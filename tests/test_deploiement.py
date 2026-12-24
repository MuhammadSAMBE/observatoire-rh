"""Fichiers de déploiement des applications : manifeste de Posit Connect Cloud à jour, dépendances Streamlit figées,
aucune connexion à la base ni secret dans le code déployé."""

import hashlib
import json
import re

from observatoire.config import RACINE

SHINY = RACINE / "apps" / "shiny_prospective"
STREAMLIT = RACINE / "apps" / "streamlit_impact"


def test_manifeste_shiny_a_jour():
    # empreintes identiques aux fichiers : sinon relancer `make manifeste`
    manifeste = json.loads((SHINY / "manifest.json").read_text(encoding="utf-8"))
    assert manifeste["metadata"]["appmode"] == "shiny"
    for nom, info in manifeste["files"].items():
        assert hashlib.md5((SHINY / nom).read_bytes()).hexdigest() == info["checksum"], f"{nom} : manifeste périmé"
    presents = {p.relative_to(SHINY).as_posix() for p in SHINY.rglob("*") if p.is_file() and p.name != "manifest.json"
                and "rsconnect" not in p.parts and not p.name.startswith(".")}
    assert presents == set(manifeste["files"]), "fichiers de l'application absents du manifeste : relancer `make manifeste`"
    assert {"shiny", "bslib", "ggplot2", "jsonlite"} <= set(manifeste["packages"])


def test_dependances_streamlit_figees():
    lignes = [ligne for ligne in (STREAMLIT / "requirements.txt").read_text(encoding="utf-8").splitlines()
              if ligne.strip() and not ligne.startswith("#")]
    assert lignes and all(re.fullmatch(r"[A-Za-z0-9_.-]+==[0-9][0-9A-Za-z.]*", ligne) for ligne in lignes)


def test_applications_sans_base_ni_secret():
    motifs = re.compile(r"psycopg|sqlalchemy|DBI::|RPostgres|st\.secrets|Sys\.getenv|os\.environ|PG_MOT_DE_PASSE|5433")
    for dossier in (SHINY, STREAMLIT):
        for fichier in list(dossier.rglob("*.py")) + list(dossier.rglob("*.R")):
            assert not motifs.search(fichier.read_text(encoding="utf-8")), f"{fichier} : accès à la base ou secret"
