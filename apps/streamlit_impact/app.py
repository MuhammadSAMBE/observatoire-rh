"""Étude d'impact : regroupement de sites et télétravail, effets sur les trajets des agents."""

import json
from pathlib import Path

import altair as alt
import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from scenario import JOURS_TRAVAILLES, SEUIL_COMMUNE, Parametres, classes_legende, detail, effets, par_commune

DONNEES = Path(__file__).parent / "donnees"
# couleurs de la charte (charte/charte.yml, copiée dans donnees/charte.json par `python -m observatoire.charte`)
COULEURS = json.loads((DONNEES / "charte.json").read_text(encoding="utf-8"))["couleurs"]
PRUNE, VERT_EAU, TEXTE = COULEURS["prune"], COULEURS["vert_eau"], COULEURS["texte"]
GRIS, BLANC = COULEURS["gris"], COULEURS["blanc"]
# couleur de chaque classe de la carte (scenario.CLASSES_CARTE)
COULEUR_CLASSE = {"allonge": PRUNE, "modere": GRIS, "raccourci": VERT_EAU}


def rayon(agents: float) -> float:
    """Rayon des cercles de la carte, en pixels : la surface croît avec le nombre d'agents."""
    return 4 + agents ** 0.5


def carre(couleur_fond: str, taille: int = 14) -> str:
    return (f'<span style="display:inline-block;width:{taille}px;height:{taille}px;background:{couleur_fond};'
            f'border:2px solid {TEXTE};box-sizing:border-box;vertical-align:middle"></span>')


def rond(couleur: str, r: float) -> str:
    return (f'<span style="display:inline-block;width:{2 * r:.0f}px;height:{2 * r:.0f}px;border-radius:50%;'
            f'background:{couleur};opacity:.85;vertical-align:middle"></span>')

st.set_page_config(page_title="Étude d'impact, sites et trajets", layout="wide")
st.markdown(f"""<style>
h1, h2, h3, [data-testid="stHeading"] h1, [data-testid="stHeading"] h2, [data-testid="stHeading"] h3
  {{ color: {PRUNE} !important; font-weight: 600 !important; }}
h1, [data-testid="stHeading"] h1 {{ font-weight: 700 !important; letter-spacing: -0.02em; }}
/* noms de sites entiers dans le choix des sites regroupés, sur deux lignes si besoin */
[data-testid="stMultiSelectTagsContainer"] span {{ white-space: normal !important; overflow: visible !important;
  text-overflow: clip !important; height: auto !important; line-height: 1.25; }}
[data-testid="stMultiSelectTagsContainer"] > span > span {{ padding-top: 3px; padding-bottom: 3px; }}
[data-testid="stTable"] thead th {{ background: {COULEURS["vert_eau_clair"]} !important; color: {TEXTE}; font-weight: 600; }}
[data-testid="stTable"] tbody th {{ background: {COULEURS["blanc"]} !important; font-weight: 400; }}
</style>""", unsafe_allow_html=True)


@st.cache_data
def charger():
    flux = pd.read_csv(DONNEES / "flux_domicile_travail.csv", dtype={"code_commune": str})
    trajets = pd.read_csv(DONNEES / "temps_trajet.csv", dtype={"code_commune": str})
    sites = pd.read_csv(DONNEES / "sites.csv", dtype={"code_commune": str})
    communes = pd.read_csv(DONNEES / "communes.csv", dtype={"code_commune": str})
    absences = pd.read_csv(DONNEES / "absenteisme_par_trajet.csv")
    return flux, trajets, sites, communes, absences


def nombre(x: float, decimales: int = 0) -> str:
    texte = f"{x:,.{decimales}f}".replace(",", "\u202f").replace(".", ",")
    return texte


flux, trajets, sites, communes, absences = charger()
libelles = dict(zip(sites.code_site, sites.nom_site))
actifs = sites[sites.type_site != "candidat"]
effectif_site = flux.groupby("code_site").agents.sum()

st.title("Étude d'impact : regroupement de sites et télétravail")
st.caption("Département fictif, agents sur emploi permanent au 30 septembre 2026. Données RH simulées ; "
           "temps de trajet calculés par OSRM sur OpenStreetMap ; effectifs arrondis à 5 par cellule.")

with st.sidebar:
    st.header("Scénario")
    choix_origine = actifs[actifs.type_site.isin(["solidarites", "siege", "culture", "environnement", "routes"])]
    origine = st.multiselect(
        "Sites regroupés", choix_origine.code_site,
        default=["S02", "S03"], format_func=lambda c: f"{libelles[c]}, {nombre(effectif_site.get(c, 0))} agents")
    candidats = sites[sites.type_site == "candidat"].code_site.tolist() + actifs.code_site.tolist()
    accueil = st.selectbox("Site d'accueil", candidats, format_func=lambda c: libelles[c])
    st.header("Télétravail")
    jours_tt = st.slider("Jours de télétravail supplémentaires par semaine", 0, 2, 0)
    part_eligible = st.slider("Part des agents éligibles (%)", 0, 100, 60, step=5) / 100
    st.header("Paramètres")
    emission = st.number_input("Émissions (kgCO2e par km en voiture)", value=0.218, step=0.01, format="%.3f")
    cout_km = st.number_input("Coût du kilomètre (euros, barème 5 CV)", value=0.636, step=0.01, format="%.3f")
    part_voiture = st.slider("Part des trajets en voiture (%)", 0, 100, 80, step=5) / 100

onglet_scenario, onglet_absences, onglet_methode = st.tabs(["Scénario", "Trajet et absentéisme", "Méthode"])

with onglet_scenario:
    if not origine:
        st.info("Choisir au moins un site à regrouper.")
        st.stop()
    c = detail(flux, trajets, origine, accueil)
    e = effets(c, Parametres(jours_tt, part_eligible, emission, cout_km, part_voiture))
    agents, allonges, raccourcis = e["agents"], e["allonges_15"], e["raccourcis_5"]
    km_avant, km_apres, co2_avant, co2_apres = e["km_avant"], e["km_apres"], e["co2_avant"], e["co2_apres"]
    temps_perdu = e["heures_supplementaires"]
    st.markdown("**Tableau 1 : Effets du scénario sur les trajets des agents concernés**")
    effets = pd.DataFrame([
        ("Agents concernés", nombre(agents), ""),
        ("Trajet moyen (aller)", f"{nombre((c.agents * c.duree_apres).sum() / agents)} min",
         f"{nombre((c.agents * c.ecart_min).sum() / agents, 1)} min"),
        ("Trajet allongé de plus de 15 min", nombre(allonges), f"{nombre(100 * allonges / agents)} % des agents"),
        ("Kilomètres parcourus par an", f"{nombre(km_apres / 1e6, 2)} M", f"{nombre(100 * (km_apres / km_avant - 1), 1)} %"),
        ("Émissions annuelles", f"{nombre(co2_apres)} tCO2e", f"{nombre(co2_apres - co2_avant)} tCO2e"),
        ("Coût annuel des déplacements", f"{nombre(km_apres * part_voiture * cout_km / 1e6, 2)} M€",
         f"{nombre((km_apres - km_avant) * part_voiture * cout_km / 1e3)} k€"),
        ("Heures de trajet supplémentaires par an", nombre(temps_perdu), ""),
        ("Trajet raccourci de plus de 5 min", nombre(raccourcis), f"{nombre(100 * raccourcis / agents)} % des agents"),
    ], columns=["Indicateur", "Après regroupement", "Écart ou part"]).set_index("Indicateur")
    st.table(effets)
    st.caption("Source : infocentre RH (données simulées), temps de trajet OSRM. Les écarts sont calculés par rapport à la "
               "situation actuelle des mêmes agents. Coûts et émissions supportés par les agents, hors indemnités éventuelles.")

    gauche, droite = st.columns([3, 2])
    with gauche:
        st.subheader("Variation du temps de trajet par commune de résidence")
        communes_carte = par_commune(c, communes)
        carte = folium.Map(location=[43.62, 3.6], zoom_start=9, tiles="OpenStreetMap")
        # fond gris clair et pâli, pour laisser la lecture aux cercles
        carte.get_root().header.add_child(folium.Element(
            "<style>.leaflet-tile-pane { filter: grayscale(1) contrast(.75) brightness(1.12); opacity: .55; }</style>"))
        for r in communes_carte.itertuples():
            couleur = COULEUR_CLASSE[r.classe]
            folium.CircleMarker([r.lat_centre, r.lon_centre], radius=rayon(r.agents), color=BLANC, fill=True,
                                fill_color=couleur, fill_opacity=0.85, weight=1,
                                tooltip=f"{r.nom_commune} : {nombre(r.agents)} agents, {nombre(r.ecart, 1)} min").add_to(carte)
        # place des noms : le site le plus au nord a son nom au-dessus, le plus au sud en dessous,
        # les autres du côté opposé aux autres sites, pour que les noms ne se chevauchent pas
        affiches = sites[sites.code_site.isin(origine + [accueil])].sort_values("latitude", ascending=False)
        places = {}
        for rang, s in enumerate(affiches.itertuples()):
            if rang == 0:
                places[s.code_site] = "bottom:10px;left:-7px"
            elif rang == len(affiches) - 1:
                places[s.code_site] = "top:10px;left:-7px"
            else:
                autres = affiches[affiches.code_site != s.code_site].longitude.mean()
                places[s.code_site] = "left:11px;top:-9px" if s.longitude > autres else "right:11px;top:-9px"
        for code in affiches.code_site:
            s = sites[sites.code_site == code].iloc[0]
            nom = s.nom_site.replace("Site candidat ", "").replace("Maison des solidarités ", "")
            fond = TEXTE if code == accueil else BLANC
            place = places[code]
            etiquette = (f'<div style="position:relative;width:0;height:0;font:600 12px/18px sans-serif;color:{TEXTE}">'
                         f'<span style="position:absolute;left:-7px;top:-7px;line-height:0">{carre(fond)}</span>'
                         f'<span style="position:absolute;{place};white-space:nowrap;background:{BLANC};padding:0 4px">{nom}</span></div>')
            folium.Marker([s.latitude, s.longitude], tooltip=s.nom_site,
                          icon=folium.DivIcon(html=etiquette, icon_size=(0, 0), icon_anchor=(0, 0))).add_to(carte)
        points = communes_carte[["lat_centre", "lon_centre"]].values.tolist()
        points += sites[sites.code_site.isin(origine + [accueil])][["latitude", "longitude"]].values.tolist()
        carte.fit_bounds([[min(p[0] for p in points), min(p[1] for p in points)],
                          [max(p[0] for p in points), max(p[1] for p in points)]], padding=(24, 24))
        st_folium(carte, height=470, use_container_width=True, returned_objects=[])
        tailles = " ".join(f"{rond(GRIS, rayon(n))} {n}" for n in (5, 50, 200))
        classes = "".join(f"<div>{rond(COULEUR_CLASSE[cle], 6)} {libelle}</div>" for cle, libelle in classes_legende(communes_carte))
        st.markdown(f"""<div style="display:flex;flex-wrap:wrap;gap:.4rem 2rem;font-size:.9rem;line-height:1.9">
<div><div>{carre(TEXTE)} Site d'accueil</div><div>{carre(BLANC)} Site regroupé</div></div>
<div><b>Trajet moyen des agents de la commune</b>{classes}</div>
<div><b>Agents par commune</b><div>{tailles}</div></div></div>""", unsafe_allow_html=True)
        st.caption(f"Cercles : communes de résidence d'au moins {SEUIL_COMMUNE} agents, placés au centre de la commune. "
                   "Fond de carte : OpenStreetMap, passé en gris.")
    with droite:
        st.subheader("Répartition des écarts")
        classes = pd.cut(c.ecart_min, [-1000, -15, -5, 5, 15, 30, 1000],
                         labels=["raccourci de plus de 15 min", "raccourci de 5 à 15 min", "à peu près inchangé",
                                 "allongé de 5 à 15 min", "allongé de 15 à 30 min", "allongé de plus de 30 min"])
        repartition = c.groupby(classes, observed=False).agents.sum().reset_index(name="agents")
        repartition.columns = ["classe", "agents"]
        graphique = alt.Chart(repartition).mark_bar(color=VERT_EAU).encode(
            x=alt.X("agents:Q", title="Agents"), y=alt.Y("classe:N", sort=None, title=None, axis=alt.Axis(labelLimit=260)),
            color=alt.condition(alt.datum.classe == "allongé de plus de 30 min", alt.value(PRUNE), alt.value(VERT_EAU)))
        st.altair_chart(graphique, width="stretch")
        par_territoire = c.merge(communes[["code_commune", "nom_territoire"]], on="code_commune").groupby("nom_territoire").apply(
            lambda g: pd.Series({"Agents": g.agents.sum(), "Trajet actuel (min)": (g.agents * g.duree_min).sum() / g.agents.sum(),
                                 "Trajet futur (min)": (g.agents * g.duree_apres).sum() / g.agents.sum()}),
            include_groups=False)
        par_territoire = par_territoire[par_territoire.Agents >= SEUIL_COMMUNE].round(0).astype(int)
        par_territoire.index.name = "Territoire de résidence"
        st.dataframe(par_territoire, width="stretch")

with onglet_absences:
    st.subheader("Durée de trajet et absentéisme, année 2025")
    st.warning("Ce lien a été introduit dans la simulation des données. L'onglet montre comment le mesurer et le contrôler, "
               "il ne prouve pas qu'il existe dans une collectivité réelle.")
    a = absences.groupby("tranche_trajet")[["agents", "jours_presence", "jours_absence_sante", "jours_maladie_ordinaire"]].sum()
    a["Taux santé (%)"] = 100 * a.jours_absence_sante / a.jours_presence
    a["Taux maladie ordinaire (%)"] = 100 * a.jours_maladie_ordinaire / a.jours_presence
    a = a.reset_index()
    graphique = alt.Chart(a).mark_bar(color=PRUNE).encode(
        x=alt.X("tranche_trajet:N", title="Durée du trajet aller", axis=alt.Axis(labelAngle=0)),
        y=alt.Y("Taux maladie ordinaire (%):Q"))
    st.altair_chart(graphique, width="stretch")
    par_cat = absences.groupby(["tranche_trajet", "categorie"])[["jours_presence", "jours_maladie_ordinaire"]].sum().reset_index()
    par_cat["taux"] = 100 * par_cat.jours_maladie_ordinaire / par_cat.jours_presence
    st.markdown("*À catégorie identique.* La comparaison brute mélange des populations différentes : les agents de "
                "catégorie C, plus souvent absents, n'habitent pas aux mêmes distances que les agents de catégorie A.")
    st.altair_chart(alt.Chart(par_cat).mark_line(point=True).encode(
        x=alt.X("tranche_trajet:N", title="Durée du trajet aller", axis=alt.Axis(labelAngle=0)),
        y=alt.Y("taux:Q", title="Taux de maladie ordinaire (%)"),
        color=alt.Color("categorie:N", title="Catégorie", scale=alt.Scale(range=[PRUNE, VERT_EAU, GRIS]))),
        width="stretch")
    st.dataframe(a.set_index("tranche_trajet")[["agents", "Taux santé (%)", "Taux maladie ordinaire (%)"]].round(2),
                 width="stretch")

with onglet_methode:
    st.markdown(f"""
*Population.* Agents sur emploi permanent en poste au 30 septembre 2026, par commune de résidence, site, catégorie et
nombre de jours de télétravail. Chaque effectif a été arrondi aléatoirement à un multiple de 5 avant publication : les
totaux sont approchés, aucune cellule ne permet d'identifier un agent.

*Trajets.* Durée et distance en voiture entre le centre de la commune de résidence et l'adresse du site, calculées par
OSRM sur l'extrait OpenStreetMap de l'Hérault, sans congestion. Les sites candidats ont été géocodés par la Base adresse
nationale.

*Kilomètres annuels.* Distance aller-retour × jours sur site. Jours sur site : {JOURS_TRAVAILLES} jours travaillés
× (5 − jours de télétravail) / 5. Le télétravail supplémentaire s'applique à la part d'agents éligibles choisie.

*Émissions et coûts.* Kilomètres × part des trajets en voiture × facteur d'émission (ordre de grandeur de la Base
Empreinte de l'ADEME pour une voiture particulière) ou × barème kilométrique fiscal (5 CV). Ce sont des coûts supportés
par les agents.
""")
