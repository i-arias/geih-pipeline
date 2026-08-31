-- ingreso_laboral_sexo debe tener 13 ciudades x 2 sexos = 26 filas por mes.

select mes, count(*) as filas
from {{ ref('ingreso_laboral_sexo') }}
group by mes
having count(*) != 26
