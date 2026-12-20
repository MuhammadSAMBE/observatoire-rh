select
    absence_id,
    agent_id,
    code_motif,
    type_arret,
    date_debut::date as date_debut,
    date_fin::date as date_fin,
    date_saisie::date as date_saisie
from {{ source('brut', 'absences') }}
where ligne not in ({{ lignes_ecartees('absences') }})
  and agent_id in (select agent_id from {{ ref('stg_agents') }})
