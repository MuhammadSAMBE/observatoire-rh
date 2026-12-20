-- Photographie des effectifs au dernier jour de chaque mois (grain : agent x mois)
select
    am.mois,
    am.agent_id,
    am.affectation_id,
    am.poste_id,
    am.statut,
    am.emploi_permanent,
    am.quotite as etp,
    p.code_direction,
    p.dga,
    p.code_site,
    p.code_territoire_site,
    p.metier,
    p.categorie,
    p.filiere,
    p.grade,
    p.encadrant,
    ag.sexe,
    floor((m.fin_mois - ag.mois_naissance) / 365.25)::int as age,
    {{ tranche_age('floor((m.fin_mois - ag.mois_naissance) / 365.25)') }} as tranche_age,
    round(((m.fin_mois - ag.date_entree_collectivite) / 365.25)::numeric, 1) as anciennete_annees,
    ag.code_commune_residence,
    ag.code_territoire_residence,
    ag.teletravail_jours_semaine,
    ag.duree_trajet_min,
    ag.distance_trajet_km
from {{ ref('int_affectations_mois') }} am
join {{ ref('dim_mois') }} m using (mois)
join {{ ref('dim_poste') }} p using (poste_id)
join {{ ref('dim_agent') }} ag using (agent_id)
where am.present_fin_mois
