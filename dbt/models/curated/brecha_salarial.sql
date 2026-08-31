-- Brecha salarial por ciudad y mes: cuanto gana en promedio una mujer
-- respecto a un hombre en la misma ciudad/mes, como % del ingreso
-- promedio masculino (convencion estandar OIT/OCDE).

with ingresos as (
    select ciudad, mes, sexo, ingreso_promedio
    from {{ ref('ingreso_laboral_sexo') }}
),

hombres as (
    select ciudad, mes, ingreso_promedio as ingreso_promedio_hombres
    from ingresos
    where sexo = 'Hombre'
),

mujeres as (
    select ciudad, mes, ingreso_promedio as ingreso_promedio_mujeres
    from ingresos
    where sexo = 'Mujer'
)

select
    h.ciudad,
    h.mes,
    h.ingreso_promedio_hombres,
    m.ingreso_promedio_mujeres,
    round(
        100.0 * (h.ingreso_promedio_hombres - m.ingreso_promedio_mujeres) / h.ingreso_promedio_hombres,
        2
    ) as brecha_salarial_pct
from hombres as h
inner join mujeres as m
    on h.ciudad = m.ciudad and h.mes = m.mes
