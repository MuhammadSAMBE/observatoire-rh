-- Table agrégée de l'univers Absences (grain : mois x direction x site x catégorie x filière x statut x sexe x tranche d'âge)
-- Périmètre : agents sur emploi permanent. Les ratios se calculent après agrégation (somme des numérateurs / somme des dénominateurs).
with presence as (
    select
        am.mois, am.agent_id, am.affectation_id, am.statut, am.jours_presence, am.jours_presence_etp, am.present_fin_mois,
        p.code_direction, p.dga, p.code_site, p.categorie, p.filiere,
        ag.sexe,
        {{ tranche_age('floor((m.fin_mois - ag.mois_naissance) / 365.25)') }} as tranche_age
    from {{ ref('int_affectations_mois') }} am
    join {{ ref('dim_mois') }} m using (mois)
    join {{ ref('dim_poste') }} p using (poste_id)
    join {{ ref('dim_agent') }} ag using (agent_id)
    where am.emploi_permanent
),

absences as (
    select
        affectation_id, mois,
        sum(jours_absence) filter (where raison_sante) as jours_sante,
        sum(jours_absence) filter (where code_motif = 'MO') as jours_mo,
        sum(jours_absence) filter (where code_motif in ('CLM', 'CLD', 'CGM')) as jours_longs,
        sum(jours_absence) filter (where code_motif = 'ACS') as jours_acs,
        sum(jours_absence) filter (where code_motif = 'ATR') as jours_atr,
        sum(jours_absence) filter (where code_motif = 'MPR') as jours_mpr,
        sum(jours_absence) filter (where code_motif = 'MAT') as jours_mat,
        sum(jours_absence) filter (where code_motif = 'PAT') as jours_pat,
        sum(jours_absence) filter (where compressible) as jours_compressibles,
        sum(cout_estime) filter (where raison_sante) as cout_estime_sante
    from {{ ref('fct_absences_mensuelles') }}
    group by affectation_id, mois
),

arrets as (
    select
        a.affectation_id, date_trunc('month', r.date_debut)::date as mois,
        count(*) filter (where r.raison_sante) as arrets_sante,
        count(*) filter (where r.code_motif = 'MO') as arrets_mo,
        count(*) filter (where r.code_motif = 'MO' and r.arret_court) as arrets_mo_courts,
        count(*) filter (where r.code_motif = 'MO' and r.duree_jours <= 3) as arrets_mo_1_3_jours,
        count(*) filter (where r.code_motif = 'ACS') as arrets_acs,
        sum(r.duree_jours) filter (where r.raison_sante) as duree_arrets_sante
    from {{ ref('fct_arrets') }} r
    join {{ ref('stg_affectations') }} a
        on a.agent_id = r.agent_id and a.date_debut <= r.date_debut and coalesce(a.date_fin, '9999-12-31') >= r.date_debut
    group by a.affectation_id, date_trunc('month', r.date_debut)
)

select
    p.mois, p.code_direction, p.dga, p.code_site, p.categorie, p.filiere, p.statut, p.sexe, p.tranche_age,
    count(*) filter (where p.present_fin_mois) as effectif_fin_mois,
    sum(p.jours_presence) as jours_presence,
    sum(p.jours_presence_etp) as jours_presence_etp,
    coalesce(sum(a.jours_sante), 0) as jours_absence_sante,
    coalesce(sum(a.jours_mo), 0) as jours_maladie_ordinaire,
    coalesce(sum(a.jours_longs), 0) as jours_longue_maladie,
    coalesce(sum(a.jours_acs), 0) as jours_accident_service,
    coalesce(sum(a.jours_atr), 0) as jours_accident_trajet,
    coalesce(sum(a.jours_mpr), 0) as jours_maladie_professionnelle,
    coalesce(sum(a.jours_mat), 0) as jours_maternite,
    coalesce(sum(a.jours_pat), 0) as jours_paternite,
    coalesce(sum(a.jours_compressibles), 0) as jours_compressibles,
    coalesce(sum(r.arrets_sante), 0) as arrets_sante,
    coalesce(sum(r.arrets_mo), 0) as arrets_maladie_ordinaire,
    coalesce(sum(r.arrets_mo_courts), 0) as arrets_mo_courts,
    coalesce(sum(r.arrets_mo_1_3_jours), 0) as arrets_mo_1_3_jours,
    coalesce(sum(r.arrets_acs), 0) as arrets_accident_service,
    coalesce(sum(r.duree_arrets_sante), 0) as duree_totale_arrets_sante,
    round(coalesce(sum(a.cout_estime_sante), 0), 2) as cout_estime_absences
from presence p
left join absences a using (affectation_id, mois)
left join arrets r using (affectation_id, mois)
group by p.mois, p.code_direction, p.dga, p.code_site, p.categorie, p.filiere, p.statut, p.sexe, p.tranche_age
