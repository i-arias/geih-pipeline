"""Descarga los 12 archivos mensuales de la GEIH 2025 desde el DANE a data/raw/.

No extrae ni parsea los .zip: el dato crudo sagrado es el archivo tal como
lo entrega el DANE. La extraccion de los modulos (CSV/DTA/SAV) es trabajo
de src/load/ (Hito 2).
"""
import csv
import datetime as dt
import time
from pathlib import Path

import requests

from src.config import DANE_MICRODATOS_URL, DATA_RAW_DIR, GEIH_2025_DATASET_ID, GEIH_2025_RESOURCES
from src.utils.logging import get_logger

logger = get_logger(__name__)

YEAR = 2025
CHUNK_SIZE = 1024 * 1024  # 1 MB
MANIFEST_FIELDS = ["year", "month", "resource_id", "filename", "size_bytes", "status", "downloaded_at"]


def _download_url(resource_id: int) -> str:
    return f"{DANE_MICRODATOS_URL}/index.php/catalog/{GEIH_2025_DATASET_ID}/download/{resource_id}"


def _target_path(year: int, month: int) -> Path:
    return DATA_RAW_DIR / str(year) / f"{month:02d}" / f"geih_{year}_{month:02d}.zip"


def _manifest_path() -> Path:
    return DATA_RAW_DIR.parent / "download_manifest.csv"


def _manifest_row(year: int, month: int, resource_id: int, target: Path, status: str) -> dict:
    return {
        "year": year,
        "month": month,
        "resource_id": resource_id,
        "filename": target.name,
        "size_bytes": target.stat().st_size if target.exists() else 0,
        "status": status,
        "downloaded_at": dt.datetime.now().isoformat(timespec="seconds"),
    }


def _read_manifest() -> dict[tuple[int, int], dict]:
    path = _manifest_path()
    if not path.exists():
        return {}
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return {(int(r["year"]), int(r["month"])): r for r in rows}


def _write_manifest(entries: dict[tuple[int, int], dict]) -> None:
    path = _manifest_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=MANIFEST_FIELDS)
        writer.writeheader()
        for key in sorted(entries):
            writer.writerow(entries[key])


def _stream_download(url: str, destination: Path, timeout: int = 120) -> tuple[int, int]:
    """Descarga url a destination. Devuelve (bytes_escritos, bytes_esperados)."""
    with requests.get(url, stream=True, timeout=timeout) as response:
        response.raise_for_status()
        expected_size = int(response.headers.get("Content-Length", 0))
        written = 0
        with open(destination, "wb") as f:
            for chunk in response.iter_content(chunk_size=CHUNK_SIZE):
                f.write(chunk)
                written += len(chunk)
    return written, expected_size


def _download_one(year: int, month: int, resource_id: int) -> dict:
    target = _target_path(year, month)
    target.parent.mkdir(parents=True, exist_ok=True)

    if target.exists():
        logger.info("Ya existe %s, omito descarga (%d-%02d)", target.name, year, month)
        return _manifest_row(year, month, resource_id, target, "skipped_exists")

    url = _download_url(resource_id)
    tmp_path = target.with_name(target.name + ".tmp")

    logger.info("Descargando %d-%02d desde %s", year, month, url)
    start = time.monotonic()
    written, expected_size = _stream_download(url, tmp_path)
    elapsed = time.monotonic() - start

    if expected_size and written != expected_size:
        tmp_path.unlink(missing_ok=True)
        raise IOError(
            f"Descarga incompleta para {year}-{month:02d}: "
            f"se esperaban {expected_size} bytes, se recibieron {written}"
        )

    tmp_path.rename(target)
    logger.info("Descargado %s (%d bytes) en %.1fs", target.name, written, elapsed)
    return _manifest_row(year, month, resource_id, target, "downloaded")


def download_all() -> None:
    manifest = _read_manifest()
    failures = []

    for month, resource_id in sorted(GEIH_2025_RESOURCES.items()):
        try:
            manifest[(YEAR, month)] = _download_one(YEAR, month, resource_id)
        except Exception as exc:
            logger.error("Fallo al descargar %d-%02d: %s", YEAR, month, exc)
            manifest[(YEAR, month)] = _manifest_row(
                YEAR, month, resource_id, _target_path(YEAR, month), "failed"
            )
            failures.append(f"{YEAR}-{month:02d}: {exc}")
        finally:
            _write_manifest(manifest)

    if failures:
        raise RuntimeError(
            f"Fallaron {len(failures)} de {len(GEIH_2025_RESOURCES)} descargas: " + "; ".join(failures)
        )

    logger.info("Descarga completa: %d meses procesados", len(GEIH_2025_RESOURCES))


if __name__ == "__main__":
    download_all()
