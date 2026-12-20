select
    p.poste_id,
    p.code_direction,
    d.nom_direction,
    d.dga,
    p.code_site,
    s.nom_site,
    s.libelle_type_site,
    s.code_territoire as code_territoire_site,
    s.nom_territoire as territoire_site,
    p.metier,
    p.categorie,
    p.filiere,
    p.grade,
    p.encadrant,
    p.date_creation,
    p.date_suppression
from {{ ref('stg_postes') }} p
left join {{ ref('dim_direction') }} d using (code_direction)
left join {{ ref('dim_site') }} s using (code_site)
