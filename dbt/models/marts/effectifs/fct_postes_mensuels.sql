-- Situation des postes budgétaires ouverts au dernier jour de chaque mois
with occupes as (
    select distinct poste_id, mois
    from {{ ref('int_affectations_mois') }}
    where present_fin_mois and emploi_permanent
)

select
    m.mois,
    p.poste_id,
    p.code_direction,
    p.dga,
    p.code_site,
    p.categorie,
    p.filiere,
    p.encadrant,
    o.poste_id is not null as pourvu
from {{ ref('dim_mois') }} m
join {{ ref('dim_poste') }} p
    on p.date_creation <= m.fin_mois and (p.date_suppression is null or p.date_suppression > m.fin_mois)
left join occupes o on o.poste_id = p.poste_id and o.mois = m.mois
