import pytest

from app.modules.otimizador.solver_runner import run_selected_solver
from app.modules.otimizador.solver_utils import normalize_solver_choice


_PARAMS = {
    "lgd": 0.455,
    "taxa_uso": 0.75,
    "taxa_interchange": 0.0175,
    "tempo_medio_meses": 22,
    "multiplo_limite": 50,
    "limite_minimo": 200.0,
    "limite_maximo": 25000.0,
}


def make_row(token: str, **overrides):
    row = {
        "token": token,
        "safra_ref_uso": "202401",
        "score_interno": 600,
        "pd_produto": 0.10,
        "delta_capacidade_pagamento": 1000.0,
        "flag_filtros": 0,
        "score_propensao_contrato": 500.0,
        "renda_estimada": 3000.0,
        "fx_idade": "30-40",
        "limite_ofertado": 1000.0,
        "flag_contrato": 1,
        "over30mob3": 0.0,
    }
    row.update(overrides)
    return row


def base_dataset():
    return [
        make_row("c1", pd_produto=0.10, score_propensao_contrato=900.0, over30mob3=1.0),
        make_row("c2", pd_produto=0.20, score_propensao_contrato=600.0, over30mob3=0.0),
        make_row("c3", pd_produto=0.30, score_propensao_contrato=400.0, over30mob3=1.0),
        make_row("c4", pd_produto=0.15, score_propensao_contrato=700.0, over30mob3=0.0),
    ]


@pytest.mark.parametrize(
    ("input_value", "expected"),
    [
        ("dantzig_wolfe", "dantzig_wolfe"),
        ("dw", "dantzig_wolfe"),
        ("highs", "highs"),
        ("scipy_highs", "highs"),
        ("referencia", "highs"),
    ],
)
def test_normalize_solver_choice_accepts_aliases(input_value, expected):
    assert normalize_solver_choice(input_value) == expected


def test_normalize_solver_choice_rejects_unknown_solver():
    with pytest.raises(ValueError):
        normalize_solver_choice("unknown")


def test_selected_dantzig_wolfe_adds_standard_metadata():
    output = run_selected_solver("dantzig_wolfe", base_dataset(), _PARAMS)
    assert output.metadata["requested_solver"] == "dantzig_wolfe"
    assert output.metadata["execution_time_ms"] >= 0
    assert output.metadata["feasible"] is True
    assert output.metadata["objective_function_value"] > 0
    assert output.objective_value > 0
    assert output.metadata["viability"]["volume_ok"] is True


def test_selected_highs_adds_standard_metadata():
    pytest.importorskip("scipy")
    output = run_selected_solver("highs", base_dataset(), _PARAMS)
    assert output.solver_name == "scipy_highs_reference"
    assert output.metadata["requested_solver"] == "highs"
    assert output.metadata["execution_time_ms"] >= 0
    assert output.metadata["feasible"] is True
    assert output.metadata["objective_function_value"] > 0
    assert output.objective_value > 0


@pytest.mark.parametrize("solver", ["dantzig_wolfe", "highs"])
def test_selected_solver_reports_bank_and_final_objective_function_values(solver):
    pytest.importorskip("scipy")
    output = run_selected_solver(solver, base_dataset(), _PARAMS)

    assert output.metadata["objective_function_value_current_bank"] == pytest.approx(454.65)
    assert output.metadata["objective_function_value_current_bank_eligible"] == pytest.approx(454.65)
    assert output.metadata["objective_function_value_current_bank_all_clients"] == pytest.approx(454.65)
    assert output.metadata["objective_function_value_final_solution"] > 0


def test_dantzig_wolfe_matches_highs_objective_on_base_dataset():
    pytest.importorskip("scipy")
    dw = run_selected_solver("dantzig_wolfe", base_dataset(), _PARAMS)
    highs = run_selected_solver("highs", base_dataset(), _PARAMS)
    dw_fo = dw.metadata["objective_function_value"]
    highs_fo = highs.metadata["objective_function_value"]
    assert abs(dw_fo - highs_fo) <= 1e-2
    assert dw.objective_value + 1e-2 >= highs.objective_value


def test_viability_signals_inadimplencia_fallback_without_history():
    rows = [
        make_row("c1", flag_contrato=0),
        make_row("c2", flag_contrato=0, pd_produto=0.20),
    ]
    output = run_selected_solver("dantzig_wolfe", rows, _PARAMS)
    assert output.metadata["viability"]["inadimplencia_baseline_fallback"] is True


def test_viability_does_not_signal_fallback_with_history():
    output = run_selected_solver("dantzig_wolfe", base_dataset(), _PARAMS)
    assert output.metadata["viability"]["inadimplencia_baseline_fallback"] is False
