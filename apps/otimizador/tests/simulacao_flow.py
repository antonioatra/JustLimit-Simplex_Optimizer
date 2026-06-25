import os
import sys
import tempfile
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

TEMP_ROOT = Path(tempfile.mkdtemp(prefix="banco-pan-simulacao-flow-"))
os.environ["DATABASE_URL"] = f"sqlite:///{TEMP_ROOT / 'backend.db'}"
os.environ["STORAGE_DIR"] = str(TEMP_ROOT / "storage")
os.environ["CELERY_BROKER_URL"] = "memory://"
os.environ["CELERY_RESULT_BACKEND"] = "cache+memory://"

from fastapi.testclient import TestClient  # noqa: E402

from app.core.database import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.modules.simulacao import repository as sim_repo  # noqa: E402


CSV_HEADER = (
    "safra_ref_uso,score_interno,pd_produto,score_generico_1,score_generico_2,"
    "capacidade_pagamento,delta_capacidade_pagamento,flag_filtros,"
    "score_propensao_contrato,score_credito_cross,renda_estimada,fx_idade,"
    "limite_ofertado,flag_contrato,flag_ativacao,over30mob3,token\n"
)


def upload_csv(client: TestClient, filename: str, rows: str) -> dict:
    response = client.post(
        "/simulacoes/datasets/upload",
        params={"filename": filename},
        content=f"{CSV_HEADER}{rows}".encode("utf-8"),
    )
    assert response.status_code == 201, response.text
    return response.json()


def seed_metrics(run_id: str, scenario_id: int) -> None:
    db = SessionLocal()
    try:
        sim_repo.save_simulation_metrics(
            db,
            run_id=run_id,
            scenario_id=scenario_id,
            publico_elegivel=2,
            limite_total=2500,
            limite_medio_atual=900,
            limite_medio_novo=1250,
            receita_projetada=10.94,
            perda_esperada=95,
            rentabilidade_esperada=-84.06,
            inadimplencia_fisica=0.115,
            inadimplencia_financeira=0.076,
            baseline_limite_total=1800,
            baseline_limite_medio=900,
            baseline_receita=7.88,
            baseline_perda=97,
            baseline_inadimplencia_fisica=0.115,
            baseline_inadimplencia_financeira=0.108,
        )
        sim_repo.save_distribution_metrics(
            db,
            run_id=run_id,
            scenario_id=scenario_id,
            dimension="renda",
            data=[{"label": "2k-5k", "count": 2, "limite_medio": 1250, "receita": 10.94}],
        )
        sim_repo.save_distribution_metrics(
            db,
            run_id=run_id,
            scenario_id=scenario_id,
            dimension="risk_return",
            data=[{"pd_medio": 0.115, "rentabilidade": -84.06, "decil": "D1", "client_count": 2}],
        )
        sim_repo.save_cluster_metrics(
            db,
            run_id=run_id,
            scenario_id=scenario_id,
            clusters=[
                {
                    "decil": "D1",
                    "client_count": 2,
                    "limite_medio_atual": 900,
                    "limite_medio_novo": 1250,
                    "variacao_percentual": 0.3889,
                    "inadimplencia_media": 0.115,
                }
            ],
        )
        db.commit()
    finally:
        db.close()


def main() -> None:
    with TestClient(app) as client:
        invalid_dataset = upload_csv(
            client,
            "invalid.csv",
            "M1,800,0.05,700,710,3000,1200,0,0.8,0.7,5000,30-40,1000,1,1,0,\n",
        )
        assert invalid_dataset["status"] == "INVALID", invalid_dataset
        invalid_preview = client.get(
            f"/simulacoes/datasets/{invalid_dataset['dataset_id']}/preview"
        )
        assert invalid_preview.status_code == 200, invalid_preview.text
        assert invalid_preview.json()["preview_rows"][0]["token"] is None

        valid_dataset = upload_csv(
            client,
            "valid.csv",
            (
                "M1,800,0.05,700,710,3000,1200,0,0.8,0.7,5000,30-40,1000,1,1,0,TK-1\n"
                "M1,650,0.18,600,610,1500,500,0,0.4,0.5,2800,40-50,800,0,1,1,TK-2\n"
            ),
        )
        assert valid_dataset["status"] == "VALID", valid_dataset

        scenario_payload = {
            "dataset_id": valid_dataset["dataset_id"],
            "lgd": 0.5,
            "taxa_uso": 0.25,
            "multiplo_limite": 50,
            "limite_minimo": 200,
            "limite_maximo": 5000,
            "tolerancia_risco_fisico": 5,
            "tolerancia_risco_financeiro": 5,
        }
        scenario = client.post("/simulacoes/cenarios", json=scenario_payload)
        assert scenario.status_code == 201, scenario.text

        run_id = "run-simulacao-test"
        seed_metrics(run_id, scenario.json()["id"])

        checks = [
            client.get(f"/simulacoes/{run_id}/summary"),
            client.get(f"/simulacoes/{run_id}/comparison"),
            client.get(f"/simulacoes/{run_id}/distributions?by=renda"),
            client.get(f"/simulacoes/{run_id}/risk-return-curve"),
            client.get(f"/simulacoes/{run_id}/cluster-impact"),
        ]
        for response in checks:
            assert response.status_code == 200, response.text

    print("simulacao flow ok: invalid preview, scenario and string run_id metrics")


if __name__ == "__main__":
    main()
