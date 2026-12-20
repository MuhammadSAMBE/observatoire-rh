import json
import shutil
import subprocess

import pandas as pd
import pytest

from observatoire import prospective
from observatoire.config import RACINE
from observatoire.prospective import Scenario, probabilite_depart, projeter_departs

TAUX = {58: 0.0, 60: 0.01, 62: 0.2, 64: 0.45, 65: 0.5}


def test_probabilite_depart():
    assert probabilite_depart(40, TAUX) == 0.0
    assert probabilite_depart(62, TAUX) == 0.2
    assert probabilite_depart(65, TAUX) == 0.5
    assert probabilite_depart(66, TAUX) == 1.0
    assert probabilite_depart(64, TAUX, multiplicateur=3) == 1.0


def test_departs_bornes_par_les_effectifs():
    cohortes = pd.DataFrame({"age": [30, 61, 64], "categorie": ["A", "C", "C"], "sexe": ["F", "M", "F"],
                             "agents": [100, 50, 20], "etp": [100, 50, 20]})
    d = projeter_departs(cohortes, Scenario(horizon=10))
    assert d.departs.min() >= 0
    # tous les agents de 61 et 64 ans sont partis au bout de dix ans, aucun de ceux de 30 ans
    assert d.departs.sum() == pytest.approx(70)
    assert d[d.categorie == "A"].departs.sum() == 0


def test_propension_augmente_les_departs_a_cinq_ans():
    bas = prospective.synthese(Scenario(multiplicateur_departs=0.8))["departs_5_ans"]
    haut = prospective.synthese(Scenario(multiplicateur_departs=1.2))["departs_5_ans"]
    assert bas < haut


def test_effet_cnracl_conforme_au_decret():
    r = prospective.synthese()
    masse = r["masse"].set_index("annee")
    tib = r["base"]["tib_titulaires_2025"]
    # +3 points en 2026 appliqués au traitement indiciaire des fonctionnaires
    assert masse.loc[2026, "effet_cnracl"] == pytest.approx(0.03 * tib, rel=1e-6)
    assert masse.loc[2029, "effet_cnracl"] == 0


def _r_disponible() -> bool:
    if shutil.which("Rscript") is None:
        return False
    return subprocess.run(["Rscript", "-e", "library(jsonlite)"], capture_output=True).returncode == 0


@pytest.mark.skipif(not _r_disponible(), reason="R ou le paquet jsonlite non installé")
def test_application_shiny_et_module_python_concordent():
    script = """
    source("R/projection.R")
    co <- read.csv("donnees/cohortes.csv"); tx <- read.csv("donnees/taux_depart_observes.csv")
    b <- jsonlite::fromJSON("donnees/base_2025.json"); pa <- jsonlite::fromJSON("donnees/parametres.json")
    d <- projeter_departs(co, tx); m <- projeter_masse(d, b, unlist(pa$taux_cnracl))
    cat(jsonlite::toJSON(list(d5 = sum(d$departs[d$annee <= 2031]), d10 = sum(d$departs), masse = m$masse), digits = 10))
    """
    sortie = subprocess.run(["Rscript", "-e", script], cwd=RACINE / "apps" / "shiny_prospective",
                            capture_output=True, text=True, check=True)
    r = json.loads(sortie.stdout)
    py = prospective.synthese()
    assert r["d5"][0] == pytest.approx(py["departs_5_ans"], rel=1e-9)
    assert r["d10"][0] == pytest.approx(py["departs_10_ans"], rel=1e-9)
    assert r["masse"] == pytest.approx(py["masse"].masse.tolist(), rel=1e-9)
