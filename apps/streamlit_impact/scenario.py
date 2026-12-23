"""Calcul d'un scénario de regroupement de sites : effets sur les trajets des agents concernés.

Utilisé par l'application (app.py) et par les figures du portfolio (outils/visuels_site.py), pour que les deux
affichent les mêmes résultats.
"""

from dataclasses import dataclass

import pandas as pd

JOURS_TRAVAILLES = 205


@dataclass
class Parametres:
    jours_tt: int = 0            # jours de télétravail supplémentaires par semaine
    part_eligible: float = 0.6   # part des agents éligibles à ce télétravail supplémentaire
    emission: float = 0.218      # kgCO2e par km en voiture
    cout_km: float = 0.636       # euros par km, barème fiscal 5 CV
    part_voiture: float = 0.8    # part des trajets faits en voiture


def detail(flux: pd.DataFrame, trajets: pd.DataFrame, origine: list[str], accueil: str) -> pd.DataFrame:
    """Une ligne par commune de résidence, site d'origine, catégorie et télétravail : trajet avant et après."""
    concernes = flux[flux.code_site.isin(origine)].copy()
    avant = concernes.merge(trajets, on=["code_commune", "code_site"], how="left")
    apres = concernes.assign(code_site=accueil).merge(trajets, on=["code_commune", "code_site"], how="left")
    c = avant[["code_commune", "categorie", "teletravail_jours", "agents", "duree_min", "distance_km"]].copy()
    c["duree_apres"] = apres.duree_min.to_numpy()
    c["distance_apres"] = apres.distance_km.to_numpy()
    c["ecart_min"] = c.duree_apres - c.duree_min
    return c


def effets(c: pd.DataFrame, p: Parametres) -> dict[str, float]:
    """Indicateurs du scénario, calculés sur le détail renvoyé par `detail`."""
    jours_avant = c.teletravail_jours.map(lambda t: (5 - t) / 5 * JOURS_TRAVAILLES)
    jours_apres = ((5 - c.teletravail_jours) / 5 - p.part_eligible * p.jours_tt / 5).clip(lower=0) * JOURS_TRAVAILLES
    km_avant = (c.agents * c.distance_km * 2 * jours_avant).sum()
    km_apres = (c.agents * c.distance_apres * 2 * jours_apres).sum()
    agents = c.agents.sum()
    return {
        "agents": agents,
        "trajet_avant": (c.agents * c.duree_min).sum() / agents,
        "trajet_apres": (c.agents * c.duree_apres).sum() / agents,
        "ecart_moyen": (c.agents * c.ecart_min).sum() / agents,
        "allonges_15": c.loc[c.ecart_min > 15, "agents"].sum(),
        "allonges_30": c.loc[c.ecart_min > 30, "agents"].sum(),
        "raccourcis_5": c.loc[c.ecart_min < -5, "agents"].sum(),
        "km_avant": km_avant,
        "km_apres": km_apres,
        "co2_avant": km_avant * p.part_voiture * p.emission / 1000,
        "co2_apres": km_apres * p.part_voiture * p.emission / 1000,
        "cout_avant": km_avant * p.part_voiture * p.cout_km,
        "cout_apres": km_apres * p.part_voiture * p.cout_km,
        "heures_supplementaires": (c.agents * c.ecart_min.clip(lower=0) * 2 * jours_apres).sum() / 60,
    }
