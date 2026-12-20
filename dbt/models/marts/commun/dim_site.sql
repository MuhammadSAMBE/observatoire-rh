select
    s.code_site,
    s.nom_site,
    s.type_site,
    case s.type_site
        when 'siege' then 'Siège'
        when 'solidarites' then 'Maison des solidarités'
        when 'routes' then 'Agence ou centre routier'
        when 'college' then 'Collège'
        when 'culture' then 'Équipement culturel'
        when 'environnement' then 'Espace naturel'
        else 'Site candidat'
    end as libelle_type_site,
    s.code_commune,
    c.nom_commune,
    s.code_territoire,
    t.nom_territoire,
    s.longitude,
    s.latitude,
    s.geom
from {{ ref('stg_sites') }} s
left join {{ ref('stg_communes') }} c using (code_commune)
left join {{ source('referentiel', 'territoires') }} t on t.code_territoire = s.code_territoire
