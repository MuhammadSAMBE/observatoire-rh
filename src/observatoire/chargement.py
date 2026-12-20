"""Chargement des tables dans PostgreSQL : schémas brut (SIRH pseudonymisé), referentiel et qualite."""

import io

import geopandas as gpd
import pandas as pd
import yaml
from sqlalchemy import text

from observatoire.base import moteur
from observatoire.config import EXTERNES, RACINE

TYPES_PG = {"int64": "bigint", "Int64": "bigint", "float64": "double precision", "bool": "boolean",
            "datetime64[ns]": "timestamp", "datetime64[us]": "timestamp"}


def _type_pg(serie: pd.Series) -> str:
    if str(serie.dtype) in TYPES_PG:
        return TYPES_PG[str(serie.dtype)]
    exemple = serie.dropna().head(1)
    if len(exemple) and exemple.map(type).iloc[0].__name__ == "date":
        return "date"
    return "text"


def copier(table: pd.DataFrame, schema: str, nom: str) -> None:
    # COPY est nettement plus rapide que des INSERT pour les 260 000 lignes de rémunérations
    colonnes = ", ".join(f'"{c}" {_type_pg(table[c])}' for c in table.columns)
    tampon = io.StringIO()
    table.to_csv(tampon, index=False, header=False, na_rep="\\N")
    tampon.seek(0)
    brute = moteur().raw_connection()
    try:
        with brute.cursor() as cur:
            cur.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
            cur.execute(f'DROP TABLE IF EXISTS {schema}."{nom}" CASCADE')
            cur.execute(f'CREATE TABLE {schema}."{nom}" ({colonnes})')
            with cur.copy(f"COPY {schema}.\"{nom}\" FROM STDIN WITH (FORMAT csv, NULL '\\N')") as copie:
                copie.write(tampon.getvalue())
        brute.commit()
    finally:
        brute.close()


def charger_sirh(tables: dict[str, pd.DataFrame]) -> None:
    for nom, table in tables.items():
        if nom == "sites":
            continue
        copier(table, "brut", nom)
        print(f"  brut.{nom} : {len(table)} lignes")


def charger_referentiels() -> None:
    gpkg = EXTERNES / "referentiel_geographique.gpkg"
    org = yaml.safe_load((RACINE / "config" / "organisation.yml").read_text(encoding="utf-8"))
    communes = gpd.read_file(gpkg, layer="communes")
    epci_territoire = {e: code for code, t in org["territoires"].items() for e in t["epci"]}
    communes["code_territoire"] = communes.code_epci.map(epci_territoire)
    densite = pd.read_csv(EXTERNES / "densite_communes_insee_2024.csv", dtype=str)
    communes = communes.merge(densite, on="code_commune", how="left")
    with moteur().begin() as cnx:
        # les couches dbt dépendent des tables chargées ici : elles sont supprimées puis reconstruites par dbt build
        for schema in ("diffusion", "marts", "intermediaire", "staging"):
            cnx.execute(text(f"DROP SCHEMA IF EXISTS {schema} CASCADE"))
        cnx.execute(text("CREATE SCHEMA IF NOT EXISTS referentiel"))
    for couche, gdf in [("communes", communes), ("epci", gpd.read_file(gpkg, layer="epci")),
                        ("cantons", gpd.read_file(gpkg, layer="cantons")),
                        ("departement", gpd.read_file(gpkg, layer="departement"))]:
        gdf.rename_geometry("geom").to_postgis(couche, moteur(), schema="referentiel", if_exists="replace", index=False)
    territoires = pd.DataFrame([{"code_territoire": c, "nom_territoire": t["nom"]} for c, t in org["territoires"].items()])
    copier(territoires, "referentiel", "territoires")
    directions = pd.DataFrame([{"code_direction": c, "nom_direction": d["nom"], "dga": d["dga"]}
                               for c, d in org["directions"].items()])
    copier(directions, "referentiel", "directions")
    sites = pd.read_csv(EXTERNES / "sites_geocodes.csv", dtype={"code_commune": str})
    sites = gpd.GeoDataFrame(sites, geometry=gpd.points_from_xy(sites.longitude, sites.latitude), crs=4326).to_crs(2154)
    sites.rename_geometry("geom").to_postgis("sites", moteur(), schema="referentiel", if_exists="replace", index=False)
    copier(pd.read_csv(EXTERNES / "temps_trajet_communes_sites.csv", dtype={"code_commune": str}), "referentiel", "temps_trajet")
    copier(pd.read_csv(EXTERNES / "ofgl_frais_personnel_departements.csv", dtype={"dep_code": str}), "referentiel", "ofgl_departements")
    references = pd.read_csv(RACINE / "donnees" / "references" / "references_nationales.csv")
    copier(references, "referentiel", "references_nationales")
    print("  référentiels chargés")


def charger_qualite(anomalies: pd.DataFrame, synthese: pd.DataFrame) -> None:
    copier(anomalies, "qualite", "anomalies")
    copier(synthese, "qualite", "synthese_controles")
