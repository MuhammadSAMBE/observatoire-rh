select
    a.agent_id,
    a.sexe,
    case a.sexe when 'F' then 'Femme' when 'M' then 'Homme' end as libelle_sexe,
    a.mois_naissance,
    extract(year from a.mois_naissance)::int as annee_naissance,
    a.date_entree_collectivite,
    a.code_commune_residence,
    c.nom_commune as commune_residence,
    c.code_territoire as code_territoire_residence,
    c.nom_territoire as territoire_residence,
    c.densite_libelle as densite_commune_residence,
    a.teletravail_jours_semaine,
    a.nb_enfants_a_charge,
    p.code_site as code_site_actuel,
    p.duree_trajet_min,
    p.distance_trajet_km
from {{ ref('stg_agents') }} a
left join {{ ref('dim_commune') }} c on c.code_commune = a.code_commune_residence
left join {{ ref('int_agents_poste') }} p using (agent_id)
