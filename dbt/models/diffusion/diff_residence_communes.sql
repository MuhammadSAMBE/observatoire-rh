-- Agents sur emploi permanent par commune de résidence au dernier mois (secret statistique appliqué)
with dernier as (select max(mois) as mois from {{ ref('dim_mois') }})

select
    c.code_commune, c.nom_commune, c.code_territoire, c.nom_territoire,
    {{ secret('count(e.agent_id)', 'count(e.agent_id)') }} as agents_residents,
    {{ secret('round(avg(e.duree_trajet_min)::numeric, 0)', 'count(e.agent_id)') }} as duree_trajet_moyenne_min
from {{ ref('dim_commune') }} c
join {{ ref('fct_effectifs_mensuels') }} e
    on e.code_commune_residence = c.code_commune and e.emploi_permanent and e.mois = (select mois from dernier)
group by c.code_commune, c.nom_commune, c.code_territoire, c.nom_territoire
