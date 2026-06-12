from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from app.modules.otimizador.constraints import (
    LIMITE_MINIMO,
    MULTIPLO_LIMITE,
    RHO_INADIMPLENCIA,
    as_float,
    as_int,
    calcular_bases,
    calcular_inadimplencia_fisica,
    calcular_limites_superiores,
    calcular_mascara_elegivel,
    decision,
)
from app.modules.otimizador.objective import expected_profitability
from app.modules.otimizador.solver import normalize_risk_buckets


DEFAULT_SOLVER = "dantzig_wolfe"
SOLVER_ALIASES = {
    "dantzig_wolfe": "dantzig_wolfe",
    "dw": "dantzig_wolfe",
    "dantzig-wolfe": "dantzig_wolfe",
    "simplex": "dantzig_wolfe",
    "highs": "highs",
    "scipy_highs": "highs",
    "scipy-highs": "highs",
    "referencia": "highs",
    "reference": "highs",
}
SUPPORTED_SOLVERS = tuple(sorted({"dantzig_wolfe", "highs"}))


def normalize_solver_choice(value: Optional[str]) -> str:
    solver = (value or DEFAULT_SOLVER).strip().lower()
    try:
        return SOLVER_ALIASES[solver]
    except KeyError as exc:
        supported = ", ".join(SUPPORTED_SOLVERS)
        raise ValueError(f"solver must be one of: {supported}") from exc


def calculate_solver_baselines(
    flag_contrato: np.ndarray,
    over30: np.ndarray,
    limite_ofertado: np.ndarray,
    pd_arr: np.ndarray,
) -> Tuple[float, float]:
    try:
        bases = calcular_bases(flag_contrato, over30, limite_ofertado)
        base_inad_fisica = bases["base_inad_fisica"]
        base_inad_financeira = bases["base_inad_financeira"]
    except ValueError:
        base_inad_fisica = 0.0
        base_inad_financeira = 0.0

    if base_inad_financeira <= 0.0:
        pd_max = float(pd_arr.max()) if pd_arr.size else 0.0
        return 1.0, RHO_INADIMPLENCIA * pd_max + 1.0
    return base_inad_fisica, base_inad_financeira


def baseline_inadimplencia_indisponivel(
    flag_contrato: np.ndarray,
    over30: np.ndarray,
    limite_ofertado: np.ndarray,
) -> bool:
    try:
        bases = calcular_bases(flag_contrato, over30, limite_ofertado)
    except ValueError:
        return True
    return bases["base_inad_financeira"] <= 0.0


def build_client_results(
    dataset_rows: List[Dict[str, Any]],
    limits: np.ndarray,
    *,
    lgd: float,
    taxa_uso: float,
    taxa_interchange: float,
    tempo_medio_meses: int,
) -> Tuple[List[Dict[str, Any]], float]:
    risk_buckets = normalize_risk_buckets(dataset_rows)
    client_results: List[Dict[str, Any]] = []
    objective_value = 0.0

    for i, client in enumerate(dataset_rows):
        token = str(client.get("token", ""))
        current_limit = as_float(client.get("limite_ofertado"))
        pd_produto = as_float(client.get("pd_produto"))
        new_limit = float(limits[i])

        profitability = expected_profitability(
            limit_value=new_limit,
            pd_produto=pd_produto,
            lgd=lgd,
            taxa_uso=taxa_uso,
            taxa_interchange=taxa_interchange,
            tempo_medio_meses=tempo_medio_meses,
        )
        objective_value += profitability["rentabilidade_esperada"]

        bucket = risk_buckets.get(token, {"decil_risco": None, "perfil_risco": None})
        variation_absolute = new_limit - current_limit
        variation_percent = variation_absolute / current_limit if current_limit else 0.0

        client_results.append(
            {
                "token": token,
                "safra_ref_uso": client.get("safra_ref_uso"),
                "score_interno": client.get("score_interno"),
                "pd_produto": pd_produto,
                "renda_estimada": as_float(client.get("renda_estimada")),
                "delta_capacidade_pagamento": as_float(client.get("delta_capacidade_pagamento")),
                "limite_atual": round(current_limit, 2),
                "novo_limite": round(new_limit, 2),
                "variacao_absoluta": round(variation_absolute, 2),
                "variacao_percentual": round(variation_percent, 6),
                "decil_risco": bucket["decil_risco"],
                "perfil_risco": bucket["perfil_risco"],
                "decisao": decision(current_limit, new_limit),
                "receita_esperada": profitability["receita_esperada"],
                "perda_esperada": profitability["perda_esperada"],
                "rentabilidade_esperada": profitability["rentabilidade_esperada"],
                "raw_data": client,
            }
        )

    return client_results, round(objective_value, 2)


def evaluate_solution_viability(
    dataset_rows: List[Dict[str, Any]],
    client_results: List[Dict[str, Any]],
    parameters: Dict[str, Any],
    *,
    tolerance: float = 1e-6,
) -> Dict[str, Any]:
    n_total = len(dataset_rows)
    if n_total == 0:
        return {
            "feasible": True,
            "volume_ok": True,
            "financial_risk_ok": True,
            "physical_risk_ok": True,
            "bounds_ok": True,
            "eligibility_ok": True,
            "post_processing_ok": True,
            "volume_total": 0.0,
            "volume_max": 0.0,
            "financial_risk_lhs": 0.0,
            "inadimplencia_fisica": 0.0,
            "base_inad_fisica": 0.0,
            "inadimplencia_baseline_fallback": False,
        }

    pd_arr = np.array([as_float(r.get("pd_produto")) for r in dataset_rows], dtype=np.float64)
    delta_cap = np.array([as_float(r.get("delta_capacidade_pagamento")) for r in dataset_rows], dtype=np.float64)
    flag_filtros = np.array([as_int(r.get("flag_filtros")) for r in dataset_rows], dtype=np.int64)
    flag_contrato = np.array([as_int(r.get("flag_contrato")) for r in dataset_rows], dtype=np.int64)
    over30 = np.array([as_float(r.get("over30mob3")) for r in dataset_rows], dtype=np.float64)
    limite_ofertado = np.array([as_float(r.get("limite_ofertado")) for r in dataset_rows], dtype=np.float64)
    limits = np.array([as_float(r.get("novo_limite")) for r in client_results], dtype=np.float64)

    elegiveis = calcular_mascara_elegivel(flag_filtros, delta_cap)
    idx = np.where(elegiveis)[0]
    limite_maximo = as_float(parameters["limite_maximo"])
    u = calcular_limites_superiores(delta_cap[idx], pd_arr[idx], limite_maximo=limite_maximo)

    volume_max = as_float(parameters.get("volume_max"))
    if volume_max <= 0:
        volume_max = float(u.sum())

    base_inad_fisica, base_inad_financeira = calculate_solver_baselines(
        flag_contrato,
        over30,
        limite_ofertado,
        pd_arr,
    )
    inadimplencia_baseline_fallback = baseline_inadimplencia_indisponivel(
        flag_contrato,
        over30,
        limite_ofertado,
    )

    eligible_limits = limits[idx]
    noneligible_limits = limits[~elegiveis]
    lower_ok = bool(np.all(limits >= -tolerance))
    upper_ok = bool(idx.size == 0 or np.all(eligible_limits <= u + tolerance))
    eligibility_ok = bool(noneligible_limits.size == 0 or np.all(noneligible_limits <= tolerance))
    bounds_ok = lower_ok and upper_ok

    volume_total = float(limits.sum())
    volume_ok = bool(volume_total <= volume_max + tolerance)

    if idx.size:
        coef_risco = RHO_INADIMPLENCIA * pd_arr[idx] - base_inad_financeira
        financial_risk_lhs = float(coef_risco @ eligible_limits)
        inad_fisica = calcular_inadimplencia_fisica(pd_arr[idx], eligible_limits, RHO_INADIMPLENCIA)
    else:
        financial_risk_lhs = 0.0
        inad_fisica = 0.0

    financial_risk_ok = bool(financial_risk_lhs <= tolerance)
    physical_risk_ok = bool(inad_fisica <= base_inad_fisica + tolerance)

    limite_minimo = as_float(parameters.get("limite_minimo", LIMITE_MINIMO))
    multiplo_limite = as_float(parameters.get("multiplo_limite", MULTIPLO_LIMITE))
    post_processing_ok = all(
        limit == 0.0
        or (
            limit >= limite_minimo
            and abs(limit % multiplo_limite) <= tolerance
        )
        for limit in limits
    )

    feasible = all(
        [
            volume_ok,
            financial_risk_ok,
            physical_risk_ok,
            bounds_ok,
            eligibility_ok,
            post_processing_ok,
        ]
    )

    return {
        "feasible": bool(feasible),
        "volume_ok": volume_ok,
        "financial_risk_ok": financial_risk_ok,
        "physical_risk_ok": physical_risk_ok,
        "bounds_ok": bounds_ok,
        "eligibility_ok": eligibility_ok,
        "post_processing_ok": bool(post_processing_ok),
        "volume_total": round(volume_total, 6),
        "volume_max": round(float(volume_max), 6),
        "financial_risk_lhs": round(financial_risk_lhs, 12),
        "inadimplencia_fisica": round(float(inad_fisica), 12),
        "base_inad_fisica": round(float(base_inad_fisica), 12),
        "inadimplencia_baseline_fallback": inadimplencia_baseline_fallback,
    }
