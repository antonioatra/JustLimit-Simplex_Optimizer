import csv
import json
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from app.core.config import get_settings
from app.modules.otimizador.solver_runner import run_selected_solver
from app.modules.otimizador.solver_utils import normalize_solver_choice


BENCHMARKS_DIR = Path(__file__).resolve().parent / "benchmarks"


def default_benchmark_parameters() -> Dict[str, Any]:
    return {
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


@dataclass(frozen=True)
class BenchmarkScenario:
    id: str
    description: str
    dataset_path: Path
    parameters: Dict[str, Any]
    candidate_solver: str = "dantzig_wolfe"
    benchmark_solver: str = "highs"
    partner_benchmark_objective_function_value: Optional[float] = None
    partner_benchmark_objective_value: Optional[float] = None
    partner_benchmark_source: str = "scipy_highs_reference"
    objective_tolerance: float = 1e-2


def default_essential_scenarios() -> List[BenchmarkScenario]:
    base_params = default_benchmark_parameters()
    return [
        BenchmarkScenario(
            id="modelagem_csv_teste",
            description="Synthetic modeling scenario with documented partner benchmark Z*.",
            dataset_path=BENCHMARKS_DIR / "csv_teste.csv",
            parameters={**base_params, "volume_max": 10000.0},
            partner_benchmark_objective_function_value=2521.4531,
            partner_benchmark_source=(
                "algoritmo_simplex/analise_modelo/analise_sensibilidade_numeros.md"
            ),
        ),
        BenchmarkScenario(
            id="base_ref_M1_v2_amostra",
            description=(
                "Amostra essencial M1 (1.000 linhas) do fluxo de integracao. Sem benchmark "
                "numerico do parceiro disponivel: validado por equivalencia entre Dantzig-Wolfe "
                "e HiGHS sobre o mesmo PL."
            ),
            dataset_path=BENCHMARKS_DIR / "base_ref_M1_v2_amostra.csv",
            parameters=base_params,
            partner_benchmark_source="sem benchmark do parceiro - equivalencia DW vs HiGHS",
        ),
    ]


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _load_csv_rows(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        raise FileNotFoundError(f"Benchmark dataset not found: {path}")

    with path.open("r", encoding="utf-8-sig", newline="") as csv_file:
        return list(csv.DictReader(csv_file))


def _solver_summary(output: Any) -> Dict[str, Any]:
    metadata = output.metadata or {}
    viability = metadata.get("viability") or {}
    return {
        "solver": metadata.get("requested_solver"),
        "solver_name": output.solver_name,
        "objective_function_value": float(
            metadata.get("objective_function_value", output.objective_value)
        ),
        "objective_value": float(metadata.get("objective_value", output.objective_value)),
        "execution_time_ms": float(metadata.get("execution_time_ms", 0.0)),
        "feasible": bool(metadata.get("feasible", False)),
        "source_rows": int(metadata.get("source_rows", 0)),
        "n_elegiveis": int(metadata.get("n_elegiveis", 0)),
        "n_aprovados": int(metadata.get("n_aprovados", 0)),
        "volume_total": float(viability.get("volume_total", 0.0)),
        "volume_max": float(viability.get("volume_max", metadata.get("volume_max", 0.0) or 0.0)),
        "viability": viability,
        "metadata": metadata,
    }


def _objective_target(scenario: BenchmarkScenario, reference_summary: Dict[str, Any]) -> Dict[str, Any]:
    if scenario.partner_benchmark_objective_function_value is None:
        return {
            "objective_function_value": reference_summary["objective_function_value"],
            "objective_value": reference_summary["objective_value"],
            "source": scenario.partner_benchmark_source,
            "is_partner_benchmark": False,
        }
    return {
        "objective_function_value": float(scenario.partner_benchmark_objective_function_value),
        "objective_value": (
            float(scenario.partner_benchmark_objective_value)
            if scenario.partner_benchmark_objective_value is not None
            else None
        ),
        "source": scenario.partner_benchmark_source,
        "is_partner_benchmark": True,
    }


def _modeling_adjustments(failed_checks: Iterable[str]) -> List[str]:
    failed = set(failed_checks)
    if not failed:
        return ["Nenhum ajuste de modelagem necessario."]

    adjustments: List[str] = []
    if "candidate_constraints" in failed:
        adjustments.append(
            "Revisar restricoes ou pos-processamento do solver candidato; a solucao final nao esta viavel."
        )
    if "benchmark_constraints" in failed:
        adjustments.append(
            "Revisar parametrizacao do cenario ou benchmark; a solucao de referencia nao esta viavel."
        )
    if "objective_vs_partner" in failed:
        adjustments.append(
            "Investigar diferenca de FO contra o benchmark do parceiro, incluindo coeficientes da FO e limites superiores."
        )
    if "objective_value_vs_partner" in failed:
        adjustments.append(
            "A rentabilidade esperada ficou abaixo do benchmark do parceiro; revisar coeficientes da funcao objetivo de negocio."
        )
    if "objective_vs_reference" in failed:
        adjustments.append(
            "Investigar diferenca de FO entre Dantzig-Wolfe e HiGHS para o mesmo PL."
        )
    if "reference_vs_partner" in failed:
        adjustments.append(
            "Reconciliar o benchmark numerico do parceiro com a implementacao HiGHS versionada no backend."
        )
    return adjustments


def validate_benchmark_scenario(
    scenario: BenchmarkScenario,
    *,
    objective_tolerance: Optional[float] = None,
) -> Dict[str, Any]:
    tolerance = (
        float(objective_tolerance)
        if objective_tolerance is not None
        else float(scenario.objective_tolerance)
    )
    rows = _load_csv_rows(scenario.dataset_path)
    candidate_solver = normalize_solver_choice(scenario.candidate_solver)
    benchmark_solver = normalize_solver_choice(scenario.benchmark_solver)

    candidate = run_selected_solver(
        candidate_solver,
        dataset_rows=rows,
        parameters=scenario.parameters,
    )
    reference = run_selected_solver(
        benchmark_solver,
        dataset_rows=rows,
        parameters=scenario.parameters,
    )
    candidate_summary = _solver_summary(candidate)
    reference_summary = _solver_summary(reference)
    target = _objective_target(scenario, reference_summary)

    candidate_fo = candidate_summary["objective_function_value"]
    reference_fo = reference_summary["objective_function_value"]
    target_fo = float(target["objective_function_value"])
    has_partner_benchmark = bool(target["is_partner_benchmark"])
    partner_objective_value = target["objective_value"] if has_partner_benchmark else None

    failed_checks: List[str] = []
    if not candidate_summary["feasible"]:
        failed_checks.append("candidate_constraints")
    if not reference_summary["feasible"]:
        failed_checks.append("benchmark_constraints")
    if has_partner_benchmark and candidate_fo + tolerance < target_fo:
        failed_checks.append("objective_vs_partner")
    if (
        partner_objective_value is not None
        and candidate_summary["objective_value"] + tolerance < float(partner_objective_value)
    ):
        failed_checks.append("objective_value_vs_partner")
    if candidate_fo + tolerance < reference_fo:
        failed_checks.append("objective_vs_reference")
    if has_partner_benchmark and abs(reference_fo - target_fo) > tolerance:
        failed_checks.append("reference_vs_partner")

    status = "PASSED" if not failed_checks else "FAILED"
    return {
        "scenario_id": scenario.id,
        "description": scenario.description,
        "dataset_path": str(scenario.dataset_path),
        "row_count": len(rows),
        "status": status,
        "failed_checks": failed_checks,
        "modeling_adjustments": _modeling_adjustments(failed_checks),
        "parameters": scenario.parameters,
        "objective_tolerance": tolerance,
        "benchmark": target,
        "solvers": {
            candidate_solver: candidate_summary,
            benchmark_solver: reference_summary,
        },
        "comparison": {
            "candidate_solver": candidate_solver,
            "benchmark_solver": benchmark_solver,
            "candidate_minus_partner_benchmark_fo": round(candidate_fo - target_fo, 6),
            "candidate_minus_reference_fo": round(candidate_fo - reference_fo, 6),
            "reference_minus_partner_benchmark_fo": round(reference_fo - target_fo, 6),
            "candidate_constraints_satisfied": candidate_summary["feasible"],
            "benchmark_constraints_satisfied": reference_summary["feasible"],
            "all_constraints_satisfied": (
                candidate_summary["feasible"] and reference_summary["feasible"]
            ),
        },
    }


def _validation_dir(storage_dir: Optional[Path] = None) -> Path:
    directory = (storage_dir or Path(get_settings().storage_dir)) / "benchmark_validations"
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def _save_validation_report(report: Dict[str, Any], storage_dir: Optional[Path] = None) -> Dict[str, Any]:
    directory = _validation_dir(storage_dir)
    path = directory / f"{report['validation_id']}.json"
    report["storage_path"] = str(path)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    latest_path = directory / "latest.json"
    latest_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def validate_essential_benchmarks(
    *,
    scenario_ids: Optional[List[str]] = None,
    objective_tolerance: Optional[float] = None,
    storage_dir: Optional[Path] = None,
    scenarios: Optional[List[BenchmarkScenario]] = None,
    save: bool = True,
    requested_by: Optional[str] = None,
) -> Dict[str, Any]:
    selected = scenarios or default_essential_scenarios()
    if scenario_ids:
        requested = set(scenario_ids)
        selected = [scenario for scenario in selected if scenario.id in requested]
        missing = sorted(requested - {scenario.id for scenario in selected})
        if missing:
            raise ValueError(f"Unknown benchmark scenario(s): {', '.join(missing)}")

    results = [
        validate_benchmark_scenario(
            scenario,
            objective_tolerance=objective_tolerance,
        )
        for scenario in selected
    ]
    failed = [result for result in results if result["status"] != "PASSED"]
    report = {
        "validation_id": str(uuid.uuid4()),
        "created_at": _utc_now_iso(),
        "requested_by": requested_by or "anonymous",
        "storage_path": None,
        "status": "PASSED" if not failed else "FAILED",
        "total_scenarios": len(results),
        "passed_scenarios": len(results) - len(failed),
        "failed_scenarios": len(failed),
        "scenarios": results,
    }
    return _save_validation_report(report, storage_dir) if save else report


def load_benchmark_validation(
    validation_id: Optional[str] = None,
    *,
    storage_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    directory = _validation_dir(storage_dir)
    path = directory / f"{validation_id}.json" if validation_id else directory / "latest.json"
    if not path.exists():
        raise FileNotFoundError("Benchmark validation report not found.")
    return json.loads(path.read_text(encoding="utf-8"))


def load_scenarios_manifest(path: Path) -> List[BenchmarkScenario]:
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(manifest, list):
        raw_scenarios = manifest
    elif isinstance(manifest, dict):
        raw_scenarios = manifest.get("scenarios", [])
    else:
        raw_scenarios = []
    if not isinstance(raw_scenarios, list):
        raise ValueError("Benchmark manifest must contain a 'scenarios' list.")

    scenarios: List[BenchmarkScenario] = []
    base_dir = path.parent
    for raw in raw_scenarios:
        if not isinstance(raw, dict):
            raise ValueError("Each benchmark scenario must be an object.")
        dataset_path = Path(raw["dataset_path"])
        if not dataset_path.is_absolute():
            dataset_path = base_dir / dataset_path
        parameters = {**default_benchmark_parameters(), **raw.get("parameters", {})}
        scenarios.append(
            BenchmarkScenario(
                id=raw["id"],
                description=raw.get("description", raw["id"]),
                dataset_path=dataset_path,
                parameters=parameters,
                candidate_solver=raw.get("candidate_solver", "dantzig_wolfe"),
                benchmark_solver=raw.get("benchmark_solver", "highs"),
                partner_benchmark_objective_function_value=raw.get(
                    "partner_benchmark_objective_function_value"
                ),
                partner_benchmark_objective_value=raw.get("partner_benchmark_objective_value"),
                partner_benchmark_source=raw.get(
                    "partner_benchmark_source",
                    "manifest",
                ),
                objective_tolerance=float(raw.get("objective_tolerance", 1e-2)),
            )
        )
    return scenarios
