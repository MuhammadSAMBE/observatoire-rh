-- Présence de chaque affectation dans chaque mois : jours calendaires et jours pondérés par la quotité
with affectations as (
    select *, coalesce(date_fin, '9999-12-31'::date) as fin
    from {{ ref('stg_affectations') }}
)

select
    a.affectation_id,
    a.agent_id,
    a.poste_id,
    a.statut,
    a.emploi_permanent,
    a.quotite,
    c.mois,
    {{ jours_communs('a.date_debut', 'a.fin', 'c.mois', 'c.fin_mois') }} as jours_presence,
    {{ jours_communs('a.date_debut', 'a.fin', 'c.mois', 'c.fin_mois') }} * a.quotite as jours_presence_etp,
    (a.date_debut <= c.fin_mois and a.fin >= c.fin_mois) as present_fin_mois
from affectations a
join {{ ref('int_calendrier_mois') }} c
    on a.date_debut <= c.fin_mois and a.fin >= c.mois
