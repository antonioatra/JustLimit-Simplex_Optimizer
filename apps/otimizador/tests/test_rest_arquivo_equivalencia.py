"""O caminho REST (consumers → service → solver) lê o dataset direto do arquivo.

Espelha o setup de `tests/integration/base_ref_m1_v2_flow.py`: sqlite + STORAGE_DIR
temporários e celery eager. Faz upload da fixture, cria um cenário, dispara o run
via `process_simulation_requested` e verifica que as métricas/clusters/resultados
foram persistidos e que o summary devolve cards coerentes — sem `dataset_rows`.
"""

import os
import sys
import tempfile
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

TEMP_ROOT = Path(tempfile.mkdtemp(prefix="rest-arquivo-equivalencia-"))
os.environ["DATABASE_URL"] = f"sqlite:///{TEMP_ROOT / 'backend.db'}"
os.environ["STORAGE_DIR"] = str(TEMP_ROOT / "storage")
os.environ["CELERY_BROKER_URL"] = "memory://"
os.environ["CELERY_RESULT_BACKEND"] = "cache+memory://"

from sqlalchemy import create_engine  # noqa: E402

import app.core.database as _database  # noqa: E402

# Rebind o engine global ao DB temporário deste módulo: get_settings() é lru_cached,
# então em suíte completa o engine importado primeiro pode apontar para outro DB.
_engine = create_engine(
    os.environ["DATABASE_URL"], connect_args={"check_same_thread": False}
)
_database.engine.dispose()
_database.engine = _engine
_database.SessionLocal.configure(bind=_engine)

from fastapi.testclient import TestClient  # noqa: E402

from app.core.celery_app import celery_app  # noqa: E402
from app.core.database import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.modules.otimizador import repository as opt_repo  # noqa: E402
from app.modules.simulacao import repository as sim_repo  # noqa: E402
from app.shared.storage import contar_resultados  # noqa: E402
from app.workers.optimization_worker import process_simulation_requested  # noqa: E402

CSV_PATH = BACKEND_ROOT / "tests" / "integration" / "fixtures" / "base_ref_M1_v2_amostra.csv"


def _upload(client: TestClient) -> dict:
    with CSV_PATH.open("rb") as csv_file:
        response = client.post(
            "/simulacoes/datasets/upload",
            params={"filename": CSV_PATH.name},
            content=csv_file.read(),
        )
    assert response.status_code == 201, response.text
    dataset = response.json()
    assert dataset["row_count"] == 1000
    assert dataset["status"] == "VALID"
    return dataset


def _create_scenario(client: TestClient, dataset_id: int) -> dict:
    payload = {
        "dataset_id": dataset_id,
        "lgd": 0.8,
        "taxa_uso": 0.75,
        "multiplo_limite": 50,
        "limite_minimo": 200,
        "limite_maximo": 25000,
        "tolerancia_risco_fisico": 5,
        "tolerancia_risco_financeiro": 5,
    }
    response = client.post("/simulacoes/cenarios", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def test_rest_le_arquivo_e_persiste_resultados():
    with TestClient(app) as client:
        dataset = _upload(client)
        scenario = _create_scenario(client, dataset["dataset_id"])

        celery_app.conf.task_always_eager = False
        response = client.post(
            "/otimizacoes",
            json={"scenario_id": scenario["id"], "user_id": "rest-equiv-test"},
        )
        assert response.status_code == 202, response.text
        run = response.json()
        run_id = run["run_id"]

        payload = {
            "event_name": "simulation.requested",
            "job_id": run["job_id"],
            "run_id": run_id,
            "scenario_id": scenario["id"],
            "dataset_id": dataset["dataset_id"],
            "user_id": "rest-equiv-test",
        }
        celery_app.conf.task_always_eager = True
        celery_app.conf.task_eager_propagates = True
        task_result = process_simulation_requested.apply(args=(payload,))
        assert task_result.successful(), task_result.result

        status = client.get(f"/otimizacoes/{run_id}/status").json()
        assert status["status"] == "COMPLETED", status

        db = SessionLocal()
        try:
            metrics = sim_repo.get_simulation_metrics(db, run_id)
            assert metrics is not None
            assert metrics.publico_elegivel > 0
            assert metrics.limite_total > 0

            clusters = sim_repo.get_cluster_metrics(db, run_id)
            assert len(clusters) > 0

            run_row = opt_repo.optimization_repository.get_run(db, run_id)
            db.refresh(run_row)
            assert run_row.results_prefix
            assert contar_resultados(run_row.results_prefix) == 1000
        finally:
            db.close()

        summary = client.get(f"/simulacoes/{run_id}/summary").json()
        cards = summary["cards"]
        assert len(cards) == 8
        publico = next(c for c in cards if c["label"] == "Público elegível")
        assert publico["value"] > 0
        limite_total = next(c for c in cards if c["label"] == "Limite total")
        assert limite_total["value"] > 0
