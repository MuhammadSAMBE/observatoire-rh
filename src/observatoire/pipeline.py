"""Pipeline de production : extraction, simulation, pseudonymisation, contrôles, chargement."""

import argparse
import time

import geopandas as gpd
import pandas as pd

from observatoire import anomalies, chargement, confidentialite, extraction, qualite, simulation, trajets
from observatoire.config import EXTERNES, LIVRABLES, SIMULEES
from observatoire.rapport_qualite import ecrire_rapport


def etape(message: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {message}")


def produire(regenerer: bool = True) -> None:
    etape("Extraction des données ouvertes (cache dans donnees/externes)")
    extraction.extraire_tout()
    trajets.calculer_matrice()
    dossier = SIMULEES / "extraction_sirh"
    if regenerer or not (dossier / "agents.parquet").exists():
        etape("Génération de l'extraction SIRH simulée")
        simulation.generer(dossier)
    tables = {f.stem: pd.read_parquet(f) for f in dossier.glob("*.parquet")}
    etape("Dégradation de l'extraction (anomalies types d'un SIRH)")
    tables = anomalies.injecter(tables)
    etape("Pseudonymisation")
    tables = confidentialite.pseudonymiser(tables)
    etape("Contrôles qualité")
    communes = set(gpd.read_file(EXTERNES / "referentiel_geographique.gpkg", layer="communes", ignore_geometry=True).code_commune)
    anomalies_trouvees = qualite.controler(tables, communes)
    synthese = qualite.synthese(anomalies_trouvees, tables)
    print(synthese[["regle", "libelle", "anomalies"]].to_string(index=False))
    etape("Chargement dans PostgreSQL")
    chargement.charger_referentiels()
    chargement.charger_sirh(tables)
    chargement.charger_qualite(anomalies_trouvees, synthese)
    ecrire_rapport(anomalies_trouvees, synthese, LIVRABLES / "qualite")
    etape("Terminé : lancer ensuite dbt build")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--sans-regeneration", action="store_true")
    produire(regenerer=not parser.parse_args().sans_regeneration)
