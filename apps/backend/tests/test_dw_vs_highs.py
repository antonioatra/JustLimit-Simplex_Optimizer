"""Validação do otimizador exato (Dantzig-Wolfe + Simplex) contra scipy/HiGHS.

Resolve o MESMO PL pelos dois métodos e compara o valor ótimo. Confirma que o
solver implementado do zero (`dw_resolver`) chega ao mesmo ótimo que um solver
consolidado (HiGHS), em instâncias com a restrição de inadimplência financeira
(R3) ativa.

PL resolvido:
    max  c·L   s.t.   Σ L_i ≤ V_max ,   Σ coef_risco_i·L_i ≤ 0 ,   0 ≤ L_i ≤ u_i

O scipy é dependência apenas de validação (não entra no solver do projeto, que
usa só numpy). O teste é pulado quando o scipy não está instalado.

Como rodar (com scipy efêmero):
    cd apps/backend
    PYTHONPATH=. uv run --with scipy python -m pytest tests/test_dw_vs_highs.py -v
"""

import numpy as np
import pytest

pytest.importorskip("scipy")
from scipy.optimize import linprog  # noqa: E402

from app.modules.otimizador.constraints import RHO_INADIMPLENCIA  # noqa: E402
from app.modules.otimizador.dantzig_wolfe import resolver as dw_resolver  # noqa: E402

# Receita esperada por R$1 de limite com os parâmetros do parceiro (T·u·r_ic).
_RECEITA_UNITARIA = 22 * 0.75 * 0.0175
_LGD = 0.8
_BASE_INAD_FINANCEIRA = 0.0388  # baseline com R3 vinculante (como no dataset de 100k)
_TOL = 1e-6


def _instancia(seed: int, n: int):
    """Gera um PL de crédito sintético, determinístico por seed, com R3 ativa."""
    rng = np.random.default_rng(seed)
    pd = rng.uniform(0.05, 0.90, n)
    p_contrato = rng.uniform(0.0, 1.0, n)
    c = p_contrato * (_RECEITA_UNITARIA - pd * _LGD)  # lucrativo (>0) ou deficitário (<0)
    u = rng.uniform(200.0, 25_000.0, n)
    coef_risco = RHO_INADIMPLENCIA * pd - _BASE_INAD_FINANCEIRA
    volume_max = float(u.sum())  # não-vinculante, como em run_dw_solver
    return c, u, coef_risco, volume_max


def _objetivo_highs(c, u, coef_risco, volume_max) -> float:
    n = len(c)
    A_ub = np.vstack([np.ones(n), coef_risco])
    b_ub = np.array([volume_max, 0.0])
    bounds = list(zip(np.zeros(n), u))
    res = linprog(c=-c, A_ub=A_ub, b_ub=b_ub, bounds=bounds, method="highs")
    assert res.status == 0, res.message
    return float(c @ res.x)


@pytest.mark.parametrize("seed", [1, 7, 42, 123])
def test_dw_atinge_o_mesmo_otimo_que_highs(seed):
    c, u, coef_risco, volume_max = _instancia(seed, 500)
    l_dw, _, _ = dw_resolver(c, u, coef_risco, volume_max)
    obj_dw = float(c @ l_dw)
    obj_highs = _objetivo_highs(c, u, coef_risco, volume_max)
    assert abs(obj_dw - obj_highs) <= _TOL * (abs(obj_highs) + 1.0)


def test_solucao_dw_e_factivel():
    c, u, coef_risco, volume_max = _instancia(42, 500)
    l_dw, _, _ = dw_resolver(c, u, coef_risco, volume_max)
    assert l_dw.min() >= -1e-9                       # L ≥ 0
    assert float((l_dw - u).max()) <= _TOL           # L ≤ u (teto individual)
    assert l_dw.sum() <= volume_max + _TOL           # volume
    assert float(coef_risco @ l_dw) <= _TOL          # R3 (inadimplência financeira)


def test_carteira_toda_deficitaria_tem_objetivo_zero():
    # Todos os clientes com PD alta → c < 0 → o ótimo é não conceder nada.
    n = 50
    c = np.full(n, -0.1)
    u = np.full(n, 1000.0)
    coef_risco = np.full(n, 0.05)
    l_dw, _, _ = dw_resolver(c, u, coef_risco, float(u.sum()))
    obj_dw = float(c @ l_dw)
    obj_highs = _objetivo_highs(c, u, coef_risco, float(u.sum()))
    assert abs(obj_dw) <= _TOL
    assert abs(obj_dw - obj_highs) <= _TOL
