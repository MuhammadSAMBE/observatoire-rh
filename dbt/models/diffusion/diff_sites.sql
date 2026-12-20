-- Effectifs et absentéisme des douze derniers mois par site, pour les cartes (secret statistique appliqué)
with derniers_mois as (
    select mois from {{ ref('dim_mois') }} order by mois desc limit 12
),

abs as (
    select code_site,
           sum(jours_presence) / 365.0 as effectif_moyen,
           sum(jours_absence_sante)::numeric / sum(jours_presence) as taux
    from {{ ref('agg_absenteisme_mensuel') }}
    where mois in (select mois from derniers_mois)
    group by code_site
),

eff as (
    select code_site, count(*) as effectif, sum(etp) as etp
    from {{ ref('fct_effectifs_mensuels') }}
    where emploi_permanent and mois = (select max(mois) from derniers_mois)
    group by code_site
)

select
    s.code_site, s.nom_site, s.libelle_type_site, s.nom_commune, s.nom_territoire, s.longitude, s.latitude,
    {{ secret('eff.effectif', 'eff.effectif') }} as effectif,
    {{ secret('round(eff.etp, 1)', 'eff.effectif') }} as etp,
    {{ secret('round(abs.taux, 4)', 'abs.effectif_moyen') }} as taux_absenteisme_12_mois
from {{ ref('dim_site') }} s
join eff using (code_site)
left join abs using (code_site)
