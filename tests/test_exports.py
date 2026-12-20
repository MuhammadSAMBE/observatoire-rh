import pandas as pd
import pytest
from frictionless import Resource, Schema

from observatoire.config import LIVRABLES, RACINE
from observatoire.confidentialite import SEUIL
from observatoire.exports import SCHEMA_OPEN_DATA, arrondi_aleatoire_5

OPEN_DATA = LIVRABLES / "open_data"
APPS = RACINE / "apps"


def test_arrondi_aleatoire_en_base_5():
    valeurs = pd.Series([1, 2, 3, 4, 5, 6, 7, 12, 13] * 2000)
    arrondi = arrondi_aleatoire_5(valeurs)
    assert (arrondi % 5 == 0).all()
    assert ((arrondi - valeurs).abs() < 5).all()
    # non biaisé : la moyenne est conservée à moins de 2 %
    assert arrondi.mean() == pytest.approx(valeurs.mean(), rel=0.02)


def test_jeu_open_data_conforme_au_schema():
    rapport = Resource(path="absenteisme_trimestriel_direction_categorie.csv", basepath=str(OPEN_DATA),
                       schema=Schema.from_descriptor(SCHEMA_OPEN_DATA)).validate()
    assert rapport.valid, rapport.flatten(["rowNumber", "fieldName", "type"])[:5]


def test_jeu_open_data_respecte_le_secret():
    t = pd.read_csv(OPEN_DATA / "absenteisme_trimestriel_direction_categorie.csv")
    publiees = t[t.secret_statistique == "non"]
    assert (publiees.effectif_moyen >= SEUIL).all()
    assert t.loc[t.secret_statistique == "oui", "taux_absenteisme_sante"].isna().all()


@pytest.mark.parametrize("fichier,colonne", [
    ("shiny_prospective/donnees/cohortes.csv", "agents"),
    ("shiny_prospective/donnees/taux_depart_observes.csv", "agents"),
    ("streamlit_impact/donnees/absenteisme_par_trajet.csv", "agents"),
])
def test_donnees_des_applications_au_dessus_du_seuil(fichier, colonne):
    assert (pd.read_csv(APPS / fichier)[colonne] >= SEUIL).all()


def test_flux_publies_arrondis():
    flux = pd.read_csv(APPS / "streamlit_impact/donnees/flux_domicile_travail.csv")
    assert (flux.agents % 5 == 0).all() and (flux.agents > 0).all()


def test_aucun_identifiant_individuel_dans_les_fichiers_publies():
    interdits = {"agent_id", "matricule", "nom", "prenom", "date_naissance", "mois_naissance"}
    fichiers = list(APPS.glob("*/donnees/*.csv")) + list(OPEN_DATA.glob("*.csv"))
    assert fichiers
    for f in fichiers:
        assert not interdits & set(pd.read_csv(f, nrows=1).columns), f.name
