"""Simplex baseado em NumPy para o PL mestre de Dantzig-Wolfe.

Resolve  max c^T x  s.t.  A x <= b,  x >= 0.
Retorna a solução primal, o valor ótimo e os preços duais
(preços-sombra por restrição) necessários para a precificação de colunas DW.
"""

from typing import Tuple

import numpy as np


def simplex_mestre(
    A: np.ndarray,
    b: np.ndarray,
    c: np.ndarray,
    max_iteracoes: int = 5000,
) -> Tuple[np.ndarray, float, np.ndarray]:
    """Resolve max c^T x s.t. A x <= b, x >= 0 via Simplex de tableau completo.

    Retorno
    -------
    solucao : ndarray (n,)
        Valores primais ótimos para as variáveis originais.
    valor_otimo : float
        c^T * solucao na otimalidade.
    precos_duais : ndarray (m,)
        Preço-sombra para cada restrição i (não-negativo na otimalidade para MAX).
        precos_duais[i] = aumento no objetivo por unidade de aumento em b[i].
    """
    m, n = A.shape

    # Layout do tableau: [A | I_m | b]  com linha do objetivo  [-c | 0_m | 0]
    tableau = np.zeros((m + 1, n + m + 1), dtype=np.float64)
    tableau[:m, :n] = A
    tableau[:m, n : n + m] = np.eye(m)
    tableau[:m, -1] = b
    tableau[-1, :n] = -c  # negado: variável entrante reduz o valor da linha para zero

    base = list(range(n, n + m))  # variáveis de folga formam a base inicial

    for _ in range(max_iteracoes):
        linha_obj = tableau[-1, :-1]
        coluna_pivo = int(np.argmin(linha_obj))
        if linha_obj[coluna_pivo] >= -1e-9:
            break  # todos os custos reduzidos não-negativos → ótimo

        vals_coluna = tableau[:-1, coluna_pivo]
        rhs = tableau[:-1, -1]
        with np.errstate(divide="ignore", invalid="ignore"):
            razoes = np.where(vals_coluna > 1e-9, rhs / vals_coluna, np.inf)
        linha_pivo = int(np.argmin(razoes))
        if np.isinf(razoes[linha_pivo]):
            raise ValueError("O PL mestre é ilimitado.")

        base[linha_pivo] = coluna_pivo
        tableau[linha_pivo] /= tableau[linha_pivo, coluna_pivo]
        for i in range(m + 1):
            if i != linha_pivo:
                tableau[i] -= tableau[i, coluna_pivo] * tableau[linha_pivo]
    else:
        raise RuntimeError(
            f"O Simplex não convergiu em {max_iteracoes} iterações."
        )

    solucao = np.zeros(n)
    for idx_linha, idx_coluna in enumerate(base):
        if idx_coluna < n:
            solucao[idx_coluna] = max(0.0, tableau[idx_linha, -1])

    valor_otimo = float(tableau[-1, -1])

    # Para MAX com tableau padrão, entradas da linha do objetivo para folga s_i (coluna n+i)
    # igualam o preço-sombra (variável dual) para restrição i na otimalidade.
    precos_duais = tableau[-1, n : n + m].copy()

    return solucao, valor_otimo, precos_duais
