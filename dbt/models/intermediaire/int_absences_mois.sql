-- Jours d'absence de chaque arrêt, ventilés par affectation et par mois, bornés à la période de présence
with affectations as (
    select *, coalesce(date_fin, '9999-12-31'::date) as fin
    from {{ ref('stg_affectations') }}
)

select
    r.arret_id,
    r.agent_id,
    r.code_motif,
    a.affectation_id,
    c.mois,
    greatest(0, least(r.date_fin, a.fin, c.fin_mois) - greatest(r.date_debut, a.date_debut, c.mois) + 1) as jours_absence
from {{ ref('int_arrets') }} r
join affectations a
    on a.agent_id = r.agent_id and a.date_debut <= r.date_fin and a.fin >= r.date_debut
join {{ ref('int_calendrier_mois') }} c
    on c.mois <= least(r.date_fin, a.fin) and c.fin_mois >= greatest(r.date_debut, a.date_debut)
where least(r.date_fin, a.fin, c.fin_mois) >= greatest(r.date_debut, a.date_debut, c.mois)
