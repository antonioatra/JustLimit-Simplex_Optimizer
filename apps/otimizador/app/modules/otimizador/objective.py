"""Coeficientes da função objetivo do PL de crédito.

O que este arquivo faz
----------------------
Define como calcular o "valor" de conceder R$1 de limite para cada cliente.
Esse valor é o coeficiente c_i da função objetivo do LP:

    max  Σ_i  L_i * c_i

onde L_i é o limite a ser otimizado e c_i é o retorno líquido esperado por R$ de limite.

Fórmula do coeficiente c_i
--------------------------
    c_i = P_contrato_i * (receita_unitaria - PD_i * LGD)

onde:
    receita_unitaria = T * u * r_ic  =  22 * 0.75 * 0.0175  ≈  0.28875
    - T  = tempo médio de permanência no produto (22 meses)
    - u  = taxa de utilização esperada do limite (75%)
    - r_ic = taxa de interchange por R$ transacionado (1.75%)

    PD_i * LGD  = perda esperada por R$ concedido
    - PD_i = probabilidade de inadimplência do cliente i (0 a 1)
    - LGD  = perda dado default (80% do limite concedido)

    P_contrato_i = propensão relativa do cliente a aceitar a oferta (0 a 1)
    - Derivada do score_propensao_contrato via normalização min-max

Interpretação econômica
-----------------------
- Se c_i > 0: cliente é lucrativo. O solver quer dar a ele o máximo de limite possível.
- Se c_i < 0: cliente dá prejuízo. O solver tende a dar limite zero (descarte automático).
- Limiar de rentabilidade: PD* = receita_unitaria / LGD ≈ 0.361 (36.1%)
  → Clientes com PD > 36.1% têm coeficiente negativo.

Dois grupos de funções
-----------------------
1. `calcular_c()` — usada pelo pipeline DW (vetorizada em numpy, escala para 1M clientes)
2. `expected_profitability()` e `objective_coefficient()` — usadas pelo solver legado MVP
   (operam sobre escalares/dicionários, compatíveis com o fluxo REST API)
"""

from typing import Dict

import numpy as np

# Parâmetros econômicos fixados pelo parceiro (financial institution)
TEMPO_MEDIO_MESES: int = 22       # Horizonte médio de permanência do cliente no produto
TAXA_UTILIZACAO: float = 0.75     # 75% do limite é utilizado em média
TAXA_INTERCAMBIO: float = 0.0175  # 1.75% de interchange por R$ transacionado
LGD: float = 0.80                 # 80% do limite é perdido em caso de default

# Receita acumulada por R$1 de limite ao longo de T meses:
# R$1 * 75% utilização * 1.75% interchange * 22 meses = R$0.28875
_RECEITA_UNITARIA: float = TEMPO_MEDIO_MESES * TAXA_UTILIZACAO * TAXA_INTERCAMBIO


def calcular_c(
    pd_produto: np.ndarray,
    score_propensao_contrato: np.ndarray,
    score_min: float,
    score_max: float,
    receita_unitaria: float = _RECEITA_UNITARIA,
    lgd: float = LGD,
) -> np.ndarray:
    """Calcula os coeficientes objetivo c_i para todos os clientes elegíveis (vetorizado).

    Esta função é chamada pelo worker DW antes de resolver o LP. O resultado c é
    o vetor que diz ao otimizador "quanto vale conceder R$1 a este cliente".

    Por que normalizar o score_propensao_contrato?
    ----------------------------------------------
    O score_propensao_contrato está em escala ordinal (ex: 0-1000). Para entrar
    na função objetivo como probabilidade de conversão, ele precisa ser convertido
    para o intervalo [0, 1]. Usa-se normalização min-max:

        P_contrato_i = (score_i - min_global) / (max_global - min_global)

    IMPORTANTE: min e max são calculados sobre TODOS os clientes do dataset
    (não só os elegíveis), para que a escala relativa não mude com os filtros.
    Se score_min == score_max (todos têm o mesmo score), assume P_contrato = 1.

    Parâmetros
    ----------
    pd_produto : (n,) probabilidades de inadimplência dos clientes elegíveis
    score_propensao_contrato : (n,) scores de propensão a contratar (escala ordinal)
    score_min : float — mínimo global do score em TODO o dataset
    score_max : float — máximo global do score em TODO o dataset
    receita_unitaria : float — receita esperada por R$1 de limite (default: constantes do parceiro).
        O fluxo REST passa T * taxa_uso * taxa_interchange derivado dos parâmetros do cenário.
    lgd : float — perda dado default (default: 0.80). O fluxo REST passa o LGD do cenário.

    Retorno
    -------
    c : (n,) coeficientes objetivo. Positivo = lucrativo, negativo = prejuízo.
    """
    if score_max == score_min:
        # Todos os clientes têm o mesmo score → propensão uniforme = 1
        p_contrato = np.ones(len(pd_produto), dtype=np.float64)
    else:
        p_contrato = (score_propensao_contrato - score_min) / (score_max - score_min)

    retorno_liquido = receita_unitaria - pd_produto * lgd
    return p_contrato * retorno_liquido

# Funções do solver legado MVP (run_solver, baseline de referência).
# O fluxo REST usa calcular_c (acima) via dw_pipeline.run_dw_solver.

def expected_profitability(
    limit_value: float,
    pd_produto: float,
    lgd: float,
    taxa_uso: float,
    taxa_interchange: float,
    tempo_medio_meses: int,
) -> Dict[str, float]:
    """Calcula receita, perda e rentabilidade esperadas para um único cliente e limite.

    Usado pelo solver MVP para montar o relatório por cliente.
    Para o pipeline DW, a função objetivo vetorizada `calcular_c` é usada.

    Parâmetros
    ----------
    limit_value : valor do limite concedido (R$)
    pd_produto, lgd, taxa_uso, taxa_interchange, tempo_medio_meses : parâmetros do cenário

    Retorno
    -------
    dict com:
        "receita_esperada"       = limit_value * taxa_uso * taxa_interchange * T
        "perda_esperada"         = limit_value * PD * LGD
        "rentabilidade_esperada" = receita - perda
    """
    receita = limit_value * taxa_uso * taxa_interchange * tempo_medio_meses
    perda = limit_value * pd_produto * lgd
    return {
        "receita_esperada": round(receita, 2),
        "perda_esperada": round(perda, 2),
        "rentabilidade_esperada": round(receita - perda, 2),
    }


def objective_coefficient(
    pd_produto: float,
    lgd: float,
    taxa_uso: float,
    taxa_interchange: float,
    tempo_medio_meses: int,
    p_contrato: float = 1.0,
) -> float:
    """Retorna o coeficiente objetivo escalar para um único cliente.

    Equivalente a calcular_c() para um único cliente. Usado pelo solver MVP.
    Retorno positivo → cliente lucrativo. Negativo → cliente não deve receber limite.
    """
    receita_unitaria = taxa_uso * taxa_interchange * tempo_medio_meses
    perda_unitaria = pd_produto * lgd
    return p_contrato * (receita_unitaria - perda_unitaria)
