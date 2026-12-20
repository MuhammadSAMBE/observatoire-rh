{# Les schémas portent directement le nom de la couche (staging, intermediaire, marts, diffusion) #}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {{ custom_schema_name if custom_schema_name else target.schema }}
{%- endmacro %}
