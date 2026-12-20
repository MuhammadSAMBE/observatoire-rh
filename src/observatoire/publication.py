"""Copie des vues de diffusion (agrégées, secret appliqué) vers une base PostgreSQL hébergée (Neon ou Supabase)."""

import os

from sqlalchemy import create_engine, text

from observatoire.base import lire
from observatoire.confidentialite import SEUIL, verifier_secret

VUES = {
    "diff_indicateurs_mensuels": None,
    "diff_absenteisme_annuel_direction": "effectif_moyen",
    "diff_sites": "effectif",
    "diff_residence_communes": "agents_residents",
}


def publier() -> None:
    url = os.getenv("PUBLICATION_URL")
    if not url:
        raise SystemExit("PUBLICATION_URL absente du fichier .env (chaîne de connexion fournie par Neon ou Supabase)")
    distant = create_engine(url.replace("postgresql://", "postgresql+psycopg://", 1))
    with distant.begin() as cnx:
        cnx.execute(text("create schema if not exists diffusion"))
    for vue, effectif in VUES.items():
        table = lire(f"select * from diffusion.{vue}")
        if effectif:
            assert verifier_secret(table, effectif, SEUIL), f"{vue} : cellule sous le seuil, publication refusée"
        table.to_sql(vue, distant, schema="diffusion", if_exists="replace", index=False)
        print(f"  {vue} : {len(table)} lignes publiées")


if __name__ == "__main__":
    publier()
