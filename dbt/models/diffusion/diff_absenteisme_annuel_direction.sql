-- Taux d'absentéisme annuel par direction et catégorie, secret statistique appliqué
with base as (
    select
        m.annee, a.dga, a.code_direction, d.nom_direction, a.categorie,
        sum(a.jours_presence) / 365.0 as effectif_moyen,
        sum(a.jours_absence_sante) as jours_absence_sante,
        sum(a.jours_presence) as jours_presence,
        sum(a.arrets_sante) as arrets_sante
    from {{ ref('agg_absenteisme_mensuel') }} a
    join {{ ref('dim_mois') }} m using (mois)
    join {{ ref('dim_direction') }} d using (code_direction)
    group by m.annee, a.dga, a.code_direction, d.nom_direction, a.categorie
)

select
    annee, dga, code_direction, nom_direction, categorie,
    {{ secret('round(effectif_moyen::numeric, 1)', 'effectif_moyen') }} as effectif_moyen,
    {{ secret('round(jours_absence_sante::numeric / jours_presence, 4)', 'effectif_moyen') }} as taux_absenteisme_sante,
    {{ secret('round(100.0 * arrets_sante / effectif_moyen, 1)', 'effectif_moyen') }} as arrets_pour_100_agents,
    effectif_moyen < {{ var('seuil_secret') }} as secret_applique
from base
