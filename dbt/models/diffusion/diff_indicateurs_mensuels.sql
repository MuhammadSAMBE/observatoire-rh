-- Indicateurs clés mensuels pour l'ensemble de la collectivité (effectifs élevés, pas de secret à appliquer)
with abs as (
    select mois,
           sum(effectif_fin_mois) as effectif_permanent,
           sum(jours_presence) as jours_presence,
           sum(jours_absence_sante) as jours_absence_sante,
           sum(jours_maladie_ordinaire) as jours_maladie_ordinaire,
           sum(arrets_sante) as arrets_sante,
           sum(cout_estime_absences) as cout_estime_absences
    from {{ ref('agg_absenteisme_mensuel') }}
    group by mois
),

etp as (
    select mois, sum(etp) filter (where emploi_permanent) as etp_permanent,
           avg(age) filter (where emploi_permanent) as age_moyen,
           avg(case when age >= 55 then 1.0 else 0 end) filter (where emploi_permanent) as part_55_ans_plus
    from {{ ref('fct_effectifs_mensuels') }}
    group by mois
),

postes as (
    select mois, count(*) as postes_ouverts, count(*) filter (where not pourvu) as postes_vacants
    from {{ ref('fct_postes_mensuels') }}
    group by mois
),

masse as (
    select mois, sum(cout_total) as masse_salariale
    from {{ ref('agg_masse_salariale') }}
    group by mois
)

select
    m.mois,
    m.libelle_mois,
    m.code_trimestre,
    m.annee,
    abs.effectif_permanent,
    round(etp.etp_permanent::numeric, 1) as etp_permanent,
    round(etp.age_moyen::numeric, 1) as age_moyen,
    round(etp.part_55_ans_plus::numeric, 4) as part_55_ans_plus,
    postes.postes_ouverts,
    postes.postes_vacants,
    round(postes.postes_vacants::numeric / postes.postes_ouverts, 4) as taux_vacance,
    round(abs.jours_absence_sante::numeric / abs.jours_presence, 4) as taux_absenteisme_sante,
    round(abs.jours_maladie_ordinaire::numeric / abs.jours_presence, 4) as taux_absenteisme_mo,
    abs.arrets_sante,
    round(abs.cout_estime_absences::numeric, 0) as cout_estime_absences,
    round(masse.masse_salariale::numeric, 0) as masse_salariale
from {{ ref('dim_mois') }} m
join abs using (mois)
join etp using (mois)
join postes using (mois)
join masse using (mois)
