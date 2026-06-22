import csv
import io
import os
import tempfile
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Aponta a engine global do app para um SQLite isolado ANTES de importar app.main:
# sem isso, TestClient(app) dispara o on_startup contra o Postgres padrao e os
# testes de endpoint falham com OperationalError quando a stack Docker nao esta no ar.
_TEMP = Path(tempfile.mkdtemp(prefix="solver-comparison-"))
os.environ.setdefault("DATABASE_URL", f"sqlite:///{_TEMP / 'b.db'}")
os.environ.setdefault("STORAGE_DIR", str(_TEMP / "storage"))

import app.modules.otimizador.models  # noqa: E402,F401
import app.modules.resultados.models  # noqa: E402,F401
import app.modules.simulacao.models  # noqa: E402,F401
from app.core.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.modules.otimizador.solver_runner import run_selected_solver  # noqa: E402
from app.shared.csv_parser import REQUIRED_COLUMNS  # noqa: E402


_PARAMS = {
    "lgd": 0.8,
    "taxa_uso": 0.75,
    "taxa_interchange": 0.0175,
    "tempo_medio_meses": 22,
    "multiplo_limite": 50,
    "limite_minimo": 200.0,
    "limite_maximo": 25000.0,
    "volume_max": None,
    "piso_operacionalizacao": None,
    "tolerancia_risco_fisico": 5.0,
    "tolerancia_risco_financeiro": 5.0,
}


def _row(token: str, **overrides):
    row = {
        "safra_ref_uso": "M_TESTE",
        "score_interno": 700,
        "pd_produto": 0.08,
        "score_generico_1": 720,
        "score_generico_2": 730,
        "capacidade_pagamento": 4500.0,
        "delta_capacidade_pagamento": 2000.0,
        "flag_filtros": 0,
        "score_propensao_contrato": 700.0,
        "score_credito_cross": 710,
        "renda_estimada": 5000.0,
        "fx_idade": "31-40",
        "limite_ofertado": 1000.0,
        "flag_contrato": 1,
        "flag_ativacao": 1,
        "over30mob3": 0.0,
        "token": token,
    }
    row.update(overrides)
    return row


def _dataset():
    return [
        _row("c1", pd_produto=0.04, score_propensao_contrato=900.0, over30mob3=0.0),
        _row("c2", pd_produto=0.08, score_propensao_contrato=760.0, over30mob3=0.0),
        _row("c3", pd_produto=0.18, score_propensao_contrato=620.0, over30mob3=1.0),
        _row("c4", pd_produto=0.30, score_propensao_contrato=480.0, over30mob3=1.0),
        _row("c5", pd_produto=0.55, score_propensao_contrato=220.0, over30mob3=0.0),
        _row("c6", flag_filtros=1, delta_capacidade_pagamento=2500.0),
        _row("c7", delta_capacidade_pagamento=0.0),
    ]


def _csv_bytes(rows):
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=REQUIRED_COLUMNS)
    writer.writeheader()
    for row in rows:
        writer.writerow({column: row.get(column, "") for column in REQUIRED_COLUMNS})
    return stream.getvalue().encode("utf-8")


@pytest.fixture()
def client(tmp_path, monkeypatch):
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    SessionFactory = sessionmaker(bind=engine, autocommit=False, autoflush=False)

    def _override_get_db():
        session = SessionFactory()
        try:
            yield session
        finally:
            session.close()

    monkeypatch.setattr(
        "app.modules.otimizador.service.get_settings",
        lambda: SimpleNamespace(storage_dir=str(tmp_path)),
    )
    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()


def _create_scenario(client: TestClient) -> int:
    upload = client.post(
        "/simulacoes/datasets/upload",
        params={"filename": "solver_comparison.csv"},
        content=_csv_bytes(_dataset()),
    )
    assert upload.status_code == 201, upload.text
    dataset_id = upload.json()["dataset_id"]

    scenario = client.post(
        "/simulacoes/cenarios",
        json={
            "dataset_id": dataset_id,
            "lgd": _PARAMS["lgd"],
            "taxa_uso": _PARAMS["taxa_uso"],
            "multiplo_limite": _PARAMS["multiplo_limite"],
            "limite_minimo": _PARAMS["limite_minimo"],
            "limite_maximo": _PARAMS["limite_maximo"],
            "tolerancia_risco_fisico": _PARAMS["tolerancia_risco_fisico"],
            "tolerancia_risco_financeiro": _PARAMS["tolerancia_risco_financeiro"],
        },
    )
    assert scenario.status_code == 201, scenario.text
    return scenario.json()["id"]


@pytest.mark.parametrize("solver_name", ["dantzig_wolfe", "highs"])
def test_selected_solvers_return_standard_metrics_and_feasible_solution(solver_name):
    pytest.importorskip("scipy")
    output = run_selected_solver(solver_name, _dataset(), _PARAMS)
    metadata = output.metadata
    viability = metadata["viability"]

    assert metadata["requested_solver"] == solver_name
    assert metadata["execution_time_ms"] >= 0.0
    assert metadata["objective_function_value"] >= 0.0
    assert metadata["feasible"] is True
    assert viability["feasible"] is True
    assert viability["volume_ok"] is True
    assert viability["financial_risk_ok"] is True
    assert viability["physical_risk_ok"] is True
    assert viability["bounds_ok"] is True
    assert viability["eligibility_ok"] is True
    assert viability["post_processing_ok"] is True
    assert len(output.client_results) == len(_dataset())


def test_post_processing_ok_respeita_multiplo_do_cenario():
    """Viabilidade usa multiplo_limite/limite_minimo do cenario, nao constantes fixas."""
    from app.modules.otimizador.solver_utils import evaluate_solution_viability

    dataset_rows = [{
        "pd_produto": 0.05,
        "delta_capacidade_pagamento": 50000.0,
        "flag_filtros": 0,
        "flag_contrato": 0,
        "over30mob3": 0,
        "limite_ofertado": 0,
    }]
    client_results = [{"novo_limite": 210.0}]
    base = {"limite_maximo": 25000.0, "volume_max": 100000.0, "limite_minimo": 200.0}

    # 210 e multiplo de 30 (param do cenario), mas nao de 50 (constante antiga hardcoded).
    ok = evaluate_solution_viability(dataset_rows, client_results, {**base, "multiplo_limite": 30})
    assert ok["post_processing_ok"] is True
    nok = evaluate_solution_viability(dataset_rows, client_results, {**base, "multiplo_limite": 50})
    assert nok["post_processing_ok"] is False


@pytest.mark.parametrize("solver_name", ["dantzig_wolfe", "highs"])
def test_solver_discretiza_no_grid_do_cenario_nao_padrao(solver_name):
    """O solver arredonda os limites para o multiplo/piso do cenario, nao para as
    constantes 50/200. Com cenario nao-padrao a viabilidade tem de continuar True.

    As capacidades sao escolhidas para que o teto continuo caia FORA do grid
    do cenario quando arredondado a 50: u=1275 -> 1250 (multiplo de 50, nao de 100)
    e u=420 -> 400 (acima do piso 200 antigo, abaixo do piso 500 do cenario).
    """
    pytest.importorskip("scipy")
    rows = [
        _row("g1", pd_produto=0.08, delta_capacidade_pagamento=425.0),
        _row("g2", pd_produto=0.08, delta_capacidade_pagamento=140.0),
        _row("g3", pd_produto=0.08, delta_capacidade_pagamento=2000.0),
    ]
    params = {**_PARAMS, "multiplo_limite": 100, "limite_minimo": 500.0}
    output = run_selected_solver(solver_name, rows, params)

    assert output.metadata["feasible"] is True
    assert output.metadata["viability"]["post_processing_ok"] is True
    for item in output.client_results:
        limite = float(item["novo_limite"])
        if limite > 0.0:
            assert limite >= 500.0
            assert limite % 100 == 0


def test_dantzig_wolfe_and_highs_match_objective_function_on_same_dataset():
    pytest.importorskip("scipy")
    dw_output = run_selected_solver("dantzig_wolfe", _dataset(), _PARAMS)
    highs_output = run_selected_solver("highs", _dataset(), _PARAMS)

    dw_fo = dw_output.metadata["objective_function_value"]
    highs_fo = highs_output.metadata["objective_function_value"]
    assert abs(dw_fo - highs_fo) <= 0.01
    assert dw_output.metadata["feasible"] is True
    assert highs_output.metadata["feasible"] is True


def test_compare_solvers_endpoint_returns_side_by_side_metrics_and_persists(client):
    scenario_id = _create_scenario(client)

    response = client.post(
        "/otimizacoes/comparar",
        json={
            "scenario_id": scenario_id,
            "include_client_results": True,
            "max_client_results": 2,
        },
    )
    assert response.status_code == 200, response.text
    payload = response.json()

    assert payload["scenario_id"] == scenario_id
    assert set(payload["solvers"]) == {"dantzig_wolfe", "highs"}
    assert payload["solvers"]["dantzig_wolfe"]["feasible"] is True
    assert payload["solvers"]["highs"]["feasible"] is True
    assert payload["comparison"]["both_feasible"] is True
    assert abs(payload["comparison"]["objective_function_value_delta"]) <= 0.01
    assert payload["storage_path"]
    assert Path(payload["storage_path"]).exists()
    assert payload["client_comparisons"] is not None
    assert len(payload["client_comparisons"]) == 2
    assert len(payload["solvers"]["dantzig_wolfe"]["client_results"]) == 2
    assert len(payload["solvers"]["highs"]["client_results"]) == 2

    recovered = client.get(
        f"/otimizacoes/comparar/{scenario_id}?include_client_results=false"
    )
    assert recovered.status_code == 200, recovered.text
    recovered_payload = recovered.json()
    assert recovered_payload["comparison_id"] == payload["comparison_id"]
    assert recovered_payload["client_comparisons"] is None
    assert recovered_payload["solvers"]["dantzig_wolfe"]["client_results"] is None
    assert recovered_payload["solvers"]["highs"]["client_results"] is None

    recovered_by_id = client.get(
        f"/otimizacoes/comparar/{scenario_id}"
        f"?comparison_id={payload['comparison_id']}"
        "&include_client_results=false"
    )
    assert recovered_by_id.status_code == 200, recovered_by_id.text
    assert recovered_by_id.json()["comparison_id"] == payload["comparison_id"]


def test_compare_solvers_endpoint_rejects_unknown_scenario(client):
    response = client.post(
        "/otimizacoes/comparar",
        json={"scenario_id": 99999, "include_client_results": False},
    )
    assert response.status_code == 404


def test_compare_solvers_uses_sample_above_threshold(client, monkeypatch):
    monkeypatch.setattr("app.modules.otimizador.service.COMPARISON_MAX_ROWS", 3)
    scenario_id = _create_scenario(client)

    response = client.post(
        "/otimizacoes/comparar",
        json={"scenario_id": scenario_id, "include_client_results": False},
    )
    assert response.status_code == 200, response.text
    summary = response.json()["comparison"]
    assert summary["sampled"] is True
    assert summary["sample_size"] == 3
    assert summary["total_rows"] == 7
    assert summary["both_feasible"] is True
