import os
from functools import lru_cache
from pathlib import Path

import yaml
from dotenv import load_dotenv

RACINE = Path(__file__).resolve().parents[2]
DONNEES = RACINE / "donnees"
EXTERNES = DONNEES / "externes"
SIMULEES = DONNEES / "simulees"
LIVRABLES = RACINE / "livrables"

load_dotenv(RACINE / ".env")


@lru_cache
def parametres() -> dict:
    with open(RACINE / "config" / "parametres.yml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def mot_de_passe_base() -> str:
    """Mot de passe PostgreSQL, lu dans .env uniquement (aucune valeur par défaut versionnée)."""
    valeur = os.getenv("PG_MOT_DE_PASSE")
    if not valeur:
        raise RuntimeError("PG_MOT_DE_PASSE manquant dans .env : lancer infra/creer_env.sh")
    return valeur


def url_base() -> str:
    return (
        f"postgresql+psycopg://{os.getenv('PG_UTILISATEUR', 'analyste')}:"
        f"{mot_de_passe_base()}@{os.getenv('PG_HOTE', 'localhost')}:"
        f"{os.getenv('PG_PORT', '5433')}/{os.getenv('PG_BASE', 'observatoire')}"
    )
