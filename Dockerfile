# Imagen del pipeline en si (ingesta, carga, dbt). Separada de la imagen
# de Airflow a proposito: dbt-core y Airflow suelen chocar en dependencias
# transitivas si se instalan en el mismo entorno. Airflow solo orquesta;
# esta imagen es la que realmente hace el trabajo, vía DockerOperator.
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ src/
COPY dbt/ dbt/

ENTRYPOINT []
