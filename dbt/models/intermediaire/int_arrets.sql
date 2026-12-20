-- Consolidation des lignes SIRH : un arrêt initial et ses prolongations contiguës forment un seul arrêt
with ordonnees as (
    select
        *,
        lag(date_fin) over w as fin_precedente,
        lag(code_motif) over w as motif_precedent
    from {{ ref('stg_absences') }}
    window w as (partition by agent_id order by date_debut, absence_id)
),

marquees as (
    select
        *,
        case
            when type_arret = 'Initial' then 1
            when motif_precedent is distinct from code_motif then 1
            when date_debut > fin_precedente + 1 then 1
            else 0
        end as nouvel_arret
    from ordonnees
),

numerotees as (
    select *, sum(nouvel_arret) over (partition by agent_id order by date_debut, absence_id) as rang_arret
    from marquees
)

select
    (array_agg(absence_id order by date_debut))[1] as arret_id,
    agent_id,
    code_motif,
    min(date_debut) as date_debut,
    max(date_fin) as date_fin,
    max(date_fin) - min(date_debut) + 1 as duree_jours,
    count(*) - 1 as nb_prolongations,
    min(date_saisie) as date_saisie_initiale
from numerotees
group by agent_id, rang_arret, code_motif
