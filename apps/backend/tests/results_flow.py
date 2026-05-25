import os
import sys
import tempfile
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

TEMP_ROOT = Path(tempfile.mkdtemp(prefix="banco-pan-results-flow-"))
os.environ["DATABASE_URL"] = f"sqlite:///{TEMP_ROOT / 'backend.db'}"
os.environ["STORAGE_DIR"] = str(TEMP_ROOT / "storage")
os.environ["CELERY_BROKER_URL"] = "memory://"
os.environ["CELERY_RESULT_BACKEND"] = "cache+memory://"

from fastapi.testclient import TestClient  # noqa: E402

from app.core.database import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.modules.resultados.models import OptimizationClientResult  # noqa: E402
from app.modules.resultados.repository import results_repository  # noqa: E402
from app.modules.resultados.service import results_service  # noqa: E402


def seed_results() -> None:
    db = SessionLocal()
    try:
        db.add_all(
            [
                OptimizationClientResult(
                    run_id="run-results-test",
                    token="TK-1",
                    safra_ref_uso="M1",
                    score_interno=800,
                    pd_produto=0.08,
                    renda_estimada=5000,
                    delta_capacidade_pagamento=2000,
                    limite_atual=1000,
                    novo_limite=1500,
                    variacao_absoluta=500,
                    variacao_percentual=0.5,
                    decil_risco="D1",
                    perfil_risco="baixo",
                    decisao="Aprovado",
                    receita_esperada=100,
                    perda_esperada=20,
                    rentabilidade_esperada=80,
                    raw_data={"origem": "teste"},
                ),
                OptimizationClientResult(
                    run_id="run-results-test",
                    token="TK-2",
                    safra_ref_uso="M1",
                    score_interno=650,
                    pd_produto=0.35,
                    renda_estimada=2500,
                    delta_capacidade_pagamento=600,
                    limite_atual=800,
                    novo_limite=0,
                    variacao_absoluta=-800,
                    variacao_percentual=-1.0,
                    decil_risco="D7",
                    perfil_risco="alto",
                    decisao="Reprovado",
                    receita_esperada=0,
                    perda_esperada=0,
                    rentabilidade_esperada=0,
                    raw_data={"origem": "teste"},
                ),
            ]
        )
        db.commit()
    finally:
        db.close()


def main() -> None:
    with TestClient(app) as client:
        seed_results()

        checks = [
            client.get("/resultados/run-results-test/clientes"),
            client.get("/resultados/run-results-test/clientes/TK-1"),
            client.get("/resultados/run-results-test/comparison"),
            client.get("/resultados/run-results-test/distributions?dimension=decil_risco"),
            client.get("/resultados/historico"),
            client.get("/resultados/auditoria?run_id=run-results-test"),
        ]
        for response in checks:
            assert response.status_code == 200, response.text

        db = SessionLocal()
        try:
            export = results_repository.create_export(
                db=db,
                run_id="run-results-test",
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

    print("results flow ok: endpoints, audit and csv export")


if __name__ == "__main__":
    main()
