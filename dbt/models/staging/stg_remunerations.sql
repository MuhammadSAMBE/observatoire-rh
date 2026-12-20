select
    agent_id,
    mois::date as mois,
    poste_id,
    statut,
    quotite::numeric(3, 2) as quotite,
    indice_majore::int as indice_majore,
    traitement_indiciaire,
    nbi,
    ifse,
    cia,
    sft,
    heures_supplementaires,
    retenue_absence,
    brut_total,
    charges_patronales,
    brut_total + charges_patronales as cout_total
from {{ source('brut', 'remunerations') }}
where ligne not in ({{ lignes_ecartees('remunerations') }})
  and agent_id in (select agent_id from {{ ref('stg_agents') }})
