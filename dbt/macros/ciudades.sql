{#
    Mapeo AREA -> ciudad, verificado contra el diccionario de variables del
    DANE el 2026-08-20 (ver comentario en src/config.py). Se usa en cada
    modelo de staging para decodificar y filtrar sin necesidad de un join
    -- "staging: sin joins" (CLAUDE.md seccion 4).
#}
{% macro decode_ciudad(area_column) %}
    case {{ area_column }}
        when '05' then 'Medellín'
        when '08' then 'Barranquilla'
        when '11' then 'Bogotá'
        when '13' then 'Cartagena'
        when '17' then 'Manizales'
        when '23' then 'Montería'
        when '50' then 'Villavicencio'
        when '52' then 'Pasto'
        when '54' then 'Cúcuta'
        when '66' then 'Pereira'
        when '68' then 'Bucaramanga'
        when '73' then 'Ibagué'
        when '76' then 'Cali'
    end
{% endmacro %}

{% macro codigos_ciudades_principales() %}
    ('05', '08', '11', '13', '17', '23', '50', '52', '54', '66', '68', '73', '76')
{% endmacro %}
