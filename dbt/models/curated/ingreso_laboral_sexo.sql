-- Ingreso laboral promedio y mediano por ciudad, mes y sexo, ponderado
-- por factor de expansion. La mediana ponderada se calcula acumulando
-- el peso ordenado por ingreso y tomando el primer valor donde el peso
-- acumulado cruza el 50% del peso total -- percentile_cont() de Postgres
-- no pondera, trata cada fila como peso 1.

with ocupados_con_ingreso as (
    select
        o.ciudad,
        o.mes,
        o.ingreso_laboral,
        o.factor_expansion,
        p.sexo
    from {{ ref('stg_ocupados') }} as o
    inner join {{ ref('stg_caracteristicas_generales') }} as p
        on o.person_id = p.person_id
    where o.ingreso_laboral is not null
      and p.sexo is not null
),

promedio as (
    select
        ciudad,
        mes,
        sexo,
        sum(ingreso_laboral * factor_expansion) / sum(factor_expansion) as ingreso_promedio
    from ocupados_con_ingreso
    group by ciudad, mes, sexo
),

con_peso_acumulado as (
    select
        ciudad,
        mes,
        sexo,
        ingreso_laboral,
        sum(factor_expansion) over (
            partition by ciudad, mes, sexo
            order by ingreso_laboral
            rows between unbounded preceding and current row
        ) as peso_acumulado,
        sum(factor_expansion) over (partition by ciudad, mes, sexo) as peso_total
    from ocupados_con_ingreso
),

mediana as (
    select
        ciudad,
        mes,
        sexo,
        min(ingreso_laboral) as ingreso_mediano
    from con_peso_acumulado
    where peso_acumulado >= peso_total / 2.0
    group by ciudad, mes, sexo
)

select
    promedio.ciudad,
    promedio.mes,
    promedio.sexo,
    round(promedio.ingreso_promedio, 0) as ingreso_promedio,
    mediana.ingreso_mediano
from promedio
inner join mediana
    on promedio.ciudad = mediana.ciudad
    and promedio.mes = mediana.mes
    and promedio.sexo = mediana.sexo
