"""Tests de la logica de descarga de src/ingest/download_geih.py.

No golpean la red: requests.get se reemplaza por un FakeResponse.
"""
import requests

from src.ingest import download_geih as dg


class FakeResponse:
    def __init__(self, content: bytes, content_length: int | None = None, status_code: int = 200):
        self._content = content
        self.status_code = status_code
        self.headers = {}
        if content_length is not None:
            self.headers["Content-Length"] = str(content_length)

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.exceptions.HTTPError(f"status {self.status_code}")

    def iter_content(self, chunk_size):
        for i in range(0, len(self._content), chunk_size):
            yield self._content[i : i + chunk_size]

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def test_target_path_builds_expected_structure(monkeypatch, tmp_path):
    monkeypatch.setattr(dg, "DATA_RAW_DIR", tmp_path)
    path = dg._target_path(2025, 6)
    assert path == tmp_path / "2025" / "06" / "geih_2025_06.zip"


def test_download_one_skips_when_file_already_exists(monkeypatch, tmp_path):
    monkeypatch.setattr(dg, "DATA_RAW_DIR", tmp_path)
    target = dg._target_path(2025, 1)
    target.parent.mkdir(parents=True)
    target.write_bytes(b"contenido previo")

    def fail_if_called(*args, **kwargs):
        raise AssertionError("no deberia llamar a requests.get si el archivo ya existe")

    monkeypatch.setattr(dg.requests, "get", fail_if_called)

    row = dg._download_one(2025, 1, 24263)

    assert row["status"] == "skipped_exists"
    assert row["size_bytes"] == len(b"contenido previo")


def test_download_one_downloads_and_renames_on_success(monkeypatch, tmp_path):
    monkeypatch.setattr(dg, "DATA_RAW_DIR", tmp_path)
    content = b"x" * 5000

    def fake_get(url, stream, timeout):
        return FakeResponse(content, content_length=len(content))

    monkeypatch.setattr(dg.requests, "get", fake_get)

    row = dg._download_one(2025, 2, 24264)
    target = dg._target_path(2025, 2)

    assert row["status"] == "downloaded"
    assert row["size_bytes"] == len(content)
    assert target.exists()
    assert target.read_bytes() == content
    assert not target.with_name(target.name + ".tmp").exists()


def test_download_one_raises_and_cleans_tmp_on_size_mismatch(monkeypatch, tmp_path):
    monkeypatch.setattr(dg, "DATA_RAW_DIR", tmp_path)

    def fake_get(url, stream, timeout):
        # El servidor anuncia mas bytes de los que realmente entrega.
        return FakeResponse(b"incompleto", content_length=9999)

    monkeypatch.setattr(dg.requests, "get", fake_get)

    try:
        dg._download_one(2025, 3, 24267)
        assert False, "se esperaba IOError por tamano incompleto"
    except IOError:
        pass

    target = dg._target_path(2025, 3)
    assert not target.exists()
    assert not target.with_name(target.name + ".tmp").exists()


def test_manifest_roundtrip(monkeypatch, tmp_path):
    monkeypatch.setattr(dg, "DATA_RAW_DIR", tmp_path / "data" / "raw")
    entries = {
        (2025, 1): {
            "year": 2025,
            "month": 1,
            "resource_id": 24263,
            "filename": "geih_2025_01.zip",
            "size_bytes": 123,
            "status": "downloaded",
            "downloaded_at": "2026-08-12T10:00:00",
        }
    }

    dg._write_manifest(entries)
    result = dg._read_manifest()

    assert result[(2025, 1)]["filename"] == "geih_2025_01.zip"
    assert result[(2025, 1)]["status"] == "downloaded"


def test_download_all_continues_after_failure_and_raises(monkeypatch, tmp_path):
    monkeypatch.setattr(dg, "DATA_RAW_DIR", tmp_path)
    monkeypatch.setattr(dg, "GEIH_2025_RESOURCES", {1: 111, 2: 222})

    def fake_get(url, stream, timeout):
        if "111" in url:
            return FakeResponse(b"ok", content_length=2)
        raise requests.exceptions.ConnectionError("simulado: red caida")

    monkeypatch.setattr(dg.requests, "get", fake_get)

    try:
        dg.download_all()
        assert False, "se esperaba RuntimeError por el mes fallido"
    except RuntimeError as exc:
        assert "2025-02" in str(exc)

    manifest = dg._read_manifest()
    assert manifest[(2025, 1)]["status"] == "downloaded"
    assert manifest[(2025, 2)]["status"] == "failed"
