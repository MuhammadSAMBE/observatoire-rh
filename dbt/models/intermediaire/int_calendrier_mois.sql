select
    m::date as mois,
    (m + interval '1 month - 1 day')::date as fin_mois,
    extract(year from m)::int as annee,
    extract(quarter from m)::int as trimestre,
    extract(year from m)::text || 'T' || extract(quarter from m)::text as code_trimestre,
    extract(day from m + interval '1 month - 1 day')::int as jours_mois
from generate_series('{{ var("debut_periode") }}'::date, '{{ var("fin_periode") }}'::date, interval '1 month') as m
