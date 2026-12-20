-- Un arrêt consolidé par ligne, rattaché au poste et au statut occupés à la date de début
select
    r.arret_id,
    r.agent_id,
    r.code_motif,
    mo.groupe_motif,
    mo.raison_sante,
    mo.compressible,
    r.date_debut,
    r.date_fin,
    r.duree_jours,
    r.nb_prolongations,
    r.date_saisie_initiale - r.date_debut as delai_saisie_jours,
    case
        when r.duree_jours <= 3 then '1 à 3 jours'
        when r.duree_jours <= 7 then '4 à 7 jours'
        when r.duree_jours <= 30 then '8 à 30 jours'
        when r.duree_jours <= 90 then '31 à 90 jours'
        when r.duree_jours <= 180 then '91 à 180 jours'
        else 'Plus de 180 jours'
    end as classe_duree,
    r.duree_jours <= 7 as arret_court,
    date_trunc('month', r.date_debut)::date as mois_debut,
    r.date_debut between '{{ var("debut_periode") }}' and '{{ var("fin_periode") }}' as debute_dans_periode,
    a.statut,
    a.emploi_permanent,
    p.code_direction,
    p.dga,
    p.code_site,
    p.categorie,
    p.filiere,
    p.metier,
    ag.sexe,
    floor((r.date_debut - ag.mois_naissance) / 365.25)::int as age_debut_arret,
    ag.duree_trajet_min
from {{ ref('int_arrets') }} r
join {{ ref('dim_motif') }} mo using (code_motif)
join {{ ref('stg_affectations') }} a
    on a.agent_id = r.agent_id and a.date_debut <= r.date_debut and coalesce(a.date_fin, '9999-12-31') >= r.date_debut
join {{ ref('dim_poste') }} p on p.poste_id = a.poste_id
join {{ ref('dim_agent') }} ag on ag.agent_id = r.agent_id
