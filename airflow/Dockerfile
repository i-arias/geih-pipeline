# Imagen de Airflow sin tocar sus dependencias -- solo se le agrega el
# provider de Docker, necesario para que el DAG dispare contenedores del
# pipeline (imagen geih-pipeline, ver Dockerfile en la raiz) via
# DockerOperator, en vez de instalar todo el pipeline junto con Airflow.
FROM apache/airflow:2.10.5-python3.11

# El constraints file es obligatorio al instalar algo sobre la imagen
# oficial de Airflow: sin el, pip resuelve las dependencias de
# apache-airflow por su cuenta y puede reinstalarlo con metadata distinta
# -- lo vimos romper el entry point "airflow" y dejar "apache-airflow" en
# su lugar. El constraints file fija todo lo que ya trae la imagen para
# que pip no le mueva nada de eso.
RUN pip install --no-cache-dir \
    --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-2.10.5/constraints-3.11.txt" \
    apache-airflow-providers-docker==4.0.0
