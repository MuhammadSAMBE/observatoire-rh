-- Dernier poste occupé par chaque agent et temps de trajet domicile-travail correspondant
with derniere as (
    select distinct on (agent_id) agent_id, poste_id
    from {{ ref('stg_affectations') }}
    order by agent_id, date_debut desc
)

select
    d.agent_id,
    d.poste_id,
    p.code_site,
    t.duree_min as duree_trajet_min,
    t.distance_km as distance_trajet_km
from derniere d
join {{ ref('stg_postes') }} p using (poste_id)
left join {{ ref('stg_agents') }} ag using (agent_id)
left join {{ ref('stg_temps_trajet') }} t
    on t.code_commune = ag.code_commune_residence and t.code_site = p.code_site
