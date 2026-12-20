-- Aucune valeur publiée sous le seuil du secret statistique
select 'residence' as vue, code_commune as cle from {{ ref('diff_residence_communes') }}
where agents_residents is not null and agents_residents < {{ var('seuil_secret') }}
union all
select 'sites', code_site from {{ ref('diff_sites') }}
where effectif is not null and effectif < {{ var('seuil_secret') }}
union all
select 'directions', code_direction from {{ ref('diff_absenteisme_annuel_direction') }}
where effectif_moyen is not null and effectif_moyen < {{ var('seuil_secret') }}
union all
select 'tableau de bord', perimetre || ' ' || mois from {{ ref('diff_tableau_bord_direction') }}
where effectif_permanent is not null and effectif_permanent < {{ var('seuil_secret') }}
