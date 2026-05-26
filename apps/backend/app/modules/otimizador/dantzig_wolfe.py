"""Geração de colunas de Dantzig-Wolfe para o PL de crédito.

Estrutura
---------
Um PL mestre com restrições globais, iterado contra um único subproblema
de precificação por cliente. A sincronização ocorre a cada iteração: mestre resolve
→ duais para os clientes → clientes geram uma coluna → volta ao mestre.

PL Mestre (3 restrições):
    max   Σ_p  obj_p * λ_p
    s.t.
      Σ_p  vol_p   * λ_p  <=  V_max   [π_vol]
      Σ_p  risco_p * λ_p  <=  0       [π_risco]
      Σ_p            λ_p  <=  1       [σ]   (convexidade)
      λ_p >= 0

Cada iteração gera exatamente UMA coluna de todos os clientes elegíveis:

    Precificação (vetorizada sobre todos os N clientes):
        rc_i = c_i - π_vol - π_risco * coef_risco_i
        L_i  = u_i  se rc_i > 0  caso contrário  0

    Custo reduzido da coluna:
        rc_col = Σ c_i L_i - π_vol Σ L_i - π_risco Σ coef_risco_i L_i - σ

Para quando rc_col <= ε (nenhuma coluna de melhoria → PL ótimo).

Recuperação (combinação convexa das propostas armazenadas):
    L_i = Σ_p  λ_p * L_i^p

Colunas são armazenadas como máscaras booleanas de inclusão (1 byte/cliente) para
manter a memória limitada: ~1 MB por coluna para N = 1 M clientes.

A clusterização pertence apenas ao relatório de saída, não ao DW.
"""

from typing import Tuple

import numpy as np

from app.modules.otimizador.solver import simplex_mestre

_EPS = 1e-8
_MAX_ITERACOES = 100


def resolver(
    c: np.ndarray,
    u: np.ndarray,
    coef_risco: np.ndarray,
    volume_max: float,
) -> Tuple[np.ndarray, float, int]:
    """Executa a geração de colunas de Dantzig-Wolfe para o PL de crédito.

    Parâmetros
    ----------
    c : (n,) coeficiente objetivo por cliente elegível
    u : (n,) limite superior individual por cliente elegível
    coef_risco : (n,) ρ*PD_i − base_inad_financeira por cliente elegível
    volume_max : orçamento global de volume de crédito

    Retorno
    -------
    solucao_l : (n,) alocação contínua ótima por cliente
    valor_otimo : valor do objetivo do PL na convergência
    n_iteracoes : número de re-resoluções do mestre realizadas
    """
    n = len(c)

    # Cada coluna é armazenada como:
    #   mascara : bool (n,) — quais clientes estão incluídos (L_i = u_i)
    #   vol, risco, obj : escalares derivados da máscara
    # Coluna zero inicial → mestre é trivialmente viável com λ_0 = 1.
    colunas_mascara = [np.zeros(n, dtype=bool)]
    colunas_vol = [0.0]
    colunas_risco = [0.0]
    colunas_obj = [0.0]

    b_mestre = np.array([volume_max, 0.0, 1.0], dtype=np.float64)

    lam = np.ones(1, dtype=np.float64)  # λ inicial = [1] para a coluna zero
    valor_otimo = 0.0
    iteracao = 0

    for iteracao in range(_MAX_ITERACOES):
        P = len(colunas_mascara)

        A_mestre = np.zeros((3, P), dtype=np.float64)
        c_mestre = np.zeros(P, dtype=np.float64)
        A_mestre[0] = colunas_vol
        A_mestre[1] = colunas_risco
        A_mestre[2] = 1.0
        c_mestre[:] = colunas_obj

        lam, valor_otimo, precos_duais = simplex_mestre(A_mestre, b_mestre, c_mestre)

        pi_vol = float(precos_duais[0])
        pi_risco = float(precos_duais[1])
        sigma = float(precos_duais[2])

        # Precificação vetorizada por cliente — sem Pool, sem clusterização
        rc_i = c - pi_vol - pi_risco * coef_risco
        mascara = rc_i > 0

        vol = float(u[mascara].sum())
        risco = float((coef_risco[mascara] * u[mascara]).sum())
        obj = float((c[mascara] * u[mascara]).sum())
        rc_col = obj - pi_vol * vol - pi_risco * risco - sigma

        if rc_col <= _EPS:
            break  # nenhuma coluna de melhoria → PL ótimo

        colunas_mascara.append(mascara)
        colunas_vol.append(vol)
        colunas_risco.append(risco)
        colunas_obj.append(obj)

    # Recupera o primal: L_i = Σ_p λ_p * u_i * mascara_p_i
    solucao_l = np.zeros(n, dtype=np.float64)
    for p, lam_p in enumerate(lam):
        if lam_p > _EPS:
            solucao_l[colunas_mascara[p]] += lam_p * u[colunas_mascara[p]]

    return solucao_l, float(valor_otimo), iteracao + 1
