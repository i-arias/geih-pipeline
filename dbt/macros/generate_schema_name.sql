{#
    Por default, dbt concatena el schema del target con el +schema del
    modelo (ej. "public_staging"). Acá usamos el nombre del modelo tal
    cual, para que las tablas queden en "staging"/"curated" como dice
    la arquitectura del proyecto. Patron estandar de la doc de dbt.
#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
