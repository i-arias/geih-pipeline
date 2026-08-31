-- Un registro por persona encuestada, filtrado a las 13 ciudades del
-- proyecto. Se seleccionan solo las columnas que necesitan los indicadores
-- de curated (llaves de union, ciudad, factor de expansion, sexo) -- no
-- las 55 columnas del modulo original. El resto (salud, discapacidad,
-- etnia, educacion) se agrega el dia que algun indicador lo necesite.
--
-- Mapeo AREA -> ciudad y P3271 -> sexo verificados contra el diccionario
-- de variables y el cuestionario del DANE el 2026-08-20 (ver comentario
-- en src/config.py: mismo mapeo de ciudades, duplicado a proposito entre
-- Python y SQL en vez de usar un seed de dbt para 13 filas).

with source as (
    select * from {{ source('raw', 'caracteristicas_generales') }}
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
    case area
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
    end as ciudad,

    clase as clase_id,
    case clase
        when '1' then 'Urbano'
        when '2' then 'Rural'
    end as clase,

    fex_c18::numeric as factor_expansion,

    -- P3271: "Cual fue su sexo al nacer?" (verificado en el cuestionario
    -- del DANE: 1 Hombre, 2 Mujer). No es P6020 -- ese codigo no existe en
    -- este modulo para la GEIH 2025.
    p3271 as sexo_id,
    case p3271
        when '1' then 'Hombre'
        when '2' then 'Mujer'
    end as sexo

from source
where area in ('05', '08', '11', '13', '17', '23', '50', '52', '54', '66', '68', '73', '76')
