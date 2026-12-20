-- Indicateurs clés par mois et par périmètre (chaque direction et l'ensemble de la collectivité),
-- avec la valeur de l'année précédente. Stocks au dernier jour du mois, flux sur 12 mois glissants.
{% set ensemble = "Ensemble de la collectivité" %}

with abs as (
    select mois, code_direction,
           sum(effectif_fin_mois) as effectif,
           sum(jours_presence) as jours_presence,
           sum(jours_absence_sante) as jours_absence_sante,
           sum(jours_maladie_ordinaire) as jours_maladie_ordinaire,
           sum(cout_estime_absences) as cout_absences
    from {{ ref('agg_absenteisme_mensuel') }}
    group by 1, 2
),

eff as (
    select mois, code_direction,
           sum(etp) as etp,
           sum(age) as somme_ages,
           count(*) as agents,
           count(*) filter (where age >= 55) as agents_55_plus
    from {{ ref('fct_effectifs_mensuels') }}
    where emploi_permanent
    group by 1, 2
),

postes as (
    select mois, code_direction, count(*) as postes_ouverts, count(*) filter (where not pourvu) as postes_vacants
    from {{ ref('fct_postes_mensuels') }}
    group by 1, 2
),

-- même périmètre que la synthèse et la prospective : coût des seuls emplois permanents
masse as (
    select mois, code_direction, sum(cout_total) as masse_salariale
    from {{ ref('fct_remunerations_mensuelles') }}
    where emploi_permanent
    group by 1, 2
),

composantes as (
    select mois, coalesce(d.nom_direction, '{{ ensemble }}') as perimetre,
           sum(abs.effectif) as effectif, sum(eff.etp) as etp, sum(eff.somme_ages) as somme_ages,
           sum(eff.agents) as agents, sum(eff.agents_55_plus) as agents_55_plus,
           sum(postes.postes_ouverts) as postes_ouverts, sum(postes.postes_vacants) as postes_vacants,
           sum(abs.jours_presence) as jours_presence, sum(abs.jours_absence_sante) as jours_absence_sante,
           sum(abs.jours_maladie_ordinaire) as jours_maladie_ordinaire,
           sum(abs.cout_absences) as cout_absences, sum(masse.masse_salariale) as masse_salariale
    from abs
    join eff using (mois, code_direction)
    join postes using (mois, code_direction)
    join masse using (mois, code_direction)
    join {{ ref('dim_direction') }} d using (code_direction)
    group by grouping sets ((mois, d.nom_direction), (mois))
),

glissant as (
    select *,
           count(*) over w as mois_cumules,
           sum(jours_absence_sante) over w as jours_absence_12_mois,
           sum(jours_maladie_ordinaire) over w as jours_mo_12_mois,
           sum(jours_presence) over w as jours_presence_12_mois,
           sum(cout_absences) over w as cout_absences_12_mois,
           sum(masse_salariale) over w as masse_salariale_12_mois
    from composantes
    window w as (partition by perimetre order by mois rows between 11 preceding and current row)
),

indicateurs as (
    select mois, perimetre, effectif,
           round(etp::numeric, 1) as etp,
           round((somme_ages::numeric / agents), 1) as age_moyen,
           round(agents_55_plus::numeric / agents, 4) as part_55_ans_plus,
           round(postes_vacants::numeric / postes_ouverts, 4) as taux_vacance,
           case when mois_cumules = 12 then round(jours_absence_12_mois::numeric / jours_presence_12_mois, 4) end as taux_absenteisme_12_mois,
           case when mois_cumules = 12 then round(jours_mo_12_mois::numeric / jours_presence_12_mois, 4) end as taux_absenteisme_mo_12_mois,
           case when mois_cumules = 12 then round((masse_salariale_12_mois / 1e6)::numeric, 1) end as masse_salariale_12_mois,
           case when mois_cumules = 12 then round((cout_absences_12_mois / 1e6)::numeric, 1) end as cout_absences_12_mois
    from glissant
)

select
    i.mois,
    m.libelle_mois,
    i.perimetre,
    {{ secret('i.effectif', 'i.effectif') }} as effectif_permanent,
    {{ secret('p.effectif', 'p.effectif') }} as effectif_permanent_n1,
    {{ secret('i.etp', 'i.effectif') }} as etp_permanent,
    {{ secret('p.etp', 'p.effectif') }} as etp_permanent_n1,
    {{ secret('i.age_moyen', 'i.effectif') }} as age_moyen,
    {{ secret('p.age_moyen', 'p.effectif') }} as age_moyen_n1,
    {{ secret('i.part_55_ans_plus', 'i.effectif') }} as part_55_ans_plus,
    {{ secret('p.part_55_ans_plus', 'p.effectif') }} as part_55_ans_plus_n1,
    {{ secret('i.taux_vacance', 'i.effectif') }} as taux_vacance,
    {{ secret('p.taux_vacance', 'p.effectif') }} as taux_vacance_n1,
    {{ secret('i.taux_absenteisme_12_mois', 'i.effectif') }} as taux_absenteisme_12_mois,
    {{ secret('p.taux_absenteisme_12_mois', 'p.effectif') }} as taux_absenteisme_12_mois_n1,
    {{ secret('i.taux_absenteisme_mo_12_mois', 'i.effectif') }} as taux_absenteisme_mo_12_mois,
    {{ secret('p.taux_absenteisme_mo_12_mois', 'p.effectif') }} as taux_absenteisme_mo_12_mois_n1,
    {{ secret('i.masse_salariale_12_mois', 'i.effectif') }} as masse_salariale_12_mois,
    {{ secret('p.masse_salariale_12_mois', 'p.effectif') }} as masse_salariale_12_mois_n1,
    {{ secret('i.cout_absences_12_mois', 'i.effectif') }} as cout_absences_12_mois,
    {{ secret('p.cout_absences_12_mois', 'p.effectif') }} as cout_absences_12_mois_n1
from indicateurs i
join indicateurs p on p.perimetre = i.perimetre and p.mois = i.mois - interval '12 months'
join {{ ref('dim_mois') }} m on m.mois = i.mois
-- seuls les mois qui ont 12 mois glissants complets et une valeur N-1 comparable
where p.taux_absenteisme_12_mois is not null
