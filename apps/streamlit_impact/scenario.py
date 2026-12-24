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


SEUIL_COMMUNE = 5      # communes de moins de 5 agents non représentées sur la carte
SEUIL_ALLONGE = 15     # minutes : au-delà, le trajet est dit fortement allongé

# classes de la carte, dans l'ordre de la légende : (clé, libellé)
CLASSES_CARTE = [
    ("allonge", "Trajet allongé de plus de 15 min"),
    ("modere", "Trajet allongé de 15 min au plus"),
    ("raccourci", "Trajet raccourci ou inchangé"),
]


def classe_ecart(ecart: float) -> str:
    """Classe de la carte selon l'écart moyen de trajet de la commune, en minutes."""
    if ecart > SEUIL_ALLONGE:
        return "allonge"
    return "raccourci" if ecart <= 0 else "modere"


def par_commune(c: pd.DataFrame, communes: pd.DataFrame) -> pd.DataFrame:
    """Agents et écart moyen de trajet par commune de résidence, communes d'au moins SEUIL_COMMUNE agents."""
    g = c.assign(pondere=c.agents * c.ecart_min).groupby("code_commune")[["agents", "pondere"]].sum().reset_index()
    g["ecart"] = g.pondere / g.agents
    g = g.drop(columns="pondere").merge(communes, on="code_commune")
    g = g[g.agents >= SEUIL_COMMUNE].copy()
    g["classe"] = g.ecart.map(classe_ecart)
    return g


def classes_legende(communes_carte: pd.DataFrame) -> list[tuple[str, str]]:
    """Classes de la légende : seulement celles qui figurent sur la carte, dans l'ordre de CLASSES_CARTE."""
    presentes = set(communes_carte.classe)
    return [(cle, libelle) for cle, libelle in CLASSES_CARTE if cle in presentes]
