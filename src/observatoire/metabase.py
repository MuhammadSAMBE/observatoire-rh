"""Création du tableau de bord stratégique dans Metabase par l'API, puis export des captures d'écran."""

import json
import os
import time
from urllib.parse import urlencode

import geopandas as gpd
import requests
from sqlalchemy import text

from observatoire.base import moteur
from observatoire.charte import DEGRADE, PRUNE, VERT_EAU
from observatoire.config import LIVRABLES, mot_de_passe_base

URL = f"http://localhost:{os.getenv('METABASE_PORT', '3000')}"
EMAIL = os.getenv("METABASE_ADMIN_EMAIL", "analyste@departement-fictif.fr")
MOT_DE_PASSE = os.getenv("METABASE_ADMIN_MOT_DE_PASSE", "")
NOM_BASE = "Infocentre RH"
NOM_COLLECTION = "Observatoire RH"
CAPTURES = LIVRABLES / "captures"


class Metabase:
    def __init__(self) -> None:
        self.s = requests.Session()

    def api(self, methode: str, chemin: str, **kwargs):
        r = self.s.request(methode, f"{URL}/api{chemin}", timeout=120, **kwargs)
        if r.status_code >= 400:
            raise RuntimeError(f"{methode} {chemin} : {r.status_code} {r.text[:500]}")
        return r.json() if r.text else None

    def connecter(self) -> None:
        if MOT_DE_PASSE in ("", "a-definir"):
            raise SystemExit("METABASE_ADMIN_MOT_DE_PASSE manque dans .env : lancer infra/creer_env.sh ou le renseigner.")
        for _ in range(60):
            try:
                if requests.get(f"{URL}/api/health", timeout=5).json().get("status") == "ok":
                    break
            except requests.RequestException:
                pass
            time.sleep(5)
        proprietes = self.api("GET", "/session/properties")
        if not proprietes.get("has-user-setup"):
            self.api("POST", "/setup", json={
                "token": proprietes["setup-token"],
                "user": {"first_name": "Analyste", "last_name": "Études et Données", "email": EMAIL,
                         "password": MOT_DE_PASSE, "site_name": "Observatoire RH"},
                "prefs": {"site_name": "Observatoire RH", "site_locale": "fr", "allow_tracking": False},
            })
        session = self.api("POST", "/session", json={"username": EMAIL, "password": MOT_DE_PASSE})
        self.s.headers["X-Metabase-Session"] = session["id"]
        self.session = session["id"]
        # formats français : virgule décimale, espace pour les milliers
        self.api("PUT", "/setting/site-locale", json={"value": "fr"})
        self.api("PUT", "/setting/custom-formatting", json={"value": {
            "type/Number": {"number_separators": ", "},
            "type/Temporal": {"date_style": "MMMM YYYY", "date_abbreviate": True}}})
        utilisateur = self.api("GET", "/user/current")
        self.api("PUT", f"/user/{utilisateur['id']}", json={"locale": "fr"})

    def base_infocentre(self) -> int:
        details = {"host": "base", "port": 5432, "dbname": os.getenv("PG_BASE", "observatoire"),
                   "user": os.getenv("PG_UTILISATEUR", "analyste"), "password": mot_de_passe_base(),
                   "schema-filters-type": "inclusion", "schema-filters-patterns": "marts,diffusion", "ssl": False}
        for base in self.api("GET", "/database")["data"]:
            if base["name"] == NOM_BASE:
                # met à jour la connexion si le mot de passe de la base a changé
                self.api("PUT", f"/database/{base['id']}", json={"details": details})
                return base["id"]
        base = self.api("POST", "/database", json={
            "engine": "postgres", "name": NOM_BASE, "is_full_sync": True, "details": details})
        return base["id"]

    def collection(self) -> int:
        for c in self.api("GET", "/collection"):
            if c.get("name") == NOM_COLLECTION and not c.get("archived"):
                self.api("PUT", f"/collection/{c['id']}", json={"archived": True})
        return self.api("POST", "/collection", json={"name": NOM_COLLECTION, "color": PRUNE,
                                                      "description": "Tableau de bord stratégique de la DGA RH (données simulées)"})["id"]

    def question(self, collection: int, nom: str, requete: dict, affichage: str, reglages: dict) -> int:
        return self.api("POST", "/card", json={"name": nom, "collection_id": collection, "display": affichage,
                                               "dataset_query": requete, "visualization_settings": reglages})["id"]

    def geojson(self) -> None:
        territoires = gpd.read_postgis(
            "select c.code_territoire, t.nom_territoire, st_union(c.geom) as geom from referentiel.communes c "
            "join referentiel.territoires t using (code_territoire) group by 1, 2", moteur(), geom_col="geom")
        territoires["geom"] = territoires.geom.simplify(150)
        dossier = LIVRABLES / "geo" / "metabase"
        dossier.mkdir(parents=True, exist_ok=True)
        territoires.to_crs(4326).to_file(dossier / "territoires.json", driver="GeoJSON")
        try:
            self.api("PUT", "/setting/custom-geojson", json={"value": {"territoires": {
                "name": "Territoires d'action", "url": "http://geojson/territoires.json",
                "region_key": "code_territoire", "region_name": "nom_territoire"}}})
            self.carte_regions = True
        except RuntimeError as erreur:
            print(f"  carte des territoires indisponible : {erreur}")
            self.carte_regions = False


ENSEMBLE = "Ensemble de la collectivité"
MOIS_REF = "(select mois from marts.dim_mois where libelle_mois = {{mois_ref}})"
PERIMETRE = "({{direction}} = 'Ensemble de la collectivité' or d.nom_direction = {{direction}})"
GLISSANT, PRECEDENT = "12 mois glissants", "12 mois précédents"
SEUIL = 5
FILTRE_EXEMPLE = {"mois": "déc. 2025", "direction": "Direction des routes"}


def pourcentage(colonne: str, decimales: int = 1) -> dict:
    return {json.dumps(["name", colonne]): {"number_style": "percent", "decimals": decimales}}


def decimales(colonne: str, n: int) -> dict:
    return {json.dumps(["name", colonne]): {"decimals": n}}


# Indicateurs clés : code dans diffusion.diff_indicateurs_cles et titre de la carte (période comprise)
# Une ligne par thème : effectifs, absences, postes et budget
INDICATEURS = [
    ("effectif_permanent", "Effectif permanent, fin de mois"),
    ("etp_permanent", "Équivalents temps plein, fin de mois"),
    ("age_moyen", "Âge moyen, fin de mois"),
    ("taux_absenteisme", "Taux d'absentéisme, 12 mois glissants"),
    ("taux_absenteisme_mo", "Taux d'absentéisme pour maladie ordinaire, 12 mois glissants"),
    ("cout_absences", "Coût direct des absences, 12 mois glissants"),
    ("masse_salariale", "Masse salariale des emplois permanents, 12 mois glissants"),
    ("taux_vacance", "Taux de vacance des postes, fin de mois"),
    ("part_55_ans_plus", "Part des agents de 55 ans et plus, fin de mois"),
]

TEXTE_PERIODE = (
    "Mois de référence : {{mois_ref}}. Périmètre : {{direction}}.\n\n"
    "Effectifs, âge et vacance : situation au dernier jour du mois de référence. Absentéisme, masse salariale chargée "
    "des emplois permanents et coût des absences : 12 mois qui se terminent ce mois-là. Sous chaque indicateur clé, "
    "l'écart avec la même mesure un an plus tôt : en points pour les taux, en valeur pour les autres indicateurs.\n\n"
    "Données simulées. Valeurs masquées sous 5 agents."
)


def requete_indicateur(code: str, colonne: str) -> str:
    return (f"select {colonne} from diffusion.diff_indicateurs_cles "
            f"where libelle_mois = {{{{mois_ref}}}} and perimetre = {{{{direction}}}} and code_indicateur = '{code}'")


def graphiques(carte_regions: bool) -> list[dict]:
    # première série en prune, seconde en vert d'eau (charte/charte.yml)
    comparaison = {GLISSANT: {"color": PRUNE}, PRECEDENT: {"color": VERT_EAU}}
    bornes = f"bornes as (select {MOIS_REF} as fin)"
    periode = (f"case when a.mois > fin - interval '12 months' then '{GLISSANT}' else '{PRECEDENT}' end")
    q = [
        {"nom": "Taux d'absentéisme mensuel jusqu'au mois de référence", "place": (0, 0, 12, 6), "affichage": "line",
         "sql": "select a.mois, sum(a.jours_absence_sante)::numeric / sum(a.jours_presence) as \"Raison de santé\", "
                "sum(a.jours_maladie_ordinaire)::numeric / sum(a.jours_presence) as \"Maladie ordinaire\" "
                "from marts.agg_absenteisme_mensuel a join marts.dim_direction d using (code_direction) "
                f"where a.mois <= {MOIS_REF} and {PERIMETRE} group by 1 order by 1",
         "reglages": {"graph.dimensions": ["mois"], "graph.metrics": ["Raison de santé", "Maladie ordinaire"],
                      "series_settings": {"Raison de santé": {"color": PRUNE}, "Maladie ordinaire": {"color": VERT_EAU}},
                      "column_settings": {**pourcentage("Raison de santé"), **pourcentage("Maladie ordinaire")},
                      "graph.y_axis.title_text": "Taux", "graph.x_axis.title_text": ""}},
        {"nom": "Taux de vacance des postes jusqu'au mois de référence", "place": (0, 12, 12, 6), "affichage": "line",
         "sql": "select p.mois, count(*) filter (where not p.pourvu)::numeric / count(*) as \"Taux de vacance\" "
                "from marts.fct_postes_mensuels p join marts.dim_direction d using (code_direction) "
                f"where p.mois <= {MOIS_REF} and {PERIMETRE} group by 1 order by 1",
         "reglages": {"graph.dimensions": ["mois"], "graph.metrics": ["Taux de vacance"],
                      "series_settings": {"Taux de vacance": {"color": PRUNE}}, "column_settings": pourcentage("Taux de vacance"),
                      "graph.x_axis.title_text": "", "graph.y_axis.title_text": "Postes vacants / postes ouverts"}},
        {"nom": "Taux d'absentéisme par direction, 12 mois glissants et année précédente", "place": (6, 0, 12, 18), "affichage": "row",
         "sql": f"with {bornes} select d.nom_direction as \"Direction\", "
                f"sum(a.jours_absence_sante) filter (where a.mois > fin - interval '12 months')::numeric "
                f"/ sum(a.jours_presence) filter (where a.mois > fin - interval '12 months') as \"{GLISSANT}\", "
                f"sum(a.jours_absence_sante) filter (where a.mois <= fin - interval '12 months')::numeric "
                f"/ sum(a.jours_presence) filter (where a.mois <= fin - interval '12 months') as \"{PRECEDENT}\" "
                "from marts.agg_absenteisme_mensuel a join marts.dim_direction d using (code_direction) cross join bornes "
                f"where a.mois > fin - interval '24 months' and a.mois <= fin and {PERIMETRE} group by 1 order by 2 desc",
         "reglages": {"graph.dimensions": ["Direction"], "graph.metrics": [GLISSANT, PRECEDENT],
                      "series_settings": comparaison, "column_settings": {**pourcentage(GLISSANT), **pourcentage(PRECEDENT)},
                      "graph.show_values": False,
                      "graph.y_axis.title_text": "", "graph.x_axis.title_text": ""}},
        {"nom": "Jours d'absence pour raison de santé par motif, 12 mois glissants et année précédente", "place": (6, 12, 12, 9),
         "affichage": "row",
         "sql": f"with {bornes} select v.motif as \"Motif\", "
                f"sum(v.jours) filter (where a.mois > fin - interval '12 months') as \"{GLISSANT}\", "
                f"sum(v.jours) filter (where a.mois <= fin - interval '12 months') as \"{PRECEDENT}\" "
                "from marts.agg_absenteisme_mensuel a join marts.dim_direction d using (code_direction) cross join bornes "
                "cross join lateral (values ('Maladie ordinaire', a.jours_maladie_ordinaire), "
                "('Longue maladie, longue durée, grave maladie', a.jours_longue_maladie), "
                "('Accident de service ou du travail', a.jours_accident_service), "
                "('Maladie professionnelle', a.jours_maladie_professionnelle), ('Accident de trajet', a.jours_accident_trajet)) v(motif, jours) "
                f"where a.mois > fin - interval '24 months' and a.mois <= fin and {PERIMETRE} group by 1 order by 2 desc",
         "reglages": {"graph.dimensions": ["Motif"], "graph.metrics": [GLISSANT, PRECEDENT], "series_settings": comparaison,
                      "graph.show_values": True, "graph.y_axis.title_text": "", "graph.x_axis.title_text": ""}},
        {"nom": "Absentéisme des sites, 12 mois glissants (secret statistique appliqué)", "place": (24, 0, 12, 9), "affichage": "map",
         "sql": f"with {bornes}, "
                "abs as (select a.code_site, sum(a.jours_presence) / 365.0 as effectif_moyen, "
                "sum(a.jours_absence_sante)::numeric / sum(a.jours_presence) as taux "
                "from marts.agg_absenteisme_mensuel a join marts.dim_direction d using (code_direction) cross join bornes "
                f"where a.mois > fin - interval '12 months' and a.mois <= fin and {PERIMETRE} group by 1), "
                "eff as (select e.code_site, count(*) as effectif from marts.fct_effectifs_mensuels e "
                "join marts.dim_direction d using (code_direction) cross join bornes "
                f"where e.emploi_permanent and e.mois = fin and {PERIMETRE} group by 1) "
                "select s.nom_site as \"Site\", s.libelle_type_site as \"Type\", s.latitude, s.longitude, eff.effectif as \"Effectif\", "
                f"case when abs.effectif_moyen >= {SEUIL} then round(abs.taux, 4) end as \"Taux\" "
                f"from marts.dim_site s join eff using (code_site) left join abs using (code_site) where eff.effectif >= {SEUIL}",
         "reglages": {"map.type": "pin", "map.latitude_column": "latitude", "map.longitude_column": "longitude",
                      "map.center_latitude": 43.6, "map.center_longitude": 3.4, "map.zoom": 8,
                      "column_settings": pourcentage("Taux")}},
        {"nom": "Agents permanents par âge et par sexe, fin de mois", "place": (15, 12, 12, 9), "affichage": "bar",
         "sql": "select replace(e.tranche_age, 'Moins de 30 ans', '20 à 29 ans') as \"Tranche d'âge\", "
                "case e.sexe when 'F' then 'Femmes' else 'Hommes' end as \"Sexe\", "
                f"case when count(*) >= {SEUIL} then count(*) end as \"Agents\" "
                "from marts.fct_effectifs_mensuels e join marts.dim_direction d using (code_direction) "
                f"where e.emploi_permanent and e.mois = {MOIS_REF} and {PERIMETRE} group by 1, 2 order by 1",
         "reglages": {"graph.dimensions": ["Tranche d'âge", "Sexe"], "graph.metrics": ["Agents"],
                      "series_settings": {"Hommes": {"color": PRUNE}, "Femmes": {"color": VERT_EAU}}}},
    ]
    if carte_regions:
        q.append({"nom": "Agents permanents par territoire de résidence, fin de mois", "place": (24, 12, 12, 9), "affichage": "map",
                  "sql": "select e.code_territoire_residence as code_territoire, "
                         f"case when count(*) >= {SEUIL} then count(*) end as agents "
                         "from marts.fct_effectifs_mensuels e join marts.dim_direction d using (code_direction) "
                         f"where e.emploi_permanent and e.mois = {MOIS_REF} and {PERIMETRE} "
                         "and e.code_territoire_residence is not null group by 1",
                  "reglages": {"map.type": "region", "map.region": "territoires", "map.dimension": "code_territoire",
                               "map.metric": "agents", "map.colors": DEGRADE}})
    q.append({"nom": "Masse salariale chargée des emplois permanents par DGA, 12 mois glissants et année précédente (millions d'euros)",
              "place": (33, 0, 24, 7) if carte_regions else (24, 12, 12, 9), "affichage": "table",
              "sql": f"with {bornes} select d.dga as \"DGA\", "
                     f"round((sum(m.cout_total) filter (where m.mois > fin - interval '12 months') / 1e6)::numeric, 1) as \"12 mois\", "
                     f"round((sum(m.cout_total) filter (where m.mois <= fin - interval '12 months') / 1e6)::numeric, 1) as \"N-1\", "
                     "round((100 * (sum(m.cout_total) filter (where m.mois > fin - interval '12 months') "
                     "/ sum(m.cout_total) filter (where m.mois <= fin - interval '12 months') - 1))::numeric, 1) as \"Évolution (%)\" "
                     "from marts.fct_remunerations_mensuelles m join marts.dim_direction d using (code_direction) cross join bornes "
                     f"where m.emploi_permanent and m.mois > fin - interval '24 months' and m.mois <= fin and {PERIMETRE} "
                     "group by 1 order by 2 desc",
              "reglages": {"column_settings": {**decimales("12 mois", 1), **decimales("N-1", 1), **decimales("Évolution (%)", 1)}}})
    return q


def variables(sql: str, defauts: dict) -> dict:
    """Variables de texte d'une requête SQL, obligatoires et renseignées par défaut."""
    noms = {"mois_ref": "Mois de référence", "direction": "Direction"}
    return {nom: {"id": f"variable-{nom}", "name": nom, "display-name": libelle, "type": "text",
                  "required": True, "default": defauts[nom]}
            for nom, libelle in noms.items() if "{{" + nom + "}}" in sql}


def sql_executable(sql: str, valeurs: dict) -> str:
    """Remplace les variables par des littéraux, comme le fait Metabase (sert aux tests)."""
    for nom, valeur in valeurs.items():
        sql = sql.replace("{{" + nom + "}}", "'" + valeur.replace("'", "''") + "'")
    return sql


def listes_filtres() -> tuple[list[str], list[str]]:
    with moteur().connect() as cnx:
        mois = [r[0] for r in cnx.execute(text(
            "select libelle_mois from diffusion.diff_tableau_bord_direction group by mois, libelle_mois order by mois desc"))]
        directions = [r[0] for r in cnx.execute(text(
            "select distinct perimetre from diffusion.diff_tableau_bord_direction where perimetre <> :e order by 1"),
            {"e": ENSEMBLE})]
    return mois, [ENSEMBLE, *directions]


def filtre(identifiant: str, nom: str, valeurs: list[str]) -> dict:
    return {"id": identifiant, "name": nom, "slug": identifiant, "type": "string/=", "sectionId": "string",
            "default": [valeurs[0]], "required": True, "isMultiSelect": False,
            "values_query_type": "list", "values_source_type": "static-list", "values_source_config": {"values": valeurs}}


def construire() -> int:
    mb = Metabase()
    mb.connecter()
    base = mb.base_infocentre()
    mb.api("POST", f"/database/{base}/sync_schema")
    mb.geojson()
    collection = mb.collection()
    mois, directions = listes_filtres()
    defauts = {"mois_ref": mois[0], "direction": ENSEMBLE}
    cartes = []
    liens_sql = {"mois": ["variable", ["template-tag", "mois_ref"]], "direction": ["variable", ["template-tag", "direction"]]}

    def question_sql(nom: str, sql: str, affichage: str, reglages: dict) -> tuple[int, dict]:
        balises = variables(sql, defauts)
        requete = {"type": "native", "native": {"query": sql, "template-tags": balises}, "database": base}
        liens = {k: v for k, v in liens_sql.items() if v[1][1] in balises}
        return mb.question(collection, nom, requete, affichage, reglages), liens

    # chaque indicateur clé : la valeur, et sous elle l'écart sur un an rédigé en SQL
    for i, (code, titre) in enumerate(INDICATEURS):
        ligne, colonne = 4 + 5 * (i // 3), 8 * (i % 3)
        carte, liens = question_sql(titre, requete_indicateur(code, "valeur_texte as \"Valeur\""), "scalar", {})
        cartes.append((carte, (ligne, colonne, 8, 3), liens))
        carte, liens = question_sql(f"{titre} : évolution sur un an", requete_indicateur(code, "ecart_texte as \"Évolution\""),
                                    "scalar", {"card.title": "Évolution sur un an"})
        cartes.append((carte, (ligne + 3, colonne, 8, 2), liens))
    for q in graphiques(mb.carte_regions):
        carte, liens = question_sql(q["nom"], q["sql"], q["affichage"], q["reglages"])
        ligne, colonne, largeur, haut = q["place"]
        cartes.append((carte, (4 + 5 * 3 + ligne, colonne, largeur, haut), liens))
    tableau = mb.api("POST", "/dashboard", json={
        "name": "Tableau de bord stratégique RH", "collection_id": collection,
        "description": "Indicateurs clés de la DGA RH par mois de référence et par direction, comparés à l'année précédente. "
                       "Mis à jour après chaque chargement de l'infocentre. Données simulées.",
        "width": "full",
        "parameters": [filtre("mois", "Mois de référence", mois), filtre("direction", "Direction", directions)]})
    texte = {"id": -1, "card_id": None, "row": 0, "col": 0, "size_x": 24, "size_y": 4,
             "parameter_mappings": [{"parameter_id": "mois", "target": ["text-tag", "mois_ref"]},
                                    {"parameter_id": "direction", "target": ["text-tag", "direction"]}],
             "visualization_settings": {"text": TEXTE_PERIODE, "virtual_card": {
                 "name": None, "display": "text", "visualization_settings": {}, "dataset_query": {}, "archived": False}}}
    dashcards = [texte]
    for i, (carte, place, liens) in enumerate(cartes):
        ligne, colonne, largeur, haut = place
        dashcards.append({"id": -(i + 2), "card_id": carte, "row": ligne, "col": colonne, "size_x": largeur, "size_y": haut,
                          "parameter_mappings": [{"parameter_id": p, "card_id": carte, "target": cible} for p, cible in liens.items()],
                          "visualization_settings": {}})
    mb.api("PUT", f"/dashboard/{tableau['id']}", json={"dashcards": dashcards})
    print(f"  tableau de bord {URL}/dashboard/{tableau['id']} ({len(cartes)} questions, filtres mois et direction)")
    capturer(mb.session, tableau["id"])
    return tableau["id"]


def capturer(session: str, tableau: int) -> None:
    from playwright.sync_api import sync_playwright
    CAPTURES.mkdir(parents=True, exist_ok=True)

    def ouvrir(page, adresse: str) -> None:
        page.goto(adresse, wait_until="networkidle")
        page.wait_for_timeout(6000)
        bouton = page.locator('[data-testid="sidebar-toggle"]')
        if bouton.count() and page.locator('[data-testid="main-navbar-root"]').is_visible():
            bouton.first.click()
            page.wait_for_timeout(1500)
        page.wait_for_timeout(15000)

    with sync_playwright() as p:
        navigateur = p.chromium.launch()
        contexte = navigateur.new_context(viewport={"width": 1800, "height": 3300}, device_scale_factor=2, locale="fr-FR")
        contexte.add_cookies([{"name": "metabase.SESSION", "value": session, "url": URL}])
        page = contexte.new_page()
        ouvrir(page, f"{URL}/dashboard/{tableau}")
        page.screenshot(path=str(CAPTURES / "metabase_tableau_de_bord.png"), full_page=True)
        _rogner(CAPTURES / "metabase_tableau_de_bord.png")
        page.set_viewport_size({"width": 1800, "height": 1000})
        page.wait_for_timeout(3000)
        page.screenshot(path=str(CAPTURES / "metabase_apercu.png"))
        # même tableau de bord filtré sur une direction et un mois antérieur
        ouvrir(page, f"{URL}/dashboard/{tableau}?{urlencode(FILTRE_EXEMPLE)}")
        page.screenshot(path=str(CAPTURES / "metabase_filtre_direction.png"))
        navigateur.close()
    print(f"  captures : {CAPTURES}")


def _rogner(chemin) -> None:
    # supprime la bande vide sous la dernière carte du tableau de bord
    from PIL import Image, ImageChops
    image = Image.open(chemin).convert("RGB")
    fond = Image.new("RGB", image.size, image.getpixel((image.width - 5, image.height - 5)))
    boite = ImageChops.difference(image, fond).getbbox()
    if boite:
        image.crop((0, 0, image.width, min(image.height, boite[3] + 40))).save(chemin)


if __name__ == "__main__":
    construire()
