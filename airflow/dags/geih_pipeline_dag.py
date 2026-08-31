"""DAG del pipeline GEIH: ingesta -> carga -> dbt run -> dbt test.

Cada tarea corre en un contenedor propio de la imagen geih-pipeline
(Dockerfile en la raiz del repo), no dentro del contenedor de Airflow --
evita chocar las dependencias de dbt con las de Airflow. Airflow solo
orquesta.

Disparo manual (schedule=None): la GEIH se publica una vez al mes y en
una fecha que varia, no tiene sentido un cron fijo por ahora.
"""
from datetime import datetime

from airflow import DAG
from airflow.providers.docker.operators.docker import DockerOperator
from docker.types import Mount

# TODO: en un despliegue real esto va en Airflow Connections/Variables,
# no en el codigo del DAG. Para este proyecto local alcanza con env vars
# fijas porque no son credenciales de un sistema expuesto.
PIPELINE_ENV = {
    "POSTGRES_HOST": "postgres",
    "POSTGRES_PORT": "5432",
    "POSTGRES_DB": "geih",
    "POSTGRES_USER": "geih",
    "POSTGRES_PASSWORD": "geih_dev_password",
    "LOG_LEVEL": "INFO",
}

# Volumen compartido para data/raw/ entre las tareas de ingesta y carga --
# cada tarea es un contenedor nuevo, no comparten filesystem sin esto.
RAW_DATA_MOUNT = [Mount(source="geih-pipeline_geih_raw_data", target="/app/data/raw", type="volume")]

DOCKER_TASK_DEFAULTS = dict(
    image="geih-pipeline:latest",
    network_mode="geih-pipeline_default",
    environment=PIPELINE_ENV,
    auto_remove="success",
    docker_url="unix://var/run/docker.sock",
    mount_tmp_dir=False,
)

with DAG(
    dag_id="geih_pipeline",
    description="Ingesta -> carga -> dbt run -> dbt test para la GEIH 2025",
    schedule=None,
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=["geih"],
) as dag:

    ingest = DockerOperator(
        task_id="ingest",
        command="python -m src.ingest.download_geih",
        mounts=RAW_DATA_MOUNT,
        **DOCKER_TASK_DEFAULTS,
    )

    load = DockerOperator(
        task_id="load",
        command="python -m src.load.load_geih",
        mounts=RAW_DATA_MOUNT,
        **DOCKER_TASK_DEFAULTS,
    )

    dbt_run = DockerOperator(
        task_id="dbt_run",
        command="dbt run --project-dir dbt --profiles-dir dbt",
        **DOCKER_TASK_DEFAULTS,
    )

    dbt_test = DockerOperator(
        task_id="dbt_test",
        command="dbt test --project-dir dbt --profiles-dir dbt",
        **DOCKER_TASK_DEFAULTS,
    )

    ingest >> load >> dbt_run >> dbt_test
