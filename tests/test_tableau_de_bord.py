import re
from decimal import ROUND_HALF_UP, Decimal

import pandas as pd
import pytest

from observatoire.base import lire
from observatoire.metabase import (ENSEMBLE, GLISSANT, INDICATEURS, PRECEDENT, graphiques, requete_indicateur,
                                  sql_executable)

PERIMETRES = [ENSEMBLE, "Direction de l'aménagement et de l'habitat"]


@pytest.fixture(scope="module")
def mois(base):
    return lire("select libelle_mois from diffusion.diff_tableau_bord_direction group by mois, libelle_mois order by mois").libelle_mois


@pytest.mark.parametrize("perimetre", PERIMETRES)
def test_requetes_executables_pour_chaque_filtre(base, mois, perimetre):
    for libelle in (mois.iloc[0], mois.iloc[-1]):
        for q in graphiques(carte_regions=True):
            resultat = lire(sql_executable(q["sql"], {"mois_ref": libelle, "direction": perimetre}))
            assert not resultat.empty, f"{q['nom']} vide pour {libelle}, {perimetre}"


def test_annee_2025_egale_au_bilan(base):
    vue = lire("select * from diffusion.diff_tableau_bord_direction where perimetre = :p and libelle_mois = 'déc. 2025'",
               p=ENSEMBLE).iloc[0]
    annuel = lire("select extract(year from mois)::int as annee, sum(jours_absence_sante)::numeric / sum(jours_presence) as taux "
                  "from marts.agg_absenteisme_mensuel group by 1").set_index("annee").taux
    assert vue.taux_absenteisme_12_mois == pytest.approx(annuel[2025], abs=5e-5)
    assert vue.taux_absenteisme_12_mois_n1 == pytest.approx(annuel[2024], abs=5e-5)


def test_comparaison_par_direction_coherente(base):
    q = next(q for q in graphiques(True) if q["nom"].startswith("Taux d'absentéisme par direction"))
    par_direction = lire(sql_executable(q["sql"], {"mois_ref": "déc. 2025", "direction": ENSEMBLE})).set_index("Direction")
    vue = lire("select perimetre, taux_absenteisme_12_mois, taux_absenteisme_12_mois_n1 from diffusion.diff_tableau_bord_direction "
               "where libelle_mois = 'déc. 2025' and perimetre <> :p", p=ENSEMBLE).set_index("perimetre")
    assert len(par_direction) == len(vue) == 15
    ecart = (par_direction[GLISSANT].astype(float) - vue.taux_absenteisme_12_mois.astype(float)).abs()
    assert ecart.max() < 5e-5
    assert (par_direction[PRECEDENT].astype(float) - vue.taux_absenteisme_12_mois_n1.astype(float)).abs().max() < 5e-5


def test_pas_de_valeur_sous_le_seuil(base, mois):
    for q in graphiques(True):
        if "Agents" in q["sql"] or "agents" in q["sql"]:
            for perimetre in PERIMETRES:
                resultat = lire(sql_executable(q["sql"], {"mois_ref": mois.iloc[-1], "direction": perimetre}))
                colonne = "Agents" if "Agents" in resultat else "agents"
                valeurs = pd.to_numeric(resultat[colonne]).dropna()
                assert (valeurs >= 5).all(), q["nom"]


def test_chaque_indicateur_cle_a_une_valeur_et_un_ecart_en_francais(base, mois):
    for perimetre in PERIMETRES:
        for code, titre in INDICATEURS:
            for colonne in ("valeur_texte", "ecart_texte"):
                sql = sql_executable(requete_indicateur(code, colonne), {"mois_ref": mois.iloc[-1], "direction": perimetre})
                resultat = lire(sql)
                assert len(resultat) == 1, f"{titre} : {len(resultat)} lignes"
                texte = resultat.iloc[0, 0]
                assert not re.search(r"\d\.\d|\dk\b|vs\.", texte), texte
    ecarts = lire("select ecart_texte from diffusion.diff_indicateurs_cles").ecart_texte
    motif = r"^(stable|[+-]\d[\d\u202f]*(,\d)?\u00a0(pt|agents?|ETP|M€|ans?)) par rapport à \S+\.? \d{4}$"
    assert ecarts.str.match(motif).all(), ecarts[~ecarts.str.match(motif)].head().tolist()


def test_ecart_des_taux_en_points(base):
    taux = lire("select valeur, valeur_n1, ecart from diffusion.diff_indicateurs_cles where nature = 'taux'")
    # arrondi au dixième de point, demi vers le haut comme PostgreSQL
    attendu = [((Decimal(str(v)) - Decimal(str(n))) * 100).quantize(Decimal("0.1"), ROUND_HALF_UP)
               for v, n in zip(taux.valeur, taux.valeur_n1)]
    assert attendu == [Decimal(str(e)) for e in taux.ecart]


def test_masse_salariale_meme_perimetre_que_la_synthese(base):
    vue = lire("select masse_salariale_12_mois from diffusion.diff_tableau_bord_direction "
               "where perimetre = :p and libelle_mois = 'déc. 2025'", p=ENSEMBLE).iloc[0, 0]
    synthese = lire("select sum(cout_total) / 1e6 as m from marts.fct_remunerations_mensuelles "
                    "where annee = 2025 and emploi_permanent").m.iloc[0]
    assert float(vue) == pytest.approx(round(synthese, 1))
