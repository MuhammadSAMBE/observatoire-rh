-- Le périmètre « Ensemble de la collectivité » du tableau de bord redonne les indicateurs mensuels publiés
with ensemble as (
    select * from {{ ref('diff_tableau_bord_direction') }} where perimetre = 'Ensemble de la collectivité'
),

glissant as (
    select mois,
           round(sum(jours_absence_sante) over w::numeric / sum(jours_presence) over w, 4) as taux_12_mois
    from (
        select mois, sum(jours_absence_sante) as jours_absence_sante, sum(jours_presence) as jours_presence
        from {{ ref('agg_absenteisme_mensuel') }} group by mois
    ) a
    window w as (order by mois rows between 11 preceding and current row)
)

select e.mois
from ensemble e
join {{ ref('diff_indicateurs_mensuels') }} d using (mois)
join glissant g using (mois)
where e.effectif_permanent <> d.effectif_permanent
   or abs(e.etp_permanent - d.etp_permanent) > 0.1
   or e.taux_vacance <> d.taux_vacance
   or e.age_moyen <> d.age_moyen
   or e.taux_absenteisme_12_mois <> g.taux_12_mois
