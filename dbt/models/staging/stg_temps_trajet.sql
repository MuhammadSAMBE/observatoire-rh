select code_commune, code_site, duree_min, distance_km, methode
from {{ source('referentiel', 'temps_trajet') }}
