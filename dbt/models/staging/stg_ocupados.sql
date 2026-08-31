-- Una fila por persona ocupada, filtrado a las 13 ciudades. Trae el
-- ingreso laboral (INGLABO) y una aproximacion de informalidad por
-- tamano de empresa.
--
-- NOTA METODOLOGICA -- informalidad simplificada:
-- El DANE no publica una sola columna "informal" en los microdatos
-- publicos. Su metodologia oficial combina posicion ocupacional, tamano
-- de empresa y afiliacion a pension, con reglas distintas por categoria
-- ocupacional. Replicar esa metodologia completa esta fuera del alcance
-- de este proyecto. Usamos el criterio principal y mas citado -- tamano
-- de empresa de hasta 5 trabajadores (P3069 para asalariados/patrones,
-- P7075 para cuenta propia, ambas variables verificadas en el
-- diccionario del DANE) -- mas las categorias ocupacionales que son
-- informales sin importar el tamano de la empresa (domestico, familiar
-- sin remuneracion, sin remuneracion en otro hogar, jornalero/peon).
-- Es una aproximacion, no la tasa de informalidad oficial del DANE.

with source as (
    select * from {{ source('raw', 'ocupados') }}
)

select
    periodo,
    mes,
    directorio,
    secuencia_p,
    orden,
    hogar,
    directorio || '-' || secuencia_p || '-' || orden as person_id,

    area as area_id,
    {{ decode_ciudad('area') }} as ciudad,

    fex_c18::numeric as factor_expansion,

    inglabo::numeric as ingreso_laboral,

    -- P6430: "En este trabajo ... Es:" (posicion ocupacional)
    -- 1 Obrero/empleado particular, 2 obrero/empleado del gobierno,
    -- 3 empleado domestico, 4 cuenta propia, 5 patron/empleador,
    -- 6 trabajador familiar sin remuneracion,
    -- 7 sin remuneracion en empresas de otros hogares, 8 jornalero/peon,
    -- 9 otro (sin clasificar aqui).
    p6430 as posicion_ocupacional_id,
    case
        when p6430 in ('3', '6', '7', '8') then true
        when p6430 in ('1', '2', '5') and p3069 in ('1', '2', '3') then true
        when p6430 = '4' and p7075 in ('1', '2') then true
        when p6430 in ('1', '2', '4', '5') then false
    end as es_informal

from source
where area in {{ codigos_ciudades_principales() }}
