#!/usr/bin/env python3
"""Compare the handwritten Dantzig-Wolfe optimizer against SciPy/HiGHS.

This script reads the same CSV columns used by the optimizer module, builds the
core LP, solves it with a reference solver, and optionally solves it with the
handwritten Dantzig-Wolfe implementation.

Example:
    python scripts/compare_optimizer_solver.py ../base_ref_M1_v2_amostra.csv \
        --volume-max 1000000 \
        --nrows 250000 \
        --output-csv /tmp/optimizer_compare.csv
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable, Optional

import numpy as np
import pandas as pd


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.modules.otimizador.constraints import (  # noqa: E402
    calcular_bases,
    calcular_inadimplencia_fisica,
    calcular_limites_superiores,
    calcular_mascara_elegivel,
    pos_processar_limites,
)
from app.modules.otimizador.dantzig_wolfe import resolver as dw_resolver  # noqa: E402
from app.modules.otimizador.objective import calcular_c  # noqa: E402


REQUIRED_COLUMNS = [
    "pd_produto",
    "score_propensao_contrato",
    "delta_capacidade_pagamento",
    "flag_filtros",
    "flag_contrato",
    "over30mob3",
    "limite_ofertado",
]


@dataclass
class SolverResult:
    name: str
    status: str
    objective_continuous: float
    objective_final: float
    volume_continuous: float
    volume_final: float
    risk_lhs_continuous: float
    risk_lhs_final: float
    inad_fisica_final: float
    n_approved_final: int
    runtime_seconds: float
    iterations: Optional[int]
    control_iterations: int
    rhs_inad_financeira: float


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Resolve o LP do otimizador com SciPy/HiGHS e compara com o "
            "Dantzig-Wolfe implementado no backend."
        )
    )
    parser.add_argument("csv_path", type=Path, help="CSV de entrada.")
    parser.add_argument(
        "--volume-max",
        type=float,
        required=True,
        help="Orçamento global de limite a conceder, em reais.",
    )
    parser.add_argument(
        "--nrows",
        type=int,
        default=None,
        help="Número máximo de linhas lidas do CSV. Use 250000 para o teste solicitado.",
    )
    parser.add_argument("--sep", default=",", help="Separador do CSV. Padrão: ','.")
    parser.add_argument(
        "--rho",
        type=float,
        default=0.25,
        help="Fator PD -> over30mob3 usado nas restrições de inadimplência.",
    )
    parser.add_argument(
        "--scipy-method",
        default="highs",
        choices=["highs", "highs-ds", "highs-ipm"],
        help="Método do scipy.optimize.linprog. Padrão: highs.",
    )
    parser.add_argument(
        "--skip-manual",
        action="store_true",
        help="Roda apenas o solver de referência SciPy/HiGHS.",
    )
    parser.add_argument(
        "--no-physical-control",
        action="store_true",
        help="Desativa o laço de controle de inadimplência física.",
    )
    parser.add_argument(
        "--base-inad-fisica",
        type=float,
        default=None,
        help="Override da base histórica física. Útil quando o CSV não tem contratos.",
    )
    parser.add_argument(
        "--base-inad-financeira",
        type=float,
        default=None,
        help="Override da base histórica financeira. Útil quando o CSV não tem contratos.",
    )
    parser.add_argument(
        "--json-out",
        type=Path,
        default=None,
        help="Caminho opcional para salvar o resumo JSON.",
    )
    parser.add_argument(
        "--output-csv",
        type=Path,
        default=None,
        help="Caminho opcional para salvar comparação cliente a cliente.",
    )
    return parser.parse_args()


def require_scipy() -> tuple[Callable, Callable]:
    try:
        from scipy.optimize import linprog
        from scipy.sparse import csr_matrix
    except ModuleNotFoundError as exc:
        raise SystemExit(
            "SciPy não está instalado neste Python. Instale com `python -m pip install scipy` "
            "ou rode com um ambiente que já tenha scipy disponível."
        ) from exc
    return linprog, csr_matrix


def read_csv(path: Path, sep: str, nrows: Optional[int]) -> pd.DataFrame:
    usecols = REQUIRED_COLUMNS + (["token"] if "token" in pd.read_csv(path, sep=sep, nrows=0).columns else [])
    df = pd.read_csv(path, sep=sep, usecols=usecols, nrows=nrows, low_memory=False)
    missing = [column for column in REQUIRED_COLUMNS if column not in df.columns]
    if missing:
        raise SystemExit(f"CSV sem colunas obrigatórias: {missing}")
    return df


def build_problem(
    df: pd.DataFrame,
    rho: float,
    base_inad_fisica_override: Optional[float],
    base_inad_financeira_override: Optional[float],
) -> dict:
    pd_arr = df["pd_produto"].fillna(0.0).to_numpy(dtype=np.float64)
    score_arr = df["score_propensao_contrato"].fillna(0.0).to_numpy(dtype=np.float64)
    delta_cap = df["delta_capacidade_pagamento"].fillna(0.0).to_numpy(dtype=np.float64)
    flag_filtros = df["flag_filtros"].fillna(1).to_numpy(dtype=np.int32)
    flag_contrato = df["flag_contrato"].fillna(0).to_numpy(dtype=np.int32)
    over30 = df["over30mob3"].fillna(0.0).to_numpy(dtype=np.float64)
    limite_ofertado = df["limite_ofertado"].fillna(0.0).to_numpy(dtype=np.float64)

    try:
        bases = calcular_bases(flag_contrato, over30, limite_ofertado)
    except ValueError as exc:
        if base_inad_fisica_override is None or base_inad_financeira_override is None:
            raise SystemExit(
                f"Não foi possível calcular bases históricas pelo CSV: {exc}. "
                "Passe --base-inad-fisica e --base-inad-financeira."
            ) from exc
        bases = {
            "base_inad_fisica": float(base_inad_fisica_override),
            "base_inad_financeira": float(base_inad_financeira_override),
            "n_contratos": int(flag_contrato.sum()),
            "volume_concedido": float(limite_ofertado[flag_contrato == 1].sum()),
        }

    if base_inad_fisica_override is not None:
        bases["base_inad_fisica"] = float(base_inad_fisica_override)
    if base_inad_financeira_override is not None:
        bases["base_inad_financeira"] = float(base_inad_financeira_override)

    eligible_mask = calcular_mascara_elegivel(flag_filtros, delta_cap)
    idx = np.where(eligible_mask)[0]
    if idx.size == 0:
        raise SystemExit("Nenhum cliente elegível no CSV.")

    pd_eligible = pd_arr[idx]
    score_eligible = score_arr[idx]
    delta_eligible = delta_cap[idx]

    score_min = float(np.nanmin(score_arr))
    score_max = float(np.nanmax(score_arr))
    c = calcular_c(pd_eligible, score_eligible, score_min, score_max)
    u = calcular_limites_superiores(delta_eligible, pd_eligible)

    return {
        "bases": bases,
        "eligible_idx": idx,
        "pd_eligible": pd_eligible,
        "c": c,
        "u": u,
    }


def solve_highs_core(
    c: np.ndarray,
    u: np.ndarray,
    coef_risco: np.ndarray,
    volume_max: float,
    method: str,
) -> tuple[np.ndarray, float, Optional[int], str]:
    linprog, csr_matrix = require_scipy()
    n = len(c)

    data = np.concatenate([np.ones(n, dtype=np.float64), coef_risco.astype(np.float64)])
    indices = np.concatenate([np.arange(n, dtype=np.int32), np.arange(n, dtype=np.int32)])
    indptr = np.array([0, n, 2 * n], dtype=np.int64)
    a_ub = csr_matrix((data, indices, indptr), shape=(2, n))
    b_ub = np.array([volume_max, 0.0], dtype=np.float64)
    bounds = np.column_stack([np.zeros(n, dtype=np.float64), u.astype(np.float64)])

    res = linprog(
        c=-c,
        A_ub=a_ub,
        b_ub=b_ub,
        bounds=bounds,
        method=method,
        options={"presolve": True},
    )
    if not res.success:
        raise RuntimeError(f"HiGHS falhou: status={res.status}, message={res.message}")

    return res.x.astype(np.float64), float(-res.fun), int(getattr(res, "nit", 0)), str(res.message)


def solve_dw_core(
    c: np.ndarray,
    u: np.ndarray,
    coef_risco: np.ndarray,
    volume_max: float,
    method: str,
) -> tuple[np.ndarray, float, Optional[int], str]:
    del method
    l_cont, objective, iterations = dw_resolver(c, u, coef_risco, volume_max)
    return l_cont, objective, iterations, "ok"


def solve_with_optional_control(
    name: str,
    solve_core: Callable[[np.ndarray, np.ndarray, np.ndarray, float, str], tuple[np.ndarray, float, Optional[int], str]],
    c: np.ndarray,
    u: np.ndarray,
    pd_eligible: np.ndarray,
    volume_max: float,
    rho: float,
    base_inad_fisica: float,
    base_inad_financeira: float,
    method: str,
    physical_control: bool,
) -> tuple[SolverResult, np.ndarray, np.ndarray]:
    start = time.perf_counter()
    rhs_current = base_inad_financeira
    step = min(0.01, base_inad_financeira) if base_inad_financeira > 0 else 0.0
    control_iterations = 0
    last_iterations: Optional[int] = None
    status = "ok"

    while True:
        coef_risco = rho * pd_eligible - rhs_current
        l_cont, objective_cont, iterations, status = solve_core(c, u, coef_risco, volume_max, method)
        last_iterations = iterations
        l_final = pos_processar_limites(l_cont)
        inad_fisica = calcular_inadimplencia_fisica(pd_eligible, l_final, rho)

        if (
            not physical_control
            or inad_fisica <= base_inad_fisica + 1e-12
            or step == 0.0
            or rhs_current <= 0.0
        ):
            elapsed = time.perf_counter() - start
            objective_final = float(np.dot(c, l_final))
            result = SolverResult(
                name=name,
                status=status,
                objective_continuous=float(objective_cont),
                objective_final=objective_final,
                volume_continuous=float(l_cont.sum()),
                volume_final=float(l_final.sum()),
                risk_lhs_continuous=float(np.dot(coef_risco, l_cont)),
                risk_lhs_final=float(np.dot(coef_risco, l_final)),
                inad_fisica_final=float(inad_fisica),
                n_approved_final=int((l_final >= 200.0).sum()),
                runtime_seconds=elapsed,
                iterations=last_iterations,
                control_iterations=control_iterations,
                rhs_inad_financeira=float(rhs_current),
            )
            return result, l_cont, l_final

        control_iterations += 1
        rhs_current = max(0.0, rhs_current - step)


def compare_vectors(reference: np.ndarray, manual: Optional[np.ndarray]) -> Optional[dict]:
    if manual is None:
        return None

    diff = manual - reference
    abs_diff = np.abs(diff)
    return {
        "max_abs_diff": float(abs_diff.max(initial=0.0)),
        "mean_abs_diff": float(abs_diff.mean()) if len(abs_diff) else 0.0,
        "p95_abs_diff": float(np.percentile(abs_diff, 95)) if len(abs_diff) else 0.0,
        "n_diff_gt_1_real": int((abs_diff > 1.0).sum()),
        "n_diff_gt_50_reais": int((abs_diff > 50.0).sum()),
        "n_diff_gt_200_reais": int((abs_diff > 200.0).sum()),
    }


def relative_gap(reference: float, candidate: float) -> float:
    denom = max(1.0, abs(reference))
    return (candidate - reference) / denom


def maybe_write_output_csv(
    path: Optional[Path],
    df: pd.DataFrame,
    eligible_idx: np.ndarray,
    c: np.ndarray,
    u: np.ndarray,
    ref_final: np.ndarray,
    manual_final: Optional[np.ndarray],
) -> None:
    if path is None:
        return

    out = pd.DataFrame(
        {
            "row_index": eligible_idx,
            "token": df["token"].iloc[eligible_idx].to_numpy() if "token" in df.columns else eligible_idx,
            "pd_produto": df["pd_produto"].iloc[eligible_idx].to_numpy(),
            "score_propensao_contrato": df["score_propensao_contrato"].iloc[eligible_idx].to_numpy(),
            "coef_objetivo": c,
            "limite_superior": u,
            "limite_ref_final": ref_final,
        }
    )
    if manual_final is not None:
        out["limite_manual_final"] = manual_final
        out["diff_manual_menos_ref"] = manual_final - ref_final

    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(path, index=False)


def main() -> None:
    args = parse_args()
    df = read_csv(args.csv_path, args.sep, args.nrows)
    problem = build_problem(
        df,
        rho=args.rho,
        base_inad_fisica_override=args.base_inad_fisica,
        base_inad_financeira_override=args.base_inad_financeira,
    )

    bases = problem["bases"]
    c = problem["c"]
    u = problem["u"]
    pd_eligible = problem["pd_eligible"]
    physical_control = not args.no_physical_control

    ref_result, ref_cont, ref_final = solve_with_optional_control(
        name=f"scipy_linprog_{args.scipy_method}",
        solve_core=solve_highs_core,
        c=c,
        u=u,
        pd_eligible=pd_eligible,
        volume_max=args.volume_max,
        rho=args.rho,
        base_inad_fisica=float(bases["base_inad_fisica"]),
        base_inad_financeira=float(bases["base_inad_financeira"]),
        method=args.scipy_method,
        physical_control=physical_control,
    )

    manual_result = None
    manual_cont = None
    manual_final = None
    if not args.skip_manual:
        manual_result, manual_cont, manual_final = solve_with_optional_control(
            name="backend_dantzig_wolfe",
            solve_core=solve_dw_core,
            c=c,
            u=u,
            pd_eligible=pd_eligible,
            volume_max=args.volume_max,
            rho=args.rho,
            base_inad_fisica=float(bases["base_inad_fisica"]),
            base_inad_financeira=float(bases["base_inad_financeira"]),
            method=args.scipy_method,
            physical_control=physical_control,
        )

    comparison = None
    if manual_result is not None and manual_cont is not None and manual_final is not None:
        comparison = {
            "continuous_objective_gap_abs": manual_result.objective_continuous
            - ref_result.objective_continuous,
            "continuous_objective_gap_rel": relative_gap(
                ref_result.objective_continuous,
                manual_result.objective_continuous,
            ),
            "final_objective_gap_abs": manual_result.objective_final - ref_result.objective_final,
            "final_objective_gap_rel": relative_gap(ref_result.objective_final, manual_result.objective_final),
            "continuous_limits": compare_vectors(ref_cont, manual_cont),
            "final_limits": compare_vectors(ref_final, manual_final),
        }

    summary = {
        "input": {
            "csv_path": str(args.csv_path),
            "rows_read": int(len(df)),
            "eligible_rows": int(len(c)),
            "volume_max": float(args.volume_max),
            "rho": float(args.rho),
            "physical_control": physical_control,
        },
        "bases": {
            key: (float(value) if isinstance(value, (float, np.floating)) or not isinstance(value, int) else int(value))
            for key, value in bases.items()
        },
        "reference": asdict(ref_result),
        "manual": asdict(manual_result) if manual_result is not None else None,
        "comparison": comparison,
    }

    print(json.dumps(summary, indent=2, ensure_ascii=False, allow_nan=False))

    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(summary, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8")

    maybe_write_output_csv(
        args.output_csv,
        df=df,
        eligible_idx=problem["eligible_idx"],
        c=c,
        u=u,
        ref_final=ref_final,
        manual_final=manual_final,
    )


if __name__ == "__main__":
    main()
