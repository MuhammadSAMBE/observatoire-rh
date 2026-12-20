select
    agent_id,
    sexe,
    mois_naissance::date as mois_naissance,
    date_entree_collectivite::date as date_entree_collectivite,
    code_commune_residence,
    nb_enfants_a_charge::int as nb_enfants_a_charge,
    teletravail_jours_semaine::int as teletravail_jours_semaine
from {{ source('brut', 'agents') }}
where ligne not in ({{ lignes_ecartees('agents') }})
