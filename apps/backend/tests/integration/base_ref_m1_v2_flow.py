import os
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict


BACKEND_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND_ROOT))

TEMP_ROOT = Path(tempfile.mkdtemp(prefix="banco-pan-base-ref-m1-flow-"))
os.environ["DATABASE_URL"] = f"sqlite:///{TEMP_ROOT / 'backend.db'}"
os.environ["STORAGE_DIR"] = str(TEMP_ROOT / "storage")
os.environ["CELERY_BROKER_URL"] = "memory://"
os.environ["CELERY_RESULT_BACKEND"] = "cache+memory://"

from fastapi.testclient import TestClient  # noqa: E402

from app.core.celery_app import celery_app  # noqa: E402
from app.main import app  # noqa: E402
from app.workers.optimization_worker import process_simulation_requested  # noqa: E402


CSV_PATH = Path(__file__).resolve().parent / "fixtures" / "base_ref_M1_v2_amostra.csv"


def assert_ok(response: Any, expected_status: int = 200) -> Any:
    assert response.status_code == expected_status, response.text
    return response.json()


def assert_openapi_documented(client: TestClient) -> None:
    docs = client.get("/docs")
    assert docs.status_code == 200, docs.text

    schema = assert_ok(client.get("/openapi.json"))
    operations = [
        operation
        for path_item in schema["paths"].values()
        for method, operation in path_item.items()
        if method in {"get", "post", "put", "patch", "delete"}
    ]
    missing_docs = [
        operation.get("operationId")
        for operation in operations
        if not operation.get("summary") or not operation.get("description")
    ]
    assert len(operations) == 27, len(operations)
    assert missing_docs == [], missing_docs


def create_dataset(client: TestClient) -> Dict[str, Any]:
    assert CSV_PATH.exists(), f"Missing fixture: {CSV_PATH}"
    assert sum(1 for _ in CSV_PATH.open("r", encoding="utf-8")) == 1001

    with CSV_PATH.open("rb") as csv_file:
        response = client.post(
            "/simulacoes/datasets/upload",
            files={"file": (CSV_PATH.name, csv_file, "text/csv")},
        )
    dataset = assert_ok(response, expected_status=201)
    assert dataset["filename"] == CSV_PATH.name
    assert dataset["row_count"] == 1000
    assert dataset["status"] == "VALID"
    assert dataset["error_count"] == 0
    assert dataset["warning_count"] == 0

    validation = assert_ok(
        client.get(f"/simulacoes/datasets/{dataset['dataset_id']}/validation")
    )
    assert validation["status"] == "VALID"
    assert validation["errors"] == []
    assert validation["warnings"] == []

    preview = assert_ok(
        client.get(f"/simulacoes/datasets/{dataset['dataset_id']}/preview?limit=3")
    )
    assert preview["total_rows"] == 1000
    assert len(preview["preview_rows"]) == 3
    assert preview["preview_rows"][0]["token"] == "0"

    return dataset


def create_scenario(client: TestClient, dataset_id: int) -> Dict[str, Any]:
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
    scenario = assert_ok(
        client.post("/simulacoes/cenarios", json=payload),
        expected_status=201,
    )
    assert scenario["dataset_id"] == dataset_id
    assert scenario["lgd"] == 0.8

    fetched = assert_ok(client.get(f"/simulacoes/cenarios/{scenario['id']}"))
    assert fetched["id"] == scenario["id"]
    return scenario


def create_and_process_optimization(
    client: TestClient,
    scenario_id: int,
    dataset_id: int,
) -> Dict[str, Any]:
    celery_app.conf.task_always_eager = False
    response = assert_ok(
        client.post(
            "/otimizacoes",
            json={"scenario_id": scenario_id, "user_id": "integration-test"},
        ),
        expected_status=202,
    )
    assert response["scenario_id"] == scenario_id
    assert response["dataset_id"] == dataset_id
    assert response["status"] == "QUEUED"

    payload = {
        "event_name": "simulation.requested",
        "job_id": response["job_id"],
        "run_id": response["run_id"],
        "scenario_id": scenario_id,
        "dataset_id": dataset_id,
        "user_id": "integration-test",
    }
    celery_app.conf.task_always_eager = True
    celery_app.conf.task_eager_propagates = True
    task_result = process_simulation_requested.apply(args=(payload,))
    assert task_result.successful(), task_result.result

    status = assert_ok(client.get(f"/otimizacoes/{response['run_id']}/status"))
    assert status["status"] == "COMPLETED", status
    return assert_ok(client.get(f"/otimizacoes/{response['run_id']}"))


def assert_simulation_endpoints(client: TestClient, run_id: str) -> None:
    summary = assert_ok(client.get(f"/simulacoes/{run_id}/summary"))
    cards = summary["cards"]
    assert cards[0]["value"] == 152
    assert cards[1]["value"] == 871600.0

    comparison = assert_ok(client.get(f"/simulacoes/{run_id}/comparison"))
    assert comparison["optimized"]["publico_elegivel"] == 152
    assert comparison["optimized"]["limite_total"] == 871600.0

    for dimension in ("renda", "risco", "safra", "decisao"):
        distribution = assert_ok(
            client.get(f"/simulacoes/{run_id}/distributions?by={dimension}")
        )
        assert distribution["dimension"] == dimension
        assert distribution["buckets"], distribution

    risk_return = assert_ok(client.get(f"/simulacoes/{run_id}/risk-return-curve"))
    assert len(risk_return["points"]) == 10

    clusters = assert_ok(client.get(f"/simulacoes/{run_id}/cluster-impact"))
    assert len(clusters["clusters"]) == 10
    assert clusters["clusters"][0]["decil"] == "D1"
    assert clusters["clusters"][-1]["decil"] == "D10"


def assert_results_endpoints(client: TestClient, run_id: str) -> None:
    clients_page = assert_ok(
        client.get(f"/resultados/{run_id}/clientes?page=1&page_size=5")
    )
    assert clients_page["pagination"]["total"] == 1000
    first_token = clients_page["items"][0]["token"]

    client_detail = assert_ok(client.get(f"/resultados/{run_id}/clientes/{first_token}"))
    assert client_detail["token"] == first_token
    assert "raw_data" in client_detail

    comparison = assert_ok(client.get(f"/resultados/{run_id}/comparison"))
    assert comparison["otimizado"]["clientes"] == 152.0
    assert comparison["otimizado"]["limite_total"] == 871600.0

    for dimension in ("decil_risco", "perfil_risco", "safra", "decisao"):
        distribution = assert_ok(
            client.get(f"/resultados/{run_id}/distributions?dimension={dimension}")
        )
        assert distribution["dimension"] == dimension
        assert distribution["items"], distribution

    history_items = assert_ok(client.get("/resultados/historico?limit=10"))
    assert any(
        item["run_id"] == run_id and item["status"] == "COMPLETED"
        for item in history_items
    )

    history = assert_ok(client.get(f"/resultados/historico/{run_id}"))
    assert history["status"] == "COMPLETED"

    audit = assert_ok(client.get(f"/resultados/auditoria?run_id={run_id}"))
    assert any(item["event_type"] == "OPTIMIZATION_COMPLETED" for item in audit)

    export = assert_ok(
        client.post(
            f"/resultados/{run_id}/exports",
            json={"export_type": "csv", "user_id": "integration-test"},
        ),
        expected_status=202,
    )
    export_detail = assert_ok(
        client.get(f"/resultados/{run_id}/exports/{export['export_id']}")
    )
    assert export_detail["status"] == "COMPLETED"
    assert Path(export_detail["storage_path"]).exists()

    export_by_id = assert_ok(client.get(f"/resultados/exports/{export['export_id']}"))
    assert export_by_id["status"] == "COMPLETED"


def assert_finished_run_guards(client: TestClient, run_id: str) -> None:
    cancel = client.post(f"/otimizacoes/{run_id}/cancel")
    assert cancel.status_code == 409, cancel.text

    retry = client.post(f"/otimizacoes/{run_id}/retry")
    assert retry.status_code == 409, retry.text


def main() -> None:
    with TestClient(app) as client:
        assert_ok(client.get("/health"))
        assert_openapi_documented(client)

        dataset = create_dataset(client)
        scenario = create_scenario(client, dataset["dataset_id"])
        run = create_and_process_optimization(
            client,
            scenario_id=scenario["id"],
            dataset_id=dataset["dataset_id"],
        )

        assert run["status"] == "COMPLETED"
        assert run["solver_name"] == "deterministic_mvp_solver"
        assert run["metadata"]["source_rows"] == 1000
        assert run["metadata"]["selected_clients"] == 1000
        assert abs(run["objective_value"] - 101358.27) < 0.01

        run_id = run["run_id"]
        assert_simulation_endpoints(client, run_id)
        assert_results_endpoints(client, run_id)
        assert_finished_run_guards(client, run_id)

    print(
        "base_ref_m1_v2 integration ok: dataset, scenario, optimization, "
        "simulation views, results views, guards and csv export"
    )


if __name__ == "__main__":
    main()
