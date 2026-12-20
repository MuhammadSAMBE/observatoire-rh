select
    mois,
    fin_mois,
    annee,
    trimestre,
    code_trimestre,
    jours_mois,
    to_char(mois, 'YYYY-MM') as code_mois,
    (array['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.'])[extract(month from mois)::int]
        || ' ' || annee as libelle_mois
from {{ ref('int_calendrier_mois') }}
