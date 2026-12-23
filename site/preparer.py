# Copie des livrables, des visuels et des polices dans le site avant le rendu (lancé par Quarto, bibliothèque standard seulement).
import shutil
from pathlib import Path

SITE = Path(__file__).resolve().parent
RACINE = SITE.parent
FICHIERS = SITE / "fichiers"

COPIES = [
    "livrables/notes/synthese_direction.pdf",
    "livrables/notes/note_bilan_absenteisme_2025.pdf",
    "livrables/notes/note_bilan_absenteisme_T3_2026.pdf",
    "livrables/notes/veille_absenteisme.pdf",
    "livrables/notes/note_rgpd.pdf",
    "livrables/notes/guide_passation.pdf",
    "livrables/notes/note_diagnostic_organisationnel.pdf",
    "livrables/cadrage/note_cadrage.pdf",
    "livrables/cadrage/fiche_demande_etude.pdf",
    "cadrage/jalons.xlsx",
    "livrables/bilans/bilan_absenteisme_2025.xlsx",
    "livrables/bilans/bilan_absenteisme_T3_2026.xlsx",
    "livrables/diagnostic_organisationnel/diagnostic_organisationnel.xlsx",
    "livrables/open_data/absenteisme_trimestriel_direction_categorie.csv",
    "livrables/open_data/schema.json",
    "livrables/qualite/rapport_qualite.html",
    "livrables/qualite/anomalies.xlsx",
    "livrables/geo/diagnostic_territorial.gpkg",
    "livrables/geo/diagnostic_territorial.qgz",
    "livrables/geo/synthese_territoires.csv",
    "livrables/cartes/carte_interactive.html",
    "livrables/cartes/carte_residence_agents.png",
    "livrables/cartes/carte_absenteisme_sites.png",
    "livrables/cartes/carte_flux_domicile_travail.png",
    "livrables/captures/carte_interactive.png",
    "livrables/captures/metabase_tableau_de_bord.png",
    "livrables/captures/metabase_apercu.png",
    "livrables/captures/metabase_filtre_direction.png",
    "livrables/captures/shiny_prospective.png",
    "livrables/captures/streamlit_impact.png",
    "livrables/notes/figures/synthese_departs.png",
    "livrables/notes/figures/note_bilan_absenteisme_2025_directions.png",
]

FICHIERS.mkdir(exist_ok=True)
for relatif in COPIES:
    source = RACINE / relatif
    if source.exists():
        shutil.copy2(source, FICHIERS / source.name)
shutil.copytree(RACINE / "livrables" / "dbt_docs", FICHIERS / "dbt_docs", dirs_exist_ok=True)
# polices web (WOFF2) et visuels du portfolio (produits par outils/visuels_site.py) :
# dossiers recréés à chaque rendu pour ne pas garder de fichier retiré de la source
for source, cible in [(RACINE / "charte" / "polices" / "web", SITE / "polices"), (RACINE / "livrables" / "site", SITE / "visuels")]:
    shutil.rmtree(cible, ignore_errors=True)
    shutil.copytree(source, cible)
