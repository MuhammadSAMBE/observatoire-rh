select c.*, t.nom_territoire
from {{ ref('stg_communes') }} c
left join {{ source('referentiel', 'territoires') }} t using (code_territoire)
