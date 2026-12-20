-- Masse salariale mensuelle (approche chapitre 012 : rémunérations brutes et charges patronales)
select
    mois,
    annee,
    code_direction,
    dga,
    categorie,
    filiere,
    statut,
    count(distinct agent_id) as agents_payes,
    sum(traitement_indiciaire) as traitement_indiciaire,
    sum(nbi) as nbi,
    sum(ifse + cia) as regime_indemnitaire,
    sum(sft) as sft,
    sum(heures_supplementaires) as heures_supplementaires,
    sum(retenue_absence) as retenues_absence,
    sum(brut_total) as remuneration_brute,
    sum(charges_patronales) as charges_patronales,
    sum(cout_total) as cout_total
from {{ ref('fct_remunerations_mensuelles') }}
group by mois, annee, code_direction, dga, categorie, filiere, statut
