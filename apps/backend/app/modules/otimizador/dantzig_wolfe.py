"""Geração de colunas de Dantzig-Wolfe para o PL de crédito.

Por que Dantzig-Wolfe?
----------------------
O problema de otimização tem uma variável de decisão por cliente (L_i = limite a conceder).
Para 1 milhão de clientes, o LP tem 1 milhão de variáveis. Resolver isso diretamente
com Simplex seria inviável: o tableau teria ~1M × 1M células.

A Decomposição de Dantzig-Wolfe resolve esse problema de forma inteligente:
em vez de trabalhar com 1M variáveis L_i, ela trabalha com um pequeno número de
"propostas de carteira" (colunas λ_p), onde cada proposta é um conjunto de clientes
a incluir. O solver descobre a melhor combinação convexa entre essas propostas.

Como funciona iterativamente
-----------------------------
Imagine que você está tentando encontrar a melhor carteira de crédito.

Iteração 1:
  - Mestre parte de uma proposta vazia (λ_0 = carteira com ninguém).
  - Resolve o LP mestre (trivial com 1 coluna) → obtém preços duais π.
  - Subproblema usa π para calcular: "dado os preços atuais, quais clientes
    deveriam entrar numa proposta que maximiza o lucro marginal?"
  - Gera 1 nova coluna (proposta) e entrega ao mestre.

Iteração 2:
  - Mestre resolve LP com 2 colunas → preços duais atualizados.
  - Subproblema verifica se existe ainda alguma coluna que melhore o objetivo.
  - Se sim, gera mais uma coluna. Se não (custo reduzido ≤ ε), termina.

Normalmente converge em 2-10 iterações. Cada iteração é O(N) com numpy.

Estrutura do PL Mestre
-----------------------
    max   Σ_p  obj_p * λ_p
    s.t.
      [Volume]       Σ_p  vol_p   * λ_p  ≤  V_max   [π_vol]
      [Risco fin.]   Σ_p  risco_p * λ_p  ≤  0        [π_risco]
      [Convexidade]  Σ_p            λ_p  ≤  1         [σ]
      λ_p ≥ 0

onde para cada proposta p:
  - vol_p   = Σ_i L_i^p  (volume total concedido pela proposta)
  - risco_p = Σ_i coef_risco_i * L_i^p  (risco ponderado)
  - obj_p   = Σ_i c_i * L_i^p  (lucro total da proposta)

Subproblema de Precificação (vetorizado sobre N clientes)
----------------------------------------------------------
Dados os preços duais π_vol, π_risco, σ do mestre, cada cliente i recebe
um custo reduzido que mede o valor marginal de incluí-lo:

    rc_i = c_i - π_vol - π_risco * coef_risco_i

Se rc_i > 0: vale incluir o cliente (conceder limite u_i).
Se rc_i ≤ 0: não vale (limite zero).

A nova proposta é: L_i^nova = u_i se rc_i > 0, else 0.

O custo reduzido da proposta inteira é:
    rc_col = Σ_i c_i*L_i - π_vol*Σ_i L_i - π_risco*Σ_i coef_risco_i*L_i - σ

Se rc_col ≤ ε → nenhuma proposta melhora mais → PL ótimo.

Memória eficiente
-----------------
Cada proposta é armazenada como uma máscara booleana (1 bit por cliente).
Para N=1M clientes e P=10 propostas: 10 × 125 KB = 1.25 MB total.
O limite contínuo L_i^p = u_i para clientes incluídos, recalculado na recuperação final.
"""

from typing import Tuple

import numpy as np

from app.modules.otimizador.solver import simplex_mestre

# Tolerância de convergência: se o custo reduzido da melhor coluna for menor que
# _EPS, consideramos que não há mais melhora possível e paramos.
_EPS = 1e-8

# Limite máximo de iterações (proteção contra loops). Na prática, 2-10 iterações bastam.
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
    c : (n,) float
        Coeficiente objetivo por cliente elegível.
        c_i > 0 → cliente lucrativo; c_i < 0 → cliente dá prejuízo.
        Calculado por `calcular_c()` em objective.py.

    u : (n,) float
        Limite superior individual por cliente elegível.
        u_i = min(delta_cap_i * mult_risco, LIMITE_MAXIMO).
        Calculado por `calcular_limites_superiores()` em constraints.py.

    coef_risco : (n,) float
        Coeficiente de risco financeiro por cliente.
        coef_risco_i = ρ * PD_i - base_inad_financeira.
        Coeficientes positivos "custam" mais na restrição de inadimplência.

    volume_max : float
        Orçamento global de crédito (R$). Nenhuma proposta pode superar este total.

    Retorno
    -------
    solucao_l : (n,) float
        Alocação contínua ótima de limite por cliente.
        Cada L_i é a combinação convexa das propostas geradas.
        Use `pos_processar_limites()` para discretizar para R$50.

    valor_otimo : float
        Valor da função objetivo (soma das rentabilidades esperadas) na convergência.

    n_iteracoes : int
        Número de iterações realizadas (tipicamente 2-10).
    """
    n = len(c)

    # --- Inicialização ---
    # Coluna zero: proposta vazia (nenhum cliente incluído).
    # Garante que o mestre seja trivialmente viável desde o início.
    colunas_mascara: list = [np.zeros(n, dtype=bool)]
    colunas_vol: list = [0.0]
    colunas_risco: list = [0.0]
    colunas_obj: list = [0.0]

    # RHS do mestre: [V_max, 0, 1]
    b_mestre = np.array([volume_max, 0.0, 1.0], dtype=np.float64)

    lam = np.ones(1, dtype=np.float64)  # λ_0 = 1 (toda a "carteira" é a proposta vazia)
    valor_otimo = 0.0
    iteracao = 0

    for iteracao in range(_MAX_ITERACOES):
        P = len(colunas_mascara)  # Número de propostas acumuladas até agora

        # --- Monta e resolve o PL mestre (3 restrições × P variáveis) ---
        # O mestre é minúsculo: mesmo após 100 iterações, tem apenas 100 variáveis.
        A_mestre = np.zeros((3, P), dtype=np.float64)
        c_mestre = np.zeros(P, dtype=np.float64)
        A_mestre[0] = colunas_vol    # Restrição de volume
        A_mestre[1] = colunas_risco  # Restrição de risco financeiro
        A_mestre[2] = 1.0            # Restrição de convexidade (Σ λ_p ≤ 1)
        c_mestre[:] = colunas_obj

        lam, valor_otimo, precos_duais = simplex_mestre(A_mestre, b_mestre, c_mestre)

        # Preços duais: quanto o objetivo cresce se relaxarmos cada restrição em 1 unidade
        pi_vol = float(precos_duais[0])    # Preço por R$ de volume adicional
        pi_risco = float(precos_duais[1])  # Preço por unidade de risco adicional
        sigma = float(precos_duais[2])     # Preço da convexidade (intercept dual)

        # --- Subproblema de precificação (vetorizado, O(N)) ---
        # rc_i > 0 → incluir o cliente i (recebe limite u_i) compensa monetariamente
        rc_i = c - pi_vol - pi_risco * coef_risco
        mascara = rc_i > 0  # True para os clientes a incluir na nova proposta

        # Calcula as contribuições da nova proposta
        vol = float(u[mascara].sum())
        risco = float((coef_risco[mascara] * u[mascara]).sum())
        obj = float((c[mascara] * u[mascara]).sum())

        # Custo reduzido da proposta: positivo → vale adicionar ao mestre
        rc_col = obj - pi_vol * vol - pi_risco * risco - sigma

        if rc_col <= _EPS:
            # Nenhuma proposta melhora mais o objetivo → converge para o ótimo
            break

        # Adiciona a nova proposta às listas de colunas
        colunas_mascara.append(mascara)
        colunas_vol.append(vol)
        colunas_risco.append(risco)
        colunas_obj.append(obj)

    # --- Recuperação da solução primal ---
    # L_i = Σ_p λ_p * u_i * mascara_p_i  (combinação convexa das propostas)
    # Clientes que aparecem em várias propostas recebem a média ponderada por λ_p.
    solucao_l = np.zeros(n, dtype=np.float64)
    for p, lam_p in enumerate(lam):
        if lam_p > _EPS:
            # Soma a contribuição da proposta p apenas para os clientes incluídos nela
            solucao_l[colunas_mascara[p]] += lam_p * u[colunas_mascara[p]]

    return solucao_l, float(valor_otimo), iteracao + 1
