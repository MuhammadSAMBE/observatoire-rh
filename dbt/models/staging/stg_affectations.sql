select
    affectation_id,
    agent_id,
    poste_id,
    statut,
    statut in ('Titulaire', 'Stagiaire', 'Contractuel permanent') as emploi_permanent,
    quotite::numeric(3, 2) as quotite,
    date_debut::date as date_debut,
    date_fin::date as date_fin,
    motif_fin
from {{ source('brut', 'affectations') }}
where ligne not in ({{ lignes_ecartees('affectations') }})
  and agent_id in (select agent_id from {{ ref('stg_agents') }})
