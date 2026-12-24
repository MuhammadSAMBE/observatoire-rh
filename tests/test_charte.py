"""La charte graphique est la seule référence des couleurs : contrastes, dégradé et fichiers dérivés."""

import re

import pytest

from observatoire.charte import CHARTE, COULEURS, DEGRADE, contraste, fichiers_derives, luminance, polices_applications
from observatoire.config import RACINE

HEXA = re.compile(r"#[0-9A-Fa-f]{6}\b")
# fichiers où une couleur écrite en dur est permise : la charte elle-même et les fichiers dérivés qu'elle génère
DERIVES = {chemin.resolve() for chemin in fichiers_derives()}
SOURCES = ["src", "apps", "outils", "charte/typst", "site", "dbt/models", "dbt/macros"]
EXTENSIONS = {".py", ".R", ".typ", ".scss", ".qmd", ".sql", ".toml", ".css"}


@pytest.mark.parametrize("premier_plan, arriere_plan", CHARTE["contrastes"])
def test_contrastes_du_texte(premier_plan, arriere_plan):
    rapport = contraste(COULEURS[premier_plan], COULEURS[arriere_plan])
    assert rapport >= 4.5, f"{premier_plan} sur {arriere_plan} : {rapport:.2f}"


def test_couleurs_claires_reservees_aux_aplats():
    # le vert d'eau et l'anis n'atteignent pas le contraste du texte sur fond blanc : la charte les interdit en texte
    for nom in ("vert_eau", "anis"):
        assert contraste(COULEURS[nom], COULEURS["blanc"]) < 4.5
        assert [nom, "blanc"] not in CHARTE["contrastes"]


def test_degrade_ordonne():
    # luminosité strictement décroissante : l'ordre des classes reste lisible sans percevoir les teintes
    luminances = [luminance(c) for c in DEGRADE]
    assert luminances == sorted(luminances, reverse=True) and len(set(luminances)) == len(luminances)
    assert COULEURS["prune"] in DEGRADE


def test_fichiers_derives_a_jour():
    for chemin, contenu in fichiers_derives().items():
        assert chemin.exists(), f"{chemin} absent : lancer python -m observatoire.charte"
        assert chemin.read_text(encoding="utf-8") == contenu, f"{chemin} périmé : lancer python -m observatoire.charte"


def test_polices_des_applications_a_jour():
    # les applications servent les mêmes fichiers de police que le site
    for cible, source in polices_applications().items():
        assert cible.exists() and cible.read_bytes() == source.read_bytes(), f"{cible} périmé : lancer python -m observatoire.charte"


def test_aucune_couleur_recopiee():
    fautes = []
    for dossier in SOURCES:
        for fichier in (RACINE / dossier).rglob("*"):
            if (fichier.suffix not in EXTENSIONS or fichier.resolve() in DERIVES
                    or any(p in fichier.parts for p in ("_site", "rsconnect", "__pycache__", ".venv"))):
                continue
            for numero, ligne in enumerate(fichier.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
                if HEXA.search(ligne):
                    fautes.append(f"{fichier.relative_to(RACINE)}:{numero}")
    assert not fautes, "couleurs écrites en dur hors de charte/charte.yml : " + ", ".join(fautes)
