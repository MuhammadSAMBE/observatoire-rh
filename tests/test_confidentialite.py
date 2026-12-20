import pandas as pd
import pytest

from observatoire.confidentialite import MARQUE_SECRET, appliquer_secret, pseudonyme, verifier_secret

CLE = b"cle-de-test"


def test_pseudonyme_stable_et_au_bon_format():
    p = pseudonyme("M012345", CLE)
    assert p == pseudonyme("M012345", CLE)
    assert len(p) == 13 and p.startswith("A") and p[1:].isalnum() and p[1:] == p[1:].upper()


def test_pseudonyme_depend_de_la_cle_et_du_matricule():
    assert pseudonyme("M012345", CLE) != pseudonyme("M012345", b"autre-cle")
    assert pseudonyme("M012345", CLE) != pseudonyme("M012346", CLE)


def test_pseudonymes_sans_collision_sur_dix_mille_matricules():
    pseudos = {pseudonyme(f"M{i:06d}", CLE) for i in range(10_000)}
    assert len(pseudos) == 10_000


@pytest.fixture
def table():
    return pd.DataFrame({
        "direction": ["D1", "D1", "D1", "D2", "D2"],
        "categorie": ["A", "B", "C", "A", "B"],
        "agents": [3, 40, 120, 12, 30],
        "taux": [0.05, 0.07, 0.09, 0.06, 0.08],
    })


def test_secret_primaire(table):
    t = appliquer_secret(table, "agents", ["taux"])
    masquees = t[t.secret_statistique == "oui"]
    assert (masquees.agents == MARQUE_SECRET).all() and (masquees.taux == MARQUE_SECRET).all()
    assert "oui" in t.loc[table.agents < 5, "secret_statistique"].tolist()
    assert t.loc[table.direction == "D2", "secret_statistique"].eq("non").all()


def test_secret_secondaire_empeche_la_reconstitution_par_difference(table):
    t = appliquer_secret(table, "agents", ["taux"], groupe_secondaire=["direction"])
    d1 = t[t.direction == "D1"]
    # une seule cellule masquée se retrouverait par différence avec le total de la direction
    assert (d1.secret_statistique == "oui").sum() == 2
    assert t.loc[1, "secret_statistique"] == "oui"


def test_verifier_secret(table):
    assert not verifier_secret(table, "agents")
    assert verifier_secret(appliquer_secret(table, "agents"), "agents")
