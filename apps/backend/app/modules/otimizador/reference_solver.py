"""Solver de referência via SciPy HiGHS para o fluxo REST.

Este módulo resolve diretamente o mesmo PL de crédito usado pelo pipeline
Dantzig-Wolfe:

    max c^T L
    s.t. sum(L) <= volume_max
         sum(coef_risco_i * L_i) <= 0
         0 <= L_i <= u_i

Ele existe como segundo otimizador selecionável e como referência operacional
contra um solver consolidado (`scipy.optimize.linprog(method="highs")`).
"""

from typing import Any, Dict, List, Tuple

import numpy as np

from app.modules.otimizador.constraints import (
    LIMITE_MINIMO,
    MULTIPLO_LIMITE,
    RHO_INADIMPLENCIA,
    as_float,
    as_int,
    calcular_inadimplencia_fisica,
    calcular_limites_superiores,
    calcular_mascara_elegivel,
    pos_processar_limites,
)
from app.modules.otimizador.objective import calcular_c
from app.modules.otimizador.solver import SolverOutput
from app.modules.otimizador.solver_utils import (
    build_client_results,
    calculate_solver_baselines,
)

_SOLVER_NAME = "scipy_highs_reference"


def _resolver_highs(
    c: np.ndarray,
    u: np.ndarray,
    coef_risco: np.ndarray,
    volume_max: float,
) -> Tuple[np.ndarray, float, Dict[str, Any]]:
    try:
        from scipy.optimize import linprog
    except ImportError as exc:
        raise RuntimeError(
            "SciPy is required for solver='highs'. Install backend dependencies with uv sync."
        ) from exc

    n = len(c)
    if n == 0:
        return np.array([], dtype=np.float64), 0.0, {"highs_status": 0, "highs_message": "empty"}

    result = linprog(
        c=-c,
        A_ub=np.vstack([np.ones(n, dtype=np.float64), coef_risco]),
        b_ub=np.array([volume_max, 0.0], dtype=np.float64),
        bounds=[(0.0, float(limit)) for limit in u],
        method="highs",
    )

    if not result.success:
        raise RuntimeError(f"HiGHS did not find a solution: {result.message}")

    solution = np.maximum(np.array(result.x, dtype=np.float64), 0.0)
    objective_value = float(c @ solution)
    return solution, objective_value, {
        "highs_status": int(result.status),
        "highs_message": str(result.message),
        "highs_iterations": int(getattr(result, "nit", 0) or 0),
    }


def executar_highs_com_controle_fisico(
    c: np.ndarray,
    u: np.ndarray,
    pd_elegiveis: np.ndarray,
    volume_max: float,
    rho: float,
    base_inad_fisica: float,
    base_inad_financeira: float,
    multiplo_limite: float = MULTIPLO_LIMITE,
    limite_minimo: float = LIMITE_MINIMO,
) -> Tuple[np.ndarray, float, int, Dict[str, Any]]:
    passo = min(0.01, base_inad_financeira) if base_inad_financeira > 0 else 0.0
    rhs_inad_financeira_atual = base_inad_financeira
    tentativas_controle = 0
    highs_metadata: Dict[str, Any] = {}

    while True:
        coef_risco = rho * pd_elegiveis - rhs_inad_financeira_atual
        l_continuo, valor_otimo, highs_metadata = _resolver_highs(
            c,
            u,
            coef_risco,
            volume_max,
        )
        l_final = pos_processar_limites(l_continuo, multiplo_limite, limite_minimo)
        inad_fis = calcular_inadimplencia_fisica(pd_elegiveis, l_final, rho)

        if inad_fis <= base_inad_fisica + 1e-12 or passo == 0.0 or rhs_inad_financeira_atual <= 0.0:
            return l_final, valor_otimo, tentativas_controle, highs_metadata

        tentativas_controle += 1
        rhs_inad_financeira_atual = max(0.0, rhs_inad_financeira_atual - passo)


def run_highs_solver(
    dataset_rows: List[Dict[str, Any]],
    parameters: Dict[str, Any],
) -> SolverOutput:
    lgd = as_float(parameters["lgd"])
    taxa_uso = as_float(parameters["taxa_uso"])
    taxa_interchange = as_float(parameters.get("taxa_interchange", 0.0175))
    tempo_medio_meses = int(parameters.get("tempo_medio_meses", 22))
    limite_maximo = as_float(parameters["limite_maximo"])
    multiplo_limite = as_float(parameters.get("multiplo_limite", MULTIPLO_LIMITE))
    limite_minimo = as_float(parameters.get("limite_minimo", LIMITE_MINIMO))
    receita_unitaria = taxa_uso * taxa_interchange * tempo_medio_meses

    n_total = len(dataset_rows)
    if n_total == 0:
        return SolverOutput(
            solver_name=_SOLVER_NAME,
            objective_value=0.0,
            metadata={
                "source_rows": 0,
                "n_elegiveis": 0,
                "n_aprovados": 0,
                "iteracoes_controle": 0,
                "objective_function_value_current_bank": 0.0,
                "objective_function_value_current_bank_eligible": 0.0,
                "objective_function_value_current_bank_all_clients": 0.0,
                "objective_function_value_final_solution": 0.0,
            },
            client_results=[],
        )

    pd_arr = np.array([as_float(r.get("pd_produto")) for r in dataset_rows], dtype=np.float64)
    score_arr = np.array([as_float(r.get("score_propensao_contrato")) for r in dataset_rows], dtype=np.float64)
    delta_cap = np.array([as_float(r.get("delta_capacidade_pagamento")) for r in dataset_rows], dtype=np.float64)
    flag_filtros = np.array([as_int(r.get("flag_filtros")) for r in dataset_rows], dtype=np.int64)
    flag_contrato = np.array([as_int(r.get("flag_contrato")) for r in dataset_rows], dtype=np.int64)
    over30 = np.array([as_float(r.get("over30mob3")) for r in dataset_rows], dtype=np.float64)
    limite_ofertado = np.array([as_float(r.get("limite_ofertado")) for r in dataset_rows], dtype=np.float64)

    score_min = float(score_arr.min())
    score_max = float(score_arr.max())
    base_inad_fisica, base_inad_financeira = calculate_solver_baselines(
        flag_contrato,
        over30,
        limite_ofertado,
        pd_arr,
    )

    elegiveis = calcular_mascara_elegivel(flag_filtros, delta_cap)
    idx = np.where(elegiveis)[0]

    limits = np.zeros(n_total, dtype=np.float64)
    valor_otimo_lp = 0.0
    tentativas_controle = 0
    highs_metadata: Dict[str, Any] = {}
    objective_current_bank_eligible = 0.0
    volume_max = as_float(parameters.get("volume_max"))
    volume_max_source = "scenario" if volume_max > 0 else "sum_upper_bounds"

    if idx.size > 0:
        pd_e = pd_arr[idx]
        c = calcular_c(
            pd_e,
            score_arr[idx],
            score_min,
            score_max,
            receita_unitaria=receita_unitaria,
            lgd=lgd,
        )
        objective_current_bank_eligible = float(c @ limite_ofertado[idx])
        u = calcular_limites_superiores(delta_cap[idx], pd_e, limite_maximo=limite_maximo)
        if volume_max <= 0:
            volume_max = float(u.sum())
        if volume_max > 0:
            l_e, valor_otimo_lp, tentativas_controle, highs_metadata = executar_highs_com_controle_fisico(
                c=c,
                u=u,
                pd_elegiveis=pd_e,
                volume_max=volume_max,
                rho=RHO_INADIMPLENCIA,
                base_inad_fisica=base_inad_fisica,
                base_inad_financeira=base_inad_financeira,
                multiplo_limite=multiplo_limite,
                limite_minimo=limite_minimo,
            )
            limits[idx] = l_e

    client_results, objective_value = build_client_results(
        dataset_rows,
        limits,
        lgd=lgd,
        taxa_uso=taxa_uso,
        taxa_interchange=taxa_interchange,
        tempo_medio_meses=tempo_medio_meses,
    )
    c_all = calcular_c(
        pd_arr,
        score_arr,
        score_min,
        score_max,
        receita_unitaria=receita_unitaria,
        lgd=lgd,
    )
    objective_current_bank_all = float(c_all @ limite_ofertado)
    objective_final_solution = float(c_all @ limits)

    return SolverOutput(
        solver_name=_SOLVER_NAME,
        objective_value=objective_value,
        metadata={
            "source_rows": n_total,
            "n_elegiveis": int(idx.size),
            "n_aprovados": int((limits >= limite_minimo).sum()),
            "iteracoes_controle": int(tentativas_controle),
            "valor_otimo_lp": round(float(valor_otimo_lp), 2),
            "volume_max": float(volume_max),
            "volume_max_source": volume_max_source,
            "objective_function_value_current_bank": round(objective_current_bank_eligible, 2),
            "objective_function_value_current_bank_eligible": round(objective_current_bank_eligible, 2),
            "objective_function_value_current_bank_all_clients": round(objective_current_bank_all, 2),
            "objective_function_value_final_solution": round(objective_final_solution, 2),
            **highs_metadata,
        },
        client_results=client_results,
    )
