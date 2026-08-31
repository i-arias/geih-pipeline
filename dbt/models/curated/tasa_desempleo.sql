-- Tasa de desempleo por ciudad y mes: desocupados / fuerza de trabajo,
-- ponderado por factor de expansion (nunca contando filas -- CLAUDE.md
-- seccion 9).

with fuerza_trabajo as (
    select
        ciudad,
        mes,
        factor_expansion,
        fuerza_trabajo_id
    from {{ ref('stg_fuerza_trabajo') }}
),

desocupados as (
    select
        ciudad,
        mes,
        factor_expansion
    from {{ ref('stg_no_ocupados') }}
    where desocupado_id = '1'
),

fuerza_trabajo_agregada as (
    select
        ciudad,
        mes,
        sum(factor_expansion) as personas_fuerza_trabajo
    from fuerza_trabajo
    where fuerza_trabajo_id = '1'
    group by ciudad, mes
),

desocupados_agregados as (
    select
        ciudad,
        mes,
        sum(factor_expansion) as personas_desocupadas
    from desocupados
    group by ciudad, mes
)

select
    ft.ciudad,
    ft.mes,
    d.personas_desocupadas,
    ft.personas_fuerza_trabajo,
    round(100.0 * d.personas_desocupadas / ft.personas_fuerza_trabajo, 2) as tasa_desempleo
from fuerza_trabajo_agregada as ft
inner join desocupados_agregados as d
    on ft.ciudad = d.ciudad and ft.mes = d.mes
