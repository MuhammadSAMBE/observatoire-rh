{# Lignes de l'extraction écartées par une anomalie bloquante du contrôle qualité #}
{% macro lignes_ecartees(table_source) -%}
    select ligne from {{ source('qualite', 'anomalies') }}
    where table_source = '{{ table_source }}' and gravite = 'bloquante'
{%- endmacro %}

{# Nombre de jours communs à deux intervalles de dates (bornes incluses), 0 s'ils sont disjoints #}
{% macro jours_communs(debut_a, fin_a, debut_b, fin_b) -%}
    greatest(0, least({{ fin_a }}, {{ fin_b }}) - greatest({{ debut_a }}, {{ debut_b }}) + 1)
{%- endmacro %}

{# Secret statistique : la valeur est masquée quand l'effectif sous-jacent est inférieur au seuil #}
{% macro secret(valeur, effectif) -%}
    case when {{ effectif }} >= {{ var('seuil_secret') }} then {{ valeur }} end
{%- endmacro %}

{% macro tranche_age(age) -%}
    case when {{ age }} < 30 then 'Moins de 30 ans' when {{ age }} < 40 then '30 à 39 ans'
         when {{ age }} < 50 then '40 à 49 ans' when {{ age }} < 55 then '50 à 54 ans'
         when {{ age }} < 60 then '55 à 59 ans' else '60 ans et plus' end
{%- endmacro %}

{% macro nombre_fr(valeur, decimales=0) -%}
    {#- nombre au format français : espace fine insécable pour les milliers, virgule décimale -#}
    translate(to_char(round(({{ valeur }})::numeric, {{ decimales }}),
        'FM999G999G990{% if decimales > 0 %}D{{ "0" * decimales }}{% endif %}'), ',.', E'\u202f,')
{%- endmacro %}

{% macro signe_fr(valeur, decimales=0) -%}
    case when round(({{ valeur }})::numeric, {{ decimales }}) > 0 then '+'
         when round(({{ valeur }})::numeric, {{ decimales }}) < 0 then '-' else '' end
    || {{ nombre_fr('abs(' ~ valeur ~ ')', decimales) }}
{%- endmacro %}
