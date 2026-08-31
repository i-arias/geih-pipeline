-- Una fila por persona no ocupada (desocupados + inactivos mezclados en
-- el mismo archivo del DANE), filtrado a las 13 ciudades. DSI distingue
-- los desocupados dentro de este archivo -- pendiente de confirmar su
-- dominio contra datos reales antes de usarlo en curated.

with source as (
    select * from {{ source('raw', 'no_ocupados') }}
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

    dsi as desocupado_id

from source
where area in {{ codigos_ciudades_principales() }}
