-- Jours d'absence par arrêt, affectation et mois, avec le coût direct estimé
-- coût estimé : coût employeur journalier de l'agent dans le mois x jours d'absence
with presence as (
    select agent_id, mois, sum(jours_presence) as jours_presence
    from {{ ref('int_affectations_mois') }}
    group by agent_id, mois
),

cout_journalier as (
    select r.agent_id, r.mois, sum(r.cout_total) / nullif(max(p.jours_presence), 0) as cout_jour
    from {{ ref('stg_remunerations') }} r
    join presence p using (agent_id, mois)
    group by r.agent_id, r.mois
)

select
    am.arret_id,
    am.agent_id,
    am.affectation_id,
    am.mois,
    am.code_motif,
    mo.groupe_motif,
    mo.raison_sante,
    mo.compressible,
    am.jours_absence,
    round((am.jours_absence * coalesce(c.cout_jour, 0))::numeric, 2) as cout_estime
from {{ ref('int_absences_mois') }} am
join {{ ref('dim_motif') }} mo using (code_motif)
left join cout_journalier c using (agent_id, mois)
