"""Configuracion centralizada de logging para el pipeline."""
import logging
import sys

from src.config import LOG_LEVEL

_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def get_logger(name: str) -> logging.Logger:
    """Logger configurado con timestamp, nivel, modulo y mensaje.

    Cada modulo debe llamar get_logger(__name__) en vez de usar print()
    (CLAUDE.md seccion 5: logging, no print).
    """
    logger = logging.getLogger(name)

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter(_FORMAT, datefmt=_DATE_FORMAT))
        logger.addHandler(handler)
        logger.setLevel(LOG_LEVEL)
        logger.propagate = False

    return logger
