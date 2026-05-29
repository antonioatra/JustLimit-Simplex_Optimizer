"""Implementação do Simplex para o Problema Linear (PL) Mestre de Dantzig-Wolfe.

O que este arquivo faz
----------------------
Este arquivo contém o coração matemático do otimizador: o algoritmo Simplex.
O Simplex é um método clássico de otimização que encontra o melhor valor possível
(máximo ou mínimo) de uma função linear respeitando um conjunto de restrições lineares.

Por que o Simplex mestre é pequeno mesmo com 1 milhão de clientes?
-------------------------------------------------------------------
O truque da Decomposição de Dantzig-Wolfe (ver dantzig_wolfe.py) é que o PL mestre
nunca tem uma variável por cliente. Em vez disso, cada iteração gera uma única
"proposta de carteira" (coluna), e o mestre decide a melhor combinação entre
todas as propostas geradas até então. Com 2-10 iterações típicas, o mestre
tem apenas 2-10 variáveis (λ_p) e 3 restrições — trivial para o Simplex.

Também contém o solver legado MVP (run_solver), uma heurística gulosa mantida como
baseline de referência. O fluxo REST (POST /otimizacoes) NÃO usa mais o MVP: ele
executa o otimizador exato em dw_pipeline.run_dw_solver (Dantzig-Wolfe + Simplex).

Formação do PL mestre:
    max  c^T λ
    s.t. A λ ≤ b,   λ ≥ 0
onde cada coluna de A representa os coeficientes (volume, risco, convexidade)
de uma proposta de carteira gerada pelo subproblema de precificação.
"""

from dataclasses import dataclass
from typing import Any, Dict, List, Tuple

import numpy as np

from app.modules.otimizador.constraints import (
    apply_minimum_limit,
    as_float,
    decision,
    discretize_limit,
    max_limit_for_client,
    rejection_reason,
)
from app.modules.otimizador.objective import expected_profitability, objective_coefficient


def simplex_mestre(
    A: np.ndarray,
    b: np.ndarray,
    c: np.ndarray,
    max_iteracoes: int = 5000,
) -> Tuple[np.ndarray, float, np.ndarray]:
    """Resolve  max c^T x  s.t.  A x ≤ b,  x ≥ 0  pelo método do tableau Simplex.

    Passo a passo para quem não conhece álgebra linear
    ---------------------------------------------------
    Imagine que você quer maximizar lucro (c) escolhendo quantidades (x) dentro
    de um orçamento (b) representado por um conjunto de restrições (A).
    O Simplex explora os "cantos" do espaço de soluções viáveis de forma eficiente,
    caminhando sempre para cantos de maior valor, até não haver mais melhora.

    O "tableau" é uma matriz que contém o sistema de equações aumentado com
    variáveis de folga (slack). Em cada iteração:
      1. Escolhe a variável com maior potencial de melhora (coluna pivô = custo reduzido mais negativo).
      2. Determina qual variável deve sair da base (regra da razão mínima, evita infactibilidade).
      3. Realiza uma operação de eliminação gaussiana (pivotação) para atualizar o tableau.

    Preços duais (shadow prices)
    ----------------------------
    Ao final, os preços duais dizem "quanto o objetivo aumentaria se eu afrouxasse
    a restrição i em 1 unidade". No DW, eles são usados para calcular se vale a
    pena gerar mais colunas (ver dantzig_wolfe.py).

    Parâmetros
    ----------
    A : ndarray (m, n)
        Matriz de coeficientes das restrições (m restrições, n variáveis).
    b : ndarray (m,)
        Lado direito de cada restrição (recursos disponíveis).
    c : ndarray (n,)
        Coeficientes da função objetivo (lucro por unidade de cada variável).
    max_iteracoes : int
        Limite de segurança para evitar loop infinito em casos degenerados.

    Retorno
    -------
    solucao : ndarray (n,)
        Vetor de valores ótimos para cada variável de decisão.
    valor_otimo : float
        Valor máximo da função objetivo c^T * solucao.
    precos_duais : ndarray (m,)
        Preço-sombra de cada restrição i: quanto o objetivo cresce por unidade
        adicional de b[i]. Zero para restrições com folga (não ativas no ótimo).

    Raises
    ------
    ValueError
        Se o problema for ilimitado (sem restrições efetivas, solução → ∞).
    RuntimeError
        Se o Simplex não convergir dentro de max_iteracoes.
    """
    m, n = A.shape

    # ---------- montagem do tableau inicial ----------
    # Layout: [ A | I_m | b ]  ← m linhas de restrições
    #         [-c | 0_m | 0 ]  ← 1 linha do objetivo (negada porque maximizamos)
    # As colunas n..n+m-1 são variáveis de folga (slack), que formam a base inicial.
    tableau = np.zeros((m + 1, n + m + 1), dtype=np.float64)
    tableau[:m, :n] = A
    tableau[:m, n : n + m] = np.eye(m)
    tableau[:m, -1] = b
    # Negamos c para que a condição de otimalidade seja "linha objetivo ≥ 0"
    tableau[-1, :n] = -c

    # Índices das variáveis na base: inicialmente, as m variáveis de folga
    base = list(range(n, n + m))

    for _ in range(max_iteracoes):
        linha_obj = tableau[-1, :-1]

        # Critério de entrada: variável com custo reduzido mais negativo (regra de Bland modificada)
        coluna_pivo = int(np.argmin(linha_obj))
        if linha_obj[coluna_pivo] >= -1e-9:
            break  # todos os custos reduzidos ≥ 0 → ótimo encontrado

        # Critério de saída: razão mínima positiva (evita infactibilidade)
        vals_coluna = tableau[:-1, coluna_pivo]
        rhs = tableau[:-1, -1]
        with np.errstate(divide="ignore", invalid="ignore"):
            razoes = np.where(vals_coluna > 1e-9, rhs / vals_coluna, np.inf)
        linha_pivo = int(np.argmin(razoes))
        if np.isinf(razoes[linha_pivo]):
            raise ValueError(
                "O PL mestre é ilimitado: a função objetivo pode crescer indefinidamente."
            )

        # Pivotação: normaliza a linha pivô e elimina a coluna pivô de todas as demais
        base[linha_pivo] = coluna_pivo
        tableau[linha_pivo] /= tableau[linha_pivo, coluna_pivo]
        for i in range(m + 1):
            if i != linha_pivo:
                tableau[i] -= tableau[i, coluna_pivo] * tableau[linha_pivo]
    else:
        raise RuntimeError(
            f"O Simplex não convergiu em {max_iteracoes} iterações. "
            "O problema pode ser degenerado. Tente aumentar max_iteracoes."
        )

    # ---------- extração da solução primal ----------
    solucao = np.zeros(n)
    for idx_linha, idx_coluna in enumerate(base):
        if idx_coluna < n:
            # Clampamos a 0 para evitar valores negativos ínfimos por arredondamento
            solucao[idx_coluna] = max(0.0, tableau[idx_linha, -1])

    # O valor ótimo fica no canto inferior direito do tableau (linha objetivo, coluna RHS)
    valor_otimo = float(tableau[-1, -1])

    # ---------- extração dos preços duais ----------
    # Para maximização com tableau padrão, as entradas da linha do objetivo nas colunas
    # das variáveis de folga (colunas n..n+m-1) são exatamente os preços-sombra duais.
    # Prova: na base ótima, o dual y satisfaz y^T A = c^T para variáveis básicas;
    # como as folgas têm coluna identidade, a linha do objetivo na coluna da folga i = y_i.
    precos_duais = tableau[-1, n : n + m].copy()

    return solucao, valor_otimo, precos_duais


# =============================================================================
# Solver legado MVP — baseline de referência (NÃO é mais o fluxo REST)
# =============================================================================
# Este solver é uma heurística gulosa: para cada cliente, atribui o maior limite
# possível se o coeficiente objetivo for positivo. Não usa DW nem Simplex, e ignora
# a restrição de inadimplência financeira (R3). Mantido como baseline de comparação;
# o fluxo POST /otimizacoes usa dw_pipeline.run_dw_solver (otimizador exato).
# =============================================================================

@dataclass
class SolverOutput:
    """Resultado padronizado retornado pelo solver legado MVP.

    Campos
    ------
    solver_name : str
        Identificador do algoritmo usado (ex: "deterministic_mvp_solver").
    objective_value : float
        Soma das rentabilidades esperadas de todos os clientes aprovados (R$).
    metadata : dict
        Informações de execução: total de linhas, clientes selecionados etc.
    client_results : list[dict]
        Um dicionário por cliente com limite atual, novo limite, variação,
        perfil de risco e métricas de rentabilidade esperada.
    """

    solver_name: str
    objective_value: float
    metadata: Dict[str, Any]
    client_results: List[Dict[str, Any]]


def normalize_risk_buckets(clients: List[Dict[str, Any]]) -> Dict[str, Dict[str, str]]:
    """Classifica todos os clientes em decis de risco (1-10) e perfis (Baixo/Médio/Alto).

    A classificação é relativa: o cliente de menor PD vai para o decil 1 (Baixo Risco)
    e o de maior PD vai para o decil 10 (Alto Risco). Os perfis são:
      - Decis 1-2 → Baixo Risco
      - Decis 3-6 → Médio Risco
      - Decis 7-10 → Alto Risco

    Parâmetros
    ----------
    clients : lista de dicionários com a chave "pd_produto" e "token".

    Retorno
    -------
    dict mapeando token (str) → {"decil_risco": "X-Y", "perfil_risco": "Baixo/Medio/Alto Risco"}.
    """
    ordered = sorted(clients, key=lambda item: as_float(item.get("pd_produto")))
    total = len(ordered) or 1
    buckets: Dict[str, Dict[str, str]] = {}

    for index, client in enumerate(ordered, start=1):
        decile = min(10, int(((index - 1) / total) * 10) + 1)
        start = ((decile - 1) // 2) * 2 + 1
        end = min(start + 1, 10)

        if decile <= 2:
            profile = "Baixo Risco"
        elif decile <= 6:
            profile = "Medio Risco"
        else:
            profile = "Alto Risco"

        buckets[str(client["token"])] = {
            "decil_risco": f"{start}-{end}",
            "perfil_risco": profile,
        }

    return buckets


def run_solver(dataset_rows: List[Dict[str, Any]], parameters: Dict[str, Any]) -> SolverOutput:
    """Solver MVP determinístico (heurística gulosa, sem LP/DW).

    Cada cliente recebe o maior limite possível se seu coeficiente objetivo
    (receita esperada − perda esperada) for positivo, ou zero caso contrário.
    Não garante a otimalidade global da carteira, mas é simples e rápido.

    Baseline de referência (não é mais o fluxo REST). O fluxo POST /otimizacoes usa
    o otimizador exato em dw_pipeline.run_dw_solver (Dantzig-Wolfe + Simplex), que
    aplica as restrições globais de inadimplência (R3/R4).

    Parâmetros
    ----------
    dataset_rows : lista de dicionários — um por cliente, com campos:
        token, limite_ofertado, pd_produto, delta_capacidade_pagamento, flag_filtros
    parameters : dicionário com parâmetros do cenário:
        lgd, taxa_uso, taxa_interchange, tempo_medio_meses,
        multiplo_limite, limite_minimo, limite_maximo

    Retorno
    -------
    SolverOutput com cliente_results e objective_value.
    """
    multiple = int(parameters["multiplo_limite"])
    minimum = as_float(parameters["limite_minimo"])
    lgd = as_float(parameters["lgd"])
    taxa_uso = as_float(parameters["taxa_uso"])
    taxa_interchange = as_float(parameters.get("taxa_interchange", 0.0175))
    tempo_medio_meses = int(parameters.get("tempo_medio_meses", 22))

    risk_buckets = normalize_risk_buckets(dataset_rows)
    client_results: List[Dict[str, Any]] = []
    objective_value = 0.0

    for client in dataset_rows:
        token = str(client.get("token", ""))
        current_limit = as_float(client.get("limite_ofertado"))
        pd_produto = as_float(client.get("pd_produto"))
        upper_limit = max_limit_for_client(client, parameters)

        # Coeficiente objetivo unitário: retorno líquido esperado por R$ de limite
        coefficient = objective_coefficient(
            pd_produto=pd_produto,
            lgd=lgd,
            taxa_uso=taxa_uso,
            taxa_interchange=taxa_interchange,
            tempo_medio_meses=tempo_medio_meses,
        )

        # Decisão gulosa: ofertar teto se rentável, zero caso contrário
        proposed_limit = upper_limit if coefficient > 0 else 0.0

        new_limit = discretize_limit(proposed_limit, multiple)
        new_limit = apply_minimum_limit(new_limit, minimum)

        if rejection_reason(client) != "Elegivel":
            new_limit = 0.0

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
                "delta_capacidade_pagamento": as_float(
                    client.get("delta_capacidade_pagamento")
                ),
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

    return SolverOutput(
        solver_name="deterministic_mvp_solver",
        objective_value=round(objective_value, 2),
        metadata={
            "source_rows": len(dataset_rows),
            "selected_clients": len(client_results),
        },
        client_results=client_results,
    )
