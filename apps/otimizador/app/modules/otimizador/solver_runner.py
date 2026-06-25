from time import perf_counter
from typing import Any, Callable, Dict, List

from app.modules.otimizador.dw_pipeline import run_dw_solver_rows
from app.modules.otimizador.reference_solver import run_highs_solver
from app.modules.otimizador.solver import SolverOutput
from app.modules.otimizador.solver_utils import (
    evaluate_solution_viability,
    normalize_solver_choice,
)


SolverFunction = Callable[[List[Dict[str, Any]], Dict[str, Any]], SolverOutput]

_SOLVERS: Dict[str, SolverFunction] = {
    "dantzig_wolfe": run_dw_solver_rows,
    "highs": run_highs_solver,
}


def run_selected_solver(
    solver_name: str,
    dataset_rows: List[Dict[str, Any]],
    parameters: Dict[str, Any],
) -> SolverOutput:
    solver = normalize_solver_choice(solver_name)
    start = perf_counter()
    output = _SOLVERS[solver](dataset_rows, parameters)
    execution_time_ms = (perf_counter() - start) * 1000.0
    viability = evaluate_solution_viability(dataset_rows, output.client_results, parameters)

    output.metadata = {
        **(output.metadata or {}),
        "requested_solver": solver,
        "solver_name": output.solver_name,
        "objective_value": output.objective_value,
        "objective_function_value": (output.metadata or {}).get("valor_otimo_lp", output.objective_value),
        "execution_time_ms": round(execution_time_ms, 3),
        "feasible": viability["feasible"],
        "viability": viability,
    }
    return output
