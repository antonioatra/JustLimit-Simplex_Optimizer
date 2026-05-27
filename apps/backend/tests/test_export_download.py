"""Testes do endpoint de download de exportação (404/409/200)."""

import os
import tempfile
from pathlib import Path

# Set env vars before any app module is imported so lru_cached get_settings() picks them up.
_TEMP_ROOT = Path(tempfile.mkdtemp(prefix="banco-pan-export-dl-"))
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ["STORAGE_DIR"] = str(_TEMP_ROOT / "storage")
os.environ.setdefault("CELERY_BROKER_URL", "memory://")
os.environ.setdefault("CELERY_RESULT_BACKEND", "cache+memory://")

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

import app.modules.resultados.models  # noqa: F401 — registers models with Base
from app.core.database import Base, get_db
from app.main import app
from app.modules.resultados.models import OptimizationClientResult
from app.modules.resultados.repository import results_repository
from app.modules.resultados.service import results_service


# ---------------------------------------------------------------------------
# Fixtures — isolated in-memory SQLite, one fresh DB per test
# ---------------------------------------------------------------------------

@pytest.fixture()
def engine():
    eng = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(eng)
    yield eng
    Base.metadata.drop_all(eng)
    eng.dispose()


@pytest.fixture()
def session_factory(engine):
    return sessionmaker(bind=engine, autocommit=False, autoflush=False)


@pytest.fixture()
def client(session_factory):
    def _override_get_db():
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Seed helpers — accept a session_factory so they share the same DB as get_db
# ---------------------------------------------------------------------------

def _seed_client_result(sf, run_id: str) -> None:
    """Insere um resultado de cliente para o run, usando a mesma sessão do get_db."""
    db = sf()
    try:
        db.add(
            OptimizationClientResult(
                run_id=run_id,
                token="TK-1",
                limite_atual=1000.0,
                novo_limite=1500.0,
                variacao_absoluta=500.0,
                variacao_percentual=0.5,
                decisao="aumento",
                receita_esperada=100.0,
                perda_esperada=20.0,
                rentabilidade_esperada=80.0,
                raw_data={},
            )
        )
        db.commit()
    finally:
        db.close()


def _seed_completed_export(sf, run_id: str) -> str:
    """Cria um export e o processa inline até COMPLETED; retorna o export_id."""
    _seed_client_result(sf, run_id)
    db = sf()
    try:
        export = results_repository.create_export(
            db=db,
            run_id=run_id,
            job_id="job-dl-test",
            export_type="csv",
        )
        completed = results_service.process_export_requested(
            db=db,
            payload={"export_id": export.id},
        )
        assert completed.status == "COMPLETED"
        assert completed.storage_path and Path(completed.storage_path).exists()
        return completed.id
    finally:
        db.close()


def _seed_pending_export(sf, run_id: str) -> str:
    """Cria um export sem processá-lo (fica PENDING); retorna o export_id."""
    _seed_client_result(sf, run_id)
    db = sf()
    try:
        export = results_repository.create_export(
            db=db,
            run_id=run_id,
            job_id="job-pending-test",
            export_type="csv",
        )
        return export.id
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def test_download_404_when_export_absent(client):
    res = client.get("/resultados/run-x/exports/nonexistent-id/download")
    assert res.status_code == 404


def test_download_409_when_not_completed(client, session_factory):
    run_id = "run-dl-pending"
    export_id = _seed_pending_export(session_factory, run_id)
    res = client.get(f"/resultados/{run_id}/exports/{export_id}/download")
    assert res.status_code == 409


def test_download_returns_file_when_completed(client, session_factory):
    run_id = "run-dl-done"
    export_id = _seed_completed_export(session_factory, run_id)
    res = client.get(f"/resultados/{run_id}/exports/{export_id}/download")
    assert res.status_code == 200
    assert "text/csv" in res.headers["content-type"]
    assert f"resultados-{run_id}" in res.headers.get("content-disposition", "")
