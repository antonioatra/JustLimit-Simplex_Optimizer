"""Testes do limite de tamanho no upload de dataset."""

import io

from fastapi.testclient import TestClient

from app.main import create_app


def _client() -> TestClient:
    """TestClient sobre uma instância nova do app."""
    return TestClient(create_app())


def test_upload_rejects_file_over_limit():
    client = _client()
    big = io.BytesIO(b"x" * (26 * 1024 * 1024))  # 26 MB > 25 MB cap
    res = client.post(
        "/simulacoes/datasets/upload",
        files={"file": ("big.csv", big, "text/csv")},
    )
    assert res.status_code == 413
