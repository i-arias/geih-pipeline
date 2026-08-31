{#
    Test generico simple: falla si algun valor de la columna cae fuera de
    [min_value, max_value]. No agregamos dbt_utils como dependencia solo
    para este test -- son 10 lineas, no vale la pena el paquete completo.
#}
{% test accepted_range(model, column_name, min_value=none, max_value=none) %}

select *
from {{ model }}
where 1 = 1
{% if min_value is not none %}
  and {{ column_name }} < {{ min_value }}
{% endif %}
{% if max_value is not none %}
  and {{ column_name }} > {{ max_value }}
{% endif %}

{% endtest %}
