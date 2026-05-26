"""Worker Celery de otimização: Decomposição de Dantzig-Wolfe + laço de controle físico.

O que este arquivo faz
----------------------
Este é o "motor" da otimização. Ele é executado de forma assíncrona (em background)
pelo Celery, separado do ciclo HTTP. Quando um usuário faz `POST /otimizacoes`, a API
registra o pedido no banco e enfileira esta task — o restante roda aqui, sem travar a API.

Dois caminhos de execução
--------------------------
1. **Caminho DW (Parquet)** — ativado quando o payload tem "file_path":
   - Lê o dataset diretamente de um arquivo .parquet
   - Executa a Decomposição de Dantzig-Wolfe (ver dantzig_wolfe.py)
   - Retorna métricas resumidas (valor ótimo, volume, inadimplência, clusters)
   - Payload esperado: {"file_path": str, "volume_max": float, "rho_inadimplencia": float}

2. **Caminho REST (DB)** — ativado quando o payload tem "run_id":
   - Lê o dataset do banco de dados (via consumers.py → service.py)
   - Usa o solver MVP determinístico (ver solver.py → run_solver)
   - Persiste os resultados por cliente no banco (via results_repository)
   - Payload esperado: {"run_id": str, "scenario_id": str, "dataset_id": str, ...}

O caminho DW é mais eficiente para grandes volumes (>100k clientes) porque:
- Parquet é columnar → lê apenas as colunas necessárias
- DW tem complexidade O(N × iterações) com operações numpy vetorizadas
- Evita o overhead de serialização/desserialização do banco para cada linha

Payload retornado (caminho DW)
------------------------------
{
    "status": "concluido" | "erro",
    "task_id": str,
    "valor_otimo": float,          # Soma das rentabilidades esperadas (R$)
    "volume_total": float,          # Volume total de crédito concedido (R$)
    "inad_fisica": float,           # Taxa de inadimplência física da carteira
    "inad_fisica_ok": bool,         # True se não superou o baseline histórico
    "base_inad_fisica": float,      # Baseline histórico de referência
    "n_clientes_total": int,        # Total de clientes no dataset
    "n_clientes_elegiveis": int,    # Clientes que passaram nos filtros de elegibilidade
    "n_clientes_aprovados": int,    # Clientes que receberam limite ≥ R$200
    "n_clusters": int,              # Número de segmentos distintos no relatório
    "n_iteracoes_dw": int,          # Quantas iterações o DW precisou para convergir
    "iteracoes_controle": int,      # Quantas vezes o laço de controle físico re-executou
    "clusters": [{                  # Resumo por segmento (apenas para relatório)
        "cluster_id": str,
        "n_clientes": int,
        "n_aprovados": int,
        "volume": float,
        "limite_medio": float
    }]
}
"""

from typing import Any, Dict, Tuple

import numpy as np
import pandas as pd

from app.core.celery_app import celery_app
from app.modules.otimizador.clustering import construir_ids_cluster
from app.modules.otimizador.constraints import (
    RHO_INADIMPLENCIA,
    calcular_bases,
    calcular_inadimplencia_fisica,
    calcular_limites_superiores,
    calcular_mascara_elegivel,
    pos_processar_limites,
)
from app.modules.otimizador.dantzig_wolfe import resolver as dw_resolver
from app.modules.otimizador.objective import calcular_c

# Apenas as colunas que o DW precisa — Parquet lê só essas, economizando memória
_COLUNAS_NECESSARIAS = [
    "pd_produto",
    "score_propensao_contrato",
    "score_interno",
    "delta_capacidade_pagamento",
    "flag_filtros",
    "renda_estimada",
    "fx_idade",
    "flag_contrato",
    "over30mob3",
    "limite_ofertado",
]


def _carregar_dados(caminho_arquivo: str) -> pd.DataFrame:
    """Lê o dataset .parquet e preenche valores ausentes (NaN) com defaults seguros.

    Por que Parquet e não CSV?
    - Parquet é um formato columnar: lê apenas as colunas pedidas, ignorando o resto.
    - Para N=1M clientes com 20 colunas, ler só 10 colunas economiza ~50% de I/O.
    - Parquet também preserva os tipos das colunas (float64, int32, etc.), sem
      necessidade de conversão manual como acontece em CSV.

    Os NaNs em delta_capacidade_pagamento são tratados como 0 (não elegível).
    Os NaNs em over30mob3 são tratados como 0 (não inadimpliu).
    """
    df = pd.read_parquet(caminho_arquivo, columns=_COLUNAS_NECESSARIAS)
    df["delta_capacidade_pagamento"] = df["delta_capacidade_pagamento"].fillna(0.0)
    df["renda_estimada"] = df["renda_estimada"].fillna(0.0)
    df["over30mob3"] = df["over30mob3"].fillna(0.0)
    df["limite_ofertado"] = df["limite_ofertado"].fillna(0.0)
    df["fx_idade"] = df["fx_idade"].fillna("desconhecido")
    return df


def _executar_dw_com_controle_fisico(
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

    Na prática, o arredondamento muda quais clientes ficam acima de R$200
    (piso de aprovação), e isso pode aumentar a inadimplência física.
    O laço garante que o resultado final respeite ambas as restrições.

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


def _resumo_clusters(
    ids_cluster: np.ndarray,
    l_final: np.ndarray,
) -> list:
    """Gera resumo estatístico por cluster em O(N) usando np.bincount.

    Por que O(N) e não O(N×K)?
    --------------------------
    A versão ingênua (for cid in clusters: ids_cluster == cid) faz K comparações
    de string sobre N elementos → O(N×K). Para N=1M e K=450, são 450M ops.

    A versão otimizada usa np.unique com return_inverse para obter índices inteiros
    e np.bincount para contar/somar em O(N) — sem loop Python por cluster.
    Para N=1M e K=450, a diferença é ~100x de speedup.

    Parâmetros
    ----------
    ids_cluster : (n,) array de strings com o ID de cluster de cada cliente elegível
    l_final : (n,) limites pós-processados de cada cliente elegível

    Retorno
    -------
    Lista de dicionários com resumo por cluster, ordenada por cluster_id.
    """
    # np.unique retorna os IDs únicos + o índice inteiro de cada elemento
    # ex: ["A","B","A"] → unique=["A","B"], inverse=[0,1,0]
    clusters_unicos, inverse = np.unique(ids_cluster, return_inverse=True)
    n_clusters = len(clusters_unicos)

    aprovados = (l_final >= 200.0).astype(np.float64)

    # np.bincount soma cada "peso" para cada bin inteiro — O(N) único passo
    n_por_cluster = np.bincount(inverse, minlength=n_clusters).astype(np.int64)
    n_aprovados_por_cluster = np.bincount(inverse, weights=aprovados, minlength=n_clusters).astype(np.int64)
    volume_por_cluster = np.bincount(inverse, weights=l_final, minlength=n_clusters)

    # Limite médio apenas entre aprovados: evitar divisão por zero com np.where
    soma_limites_aprovados = np.bincount(inverse, weights=l_final * aprovados, minlength=n_clusters)
    limite_medio = np.where(
        n_aprovados_por_cluster > 0,
        soma_limites_aprovados / np.maximum(n_aprovados_por_cluster, 1),
        0.0,
    )

    return [
        {
            "cluster_id": str(clusters_unicos[i]),
            "n_clientes": int(n_por_cluster[i]),
            "n_aprovados": int(n_aprovados_por_cluster[i]),
            "volume": float(volume_por_cluster[i]),
            "limite_medio": float(limite_medio[i]),
        }
        for i in range(n_clusters)
    ]


@celery_app.task(
    bind=True,
    name="workers.optimization.process_simulation_requested",
)
def process_simulation_requested(self, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Task Celery principal do otimizador. Roteia para DW (Parquet) ou REST (DB).

    Roteamento por payload
    ----------------------
    - "file_path" no payload → caminho DW: lê Parquet, executa DW, retorna métricas
    - "run_id" no payload  → caminho REST: delega para consumers.py → service.py → MVP solver

    O caminho REST é o usado pelo fluxo POST /otimizacoes (REST API).
    O caminho DW é para execução direta de grande volume (ex: scripts batch).
    """
    # --- Caminho REST (payload vindo do service.py via jobs.py) ---
    if "file_path" not in payload:
        from app.modules.otimizador.consumers import handle_simulation_requested

        result = handle_simulation_requested(payload)
        result["task_id"] = self.request.id
        return result

    # --- Caminho DW (payload com file_path) ---
    caminho_arquivo: str = payload["file_path"]
    volume_max: float = float(payload.get("volume_max", 10_000.0))
    rho: float = float(payload.get("rho_inadimplencia", RHO_INADIMPLENCIA))

    df = _carregar_dados(caminho_arquivo)
    n_total = len(df)

    # Converte colunas do DataFrame para arrays numpy — mais rápido que operar em pandas
    pd_arr = df["pd_produto"].to_numpy(dtype=np.float64)
    score_arr = df["score_propensao_contrato"].to_numpy(dtype=np.float64)
    delta_cap = df["delta_capacidade_pagamento"].to_numpy(dtype=np.float64)
    flag_filtros = df["flag_filtros"].to_numpy(dtype=np.int32)
    score_interno = df["score_interno"].to_numpy(dtype=np.float64)
    renda = df["renda_estimada"].to_numpy(dtype=np.float64)
    fx_idade = df["fx_idade"].to_numpy(dtype=str)
    flag_contrato = df["flag_contrato"].to_numpy(dtype=np.int32)
    over30 = df["over30mob3"].to_numpy(dtype=np.float64)
    limite_ofertado = df["limite_ofertado"].to_numpy(dtype=np.float64)

    # Normalização de p_contrato usa o range GLOBAL do dataset (não só os elegíveis).
    # Isso garante que a ordenação relativa de propensão seja preservada mesmo com
    # os filtros de elegibilidade removendo parte da base.
    score_min = float(score_arr.min())
    score_max = float(score_arr.max())

    # Calcula os baselines históricos de inadimplência a partir de contratos existentes
    bases = calcular_bases(flag_contrato, over30, limite_ofertado)
    base_inad_fisica = bases["base_inad_fisica"]
    base_inad_financeira = bases["base_inad_financeira"]

    # Filtra apenas clientes elegíveis (flag_filtros=0 e delta_cap>0)
    elegiveis = calcular_mascara_elegivel(flag_filtros, delta_cap)
    idx_elegiveis = np.where(elegiveis)[0]
    n_elegiveis = int(idx_elegiveis.size)

    # Caso degenerado: sem clientes elegíveis — retorna carteira vazia
    if n_elegiveis == 0:
        return {
            "status": "concluido",
            "task_id": self.request.id,
            "valor_otimo": 0.0,
            "volume_total": 0.0,
            "inad_fisica": 0.0,
            "inad_fisica_ok": True,
            "base_inad_fisica": base_inad_fisica,
            "n_clientes_total": n_total,
            "n_clientes_elegiveis": 0,
            "n_clientes_aprovados": 0,
            "n_clusters": 0,
            "n_iteracoes_dw": 0,
            "iteracoes_controle": 0,
            "clusters": [],
        }

    # Extrai subarrays para os clientes elegíveis (operação de indexação fancy numpy)
    pd_elegiveis = pd_arr[idx_elegiveis]
    score_elegiveis = score_arr[idx_elegiveis]
    delta_cap_elegiveis = delta_cap[idx_elegiveis]
    score_interno_elegiveis = score_interno[idx_elegiveis]
    renda_elegiveis = renda[idx_elegiveis]
    fx_idade_elegiveis = fx_idade[idx_elegiveis]

    # Calcula os coeficientes do LP: c_i = p_contrato_i * (receita_unitaria - PD_i * LGD)
    c = calcular_c(pd_elegiveis, score_elegiveis, score_min, score_max)

    # Calcula os tetos individuais: u_i = min(delta_cap_i * mult_risco(PD_i), 25000)
    u = calcular_limites_superiores(delta_cap_elegiveis, pd_elegiveis)

    # Executa o DW com laço de controle físico
    l_final_elegiveis, val_otimo, iters_dw, iters_controle = _executar_dw_com_controle_fisico(
        c=c,
        u=u,
        pd_elegiveis=pd_elegiveis,
        volume_max=volume_max,
        rho=rho,
        base_inad_fisica=base_inad_fisica,
        base_inad_financeira=base_inad_financeira,
    )

    # Métricas da carteira final
    inad_fis_final = calcular_inadimplencia_fisica(pd_elegiveis, l_final_elegiveis, rho)
    n_aprovados = int((l_final_elegiveis >= 200.0).sum())
    volume_total = float(l_final_elegiveis.sum())

    # Clusterização: apenas para o relatório de segmentos.
    # Os IDs de cluster NÃO entram no DW — servem só para agregar o output.
    ids_cluster = construir_ids_cluster(score_interno_elegiveis, renda_elegiveis, fx_idade_elegiveis)
    resumo_clusters = _resumo_clusters(ids_cluster, l_final_elegiveis)

    return {
        "status": "concluido",
        "task_id": self.request.id,
        "valor_otimo": float(val_otimo),
        "volume_total": volume_total,
        "inad_fisica": inad_fis_final,
        "inad_fisica_ok": bool(inad_fis_final <= base_inad_fisica + 1e-12),
        "base_inad_fisica": base_inad_fisica,
        "n_clientes_total": n_total,
        "n_clientes_elegiveis": n_elegiveis,
        "n_clientes_aprovados": n_aprovados,
        "n_clusters": len(resumo_clusters),
        "n_iteracoes_dw": iters_dw,
        "iteracoes_controle": iters_controle,
        "clusters": resumo_clusters,
    }
