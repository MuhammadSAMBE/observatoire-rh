"""Génération du dictionnaire des données (docs/dictionnaire_donnees.md) depuis la base et le manifeste dbt."""

import json

from observatoire.base import lire
from observatoire.config import RACINE

COLONNES = {
    "affectation_id": "identifiant de l'affectation (un agent sur un poste, entre deux dates)",
    "age": "âge révolu au dernier jour du mois",
    "age_debut_arret": "âge révolu au premier jour de l'arrêt",
    "age_moyen": "âge moyen des agents",
    "agent_id": "pseudonyme de l'agent (HMAC-SHA256 du matricule)",
    "agents_payes": "nombre d'agents ayant une paie dans le mois",
    "agents_residents": "agents sur emploi permanent résidant dans la commune",
    "anciennete_annees": "ancienneté dans la collectivité, en années",
    "annee": "année civile",
    "annee_naissance": "année de naissance",
    "arret_court": "arrêt de maladie ordinaire de 7 jours ou moins",
    "arret_id": "identifiant de l'arrêt consolidé (arrêt initial et prolongations contiguës)",
    "arrets_accident_service": "arrêts pour accident de service ou du travail débutés dans le mois",
    "arrets_maladie_ordinaire": "arrêts de maladie ordinaire débutés dans le mois",
    "arrets_mo_1_3_jours": "arrêts de maladie ordinaire de 1 à 3 jours débutés dans le mois",
    "arrets_mo_courts": "arrêts de maladie ordinaire de 7 jours ou moins débutés dans le mois",
    "arrets_pour_100_agents": "arrêts pour raison de santé débutés pour 100 agents en effectif moyen",
    "arrets_sante": "arrêts pour raison de santé débutés dans la période",
    "brut_total": "rémunération brute du mois, après retenues",
    "categorie": "catégorie hiérarchique (A, B, C)",
    "charges_patronales": "cotisations employeur (CNRACL ou régime général et Ircantec, maladie, CNFPT, CDG, FNAL)",
    "cia": "complément indemnitaire annuel, versé en novembre",
    "classe_duree": "classe de durée de l'arrêt",
    "code_commune": "code officiel géographique INSEE de la commune",
    "code_commune_residence": "code INSEE de la commune de résidence de l'agent",
    "code_direction": "code de la direction",
    "code_epci": "numéro SIREN de l'EPCI",
    "code_mois": "mois au format AAAA-MM",
    "code_motif": "code du motif d'absence",
    "code_site": "code du site d'affectation (S pour les sites, C pour les collèges, K pour les sites candidats)",
    "code_site_actuel": "site de la dernière affectation connue",
    "code_territoire": "code du territoire d'action départemental (T1 à T6)",
    "code_territoire_residence": "territoire d'action de la commune de résidence",
    "code_territoire_site": "territoire d'action du site d'affectation",
    "code_trimestre": "trimestre au format AAAAT1 à AAAAT4",
    "commune_residence": "nom de la commune de résidence",
    "compressible": "motif sur lequel la prévention a prise (maladie ordinaire, accidents)",
    "cout_estime": "coût direct estimé : coût employeur journalier multiplié par les jours d'absence",
    "cout_estime_absences": "coût direct estimé des absences pour raison de santé",
    "cout_total": "coût employeur : brut et charges patronales",
    "date_creation": "date de création du poste",
    "date_debut": "date de début",
    "date_entree_collectivite": "date d'entrée dans la collectivité",
    "date_fin": "date de fin (incluse)",
    "date_mouvement": "date de l'entrée ou de la sortie",
    "date_suppression": "date de suppression du poste",
    "debute_dans_periode": "arrêt débuté entre le début et la fin de la période observée",
    "delai_saisie_jours": "jours entre le début de l'arrêt et sa saisie dans le SIRH",
    "densite_code": "niveau de la grille communale de densité INSEE (1 à 7)",
    "densite_commune_residence": "niveau de densité de la commune de résidence",
    "densite_libelle": "libellé du niveau de densité INSEE",
    "cout_absences_12_mois": "coût direct estimé des absences sur douze mois glissants, en millions d'euros",
    "dga": "direction générale adjointe",
    "distance_trajet_km": "distance routière domicile-site, en kilomètres (OSRM)",
    "duree_jours": "durée calendaire de l'arrêt consolidé",
    "duree_totale_arrets_sante": "somme des durées des arrêts pour raison de santé débutés dans le mois",
    "duree_trajet_min": "durée du trajet domicile-site en voiture, en minutes (OSRM, sans congestion)",
    "duree_trajet_moyenne_min": "durée moyenne du trajet des résidents, en minutes",
    "effectif": "nombre d'agents",
    "effectif_fin_mois": "agents en poste le dernier jour du mois",
    "effectif_moyen": "jours de présence divisés par le nombre de jours de la période",
    "effectif_permanent": "agents sur emploi permanent en poste le dernier jour du mois",
    "emploi_permanent": "titulaire, stagiaire ou contractuel sur emploi permanent",
    "encadrant": "poste d'encadrement",
    "etp": "équivalent temps plein (quotité de travail)",
    "etp_permanent": "ETP des agents sur emploi permanent",
    "filiere": "filière statutaire",
    "fin_mois": "dernier jour du mois",
    "geom": "géométrie (Lambert 93, EPSG:2154)",
    "grade": "grade statutaire",
    "groupe_motif": "regroupement des motifs d'absence",
    "heures_supplementaires": "heures supplémentaires payées (IHTS), en euros",
    "ifse": "indemnité de fonctions, de sujétions et d'expertise (RIFSEEP)",
    "indice_majore": "indice majoré de l'agent",
    "jours_absence": "jours calendaires d'absence",
    "jours_absence_sante": "jours calendaires d'absence pour raison de santé (hors maternité et paternité)",
    "jours_accident_service": "jours d'absence pour accident de service ou du travail",
    "jours_accident_trajet": "jours d'absence pour accident de trajet",
    "jours_compressibles": "jours d'absence pour maladie ordinaire et accidents",
    "jours_longue_maladie": "jours de congé de longue maladie, longue durée ou grave maladie",
    "jours_maladie_ordinaire": "jours de congé de maladie ordinaire",
    "jours_maladie_professionnelle": "jours d'absence pour maladie professionnelle",
    "jours_maternite": "jours de congé de maternité",
    "jours_mois": "nombre de jours du mois",
    "jours_paternite": "jours de congé de paternité et d'accueil de l'enfant",
    "jours_presence": "jours calendaires de présence sous contrat",
    "jours_presence_etp": "jours de présence pondérés par la quotité",
    "lat_centre": "latitude du centre de la commune (WGS 84)",
    "latitude": "latitude (WGS 84)",
    "libelle_mois": "libellé court du mois",
    "libelle_motif": "libellé du motif d'absence",
    "libelle_sexe": "Femme ou Homme",
    "libelle_type_site": "libellé du type de site",
    "lon_centre": "longitude du centre de la commune (WGS 84)",
    "longitude": "longitude (WGS 84)",
    "masse_salariale": "coût employeur total du mois",
    "metier": "métier du poste",
    "mois": "premier jour du mois",
    "mois_debut": "mois de début de l'arrêt",
    "mois_naissance": "premier jour du mois de naissance (minimisation)",
    "motif": "motif du mouvement (recrutement, retraite, mutation, démission, fin de contrat)",
    "nb_enfants_a_charge": "nombre d'enfants à charge (supplément familial de traitement)",
    "nb_prolongations": "nombre de prolongations rattachées à l'arrêt",
    "nbi": "nouvelle bonification indiciaire, en euros",
    "nom_commune": "nom de la commune",
    "nom_direction": "nom de la direction",
    "nom_site": "nom du site",
    "nom_territoire": "nom du territoire d'action",
    "part_55_ans_plus": "part des agents de 55 ans et plus",
    "population": "population municipale (INSEE)",
    "poste_id": "identifiant du poste budgétaire",
    "postes_ouverts": "postes budgétaires ouverts",
    "postes_vacants": "postes ouverts non pourvus",
    "pourvu": "poste occupé le dernier jour du mois",
    "quotite": "quotité de travail (1 = temps plein)",
    "raison_sante": "motif relevant de la santé (hors maternité et paternité)",
    "regime_indemnitaire": "IFSE et CIA, en euros",
    "remuneration_brute": "rémunération brute totale, en euros",
    "retenue_absence": "retenue pour absence (jour de carence, demi-traitement), en euros",
    "retenues_absence": "retenues pour absence, en euros",
    "secret_applique": "vrai si la cellule est masquée par le secret statistique",
    "sens": "Entrée ou Sortie",
    "masse_salariale_12_mois": "masse salariale chargée des emplois permanents sur douze mois glissants, en millions d'euros",
    "ordre": "ordre d'affichage dans le tableau de bord",
    "code_indicateur": "code de l'indicateur clé",
    "indicateur": "libellé de l'indicateur clé",
    "periode": "fin de mois (situation) ou 12 mois glissants (flux)",
    "nature": "taux, agents, etp, millions ou ans : fixe le format et l'unité de l'écart",
    "valeur": "valeur de l'indicateur le mois de référence",
    "valeur_n1": "valeur de l'indicateur douze mois plus tôt",
    "libelle_mois_n1": "libellé du mois situé douze mois plus tôt",
    "ecart": "valeur moins valeur N-1, en points de pourcentage pour les taux",
    "unite_ecart": "unité de l'écart (pt, agents, ETP, M€, ans)",
    "valeur_texte": "valeur rédigée au format français, affichée dans le tableau de bord",
    "ecart_texte": "écart sur un an rédigé au format français, par exemple « -0,3 pt par rapport à sept. 2025 »",
    "perimetre": "nom de la direction, ou « Ensemble de la collectivité »",
    "sexe": "F ou M",
    "sft": "supplément familial de traitement, en euros",
    "statut": "titulaire, stagiaire, contractuel permanent ou contractuel non permanent",
    "taux_absenteisme_12_mois": "taux d'absentéisme pour raison de santé sur les douze mois glissants qui se terminent le mois considéré",
    "taux_absenteisme_mo": "taux d'absentéisme pour maladie ordinaire",
    "taux_absenteisme_mo_12_mois": "taux d'absentéisme pour maladie ordinaire sur les douze mois glissants qui se terminent le mois considéré",
    "taux_absenteisme_sante": "jours d'absence pour raison de santé divisés par les jours de présence",
    "taux_vacance": "postes vacants divisés par postes ouverts",
    "teletravail_jours_semaine": "jours de télétravail autorisés par semaine",
    "territoire_residence": "territoire d'action de résidence",
    "territoire_site": "territoire d'action du site",
    "traitement_indiciaire": "traitement indiciaire brut : indice majoré × valeur du point × quotité",
    "tranche_age": "tranche d'âge",
    "trimestre": "numéro du trimestre (1 à 4)",
    "type_site": "type de site (siège, solidarités, routes, collège, culture, environnement, candidat)",
}


def ecrire() -> None:
    manifeste = json.loads((RACINE / "dbt" / "target" / "manifest.json").read_text(encoding="utf-8"))
    descriptions = {v["name"]: v["description"] for v in manifeste["nodes"].values() if v["resource_type"] == "model"}
    colonnes = lire("""
        select table_schema, table_name, column_name, data_type
        from information_schema.columns
        where table_schema in ('marts', 'diffusion')
        order by table_schema, table_name, ordinal_position""")
    lignes = ["# Dictionnaire des données\n",
              "Généré par `python -m observatoire.documentation` à partir de la base et du manifeste dbt. "
              "Les tables du schéma `marts` sont réservées au service Études et Données ; les vues du schéma `diffusion` "
              "portent des données agrégées, secret statistique appliqué.\n"]
    manquantes = set()
    for (schema, table), g in colonnes.groupby(["table_schema", "table_name"], sort=False):
        lignes.append(f"\n## {schema}.{table}\n")
        if descriptions.get(table):
            lignes.append(descriptions[table].strip() + "\n")
        lignes.append("| Colonne | Type | Description |\n|---|---|---|")
        for r in g.itertuples():
            description = COLONNES.get(r.column_name, "")
            if not description and r.column_name.endswith("_n1") and r.column_name[:-3] in COLONNES:
                description = COLONNES[r.column_name[:-3]] + " ; valeur du même mois de l'année précédente"
            if not description:
                manquantes.add(r.column_name)
            lignes.append(f"| `{r.column_name}` | {r.data_type} | {description} |")
    (RACINE / "docs" / "dictionnaire_donnees.md").write_text("\n".join(lignes) + "\n", encoding="utf-8")
    if manquantes:
        print("colonnes sans description :", ", ".join(sorted(manquantes)))


if __name__ == "__main__":
    ecrire()
