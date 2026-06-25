"""HTTP integration tests for the /simulacoes router.

Each test function uses the `client` fixture, which provides a TestClient
backed by an isolated in-memory database (via get_db dependency override).
"""

from tests.simulacao.helpers import default_row, make_csv


_VALID_CSV = make_csv(default_row())
_SCENARIO_PAYLOAD = {
    "lgd": 0.5,
    "taxa_uso": 0.3,
    "multiplo_limite": 50,
    "limite_minimo": 200.0,
    "limite_maximo": 25000.0,
    "tolerancia_risco_fisico": 5,
    "tolerancia_risco_financeiro": 5,
}


def _upload(client, csv_bytes=None, filename="test.csv"):
    """Helper: upload a CSV and return the parsed JSON response."""
    return client.post(
        "/simulacoes/datasets/upload",
        params={"filename": filename},
        content=csv_bytes or _VALID_CSV,
    ).json()


def _create_scenario(client, dataset_id: int, **overrides) -> dict:
    payload = {**_SCENARIO_PAYLOAD, "dataset_id": dataset_id, **overrides}
    return client.post("/simulacoes/cenarios", json=payload).json()


# --------------------------------------------------------------------------- #
# POST /simulacoes/datasets/upload
# --------------------------------------------------------------------------- #


class TestUploadDataset:
    def test_valid_csv_returns_201(self, client):
        response = client.post(
            "/simulacoes/datasets/upload",
            params={"filename": "t.csv"},
            content=_VALID_CSV,
        )
        assert response.status_code == 201

    def test_response_contains_dataset_id(self, client):
        data = _upload(client)
        assert "dataset_id" in data
        assert data["dataset_id"] > 0

    def test_valid_csv_row_count_correct(self, client):
        csv_bytes = make_csv(default_row(token="A"), default_row(token="B"))
        data = _upload(client, csv_bytes)
        assert data["row_count"] == 2

    def test_valid_csv_zero_errors(self, client):
        data = _upload(client)
        assert data["error_count"] == 0
        assert data["status"] == "VALID"

    def test_invalid_csv_still_returns_201(self, client):
        csv_bytes = make_csv(default_row(pd_produto="99"))
        response = client.post(
            "/simulacoes/datasets/upload",
            params={"filename": "bad.csv"},
            content=csv_bytes,
        )
        assert response.status_code == 201

    def test_invalid_csv_reports_errors(self, client):
        csv_bytes = make_csv(default_row(pd_produto="99"))
        data = _upload(client, csv_bytes)
        assert data["error_count"] > 0
        assert data["status"] == "INVALID"


# --------------------------------------------------------------------------- #
# GET /simulacoes/datasets/{id}/preview
# --------------------------------------------------------------------------- #


class TestPreviewDataset:
    def test_nonexistent_dataset_returns_404(self, client):
        assert client.get("/simulacoes/datasets/99999/preview").status_code == 404

    def test_returns_200_with_rows(self, client):
        dataset_id = _upload(client)["dataset_id"]
        response = client.get(f"/simulacoes/datasets/{dataset_id}/preview")
        assert response.status_code == 200

    def test_total_rows_matches_upload(self, client):
        csv_bytes = make_csv(default_row(token="A"), default_row(token="B"))
        dataset_id = _upload(client, csv_bytes)["dataset_id"]
        data = client.get(f"/simulacoes/datasets/{dataset_id}/preview").json()
        assert data["total_rows"] == 2

    def test_limit_query_param_restricts_preview_rows(self, client):
        csv_bytes = make_csv(default_row(token="A"), default_row(token="B"), default_row(token="C"))
        dataset_id = _upload(client, csv_bytes)["dataset_id"]
        data = client.get(f"/simulacoes/datasets/{dataset_id}/preview?limit=1").json()
        assert len(data["preview_rows"]) == 1

    def test_offset_query_param_shifts_results(self, client):
        csv_bytes = make_csv(default_row(token="A"), default_row(token="B"))
        dataset_id = _upload(client, csv_bytes)["dataset_id"]
        all_rows = client.get(f"/simulacoes/datasets/{dataset_id}/preview").json()["preview_rows"]
        offset_rows = client.get(f"/simulacoes/datasets/{dataset_id}/preview?offset=1").json()["preview_rows"]
        assert len(offset_rows) == 1
        assert offset_rows[0]["token"] != all_rows[0]["token"]


# --------------------------------------------------------------------------- #
# GET /simulacoes/datasets/{id}/validation
# --------------------------------------------------------------------------- #


class TestValidateDataset:
    def test_nonexistent_dataset_returns_404(self, client):
        assert client.get("/simulacoes/datasets/99999/validation").status_code == 404

    def test_valid_dataset_has_zero_errors(self, client):
        dataset_id = _upload(client)["dataset_id"]
        data = client.get(f"/simulacoes/datasets/{dataset_id}/validation").json()
        assert data["error_count"] == 0
        assert data["status"] == "VALID"

    def test_invalid_dataset_reports_errors_list(self, client):
        csv_bytes = make_csv(default_row(pd_produto="1.5"))
        dataset_id = _upload(client, csv_bytes)["dataset_id"]
        data = client.get(f"/simulacoes/datasets/{dataset_id}/validation").json()
        assert data["error_count"] > 0
        assert len(data["errors"]) > 0


# --------------------------------------------------------------------------- #
# POST /simulacoes/cenarios
# --------------------------------------------------------------------------- #


class TestCreateScenario:
    def test_valid_scenario_returns_201(self, client):
        dataset_id = _upload(client)["dataset_id"]
        payload = {**_SCENARIO_PAYLOAD, "dataset_id": dataset_id}
        response = client.post("/simulacoes/cenarios", json=payload)
        assert response.status_code == 201

    def test_response_contains_scenario_id(self, client):
        dataset_id = _upload(client)["dataset_id"]
        payload = {**_SCENARIO_PAYLOAD, "dataset_id": dataset_id}
        data = client.post("/simulacoes/cenarios", json=payload).json()
        assert data["id"] > 0

    def test_scenario_stores_lgd(self, client):
        dataset_id = _upload(client)["dataset_id"]
        payload = {**_SCENARIO_PAYLOAD, "dataset_id": dataset_id, "lgd": 0.35}
        data = client.post("/simulacoes/cenarios", json=payload).json()
        assert data["lgd"] == 0.35

    def test_invalid_dataset_status_returns_422(self, client):
        csv_bytes = make_csv(default_row(pd_produto="99"))
        dataset_id = _upload(client, csv_bytes)["dataset_id"]
        payload = {**_SCENARIO_PAYLOAD, "dataset_id": dataset_id}
        assert client.post("/simulacoes/cenarios", json=payload).status_code == 422

    def test_nonexistent_dataset_returns_404(self, client):
        payload = {**_SCENARIO_PAYLOAD, "dataset_id": 99999}
        assert client.post("/simulacoes/cenarios", json=payload).status_code == 404

    def test_lgd_above_one_returns_422(self, client):
        payload = {**_SCENARIO_PAYLOAD, "dataset_id": 1, "lgd": 2.0}
        assert client.post("/simulacoes/cenarios", json=payload).status_code == 422

    def test_limite_maximo_below_minimo_returns_422(self, client):
        payload = {**_SCENARIO_PAYLOAD, "dataset_id": 1, "limite_minimo": 5000.0, "limite_maximo": 1000.0}
        assert client.post("/simulacoes/cenarios", json=payload).status_code == 422


# --------------------------------------------------------------------------- #
# GET /simulacoes/cenarios/{id}
# --------------------------------------------------------------------------- #


class TestGetScenario:
    def test_nonexistent_scenario_returns_404(self, client):
        assert client.get("/simulacoes/cenarios/99999").status_code == 404

    def test_existing_scenario_returns_200(self, client):
        dataset_id = _upload(client)["dataset_id"]
        scenario_id = _create_scenario(client, dataset_id)["id"]
        assert client.get(f"/simulacoes/cenarios/{scenario_id}").status_code == 200

    def test_scenario_fields_in_response(self, client):
        dataset_id = _upload(client)["dataset_id"]
        scenario_id = _create_scenario(client, dataset_id)["id"]
        data = client.get(f"/simulacoes/cenarios/{scenario_id}").json()
        assert data["id"] == scenario_id
        assert data["dataset_id"] == dataset_id
        assert "lgd" in data
        assert "taxa_uso" in data


# --------------------------------------------------------------------------- #
# Run-level endpoints (summary, comparison, distributions, curves)
# All test against non-existent runs to verify 404 and 400 behaviour without
# needing a full optimization pipeline.
# --------------------------------------------------------------------------- #


class TestRunEndpoints:
    def test_summary_nonexistent_run_returns_404(self, client):
        assert client.get("/simulacoes/99999/summary").status_code == 404

    def test_comparison_nonexistent_run_returns_404(self, client):
        assert client.get("/simulacoes/99999/comparison").status_code == 404

    def test_distributions_invalid_dimension_returns_400(self, client):
        # Validation happens before DB lookup, so any run_id works
        assert client.get("/simulacoes/1/distributions?by=invalido").status_code == 400

    def test_distributions_valid_dimension_nonexistent_run_returns_404(self, client):
        assert client.get("/simulacoes/99999/distributions?by=renda").status_code == 404

    def test_distributions_all_valid_dimensions_accepted(self, client):
        for dim in ("renda", "risco", "safra", "decisao", "limite_atual", "limite_novo"):
            # 404 means dimension was accepted; 400 would mean it was rejected
            status = client.get(f"/simulacoes/99999/distributions?by={dim}").status_code
            assert status == 404, f"Dimension '{dim}' should be valid but got {status}"

    def test_risk_return_curve_nonexistent_run_returns_404(self, client):
        assert client.get("/simulacoes/99999/risk-return-curve").status_code == 404

    def test_cluster_impact_nonexistent_run_returns_404(self, client):
        assert client.get("/simulacoes/99999/cluster-impact").status_code == 404
