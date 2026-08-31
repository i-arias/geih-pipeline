-- Una fila por persona en edad de trabajar (PET), filtrado a las 13
-- ciudades. FT/FFT/PET son indicadores que ya vienen calculados por el
-- DANE (no preguntas de encuesta) -- se pasan tal cual, sin decodificar,
-- porque el dominio de valores todavia no esta verificado contra datos
-- reales (pendiente de confirmar antes de usarlos en curated).

with source as (
    select * from {{ source('raw', 'fuerza_trabajo') }}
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

    pet as en_edad_trabajar_id,
    ft as fuerza_trabajo_id,
    fft as fuera_fuerza_trabajo_id

from source
where area in {{ codigos_ciudades_principales() }}
