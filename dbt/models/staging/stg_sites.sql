select
    s.code_site,
    s.nom_site,
    s.type_site,
    s.code_commune,
    s.adresse_ban,
    s.score_ban,
    s.longitude,
    s.latitude,
    c.code_territoire,
    s.geom
from {{ source('referentiel', 'sites') }} s
left join {{ source('referentiel', 'communes') }} c using (code_commune)
