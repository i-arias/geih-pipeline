"""Tests de la logica de carga de src/load/load_geih.py.

No golpean Postgres: los que necesitan una conexion usan un FakeConnection
con FakeCursor en memoria.
"""
import io
import zipfile

import pytest

from src.load import load_geih as lg
from src.load.schemas import GEIH_MODULE_COLUMNS


def _make_zip(files: dict) -> zipfile.ZipFile:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name, content in files.items():
            zf.writestr(name, content)
    buf.seek(0)
    return zipfile.ZipFile(buf)


def _valid_csv(module_key: str, month: int, n_rows: int = 2) -> str:
    cols = GEIH_MODULE_COLUMNS[module_key]
    header = ";".join(cols)
    row = ";".join("x" if c not in ("MES",) else f"{month:02d}" for c in cols)
    return "\n".join([header] + [row] * n_rows)


def test_find_module_file_matches_unique_prefix():
    zf = _make_zip({"CSV/Ocupados.CSV": "a", "CSV/No ocupados.CSV": "b"})
    assert lg._find_module_file(zf, "Ocupados") == "CSV/Ocupados.CSV"
    assert lg._find_module_file(zf, "No") == "CSV/No ocupados.CSV"


def test_find_module_file_raises_on_no_match():
    zf = _make_zip({"CSV/Ocupados.CSV": "a"})
    with pytest.raises(ValueError):
        lg._find_module_file(zf, "Migra")


def test_read_module_happy_path():
    content = _valid_csv("no_ocupados", month=3)
    zf = _make_zip({"CSV/No ocupados.CSV": content})
    df = lg._read_module(zf, "no_ocupados", month=3)
    assert list(df.columns) == GEIH_MODULE_COLUMNS["no_ocupados"]
    assert len(df) == 2
    assert (df["MES"] == "03").all()


def test_read_module_raises_on_unexpected_columns():
    cols = GEIH_MODULE_COLUMNS["no_ocupados"][:-1]  # falta la ultima columna
    header = ";".join(cols)
    zf = _make_zip({"CSV/No ocupados.CSV": header + "\n"})
    with pytest.raises(ValueError, match="Columnas inesperadas"):
        lg._read_module(zf, "no_ocupados", month=3)


def test_read_module_raises_on_wrong_mes():
    content = _valid_csv("no_ocupados", month=3)
    zf = _make_zip({"CSV/No ocupados.CSV": content})
    with pytest.raises(ValueError, match="MES inesperado"):
        lg._read_module(zf, "no_ocupados", month=4)


def test_read_module_converts_empty_cells_to_null_not_nan_string():
    # Regresion: pandas con dtype=str igual convierte celdas vacias en NaN
    # (float) si no se pasa keep_default_na=False, y ese NaN terminaba
    # como el string literal "NaN" en Postgres en vez de NULL.
    cols = GEIH_MODULE_COLUMNS["no_ocupados"]
    header = ";".join(cols)
    # P7280S1 vacio simula una pregunta que no aplica a esa persona.
    row = ";".join("" if c == "P7280S1" else ("03" if c == "MES" else "x") for c in cols)
    zf = _make_zip({"CSV/No ocupados.CSV": header + "\n" + row})

    df = lg._read_module(zf, "no_ocupados", month=3)

    assert df["P7280S1"].iloc[0] is None
    assert "NaN" not in df["P7280S1"].astype(str).values


class FakeCursor:
    def __init__(self, log):
        self.log = log

    def execute(self, sql, params=None):
        self.log.append(("execute", sql.strip().split()[0], params))

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class FakeConnection:
    def __init__(self):
        self.log = []

    def cursor(self):
        return FakeCursor(self.log)


def test_replace_month_partition_deletes_before_insert(monkeypatch):
    calls = []
    monkeypatch.setattr(
        lg, "execute_values", lambda cur, sql, values, **kw: calls.append(("insert", len(values)))
    )

    content = _valid_csv("no_ocupados", month=5, n_rows=3)
    zf = _make_zip({"CSV/No ocupados.CSV": content})
    df = lg._read_module(zf, "no_ocupados", month=5)

    conn = FakeConnection()
    n = lg._replace_month_partition(conn, "no_ocupados", 5, df)

    assert n == 3
    delete_calls = [c for c in conn.log if c[0] == "execute" and c[1] == "DELETE"]
    assert len(delete_calls) == 1
    assert delete_calls[0][2] == ("05",)
    assert calls == [("insert", 3)]
