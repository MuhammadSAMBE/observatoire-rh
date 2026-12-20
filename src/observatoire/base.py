from functools import lru_cache

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from observatoire.config import url_base


@lru_cache
def moteur() -> Engine:
    return create_engine(url_base())


def lire(requete: str, **params) -> pd.DataFrame:
    with moteur().connect() as cnx:
        return pd.read_sql(text(requete), cnx, params=params)


def executer(requete: str) -> None:
    with moteur().begin() as cnx:
        cnx.execute(text(requete))
