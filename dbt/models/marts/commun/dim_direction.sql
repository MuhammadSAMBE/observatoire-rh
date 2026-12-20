select code_direction, nom_direction, dga
from {{ source('referentiel', 'directions') }}
