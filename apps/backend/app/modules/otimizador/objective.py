"""Coeficientes da função objetivo: c_i = p_contrato_i * (receita_unitaria - PD_i * LGD)."""

import numpy as np

TEMPO_MEDIO_MESES: int = 22
TAXA_UTILIZACAO: float = 0.75
TAXA_INTERCAMBIO: float = 0.0175
LGD: float = 0.80

_RECEITA_UNITARIA: float = TEMPO_MEDIO_MESES * TAXA_UTILIZACAO * TAXA_INTERCAMBIO


def calcular_c(
    pd_produto: np.ndarray,
    score_propensao_contrato: np.ndarray,
    score_min: float,
    score_max: float,
) -> np.ndarray:
    """Retorna os coeficientes objetivo c_i por cliente para o PL.

    p_contrato é normalizado para [0, 1] usando o min/max global de
    score_propensao_contrato em todo o conjunto de dados (não apenas no subconjunto elegível).
    """
    if score_max == score_min:
        p_contrato = np.ones(len(pd_produto), dtype=np.float64)
    else:
        p_contrato = (score_propensao_contrato - score_min) / (score_max - score_min)

    retorno_liquido = _RECEITA_UNITARIA - pd_produto * LGD
    return p_contrato * retorno_liquido
