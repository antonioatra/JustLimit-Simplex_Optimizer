"""Pipeline Dantzig-Wolfe para o fluxo REST (POST /otimizacoes).

O que este arquivo faz
----------------------
Conecta o otimizador exato (Decomposição de Dantzig-Wolfe + Simplex) ao fluxo
REST da aplicação. `run_dw_solver` recebe as linhas do dataset (dicts vindos do
banco) e os parâmetros do cenário, executa o LP exato e devolve o mesmo contrato
por cliente (`SolverOutput.client_results`) que o restante do backend já consome.

É a substituição do antigo solver guloso (`solver.run_solver`) no fluxo REST:
o algoritmo que roda quando o usuário clica em "Executar Otimização" passa a ser
o método clássico exato exigido pela modelagem (R1–R5), e não mais a heurística.

`executar_dw_com_controle_fisico` é o laço externo de controle de inadimplência
física, compartilhado entre este fluxo e o worker de execução em lote (Parquet).

Restrições modeladas (ver constraints.py):
  R1 elegibilidade · R2 teto individual · R3 inadimplência financeira (no LP) ·
  R4 inadimplência física (laço externo) · R5 piso/múltiplo (pós-processamento).
"""

from typing import Any, Dict, List, Tuple

import numpy as np

from app.modules.otimizador.constraints import (
    LIMITE_MINIMO,
    RHO_INADIMPLENCIA,
    as_float,
    as_int,
    calcular_bases,
    calcular_inadimplencia_fisica,
    calcular_limites_superiores,
    calcular_mascara_elegivel,
    decision,
    pos_processar_limites,
)
from app.modules.otimizador.dantzig_wolfe import resolver as dw_resolver
from app.modules.otimizador.objective import calcular_c, expected_profitability
from app.modules.otimizador.solver import SolverOutput, normalize_risk_buckets

_SOLVER_NAME = "dantzig_wolfe_simplex"


def executar_dw_com_controle_fisico(
    c: np.ndarray,
    u: np.ndarray,
    pd_elegiveis: np.ndarray,
    volume_max: float,
    rho: float,
    base_inad_fisica: float,
    base_inad_financeira: float,
) -> Tuple[np.ndarray, float, int, int]:
    """Executa o DW com o laço externo de controle de inadimplência física.

    Por que existe este laço?
    -------------------------
    A inadimplência física (% de clientes inadimplentes) não pode ser
    representada como restrição linear num LP puro sem variáveis binárias —
    porque ela depende de *quais* clientes foram aprovados, não apenas dos limites.

    A solução adotada é um laço externo:
      1. Resolve o DW com a restrição financeira (linear, dentro do LP)
      2. Arredonda os limites para múltiplos de R$50 (pós-processamento)
      3. Verifica se a inadimplência física da carteira pós-arredondamento
         está dentro do limite histórico
      4. Se não, aperta a restrição financeira em 0.01 e repete

    Parâmetros
    ----------
    c : (n,) coeficientes objetivo c_i por cliente elegível
    u : (n,) limites superiores individuais u_i por cliente elegível
    pd_elegiveis : (n,) PD de cada cliente elegível
    volume_max : orçamento global de crédito (R$)
    rho : fator de escala PD → over30mob3 (padrão 0.25)
    base_inad_fisica : baseline histórico de inadimplência física
    base_inad_financeira : baseline histórico de inadimplência financeira

    Retorno
    -------
    (l_final, val_otimo, iters_dw, iters_controle) onde:
    - l_final : limites pós-processados (múltiplos de R$50)
    - val_otimo : valor da função objetivo no DW
    - iters_dw : iterações do DW na última resolução
    - iters_controle : quantas vezes o laço externo re-executou
    """
    # Passo de aperto: 1% por iteração (ou menor se a base for menor que 1%)
    passo = min(0.01, base_inad_financeira) if base_inad_financeira > 0 else 0.0
    rhs_inad_financeira_atual = base_inad_financeira
    iters_controle = 0

    while True:
        # coef_risco[i] = ρ*PD_i − base_fin → restrição: Σ coef_risco_i * L_i ≤ 0
        coef_risco = rho * pd_elegiveis - rhs_inad_financeira_atual
        l_continuo, val_otimo, iters_dw = dw_resolver(c, u, coef_risco, volume_max)

        # Pós-processamento: arredonda para múltiplos de R$50, zera abaixo de R$200
        l_final = pos_processar_limites(l_continuo)

        inad_fis = calcular_inadimplencia_fisica(pd_elegiveis, l_final, rho)

        # Critérios de parada: (a) inad. física OK, (b) passo = 0 (base_fin muito pequena),
        # (c) RHS chegou a 0 (limite máximo de aperto atingido)
        if inad_fis <= base_inad_fisica + 1e-12 or passo == 0.0 or rhs_inad_financeira_atual <= 0.0:
            return l_final, val_otimo, iters_dw, iters_controle

        iters_controle += 1
        rhs_inad_financeira_atual = max(0.0, rhs_inad_financeira_atual - passo)


def _baselines(
    flag_contrato: np.ndarray,
    over30: np.ndarray,
    limite_ofertado: np.ndarray,
    pd_arr: np.ndarray,
) -> Tuple[float, float]:
    """Retorna (base_inad_fisica, base_inad_financeira).

    Quando não há histórico utilizável de inadimplência financeira — seja porque o
    dataset não tem contratos (calcular_bases levanta ValueError), seja porque o
    baseline financeiro apurado é zero (ex.: pouquíssimos contratos, nenhum default) —
    devolve baselines não-vinculantes: a física fica em 1.0 (a taxa física ρ·média(PD)
    nunca passa de ρ ≤ 0.25) e a financeira fica acima de ρ·max(PD), tornando
    coef_risco_i = ρ·PD_i − base < 0 para todos — ou seja, R3 não restringe.

    Motivação: um baseline financeiro zero não significa "carteira sem risco", e sim
    ausência de informação. Mantê-lo vinculante zeraria toda a concessão (R3 proíbe
    qualquer inadimplência acima de zero). Quando há histórico real, R3 volta a valer.
    """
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


def run_dw_solver(
    dataset_rows: List[Dict[str, Any]],
    parameters: Dict[str, Any],
) -> SolverOutput:
    """Otimizador exato (Dantzig-Wolfe) para o fluxo REST.

    Mesma assinatura e mesmo contrato de saída que `solver.run_solver`, porém os
    limites vêm do LP exato (não da heurística gulosa). Os parâmetros econômicos do
    cenário (lgd, taxa_uso, limite_maximo) entram na função objetivo e nos tetos,
    de modo que a otimização respeita a configuração escolhida pelo usuário.

    Parâmetros
    ----------
    dataset_rows : lista de dicts (uma linha por cliente, campos do CSV).
    parameters : dict do cenário (lgd, taxa_uso, taxa_interchange, tempo_medio_meses,
        multiplo_limite, limite_minimo, limite_maximo, volume_max).

    Retorno
    -------
    SolverOutput com client_results (um por cliente) e objective_value (R$).
    """
    lgd = as_float(parameters["lgd"])
    taxa_uso = as_float(parameters["taxa_uso"])
    taxa_interchange = as_float(parameters.get("taxa_interchange", 0.0175))
    tempo_medio_meses = int(parameters.get("tempo_medio_meses", 22))
    limite_maximo = as_float(parameters["limite_maximo"])
    receita_unitaria = taxa_uso * taxa_interchange * tempo_medio_meses

    n_total = len(dataset_rows)
    if n_total == 0:
        return SolverOutput(
            solver_name=_SOLVER_NAME,
            objective_value=0.0,
            metadata={"source_rows": 0, "n_elegiveis": 0, "n_aprovados": 0,
                      "n_iteracoes_dw": 0, "iteracoes_controle": 0},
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

    base_inad_fisica, base_inad_financeira = _baselines(flag_contrato, over30, limite_ofertado, pd_arr)

    elegiveis = calcular_mascara_elegivel(flag_filtros, delta_cap)
    idx = np.where(elegiveis)[0]

    l_all = np.zeros(n_total, dtype=np.float64)
    iters_dw = 0
    iters_controle = 0
    val_otimo = 0.0
    volume_max = as_float(parameters.get("volume_max"))
    volume_max_source = "scenario" if volume_max > 0 else "sum_upper_bounds"
    if idx.size > 0:
        pd_e = pd_arr[idx]
        c = calcular_c(pd_e, score_arr[idx], score_min, score_max,
                       receita_unitaria=receita_unitaria, lgd=lgd)
        u = calcular_limites_superiores(delta_cap[idx], pd_e, limite_maximo=limite_maximo)
        if volume_max <= 0:
            volume_max = float(u.sum())  # não-vinculante: R3 + tetos + laço físico governam
        if volume_max > 0:
            l_e, val_otimo, iters_dw, iters_controle = executar_dw_com_controle_fisico(
                c=c, u=u, pd_elegiveis=pd_e, volume_max=volume_max,
                rho=RHO_INADIMPLENCIA,
                base_inad_fisica=base_inad_fisica,
                base_inad_financeira=base_inad_financeira,
            )
            l_all[idx] = l_e

    risk_buckets = normalize_risk_buckets(dataset_rows)
    client_results: List[Dict[str, Any]] = []
    objective_value = 0.0

    for i, client in enumerate(dataset_rows):
        token = str(client.get("token", ""))
        current_limit = as_float(client.get("limite_ofertado"))
        pd_produto = as_float(client.get("pd_produto"))
        new_limit = float(l_all[i])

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

    return SolverOutput(
        solver_name=_SOLVER_NAME,
        objective_value=round(objective_value, 2),
        metadata={
            "source_rows": n_total,
            "n_elegiveis": int(idx.size),
            "n_aprovados": int((l_all >= LIMITE_MINIMO).sum()),
            "n_iteracoes_dw": int(iters_dw),
            "iteracoes_controle": int(iters_controle),
            "valor_otimo_lp": round(float(val_otimo), 2),
            "volume_max": float(volume_max),
            "volume_max_source": volume_max_source,
        },
        client_results=client_results,
    )
