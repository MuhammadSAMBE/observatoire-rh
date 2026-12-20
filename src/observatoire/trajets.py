"""Matrice des temps de trajet en voiture entre le centre de chaque commune et chaque site (OSRM)."""

import math

import geopandas as gpd
import numpy as np
import pandas as pd
import requests

from observatoire.config import EXTERNES

URL_OSRM = "http://localhost:5001"
FICHIER_MATRICE = EXTERNES / "temps_trajet_communes_sites.csv"


def _origines_destinations() -> tuple[pd.DataFrame, pd.DataFrame]:
    communes = gpd.read_file(EXTERNES / "referentiel_geographique.gpkg", layer="communes", ignore_geometry=True)
    sites = pd.read_csv(EXTERNES / "sites_geocodes.csv", dtype={"code_commune": str})
    return communes[["code_commune", "lon_centre", "lat_centre"]], sites[["code_site", "longitude", "latitude"]]


def osrm_disponible() -> bool:
    try:
        return requests.get(f"{URL_OSRM}/nearest/v1/driving/3.87,43.61", timeout=3).ok
    except requests.RequestException:
        return False


def matrice_osrm(origines: pd.DataFrame, destinations: pd.DataFrame, paquet: int = 100) -> pd.DataFrame:
    coord_dest = ";".join(f"{x:.5f},{y:.5f}" for x, y in destinations[["longitude", "latitude"]].to_numpy())
    resultats = []
    for debut in range(0, len(origines), paquet):
        bloc = origines.iloc[debut:debut + paquet]
        coord_orig = ";".join(f"{x:.5f},{y:.5f}" for x, y in bloc[["lon_centre", "lat_centre"]].to_numpy())
        n = len(bloc)
        url = (f"{URL_OSRM}/table/v1/driving/{coord_orig};{coord_dest}"
               f"?sources={';'.join(map(str, range(n)))}"
               f"&destinations={';'.join(map(str, range(n, n + len(destinations))))}"
               "&annotations=duration,distance")
        reponse = requests.get(url, timeout=120).json()
        durees, distances = np.array(reponse["durations"]), np.array(reponse["distances"])
        for i, commune in enumerate(bloc["code_commune"]):
            for j, site in enumerate(destinations["code_site"]):
                resultats.append((commune, site, durees[i, j] / 60, distances[i, j] / 1000))
    return pd.DataFrame(resultats, columns=["code_commune", "code_site", "duree_min", "distance_km"])


def matrice_vol_oiseau(origines: pd.DataFrame, destinations: pd.DataFrame) -> pd.DataFrame:
    # Repli sans OSRM : distance orthodromique x 1,3 (détour) à 55 km/h de moyenne
    lignes = []
    for commune, lon1, lat1 in origines.itertuples(index=False):
        for site, lon2, lat2 in destinations.itertuples(index=False):
            p1, p2 = math.radians(lat1), math.radians(lat2)
            a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
            km = 2 * 6371 * math.asin(math.sqrt(a)) * 1.3
            lignes.append((commune, site, km / 55 * 60 + 4, km))
    return pd.DataFrame(lignes, columns=["code_commune", "code_site", "duree_min", "distance_km"])


def calculer_matrice(forcer: bool = False) -> pd.DataFrame:
    if FICHIER_MATRICE.exists() and not forcer:
        return pd.read_csv(FICHIER_MATRICE, dtype={"code_commune": str})
    origines, destinations = _origines_destinations()
    if osrm_disponible():
        matrice, methode = matrice_osrm(origines, destinations), "osrm"
    else:
        matrice, methode = matrice_vol_oiseau(origines, destinations), "vol_oiseau_corrige"
    matrice["methode"] = methode
    matrice[["duree_min", "distance_km"]] = matrice[["duree_min", "distance_km"]].round(1)
    matrice.to_csv(FICHIER_MATRICE, index=False)
    print(f"Matrice des temps de trajet ({methode}) : {len(matrice)} couples commune-site")
    return matrice


if __name__ == "__main__":
    calculer_matrice(forcer=True)
