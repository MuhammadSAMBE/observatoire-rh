import pytest
from sqlalchemy import text

from observatoire.base import moteur


@pytest.fixture(scope="session")
def base():
    """Connexion à l'infocentre ; les tests qui en dépendent sont ignorés si la base Docker n'est pas lancée."""
    try:
        with moteur().connect() as cnx:
            cnx.execute(text("select 1 from marts.dim_mois limit 1"))
    except Exception as erreur:  # base arrêtée ou pas encore construite
        pytest.skip(f"infocentre indisponible : {type(erreur).__name__}")
    return moteur()
