-- Entrées et sorties de la collectivité (les changements de statut ne sont pas des mouvements)
with entrees as (
    select distinct on (agent_id)
        agent_id, poste_id, statut, date_debut as date_mouvement,
        case when statut = 'Contractuel non permanent' then 'Remplacement' else 'Recrutement' end as motif
    from {{ ref('stg_affectations') }}
    order by agent_id, date_debut
),

sorties as (
    select agent_id, poste_id, statut, date_fin as date_mouvement, motif_fin as motif
    from {{ ref('stg_affectations') }}
    where date_fin is not null and motif_fin <> 'Changement de statut'
)

select 'Entrée' as sens, e.* from entrees e
where e.date_mouvement between '{{ var("debut_periode") }}' and '{{ var("fin_periode") }}'
union all
select 'Sortie' as sens, s.* from sorties s
where s.date_mouvement between '{{ var("debut_periode") }}' and '{{ var("fin_periode") }}'
