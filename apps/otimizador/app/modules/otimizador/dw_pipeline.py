"""Pipeline Dantzig-Wolfe para o fluxo REST (POST /otimizacoes).

O que este arquivo faz
----------------------
Conecta o otimizador exato (Decomposição de Dantzig-Wolfe + Simplex) ao fluxo
REST da aplicação. `run_dw_solver` recebe o dataset como DataFrame e os
parâmetros do cenário, executa o LP exato e devolve o mesmo contrato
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

import threading
from dataclasses import dataclass
from typing import Any, Dict, Iterator, List, Tuple

import numpy as np
import pandas as pd
import pyarrow as pa

from app.modules.otimizador.constraints import (
    LIMITE_MINIMO,
    MULTIPLO_LIMITE,
    RHO_INADIMPLENCIA,
    as_float,
    calcular_bases,
    calcular_inadimplencia_fisica,
    calcular_limites_superiores,
    calcular_mascara_elegivel,
    pos_processar_limites,
)
from app.modules.otimizador.dantzig_wolfe import resolver as dw_resolver
from app.modules.otimizador.objective import calcular_c
# SolverOutput "denso" (lista de dicts) usado pelo fluxo de comparação multi-solver
# (run_selected_solver). O fluxo REST escalável usa o SolverOutput por-arrays definido
# logo abaixo; o adaptador run_dw_solver_rows faz a ponte entre os dois.
from app.modules.otimizador.solver import SolverOutput as SolverOutputDenso

_SOLVER_NAME = "dantzig_wolfe_simplex"

# Rótulos categóricos guardados como códigos inteiros no SolverOutput (em vez de
# materializar 14,5M strings Python por coluna). Viram dictionary<string> no parquet
# de resultados e strings em iter_client_results. FAIXA_LABELS[d] = faixa do decil d+1.
FAIXA_LABELS = [
    f"{((d - 1) // 2) * 2 + 1}-{min(((d - 1) // 2) * 2 + 2, 10)}" for d in range(1, 11)
]
PERFIL_LABELS = ["Baixo Risco", "Medio Risco", "Alto Risco"]
DECISAO_LABELS = ["AUMENTAR_LIMITE", "REDUZIR_LIMITE", "MANTER_LIMITE"]


@dataclass
class SolverOutput:
    """Resultado vetorizado do otimizador exato (Dantzig-Wolfe) no fluxo REST.

    Em vez de materializar uma lista de dicts (uma por cliente — inviável em
    14,5M linhas), guarda arrays numpy alinhados às linhas do dataset. Os dicts
    por-cliente são gerados sob demanda, em lotes, por ``iter_client_results``.

    Campos
    ------
    solver_name : str — identificador do algoritmo.
    objective_value : float — soma das rentabilidades esperadas (R$).
    metadata : dict — informações de execução.
    novo_limite, variacao_absoluta, variacao_percentual, receita_esperada,
    perda_esperada, rentabilidade_esperada : np.ndarray (float64) por linha.
    decil_risco, perfil_risco, decisao : np.ndarray (object/str) por linha.
    """

    solver_name: str
    objective_value: float
    metadata: Dict[str, Any]
    novo_limite: np.ndarray
    decil_cod: np.ndarray
    perfil_cod: np.ndarray
    decisao_cod: np.ndarray
    variacao_absoluta: np.ndarray
    variacao_percentual: np.ndarray
    receita_esperada: np.ndarray
    perda_esperada: np.ndarray
    rentabilidade_esperada: np.ndarray
    # argsort estável de pd_produto, calculado uma vez aqui e reaproveitado pelos
    # cálculos de decil das métricas (risco-retorno e impacto por cluster), evitando
    # reordenar 14,5M linhas três vezes.
    ordem: np.ndarray


def executar_dw_com_controle_fisico(
    c: np.ndarray,
    u: np.ndarray,
    pd_elegiveis: np.ndarray,
    volume_max: float,
    rho: float,
    base_inad_fisica: float,
    base_inad_financeira: float,
    multiplo_limite: float = MULTIPLO_LIMITE,
    limite_minimo: float = LIMITE_MINIMO,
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

        # Pós-processamento: arredonda para o grid do cenário (múltiplo/piso), zera abaixo do piso
        l_final = pos_processar_limites(l_continuo, multiplo_limite, limite_minimo)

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


def _para_float64_nan_zero(serie: pd.Series) -> np.ndarray:
    """Coluna numérica → float64 com NaN/NA→0, sem o custo de pd.to_numeric.

    Colunas vindas do .parquet (e do CSV via DuckDB) já são numéricas (float64 ou
    inteiro anulável). Nesses casos pd.to_numeric só refaz trabalho: basta materializar
    em float64 (NA→NaN) e zerar os NaN. Mantém ``inf`` intacto, igual a fillna(0.0).
    Colunas não-numéricas (object/string) caem no caminho coercivo original.
    """
    if pd.api.types.is_numeric_dtype(serie.dtype) and not pd.api.types.is_bool_dtype(serie.dtype):
        arr = serie.to_numpy(dtype=np.float64, na_value=np.nan)
        return np.where(np.isnan(arr), 0.0, arr)
    return pd.to_numeric(serie, errors="coerce").fillna(0.0).to_numpy(dtype=np.float64)


def _coluna_float(df: pd.DataFrame, coluna: str) -> np.ndarray:
    """Extrai uma coluna como float64 com semântica de as_float (branco/NaN→0)."""
    if coluna not in df.columns:
        return np.zeros(len(df), dtype=np.float64)
    return _para_float64_nan_zero(df[coluna])


def _coluna_int(df: pd.DataFrame, coluna: str) -> np.ndarray:
    """Extrai uma coluna como int64 com semântica de as_int (branco/NaN→0, trunca)."""
    if coluna not in df.columns:
        return np.zeros(len(df), dtype=np.int64)
    return _para_float64_nan_zero(df[coluna]).astype(np.int64)


def run_dw_solver(
    dataset_df: pd.DataFrame,
    parameters: Dict[str, Any],
) -> SolverOutput:
    """Otimizador exato (Dantzig-Wolfe) para o fluxo REST.

    Mesma assinatura e mesmo contrato de saída que `solver.run_solver`, porém os
    limites vêm do LP exato (não da heurística gulosa). Os parâmetros econômicos do
    cenário (lgd, taxa_uso, limite_maximo) entram na função objetivo e nos tetos,
    de modo que a otimização respeita a configuração escolhida pelo usuário.

    Parâmetros
    ----------
    dataset_df : DataFrame (uma linha por cliente, campos do CSV).
    parameters : dict do cenário (lgd, taxa_uso, taxa_interchange, tempo_medio_meses,
        multiplo_limite, limite_minimo, limite_maximo, volume_max).

    Retorno
    -------
    SolverOutput com arrays por-cliente alinhados às linhas e objective_value (R$).
    Os dicts por-cliente são gerados em lotes por ``iter_client_results``.
    """
    lgd = as_float(parameters["lgd"])
    taxa_uso = as_float(parameters["taxa_uso"])
    taxa_interchange = as_float(parameters.get("taxa_interchange", 0.0175))
    tempo_medio_meses = int(parameters.get("tempo_medio_meses", 22))
    limite_maximo = as_float(parameters["limite_maximo"])
    multiplo_limite = as_float(parameters.get("multiplo_limite", MULTIPLO_LIMITE))
    limite_minimo = as_float(parameters.get("limite_minimo", LIMITE_MINIMO))
    receita_unitaria = taxa_uso * taxa_interchange * tempo_medio_meses

    n_total = len(dataset_df)
    if n_total == 0:
        vazio_f = np.zeros(0, dtype=np.float64)
        return SolverOutput(
            solver_name=_SOLVER_NAME,
            objective_value=0.0,
            metadata={"source_rows": 0, "n_elegiveis": 0, "n_aprovados": 0,
                      "n_iteracoes_dw": 0, "iteracoes_controle": 0,
                      "objective_function_value_current_bank": 0.0,
                      "objective_function_value_current_bank_eligible": 0.0,
                      "objective_function_value_current_bank_all_clients": 0.0,
                      "objective_function_value_final_solution": 0.0},
            novo_limite=vazio_f,
            decil_cod=np.zeros(0, dtype=np.int32),
            perfil_cod=np.zeros(0, dtype=np.int32),
            decisao_cod=np.zeros(0, dtype=np.int32),
            variacao_absoluta=vazio_f,
            variacao_percentual=vazio_f,
            receita_esperada=vazio_f,
            perda_esperada=vazio_f,
            rentabilidade_esperada=vazio_f,
            ordem=np.zeros(0, dtype=np.intp),
        )

    pd_arr = _coluna_float(dataset_df, "pd_produto")

    # O argsort estável de pd_produto (~3s em 14,5M) só depende de pd_arr e é
    # independente do LP. Roda em paralelo com a resolução do DW e o pós-processamento
    # (o argsort do numpy libera o GIL), em vez de ficar serializado no caminho crítico.
    _ordem_caixa: List[np.ndarray] = []

    def _calcular_ordem() -> None:
        _ordem_caixa.append(np.argsort(pd_arr, kind="stable"))

    _thread_ordem = threading.Thread(target=_calcular_ordem)
    _thread_ordem.start()

    score_arr = _coluna_float(dataset_df, "score_propensao_contrato")
    delta_cap = _coluna_float(dataset_df, "delta_capacidade_pagamento")
    flag_filtros = _coluna_int(dataset_df, "flag_filtros")
    flag_contrato = _coluna_int(dataset_df, "flag_contrato")
    over30 = _coluna_float(dataset_df, "over30mob3")
    limite_ofertado = _coluna_float(dataset_df, "limite_ofertado")

    score_min = float(score_arr.min())
    score_max = float(score_arr.max())

    base_inad_fisica, base_inad_financeira = _baselines(flag_contrato, over30, limite_ofertado, pd_arr)

    elegiveis = calcular_mascara_elegivel(flag_filtros, delta_cap)
    idx = np.where(elegiveis)[0]

    l_all = np.zeros(n_total, dtype=np.float64)
    iters_dw = 0
    iters_controle = 0
    val_otimo = 0.0
    objective_current_bank_eligible = 0.0
    volume_max = as_float(parameters.get("volume_max"))
    volume_max_source = "scenario" if volume_max > 0 else "sum_upper_bounds"
    if idx.size > 0:
        pd_e = pd_arr[idx]
        c = calcular_c(pd_e, score_arr[idx], score_min, score_max,
                       receita_unitaria=receita_unitaria, lgd=lgd)
        objective_current_bank_eligible = float(c @ limite_ofertado[idx])
        u = calcular_limites_superiores(delta_cap[idx], pd_e, limite_maximo=limite_maximo)
        if volume_max <= 0:
            volume_max = float(u.sum())  # não-vinculante: R3 + tetos + laço físico governam
        if volume_max > 0:
            l_e, val_otimo, iters_dw, iters_controle = executar_dw_com_controle_fisico(
                c=c, u=u, pd_elegiveis=pd_e, volume_max=volume_max,
                rho=RHO_INADIMPLENCIA,
                base_inad_fisica=base_inad_fisica,
                base_inad_financeira=base_inad_financeira,
                multiplo_limite=multiplo_limite,
                limite_minimo=limite_minimo,
            )
            l_all[idx] = l_e

    _thread_ordem.join()
    ordem = _ordem_caixa[0]
    decil_cod, perfil_cod = _decis_e_perfis(pd_arr, ordem)

    current_limit = limite_ofertado
    novo_limite = np.round(l_all, 2)
    variacao_absoluta = np.round(l_all - current_limit, 2)
    with np.errstate(divide="ignore", invalid="ignore"):
        razao = np.where(current_limit != 0.0, (l_all - current_limit) / current_limit, 0.0)
    variacao_percentual = np.round(razao, 6)

    # receita/perda usam o limite NÃO arredondado (l_all), como expected_profitability.
    receita_raw = l_all * taxa_uso * taxa_interchange * tempo_medio_meses
    perda_raw = l_all * pd_arr * lgd
    receita_esperada = np.round(receita_raw, 2)
    perda_esperada = np.round(perda_raw, 2)
    rentabilidade_esperada = np.round(receita_raw - perda_raw, 2)

    # Código 0/1/2 → DECISAO_LABELS (sem materializar 14,5M strings aqui).
    decisao_cod = np.where(
        l_all > current_limit, 0, np.where(l_all < current_limit, 1, 2)
    ).astype(np.int32)

    objective_value = round(float(rentabilidade_esperada.sum()), 2)
    c_all = calcular_c(
        pd_arr,
        score_arr,
        score_min,
        score_max,
        receita_unitaria=receita_unitaria,
        lgd=lgd,
    )
    objective_current_bank_all = float(c_all @ current_limit)
    objective_final_solution = float(c_all @ novo_limite)

    return SolverOutput(
        solver_name=_SOLVER_NAME,
        objective_value=objective_value,
        metadata={
            "source_rows": n_total,
            "n_elegiveis": int(idx.size),
            "n_aprovados": int((l_all >= limite_minimo).sum()),
            "n_iteracoes_dw": int(iters_dw),
            "iteracoes_controle": int(iters_controle),
            "valor_otimo_lp": round(float(val_otimo), 2),
            "volume_max": float(volume_max),
            "volume_max_source": volume_max_source,
            "objective_function_value_current_bank": round(objective_current_bank_eligible, 2),
            "objective_function_value_current_bank_eligible": round(objective_current_bank_eligible, 2),
            "objective_function_value_current_bank_all_clients": round(objective_current_bank_all, 2),
            "objective_function_value_final_solution": round(objective_final_solution, 2),
        },
        novo_limite=novo_limite,
        decil_cod=decil_cod,
        perfil_cod=perfil_cod,
        decisao_cod=decisao_cod,
        variacao_absoluta=variacao_absoluta,
        variacao_percentual=variacao_percentual,
        receita_esperada=receita_esperada,
        perda_esperada=perda_esperada,
        rentabilidade_esperada=rentabilidade_esperada,
        ordem=ordem,
    )


def run_dw_solver_rows(
    dataset_rows: List[Dict[str, Any]],
    parameters: Dict[str, Any],
) -> SolverOutputDenso:
    """Adaptador do otimizador exato para o fluxo de comparação multi-solver.

    ``run_selected_solver`` (comparação DW × HiGHS e validação de benchmark) opera
    sobre ``dataset_rows`` (lista de dicts em memória) e consome o contrato denso
    ``solver.SolverOutput`` (``client_results`` como lista de dicts). Este fluxo roda
    em datasets pequenos (amostras/benchmark), então materializar os dicts é viável.

    Faz a ponte com o motor escalável: monta o DataFrame, roda ``run_dw_solver`` (que
    devolve arrays) e materializa ``client_results`` em ordem de linha via
    ``iter_client_results``. O fluxo REST de produção (14,5M linhas) continua usando
    ``run_dw_solver`` direto, sem materializar dicts.
    """
    dataset_df = pd.DataFrame(dataset_rows)
    out = run_dw_solver(dataset_df, parameters)
    client_results = [
        cliente
        for lote in iter_client_results(dataset_df, out)
        for cliente in lote
    ]
    return SolverOutputDenso(
        solver_name=out.solver_name,
        objective_value=out.objective_value,
        metadata=out.metadata,
        client_results=client_results,
    )


def _decis_e_perfis(pd_arr: np.ndarray, ordem: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """Códigos de decil e perfil por linha (não strings).

    Devolve ``(decil_cod, perfil_cod)`` como inteiros: ``decil_cod`` indexa
    ``FAIXA_LABELS`` (0–9, decil 1–10) e ``perfil_cod`` indexa ``PERFIL_LABELS`` (0–2).
    Reproduz a ordenação estável por ``pd_produto`` ascendente (decil = posição no
    rank); empates na ordem original. ``ordem`` é o argsort já calculado pelo chamador.
    Trabalha só com inteiros — sem materializar 14,5M strings (isso vira dictionary no
    parquet e string em iter_client_results, a partir dos códigos).
    """
    n = pd_arr.shape[0]
    total = n or 1
    ranks = np.empty(n, dtype=np.intp)
    ranks[ordem] = np.arange(n)  # posição 0-based de cada linha na ordenação por PD
    decis = np.minimum(10, (ranks * 10 // total) + 1)

    decil_cod = (decis - 1).astype(np.int32)  # 0–9 → FAIXA_LABELS
    perfil_cod = np.where(decis <= 2, 0, np.where(decis <= 6, 1, 2)).astype(np.int32)
    return decil_cod, perfil_cod


def iter_client_results(
    dataset_df: pd.DataFrame,
    solver_output: SolverOutput,
    chunk_size: int = 50_000,
) -> Iterator[List[Dict[str, Any]]]:
    """Gera, em lotes, os dicts de resultado por-cliente em ordem de linha.

    Cada lote é uma lista de dicts com os mesmos campos/ordem/arredondamentos da
    versão antiga (incluindo ``raw_data`` com NaN→None). Mantém memória limitada:
    materializa apenas ``chunk_size`` linhas por vez (fatia do DataFrame + fatias
    dos arrays do ``solver_output``), o que permite persistir 14,5M linhas sem OOM.
    """
    n = len(dataset_df)
    if n == 0:
        return
    if chunk_size <= 0:
        chunk_size = n

    out = solver_output
    for inicio in range(0, n, chunk_size):
        fim = min(inicio + chunk_size, n)
        fatia = dataset_df.iloc[inicio:fim]
        # NaN (células em branco do arquivo) vira None: JSON estrito do Postgres
        # rejeita o token NaN no campo raw_data de optimization_client_results.
        raw_rows = fatia.astype(object).where(fatia.notna(), None).to_dict("records")

        lote: List[Dict[str, Any]] = []
        for offset, client in enumerate(raw_rows):
            i = inicio + offset
            current_limit = as_float(client.get("limite_ofertado"))
            lote.append(
                {
                    "token": str(client.get("token", "")),
                    "safra_ref_uso": client.get("safra_ref_uso"),
                    "score_interno": client.get("score_interno"),
                    "pd_produto": as_float(client.get("pd_produto")),
                    "renda_estimada": as_float(client.get("renda_estimada")),
                    "delta_capacidade_pagamento": as_float(
                        client.get("delta_capacidade_pagamento")
                    ),
                    "limite_atual": round(current_limit, 2),
                    "novo_limite": float(out.novo_limite[i]),
                    "variacao_absoluta": float(out.variacao_absoluta[i]),
                    "variacao_percentual": float(out.variacao_percentual[i]),
                    "decil_risco": FAIXA_LABELS[out.decil_cod[i]],
                    "perfil_risco": PERFIL_LABELS[out.perfil_cod[i]],
                    "decisao": DECISAO_LABELS[out.decisao_cod[i]],
                    "receita_esperada": float(out.receita_esperada[i]),
                    "perda_esperada": float(out.perda_esperada[i]),
                    "rentabilidade_esperada": float(out.rentabilidade_esperada[i]),
                    "raw_data": client,
                }
            )
        yield lote


def _coluna_dict(codigos: np.ndarray, rotulos: List[str]) -> pa.Array:
    """Coluna categórica como dictionary<string> a partir de códigos inteiros.

    Evita converter 14,5M strings Python→arrow: os códigos viram os índices e os
    poucos rótulos viram o dicionário. No parquet sai dictionary-encoded (menor) e,
    na leitura via ``to_pylist``/pandas, volta como string normal.
    """
    return pa.DictionaryArray.from_arrays(
        pa.array(codigos, type=pa.int32()),
        pa.array(rotulos, type=pa.string()),
    )


def construir_tabela_resultados(dataset_df: pd.DataFrame, out: SolverOutput) -> pa.Table:
    """Monta a tabela de resultados por-cliente diretamente dos arrays (sem loop).

    Mesmos campos/arredondamentos de iter_client_results, exceto raw_data (que é a
    linha do dataset e fica disponível no parquet do dataset). Vetorizado/columnar.
    """
    # Sem .astype(str): pyarrow converte as colunas de string (já object/str) em C,
    # bem mais rápido que materializar strings Python em 14,5M linhas.
    limite_atual = np.round(_coluna_float(dataset_df, "limite_ofertado"), 2)
    # safra_ref_uso já é string (arrow-backed no .parquet): converte direto pra arrow
    # com type explícito, evitando o round-trip caro string→object(numpy)→arrow.
    return pa.table({
        # token é string no contrato; datasets podem trazê-lo como inteiro (.parquet).
        "token": pa.array(dataset_df["token"].astype(str), type=pa.string()),
        "safra_ref_uso": pa.array(dataset_df["safra_ref_uso"], type=pa.string()),
        "score_interno": _coluna_int(dataset_df, "score_interno"),
        "pd_produto": _coluna_float(dataset_df, "pd_produto"),
        "renda_estimada": _coluna_float(dataset_df, "renda_estimada"),
        "delta_capacidade_pagamento": _coluna_float(dataset_df, "delta_capacidade_pagamento"),
        "limite_atual": limite_atual,
        "novo_limite": out.novo_limite,
        "variacao_absoluta": out.variacao_absoluta,
        "variacao_percentual": out.variacao_percentual,
        "decil_risco": _coluna_dict(out.decil_cod, FAIXA_LABELS),
        "perfil_risco": _coluna_dict(out.perfil_cod, PERFIL_LABELS),
        "decisao": _coluna_dict(out.decisao_cod, DECISAO_LABELS),
        "receita_esperada": out.receita_esperada,
        "perda_esperada": out.perda_esperada,
        "rentabilidade_esperada": out.rentabilidade_esperada,
    })
