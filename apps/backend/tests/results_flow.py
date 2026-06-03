import os
import sys
import tempfile
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

TEMP_ROOT = Path(tempfile.mkdtemp(prefix="banco-pan-results-flow-"))
os.environ.setdefault("DATABASE_URL", f"sqlite:///{TEMP_ROOT / 'backend.db'}")
os.environ["STORAGE_DIR"] = str(TEMP_ROOT / "storage")
os.environ.setdefault("CELERY_BROKER_URL", "memory://")
os.environ.setdefault("CELERY_RESULT_BACKEND", "cache+memory://")

import pyarrow as pa  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

import app.modules.resultados.models  # noqa: F401,E402 — registra models no Base
import app.modules.simulacao.models  # noqa: F401,E402 — alvos das FKs
from app.core.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.modules.otimizador.models import OptimizationRun  # noqa: E402
from app.modules.resultados.repository import results_repository  # noqa: E402
from app.modules.resultados.service import results_service  # noqa: E402
from app.shared.storage import caminho_resultados, escrever_resultados  # noqa: E402


RUN_ID = "run-results-test"

_RESULTADOS = [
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
        "decisao": "Aprovado",
        "receita_esperada": 100.0,
        "perda_esperada": 20.0,
        "rentabilidade_esperada": 80.0,
    },
    {
        "token": "TK-2",
        "safra_ref_uso": "M1",
        "score_interno": 650,
        "pd_produto": 0.35,
        "renda_estimada": 2500.0,
        "delta_capacidade_pagamento": 600.0,
        "limite_atual": 800.0,
        "novo_limite": 0.0,
        "variacao_absoluta": -800.0,
        "variacao_percentual": -1.0,
        "decil_risco": "D7",
        "perfil_risco": "alto",
        "decisao": "Reprovado",
        "receita_esperada": 0.0,
        "perda_esperada": 0.0,
        "rentabilidade_esperada": 0.0,
    },
]


def _build_session_factory():
    """Engine isolado (in-memory StaticPool) para não depender da ordem de import."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, autocommit=False, autoflush=False)


def seed_results(session_factory) -> None:
    caminho = caminho_resultados(RUN_ID)
    escrever_resultados(caminho, pa.Table.from_pylist(_RESULTADOS))
    db = session_factory()
    try:
        db.add(
            OptimizationRun(
                id=RUN_ID,
                job_id="job-results-test",
                scenario_id=1,
                dataset_id=1,
                status="COMPLETED",
                results_prefix=caminho,
            )
        )
        db.commit()
    finally:
        db.close()


def main() -> None:
    session_factory = _build_session_factory()

    def _override_get_db():
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = _override_get_db
    try:
        with TestClient(app) as client:
            seed_results(session_factory)

            checks = [
                client.get(f"/resultados/{RUN_ID}/clientes"),
                client.get(f"/resultados/{RUN_ID}/clientes/TK-1"),
                client.get("/resultados/historico"),
                client.get(f"/resultados/auditoria?run_id={RUN_ID}"),
            ]
            for response in checks:
                assert response.status_code == 200, response.text

            db = session_factory()
            try:
                export = results_repository.create_export(
                    db=db,
                    run_id=RUN_ID,
                    job_id="job-export-test",
                    export_type="csv",
                )
                completed = results_service.process_export_requested(
                    db=db,
                    payload={"export_id": export.id},
                )
                assert completed.status == "COMPLETED"
                assert Path(completed.storage_path).exists()
            finally:
                db.close()
    finally:
        app.dependency_overrides.clear()

    print("results flow ok: endpoints, audit and csv export")


def test_results_flow() -> None:
    main()


if __name__ == "__main__":
    main()
