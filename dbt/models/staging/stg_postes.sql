select
    poste_id,
    code_direction,
    code_site,
    metier,
    categorie,
    filiere,
    grade,
    encadrant::boolean as encadrant,
    quotite_budgetaire::numeric(3, 2) as quotite_budgetaire,
    date_creation::date as date_creation,
    date_suppression::date as date_suppression
from {{ source('brut', 'postes') }}
