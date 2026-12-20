"""Extraction des données ouvertes de référence, mises en cache dans donnees/externes."""

import io
import json
import time
from pathlib import Path

import geopandas as gpd
import pandas as pd
import requests

from observatoire.config import EXTERNES, parametres

GEO_API = "https://geo.api.gouv.fr"
WFS_IGN = "https://data.geopf.fr/wfs/ows"
GEOCODAGE = "https://data.geopf.fr/geocodage/search"
OFGL = "https://data.ofgl.fr/api/explore/v2.1/catalog/datasets/ofgl-base-departements-consolidee/exports/csv"
DENSITE_INSEE = "https://www.insee.fr/fr/statistiques/fichier/6439600/grille_densite_7_niveaux_2024.xlsx"

SESSION = requests.Session()
SESSION.headers["User-Agent"] = "observatoire-rh/1.0"


def _get(url: str, **params) -> requests.Response:
    for essai in range(4):
        try:
            reponse = SESSION.get(url, params=params, timeout=60)
            reponse.raise_for_status()
            return reponse
        except requests.RequestException:
            if essai == 3:
                raise
            time.sleep(2 * (essai + 1))
    raise RuntimeError(url)


def communes() -> gpd.GeoDataFrame:
    dep = parametres()["departement_code"]
    r = _get(
        f"{GEO_API}/departements/{dep}/communes",
        fields="nom,code,population,codeEpci,surface,codesPostaux",
        format="geojson",
        geometry="contour",
    )
    gdf = gpd.read_file(io.StringIO(r.text))
    gdf["codesPostaux"] = gdf["codesPostaux"].apply(lambda v: v if isinstance(v, str) else ",".join(v))
    gdf = gdf.rename(columns={"code": "code_commune", "nom": "nom_commune", "codeEpci": "code_epci",
                              "surface": "surface_ha", "codesPostaux": "codes_postaux"})
    centres = pd.DataFrame(
        [{"code_commune": c["code"], "lon_centre": c["centre"]["coordinates"][0], "lat_centre": c["centre"]["coordinates"][1]}
         for c in _get(f"{GEO_API}/departements/{dep}/communes", fields="code,centre").json()])
    return gdf.merge(centres, on="code_commune").to_crs(2154)


def epci() -> gpd.GeoDataFrame:
    dep = parametres()["departement_code"]
    r = _get(f"{GEO_API}/epcis", codeDepartement=dep, fields="nom,code,population",
             format="geojson", geometry="contour")
    gdf = gpd.read_file(io.StringIO(r.text))
    return gdf.rename(columns={"code": "code_epci", "nom": "nom_epci"}).to_crs(2154)


def cantons() -> gpd.GeoDataFrame:
    dep = parametres()["departement_code"]
    r = _get(WFS_IGN, service="WFS", version="2.0.0", request="GetFeature",
             typeName="ADMINEXPRESS-COG-CARTO.LATEST:canton",
             cql_filter=f"code_insee_du_departement='{dep}'", outputFormat="application/json")
    gdf = gpd.read_file(io.StringIO(r.text))
    gdf = gdf[["code_insee", "nom_officiel", "geometry"]].rename(
        columns={"code_insee": "code_canton", "nom_officiel": "nom_canton"})
    return gdf.to_crs(2154)


def densite() -> pd.DataFrame:
    contenu = _get(DENSITE_INSEE).content
    brut = pd.read_excel(io.BytesIO(contenu), header=None, dtype=str)
    ligne_entete = brut.index[brut.iloc[:, 0].str.contains("CODGEO|Code", case=False, na=False)][0]
    table = pd.read_excel(io.BytesIO(contenu), header=ligne_entete, dtype=str)
    table.columns = [str(c).strip() for c in table.columns]
    code, libelle_densite = table.columns[0], [c for c in table.columns if "niveau" in c.lower() or "dens" in c.lower()]
    table = table[table[code].str.startswith(parametres()["departement_code"], na=False)]
    colonnes = [code] + libelle_densite[:2]
    sortie = table[colonnes].copy()
    sortie.columns = ["code_commune", "densite_code", "densite_libelle"][: len(colonnes)]
    return sortie


def frais_personnel_departements() -> pd.DataFrame:
    r = _get(OFGL, delimiter=";", select="exer,dep_code,dep_name,dep_tranche_population,agregat,montant,euros_par_habitant,ptot",
             where="agregat in ('Frais de personnel','Dépenses de fonctionnement') and exer >= '2019'")
    table = pd.read_csv(io.StringIO(r.text), sep=";", dtype={"dep_code": str, "exer": int})
    return table.sort_values(["exer", "dep_code", "agregat"]).reset_index(drop=True)


def geocoder(adresse: str, code_commune: str, nom_commune: str) -> dict:
    """Géocodage BAN (Géoplateforme). Repli sur le centre de la commune si l'adresse n'est pas trouvée."""
    r = _get(GEOCODAGE, q=adresse, citycode=code_commune, limit=1)
    resultats = r.json().get("features", [])
    if resultats and resultats[0]["properties"].get("score", 0) >= 0.5:
        p = resultats[0]["properties"]
        lon, lat = resultats[0]["geometry"]["coordinates"]
        return {"adresse_ban": p["label"], "score_ban": round(p["score"], 3), "type_ban": p["type"],
                "longitude": lon, "latitude": lat}
    r = _get(GEOCODAGE, q=nom_commune, type="municipality", citycode=code_commune, limit=1)
    f = r.json()["features"][0]
    lon, lat = f["geometry"]["coordinates"]
    return {"adresse_ban": f["properties"]["label"], "score_ban": round(f["properties"]["score"], 3),
            "type_ban": "municipality", "longitude": lon, "latitude": lat}


def geocoder_sites() -> pd.DataFrame:
    import yaml
    from observatoire.config import RACINE
    org = yaml.safe_load((RACINE / "config" / "organisation.yml").read_text(encoding="utf-8"))
    noms = gpd.read_file(EXTERNES / "referentiel_geographique.gpkg", layer="communes", ignore_geometry=True)
    noms = dict(zip(noms.code_commune, noms.nom_commune))
    lignes = []
    for code, (nom, type_site, commune, adresse) in {**org["sites"], **org["sites_candidats"]}.items():
        lignes.append({"code_site": code, "nom_site": nom, "type_site": type_site, "code_commune": commune,
                       **geocoder(f"{adresse} {noms[commune]}", commune, noms[commune])})
        time.sleep(0.05)
    numero = 0
    for commune, nombre in org["colleges"].items():
        for rang in range(nombre):
            numero += 1
            point = geocoder(f"Rue du Collège {noms[commune]}", commune, noms[commune])
            if rang > 0 or point["type_ban"] == "municipality":
                # plusieurs collèges dans une même commune : décalage fixe pour éviter les points superposés
                angle = 2.4 * (rang + 1)
                point["longitude"] += 0.012 * (rang + 1) ** 0.5 * __import__("math").cos(angle)
                point["latitude"] += 0.008 * (rang + 1) ** 0.5 * __import__("math").sin(angle)
                point["type_ban"] = "municipality_decale"
            lignes.append({"code_site": f"C{numero:02d}", "nom_site": "", "type_site": "college",
                           "code_commune": commune, **point})
    for ligne in lignes:
        if ligne["type_site"] == "college":
            ligne["nom_site"] = f"Collège {ligne['code_site'][1:]} ({noms[ligne['code_commune']]})"
            time.sleep(0.05)
    sites = pd.DataFrame(lignes)
    return sites


def extraire_tout(forcer: bool = False) -> None:
    EXTERNES.mkdir(parents=True, exist_ok=True)
    gpkg = EXTERNES / "referentiel_geographique.gpkg"
    if forcer or not gpkg.exists():
        com = communes()
        com.to_file(gpkg, layer="communes", driver="GPKG")
        epci().to_file(gpkg, layer="epci", driver="GPKG")
        cantons().to_file(gpkg, layer="cantons", driver="GPKG")
        dep = com.dissolve()[["geometry"]]
        dep["nom"] = parametres()["collectivite"]
        dep.to_file(gpkg, layer="departement", driver="GPKG")
        print(f"Référentiel géographique : {len(com)} communes")
    fichier = EXTERNES / "densite_communes_insee_2024.csv"
    if forcer or not fichier.exists():
        densite().to_csv(fichier, index=False)
    fichier = EXTERNES / "ofgl_frais_personnel_departements.csv"
    if forcer or not fichier.exists():
        frais_personnel_departements().to_csv(fichier, index=False)
    fichier = EXTERNES / "sites_geocodes.csv"
    if forcer or not fichier.exists():
        geocoder_sites().to_csv(fichier, index=False)
    _ecrire_provenance()


def _ecrire_provenance() -> None:
    provenance = {
        "referentiel_geographique.gpkg": {
            "communes, epci": f"{GEO_API} (API Découpage administratif, populations légales INSEE, contours IGN)",
            "cantons": f"{WFS_IGN} (IGN, ADMIN EXPRESS COG CARTO)",
        },
        "densite_communes_insee_2024.csv": DENSITE_INSEE,
        "ofgl_frais_personnel_departements.csv": "https://data.ofgl.fr (OFGL, comptes consolidés des départements)",
        "sites_geocodes.csv": f"{GEOCODAGE} (Base adresse nationale)",
        "date_extraction": time.strftime("%Y-%m-%d"),
    }
    (EXTERNES / "provenance.json").write_text(json.dumps(provenance, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    extraire_tout(forcer=True)
