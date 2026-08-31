"""Carga los 8 modulos de la GEIH 2025 desde los zips de data/raw/ a Postgres.

No aplica tipado de negocio ni decodifica nada: todas las columnas se
cargan como TEXT, con el mismo nombre que trae el DANE (solo en minuscula,
por convencion de Postgres). El tipado explicito, el renombrado a
snake_case, la decodificacion de categoricos y el filtro a las 13 ciudades
son trabajo de dbt staging, no de esta carga.
"""
import io
import time
import zipfile
from pathlib import Path

import pandas as pd
import psycopg2
from psycopg2.extras import execute_values

from src.config import (
    DATA_RAW_DIR,
    POSTGRES_DB,
    POSTGRES_HOST,
    POSTGRES_PASSWORD,
    POSTGRES_PORT,
    POSTGRES_USER,
)
from src.load.schemas import GEIH_MODULE_COLUMNS, MODULE_FILE_KEYWORDS
from src.utils.logging import get_logger

logger = get_logger(__name__)

YEAR = 2025
RAW_SCHEMA = "raw"


def _zip_path(year: int, month: int) -> Path:
    return DATA_RAW_DIR / str(year) / f"{month:02d}" / f"geih_{year}_{month:02d}.zip"


def _find_module_file(zf: zipfile.ZipFile, keyword: str) -> str:
    matches = [
        n
        for n in zf.namelist()
        if n.startswith("CSV/") and n.endswith(".CSV") and n.split("/")[-1].startswith(keyword)
    ]
    if len(matches) != 1:
        raise ValueError(
            f"Se esperaba 1 archivo con prefijo '{keyword}', se encontraron {len(matches)}: {matches}"
        )
    return matches[0]


def _read_module(zf: zipfile.ZipFile, module_key: str, month: int) -> pd.DataFrame:
    keyword = MODULE_FILE_KEYWORDS[module_key]
    name = _find_module_file(zf, keyword)
    with zf.open(name) as f:
        # keep_default_na=False: sin esto, pandas convierte celdas vacias en
        # NaN (float) incluso con dtype=str, y ese NaN termina como el
        # string literal "NaN" en la columna TEXT de Postgres -- no como
        # NULL. Lo detectamos porque P7075 (pregunta que no aplica a todos)
        # tenia "NaN" en el 97% de las filas en vez de NULL real.
        df = pd.read_csv(
            io.TextIOWrapper(f, encoding="latin-1"), sep=";", dtype=str, keep_default_na=False
        )
    # Celda vacia en el CSV = pregunta que no aplica a esa persona (patron
    # de salto del cuestionario). Eso es NULL, no "" ni "NaN".
    df = df.mask(df == "", None)

    expected = GEIH_MODULE_COLUMNS[module_key]
    if list(df.columns) != expected:
        missing = [c for c in expected if c not in df.columns]
        extra = [c for c in df.columns if c not in expected]
        raise ValueError(
            f"Columnas inesperadas en {module_key} ({name}) para {YEAR}-{month:02d}: "
            f"faltantes={missing}, nuevas={extra}. El DANE parece haber cambiado el "
            f"formato del archivo: revisar antes de cargar."
        )

    meses = list(df["MES"].unique())
    if meses != [f"{month:02d}"]:
        raise ValueError(
            f"MES inesperado en {module_key} para {YEAR}-{month:02d}: se encontro {meses}"
        )

    return df


def _table_name(module_key: str) -> str:
    return f"{RAW_SCHEMA}.{module_key}"


def _ensure_table(conn, module_key: str) -> None:
    columns = GEIH_MODULE_COLUMNS[module_key]
    column_defs = ", ".join(f"{c.lower()} TEXT" for c in columns)
    with conn.cursor() as cur:
        cur.execute(f"CREATE SCHEMA IF NOT EXISTS {RAW_SCHEMA}")
        cur.execute(f"CREATE TABLE IF NOT EXISTS {_table_name(module_key)} ({column_defs})")


def _replace_month_partition(conn, module_key: str, month: int, df: pd.DataFrame) -> int:
    """Idempotencia por reemplazo de particion: borra el mes y vuelve a insertar."""
    table = _table_name(module_key)
    columns = [c.lower() for c in df.columns]
    col_list = ", ".join(columns)
    values = [tuple(row) for row in df.itertuples(index=False, name=None)]

    with conn.cursor() as cur:
        cur.execute(f"DELETE FROM {table} WHERE mes = %s", (f"{month:02d}",))
        if values:
            # page_size mas alto que el default (100): menos viajes de ida y
            # vuelta a Postgres para modulos de decenas de miles de filas.
            execute_values(cur, f"INSERT INTO {table} ({col_list}) VALUES %s", values, page_size=5000)

    return len(values)


def get_connection():
    return psycopg2.connect(
        host=POSTGRES_HOST,
        port=POSTGRES_PORT,
        dbname=POSTGRES_DB,
        user=POSTGRES_USER,
        password=POSTGRES_PASSWORD,
    )


def load_month(conn, month: int) -> dict:
    zip_path = _zip_path(YEAR, month)
    if not zip_path.exists():
        raise FileNotFoundError(f"No existe {zip_path}. Corre primero src/ingest/download_geih.py")

    counts = {}
    with zipfile.ZipFile(zip_path) as zf:
        for module_key in GEIH_MODULE_COLUMNS:
            start = time.monotonic()
            df = _read_module(zf, module_key, month)
            _ensure_table(conn, module_key)
            n = _replace_month_partition(conn, module_key, month, df)
            conn.commit()
            elapsed = time.monotonic() - start
            logger.info("Cargado %s %d-%02d: %d filas en %.1fs", module_key, YEAR, month, n, elapsed)
            counts[module_key] = n

    return counts


def load_all() -> None:
    conn = get_connection()
    failures = []
    try:
        for month in range(1, 13):
            try:
                load_month(conn, month)
            except Exception as exc:
                conn.rollback()
                logger.error("Fallo al cargar %d-%02d: %s", YEAR, month, exc)
                failures.append(f"{YEAR}-{month:02d}: {exc}")
    finally:
        conn.close()

    if failures:
        raise RuntimeError(f"Fallaron {len(failures)} de 12 meses: " + "; ".join(failures))

    logger.info("Carga completa: 12 meses x %d modulos", len(GEIH_MODULE_COLUMNS))


if __name__ == "__main__":
    load_all()
