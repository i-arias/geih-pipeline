-- Cada mes debe tener exactamente 13 filas (una por ciudad) en
-- tasa_desempleo y tasa_informalidad. Si aparece una ciudad de mas o de
-- menos, el filtro de AREA en staging esta fallando en silencio.

with desempleo as (
    select mes, count(*) as ciudades
    from {{ ref('tasa_desempleo') }}
    group by mes
    having count(*) != 13
),

informalidad as (
    select mes, count(*) as ciudades
    from {{ ref('tasa_informalidad') }}
    group by mes
    having count(*) != 13
)

select * from desempleo
union all
select * from informalidad
