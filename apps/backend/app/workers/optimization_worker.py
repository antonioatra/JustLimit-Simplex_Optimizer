"""Worker de otimização: PL de Dantzig-Wolfe executado como tarefa Celery.

Payload esperado
----------------
{
    "file_path": str,               # caminho para o arquivo .parquet de entrada
    "volume_max": float,            # orçamento global de volume de crédito (padrão 10 000)
    "rho_inadimplencia": float,     # ρ para escalonamento de PD (padrão 0.25)
}

Dict retornado (armazenado no backend de resultados do Celery)
--------------------------------------------------------------
{
    "status": "concluido" | "erro",
    "task_id": str,
    "valor_otimo": float,
    "volume_total": float,
    "inad_fisica": float,
    "inad_fisica_ok": bool,
    "base_inad_fisica": float,
    "n_clientes_total": int,
    "n_clientes_elegiveis": int,
    "n_clientes_aprovados": int,
    "n_clusters": int,
    "n_iteracoes_dw": int,
    "iteracoes_controle": int,
    "clusters": [ {cluster_id, n_clientes, n_aprovados, volume, limite_medio}, ... ],
}
"""

from typing import Any, Dict

import numpy as np
import pandas as pd

from app.core.celery_app import celery_app
from app.modules.otimizador.clustering import construir_ids_cluster
from app.modules.otimizador.constraints import (
    RHO_INADIMPLENCIA,
    calcular_bases,
    calcular_mascara_elegivel,
    calcular_inadimplencia_fisica,
    calcular_limites_superiores,
    pos_processar_limites,
)
from app.modules.otimizador.dantzig_wolfe import resolver as dw_resolver
from app.modules.otimizador.objective import calcular_c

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
) -> tuple:
    """Executa o DW com o laço de ajuste de inadimplência física.

    Se a taxa de inadimplência física pós-arredondamento exceder a base histórica,
    o RHS de risco financeiro (base_inad_financeira) é reduzido em passos de 0.01 e o
    PL é re-resolvido até que a restrição seja satisfeita ou o RHS chegue a 0.

    Retorna (l_final, val_otimo, iters_dw, iters_controle).
    """
    passo = min(0.01, base_inad_financeira) if base_inad_financeira > 0 else 0.0
    rhs_inad_financeira_atual = base_inad_financeira
    iters_controle = 0

    while True:
        coef_risco = rho * pd_elegiveis - rhs_inad_financeira_atual
        l_continuo, val_otimo, iters_dw = dw_resolver(c, u, coef_risco, volume_max)
        l_final = pos_processar_limites(l_continuo)

        inad_fis = calcular_inadimplencia_fisica(pd_elegiveis, l_final, rho)
        if inad_fis <= base_inad_fisica + 1e-12 or passo == 0.0 or rhs_inad_financeira_atual <= 0.0:
            return l_final, val_otimo, iters_dw, iters_controle

        iters_controle += 1
        rhs_inad_financeira_atual = max(0.0, rhs_inad_financeira_atual - passo)


@celery_app.task(
    bind=True,
    name="workers.optimization.process_simulation_requested",
)
def process_simulation_requested(self, payload: Dict[str, Any]) -> Dict[str, Any]:
    caminho_arquivo: str = payload["file_path"]
    volume_max: float = float(payload.get("volume_max", 10_000.0))
    rho: float = float(payload.get("rho_inadimplencia", RHO_INADIMPLENCIA))

    df = _carregar_dados(caminho_arquivo)
    n_total = len(df)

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

    # Intervalo global de score para normalização de p_contrato (dataset completo, não apenas elegíveis)
    score_min = float(score_arr.min())
    score_max = float(score_arr.max())

    bases = calcular_bases(flag_contrato, over30, limite_ofertado)
    base_inad_fisica = bases["base_inad_fisica"]
    base_inad_financeira = bases["base_inad_financeira"]

    elegiveis = calcular_mascara_elegivel(flag_filtros, delta_cap)
    idx_elegiveis = np.where(elegiveis)[0]
    n_elegiveis = int(idx_elegiveis.size)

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

    pd_elegiveis = pd_arr[idx_elegiveis]
    score_elegiveis = score_arr[idx_elegiveis]
    delta_cap_elegiveis = delta_cap[idx_elegiveis]
    score_interno_elegiveis = score_interno[idx_elegiveis]
    renda_elegiveis = renda[idx_elegiveis]
    fx_idade_elegiveis = fx_idade[idx_elegiveis]

    c = calcular_c(pd_elegiveis, score_elegiveis, score_min, score_max)
    u = calcular_limites_superiores(delta_cap_elegiveis, pd_elegiveis)

    l_final_elegiveis, val_otimo, iters_dw, iters_controle = _executar_dw_com_controle_fisico(
        c=c,
        u=u,
        pd_elegiveis=pd_elegiveis,
        volume_max=volume_max,
        rho=rho,
        base_inad_fisica=base_inad_fisica,
        base_inad_financeira=base_inad_financeira,
    )

    inad_fis_final = calcular_inadimplencia_fisica(pd_elegiveis, l_final_elegiveis, rho)
    n_aprovados = int((l_final_elegiveis >= 200.0).sum())
    volume_total = float(l_final_elegiveis.sum())

    # Atribuição de clusters — apenas para relatório, não utilizado no DW
    ids_cluster = construir_ids_cluster(score_interno_elegiveis, renda_elegiveis, fx_idade_elegiveis)
    clusters_unicos = np.unique(ids_cluster)

    resumo_clusters = []
    for cid in clusters_unicos:
        mascara_c = ids_cluster == cid
        l_c = l_final_elegiveis[mascara_c]
        n_aprov_c = int((l_c >= 200.0).sum())
        limites_aprovados = l_c[l_c >= 200.0]
        resumo_clusters.append(
            {
                "cluster_id": str(cid),
                "n_clientes": int(mascara_c.sum()),
                "n_aprovados": n_aprov_c,
                "volume": float(l_c.sum()),
                "limite_medio": float(limites_aprovados.mean()) if n_aprov_c > 0 else 0.0,
            }
        )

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
        "n_clusters": int(clusters_unicos.size),
        "n_iteracoes_dw": iters_dw,
        "iteracoes_controle": iters_controle,
        "clusters": resumo_clusters,
    }
