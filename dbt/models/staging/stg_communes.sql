select code_commune, nom_commune, population, code_epci, code_territoire, densite_code, densite_libelle,
       lon_centre, lat_centre, geom
from {{ source('referentiel', 'communes') }}
