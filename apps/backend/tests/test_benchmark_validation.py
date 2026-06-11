import json

import pytest

from app.modules.otimizador.benchmark_validation import (
    load_benchmark_validation,
    validate_essential_benchmarks,
)


def test_validate_essential_benchmarks_persists_report(tmp_path):
    report = validate_essential_benchmarks(storage_dir=tmp_path)

    assert report["status"] == "PASSED"
    assert report["total_scenarios"] == 2
    assert report["passed_scenarios"] == 2
    assert report["failed_scenarios"] == 0
    assert report["storage_path"]

    saved = json.loads(open(report["storage_path"], encoding="utf-8").read())
    assert saved["validation_id"] == report["validation_id"]

    latest = load_benchmark_validation(storage_dir=tmp_path)
    assert latest["validation_id"] == report["validation_id"]


def test_validate_essential_benchmarks_checks_objective_and_constraints(tmp_path):
    report = validate_essential_benchmarks(
        scenario_ids=["modelagem_csv_teste"],
        storage_dir=tmp_path,
    )
    scenario = report["scenarios"][0]

    assert scenario["status"] == "PASSED"
    assert scenario["failed_checks"] == []
    assert scenario["modeling_adjustments"] == ["Nenhum ajuste de modelagem necessario."]
    assert scenario["comparison"]["all_constraints_satisfied"] is True
    assert scenario["comparison"]["candidate_minus_partner_benchmark_fo"] >= -0.01
    assert scenario["solvers"]["dantzig_wolfe"]["feasible"] is True
    assert scenario["solvers"]["highs"]["feasible"] is True


def test_validate_essential_benchmarks_rejects_unknown_scenario(tmp_path):
    with pytest.raises(ValueError):
        validate_essential_benchmarks(
            scenario_ids=["nao_existe"],
            storage_dir=tmp_path,
        )
