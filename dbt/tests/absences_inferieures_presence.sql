-- Les jours d'absence d'une affectation dans un mois ne peuvent pas dépasser ses jours de présence
select a.affectation_id, a.mois, sum(a.jours_absence) as absence, max(p.jours_presence) as presence
from {{ ref('fct_absences_mensuelles') }} a
join {{ ref('int_affectations_mois') }} p using (affectation_id, mois)
group by a.affectation_id, a.mois
having sum(a.jours_absence) > max(p.jours_presence)
