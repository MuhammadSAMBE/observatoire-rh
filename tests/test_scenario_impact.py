"""Le calcul du scénario de l'étude d'impact redonne les valeurs affichées par l'application (scénario par défaut)."""

import sys
from pathlib import Path

import pandas as pd
import pytest

APP = Path(__file__).resolve().parents[1] / "apps" / "streamlit_impact"
sys.path.insert(0, str(APP))
from scenario import Parametres, detail, effets  # noqa: E402


@pytest.fixture(scope="module")
def donnees():
    lire = lambda nom: pd.read_csv(APP / "donnees" / nom, dtype={"code_commune": str})  # noqa: E731
    return lire("flux_domicile_travail.csv"), lire("temps_trajet.csv")


def test_scenario_par_defaut(donnees):
    flux, trajets = donnees
    e = effets(detail(flux, trajets, ["S02", "S03"], "K01"), Parametres())
    assert e["agents"] == 550
    assert round(e["trajet_apres"]) == 22 and round(e["ecart_moyen"], 1) == 4.0
    assert e["allonges_15"] == 0 and e["raccourcis_5"] == 65
    assert round(e["km_apres"] / 1e6, 2) == 3.32 and round(100 * (e["km_apres"] / e["km_avant"] - 1), 1) == 32.4
    assert round(e["co2_apres"]) == 579 and round(e["co2_apres"] - e["co2_avant"]) == 142
    assert round(e["cout_apres"] / 1e6, 2) == 1.69 and round((e["cout_apres"] - e["cout_avant"]) / 1e3) == 413
    assert round(e["heures_supplementaires"]) == 16887


def test_teletravail_reduit_les_kilometres(donnees):
    flux, trajets = donnees
    c = detail(flux, trajets, ["S02", "S03"], "K04")
    sans, avec = effets(c, Parametres()), effets(c, Parametres(jours_tt=1))
    assert avec["km_apres"] < sans["km_apres"]
    assert avec["km_apres"] < avec["km_avant"]  # à Castelnau-le-Lez, un jour de plus fait baisser les kilomètres
