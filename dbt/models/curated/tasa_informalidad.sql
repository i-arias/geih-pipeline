-- Tasa de informalidad por ciudad y mes: ocupados informales / total
-- ocupados, ponderado por factor de expansion. Ver la nota metodologica
-- en stg_ocupados.sql sobre la aproximacion usada para "informal".

with ocupados as (
    select
        ciudad,
        mes,
        factor_expansion,
        es_informal
    from {{ ref('stg_ocupados') }}
    where es_informal is not null
),

agregado as (
    select
        ciudad,
        mes,
        sum(factor_expansion) as personas_ocupadas,
        sum(factor_expansion) filter (where es_informal) as personas_informales
    from ocupados
    group by ciudad, mes
)

select
    ciudad,
    mes,
    personas_informales,
    personas_ocupadas,
    round(100.0 * personas_informales / personas_ocupadas, 2) as tasa_informalidad
from agregado
