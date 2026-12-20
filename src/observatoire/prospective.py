"""Projection des départs à la retraite et de la masse salariale (même méthode que l'application Shiny)."""

import json
from dataclasses import dataclass, field

import pandas as pd

from observatoire.config import RACINE, parametres

DONNEES = RACINE / "apps" / "shiny_prospective" / "donnees"

# Taux annuels de départ à la retraite par âge en début de période, observés sur les deux dernières années
# (fichier taux_depart_observes.csv) ; au-delà de 66 ans le départ est certain (limite d'âge à 67 ans).


@dataclass
class Scenario:
    nom: str = "Tendanciel"
    multiplicateur_departs: float = 1.0
    gvt_positif: float = 0.012
    ecart_noria: float = 0.18
    taux_remplacement: float = 1.0
    hausse_point: dict[int, float] = field(default_factory=dict)
    annee_debut: int = 2027
    horizon: int = 10


def taux_observes() -> dict[int, float]:
    t = pd.read_csv(DONNEES / "taux_depart_observes.csv")
    return dict(zip(t.age, t.taux_depart))


def probabilite_depart(age: int, taux: dict[int, float], multiplicateur: float = 1.0) -> float:
    if age >= 66:
        return 1.0
    return min(1.0, taux.get(min(age, max(taux)), 0.0) * multiplicateur)


def projeter_departs(cohortes: pd.DataFrame, scenario: Scenario) -> pd.DataFrame:
    """Départs attendus par année et catégorie, sur la population en poste au 30 septembre 2026."""
    lignes = []
    taux = taux_observes()
    restants = cohortes.assign(reste=cohortes.agents.astype(float))
    for k in range(scenario.horizon):
        annee = scenario.annee_debut + k
        age = restants.age + k
        p = age.map(lambda a: probabilite_depart(a, taux, scenario.multiplicateur_departs))
        departs = restants.reste * p
        restants = restants.assign(reste=restants.reste - departs)
        par_cat = departs.groupby(restants.categorie).sum()
        for cat, n in par_cat.items():
            lignes.append({"annee": annee, "categorie": cat, "departs": n})
    return pd.DataFrame(lignes)


def projeter_masse(departs: pd.DataFrame, scenario: Scenario, base: dict) -> pd.DataFrame:
    """Masse salariale (coût total chargé, emploi permanent) depuis la base 2025."""
    taux_cnracl = {int(k): v for k, v in parametres()["taux_cnracl_employeur"].items()}
    effectif = base["effectif"]
    masse, tib = base["masse_2025"], base["tib_titulaires_2025"]
    lignes = []
    departs_annuels = departs.groupby("annee").departs.sum()
    for annee in range(2026, scenario.annee_debut + scenario.horizon):
        t_prec = taux_cnracl.get(annee - 1, taux_cnracl[max(taux_cnracl)])
        t = taux_cnracl.get(annee, taux_cnracl[max(taux_cnracl)])
        point = scenario.hausse_point.get(annee, 0.0)
        n_departs = departs_annuels.get(annee, departs_annuels.iloc[0] if annee < scenario.annee_debut else 0.0)
        cout_moyen = masse / effectif
        noria = n_departs * scenario.taux_remplacement * cout_moyen * scenario.ecart_noria
        non_remplacement = n_departs * (1 - scenario.taux_remplacement) * cout_moyen
        effet_cnracl = (t - t_prec) * tib
        effet_gvt = masse * scenario.gvt_positif
        effet_point = masse * point * base["part_indiciaire"]
        masse = masse + effet_gvt + effet_point - noria - non_remplacement + effet_cnracl
        tib = tib * (1 + scenario.gvt_positif + point) * (1 - n_departs * (1 - scenario.taux_remplacement) / effectif)
        effectif -= n_departs * (1 - scenario.taux_remplacement)
        lignes.append({"annee": annee, "masse": masse, "effet_gvt": effet_gvt, "effet_noria": -noria,
                       "effet_point": effet_point, "effet_cnracl": effet_cnracl, "effet_non_remplacement": -non_remplacement,
                       "effectif": effectif, "departs": n_departs})
    return pd.DataFrame(lignes)


def base_2025() -> dict:
    historique = pd.read_csv(DONNEES / "masse_salariale_historique.csv")
    base = json.loads((DONNEES / "base_2025.json").read_text(encoding="utf-8"))
    base["masse_totale_2025"] = float(historique.loc[historique.annee == 2025, "masse_salariale_millions"].iloc[0]) * 1e6
    return base


def synthese(scenario: Scenario | None = None) -> dict:
    scenario = scenario or Scenario()
    cohortes = pd.read_csv(DONNEES / "cohortes.csv")
    departs = projeter_departs(cohortes, scenario)
    effectif = cohortes.agents.sum()
    a5 = departs[departs.annee < scenario.annee_debut + 5]
    resultat = {
        "effectif": int(effectif),
        "departs_5_ans": float(a5.departs.sum()),
        "departs_10_ans": float(departs.departs.sum()),
        "part_5_ans": float(a5.departs.sum() / effectif),
        "part_10_ans": float(departs.departs.sum() / effectif),
        "departs_5_ans_par_categorie": a5.groupby("categorie").departs.sum().to_dict(),
        "part_5_ans_par_categorie": (a5.groupby("categorie").departs.sum()
                                     / cohortes.groupby("categorie").agents.sum()).to_dict(),
    }
    base = base_2025()
    masse = projeter_masse(departs, scenario, base)
    resultat["masse"] = masse
    resultat["departs"] = departs
    resultat["base"] = base
    return resultat


if __name__ == "__main__":
    r = synthese()
    print({k: v for k, v in r.items() if k not in ("masse", "departs")})
    print(r["masse"].assign(masse=lambda d: (d.masse / 1e6).round(1)).round(0).to_string())
