"""Testes do endpoint de download de exportação (404/409/200).

As variáveis de ambiente são definidas antes de qualquer importação de módulos da
app para que o ``get_settings()`` com ``lru_cache`` leia o banco/storage de teste.
"""

import os
import tempfile
from pathlib import Path

_TEMP_ROOT = Path(tempfile.mkdtemp(prefix="banco-pan-export-dl-"))
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ["STORAGE_DIR"] = str(_TEMP_ROOT / "storage")
os.environ.setdefault("CELERY_BROKER_URL", "memory://")
os.environ.setdefault("CELERY_RESULT_BACKEND", "cache+memory://")

import pyarrow as pa
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

import app.modules.resultados.models  # noqa: F401 — registers models with Base
import app.modules.simulacao.models  # noqa: F401 — alvos das FKs (scenarios/datasets)
from app.core.database import Base, get_db
from app.main import app
from app.modules.otimizador.models import OptimizationRun
from app.modules.resultados.repository import results_repository
from app.modules.resultados.service import results_service
from app.shared.storage import caminho_resultados, escrever_resultados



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



def _seed_client_result(sf, run_id: str) -> None:
    """Grava o parquet de resultados e o run que o referencia (via results_prefix)."""
    caminho = caminho_resultados(run_id)
    escrever_resultados(
        caminho,
        pa.Table.from_pylist(
            [
                {
                    "token": "TK-1",
                    "safra_ref_uso": "M1",
                    "score_interno": 800,
                    "pd_produto": 0.08,
                    "renda_estimada": 5000.0,
                    "delta_capacidade_pagamento": 2000.0,
                    "limite_atual": 1000.0,
                    "novo_limite": 1500.0,
                    "variacao_absoluta": 500.0,
                    "variacao_percentual": 0.5,
                    "decil_risco": "D1",
                    "perfil_risco": "baixo",
                    "decisao": "aumento",
                    "receita_esperada": 100.0,
                    "perda_esperada": 20.0,
                    "rentabilidade_esperada": 80.0,
                }
            ]
        ),
    )
    db = sf()
    try:
        db.add(
            OptimizationRun(
                id=run_id,
                job_id=f"job-{run_id}",
                scenario_id=1,
                dataset_id=1,
                status="COMPLETED",
                results_prefix=caminho,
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
