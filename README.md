# GEIH Pipeline

Pipeline de datos que procesa los microdatos de la Gran Encuesta Integrada de Hogares (GEIH) del DANE y produce indicadores del mercado laboral colombiano por ciudad y mes.

**Alcance:** año calendario 2025 completo (12 meses), 13 ciudades y áreas metropolitanas principales (Barranquilla, Bogotá, Bucaramanga, Cali, Cartagena, Cúcuta, Ibagué, Manizales, Medellín, Montería, Pasto, Pereira, Villavicencio).

**Indicadores** (schema `curated`):
| Modelo | Indicador |
|---|---|
| `tasa_desempleo` | Tasa de desempleo por ciudad y mes |
| `tasa_informalidad` | Tasa de informalidad por ciudad y mes — **aproximada**, ver nota metodológica abajo |
| `ingreso_laboral_sexo` | Ingreso laboral promedio y mediano por ciudad, mes y sexo |
| `brecha_salarial` | Brecha salarial por ciudad y mes, como % del ingreso promedio masculino |

Todos ponderados por el factor de expansión de la encuesta (`FEX_C18`), nunca contando filas.

> **Nota sobre informalidad:** el DANE no publica una sola columna "informal" en los microdatos públicos — su metodología oficial combina posición ocupacional, tamaño de empresa y afiliación a pensión con reglas distintas por categoría. Replicarla completa está fuera del alcance de este proyecto. `tasa_informalidad` usa el criterio principal y más citado (tamaño de empresa ≤5 trabajadores, más las categorías siempre-informales como servicio doméstico y trabajo familiar sin remuneración) — ver el detalle y las fuentes verificadas en `dbt/models/staging/stg_ocupados.sql`. No es la cifra oficial del DANE.

## Resultados

Estos gráficos salen directamente de las tablas de `curated`. No son capturas de pantalla: los genera `python -m src.report.generate_charts`, así que cualquiera que corra el pipeline puede reproducirlos.

![Tasa de desempleo por ciudad](docs/desempleo_por_ciudad.png)

![Evolución mensual del desempleo](docs/desempleo_mensual.png)

![Ingreso laboral promedio por ciudad y sexo](docs/ingreso_por_sexo.png)

![Brecha salarial por sexo](docs/brecha_salarial.png)

![Tasa de informalidad por ciudad](docs/informalidad_por_ciudad.png)

## Arquitectura

```
DANE (microdatos.dane.gov.co)
        │  src/ingest/download_geih.py
        ▼
data/raw/{año}/{mes}/geih_{año}_{mes}.zip     (inmutable, gitignored)
        │  src/load/load_geih.py
        ▼
Postgres: schema raw          8 tablas, una por módulo del DANE, sin
        │                     decodificar (todo TEXT, columnas tal cual)
        │  dbt (models/staging)
        ▼
Postgres: schema staging      una fila por persona, filtrado a las 13
        │                     ciudades, tipado explícito, snake_case,
        │                     categóricos decodificados
        │  dbt (models/curated)
        ▼
Postgres: schema curated      los 4 indicadores, listos para consumo
        │
        ▼
Looker Studio (dashboard, conexión manual — ver más abajo)

Todo el flujo (ingesta → carga → dbt run → dbt test) orquestado por un
DAG de Airflow. Cada tarea corre en un contenedor propio de la imagen
del pipeline (no dentro del contenedor de Airflow).
```

**División de responsabilidades** (detalle completo en `CLAUDE.md`):
- `src/ingest/` — solo descarga. No parsea, no transforma.
- `src/load/` — solo mueve bytes a Postgres. Todas las columnas `TEXT`, nombres tal cual el DANE (en minúscula por convención de Postgres). Nada de tipado de negocio ni decodificación.
- `dbt/models/staging/` — un modelo por módulo. Tipado explícito, renombrado a snake_case, decodificación de categóricos, filtro a las 13 ciudades. Sin joins, sin agregaciones.
- `dbt/models/curated/` — joins entre módulos y cálculo de los indicadores.

## Instrucciones

### Requisitos

- Docker Desktop
- Python 3.11+

### Instalación

1. Cloná el repo y entrá a la carpeta.
2. Copiá `.env.example` a `.env`. Cualquier valor sirve para desarrollo local — solo tienen que coincidir entre sí. Si ya tenés un Postgres corriendo en el puerto 5432 (nativo, de otro proyecto), cambiá `POSTGRES_PORT` a otro puerto libre (ej. `5433`) — de lo contrario los clientes del host terminan hablando con el Postgres equivocado, sin ningún error obvio de Docker.
3. Instalá las dependencias de Python:
   ```
   python -m pip install -r requirements.txt
   ```
4. Levantá Postgres:
   ```
   docker compose up -d postgres
   ```

### Uso

**Ingesta + carga (manual, sin Airflow):**
```
python -m src.ingest.download_geih
python -m src.load.load_geih
```

**Transformación con dbt** (desde la carpeta `dbt/`, inyectando `.env` con `dotenv` porque dbt no lo carga solo):
```
cd dbt
python -m dotenv -f ../.env run -- dbt build --profiles-dir .
```

**Todo el pipeline vía Airflow:**
```
docker compose build pipeline airflow-init
docker compose up -d
```
Abrí `http://localhost:8080` (usuario `admin`, contraseña `admin`) y dispará el DAG `geih_pipeline` manualmente — no tiene schedule fijo porque el DANE publica cada mes en una fecha variable. El DAG descarga y carga a un volumen de Docker propio, independiente de `data/raw/` en el host.

**Regenerar los gráficos del README:**
```
python -m src.report.generate_charts
```
Lee `curated` y reescribe los PNG de `docs/`. Los PNG se versionan a propósito — son documentación, no datos: hacen que los resultados se vean en GitHub sin que nadie tenga que levantar el pipeline.

### Dashboard (Looker Studio)

No está automatizado — requiere tu cuenta de Google y no hay forma de hacerlo desde este repo:

1. Con Postgres corriendo, andá a [lookerstudio.google.com](https://lookerstudio.google.com), creá una fuente de datos nueva con el conector **PostgreSQL**.
2. Como Postgres corre local (`localhost`), Looker Studio (en la nube) no lo alcanza directo. Opciones: exponer el puerto de Postgres con un túnel (ej. `ngrok tcp 5433`) para una demo puntual, o migrar la base a un Postgres accesible (Cloud SQL, RDS, Supabase) — ver "Posible Hito 4" en `CLAUDE.md`.
3. Conectate al schema `curated` y armá las visualizaciones sobre `tasa_desempleo`, `tasa_informalidad`, `ingreso_laboral_sexo` y `brecha_salarial`.

### Tests

```
python -m pytest tests/
cd dbt && python -m dotenv -f ../.env run -- dbt test --profiles-dir .
```
