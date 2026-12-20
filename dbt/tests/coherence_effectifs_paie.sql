{{ config(severity="warn") }}
-- Avertissement attendu : les lignes de paie écartées par le contrôle qualité (règles R30 et R31) laissent des agents sans paie ce mois-là
-- Chaque agent présent en fin de mois sur emploi permanent est payé ce mois-là
select e.agent_id, e.mois
from {{ ref('fct_effectifs_mensuels') }} e
left join {{ ref('stg_remunerations') }} r using (agent_id, mois)
where e.emploi_permanent and r.agent_id is null
