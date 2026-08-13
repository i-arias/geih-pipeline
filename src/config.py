"""Constantes del proyecto GEIH Pipeline."""
import os
from pathlib import Path

from dotenv import load_dotenv

# Puente para desarrollo local: carga variables desde .env al entorno.
# load_dotenv() nunca sobrescribe una variable que ya exista en el entorno,
# asi que cuando Docker Compose inyecte las variables reales (Hito 2), el
# .env local no las pisa.
load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_RAW_DIR = PROJECT_ROOT / "data" / "raw"

DANE_MICRODATOS_URL = "https://microdatos.dane.gov.co"

# Alcance del pipeline: ano calendario 2025 completo (12 meses).
# El catalogo de microdatos del DANE (NADA) trata cada ano de la GEIH como
# un "dataset" con id propio, y cada mes dentro de ese ano como un
# "resource" con su propio id. Los ids de resource NO son secuenciales por
# orden cronologico (se publican en el orden en que el DANE los sube, no en
# orden de mes), asi que no hay formula: el mapeo se verifico a mano contra
# microdatos.dane.gov.co el 2026-08-12 y se hardcodea aca.
GEIH_2025_DATASET_ID = 853

GEIH_2025_RESOURCES = {
    1: 24263,
    2: 24264,
    3: 24267,
    4: 24269,
    5: 24268,
    6: 24266,
    7: 24265,
    8: 24307,
    9: 24324,
    10: 24382,
    11: 24406,
    12: 24463,
}

# Ciudades principales incluidas en el pipeline (ver CLAUDE.md seccion 1).
# TODO: el DANE codifica la ciudad numericamente, no por nombre. Cuando
# verifiquemos los codigos contra la ficha tecnica del mes a procesar, esto
# pasa a ser un dict {codigo_dane: nombre_ciudad} y el filtrado se hace por
# codigo, nunca por nombre.
CITIES = [
    "Barranquilla",
    "Bogotá",
    "Bucaramanga",
    "Cali",
    "Cartagena",
    "Cúcuta",
    "Ibagué",
    "Manizales",
    "Medellín",
    "Montería",
    "Pasto",
    "Pereira",
    "Villavicencio",
]

LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")

# Conexion a Postgres (Hito 2). Sin defaults para DB/user/password: no hay
# un valor razonable que inventar para credenciales, tienen que venir del
# .env de cada quien.
POSTGRES_HOST = os.environ.get("POSTGRES_HOST", "localhost")
POSTGRES_PORT = os.environ.get("POSTGRES_PORT", "5432")
POSTGRES_DB = os.environ.get("POSTGRES_DB")
POSTGRES_USER = os.environ.get("POSTGRES_USER")
POSTGRES_PASSWORD = os.environ.get("POSTGRES_PASSWORD")
