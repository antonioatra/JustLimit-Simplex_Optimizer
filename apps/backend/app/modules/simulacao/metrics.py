"""Aggregate metric calculations for the simulation module.

Called by the optimization worker after results are saved. Cada calculador
recebe o dataset como DataFrame e o array ``novo_limite`` alinhado às linhas
(saída vetorizada do otimizador), e computa os agregados de forma vetorizada
(pandas/numpy). A ``decisao`` é derivada por comparação de ``novo_limite`` com a
coluna ``limite_ofertado`` (mesma regra de ``decision``), sem lista de dicts.
"""

from typing import Any, Dict, List

import numpy as np
import pandas as pd

from app.modules.otimizador.constraints import (
    LIMITE_MINIMO,
    RHO_INADIMPLENCIA,
    calcular_bases,
    calcular_inadimplencia_fisica,
    calcular_mascara_elegivel,
)


INTERCHANGE = 0.0175


def _safe_div(numerator: float, denominator: float, default: float = 0.0) -> float:
    return numerator / denominator if denominator != 0 else default


def _coluna_float(df: pd.DataFrame, coluna: str) -> np.ndarray:
    """Coluna como float64 com semântica de float(x or 0) (branco/NaN→0)."""
    if coluna not in df.columns:
        return np.zeros(len(df), dtype=np.float64)
    return pd.to_numeric(df[coluna], errors="coerce").fillna(0.0).to_numpy(dtype=np.float64)


def _novo_limite_arr(dataset_df: pd.DataFrame, novo_limite) -> np.ndarray:
    """Normaliza ``novo_limite`` para float64 alinhado às linhas do dataset."""
    arr = np.asarray(novo_limite, dtype=np.float64)
    if arr.shape[0] != len(dataset_df):
        raise ValueError(
            f"novo_limite ({arr.shape[0]}) desalinhado das linhas do dataset ({len(dataset_df)})"
        )
    return arr


def _decisao_arr(limite_atual: np.ndarray, novo_limite: np.ndarray) -> np.ndarray:
    """Decisão vetorizada (mesma regra de ``decision``): novo>atual AUMENTAR,
    novo<atual REDUZIR, senão MANTER."""
    return np.where(
        novo_limite > limite_atual, "AUMENTAR_LIMITE",
        np.where(novo_limite < limite_atual, "REDUZIR_LIMITE", "MANTER_LIMITE"),
    )


def calculate_aggregate_metrics(
    dataset_df: pd.DataFrame,
    novo_limite,
    lgd: float,
    taxa_uso: float,
    tempo_medio_meses: int = 1,
) -> Dict[str, float]:
    """Compute all summary cards from dataset rows and the optimized limits.

    Inadimplência segue a definição do modelo (constraints.py): a da carteira
    otimizada é ρ·média(PD) só entre aprovados; os baselines vêm do over30mob3
    histórico entre contratos ativos. ``publico_elegivel`` é quem passou nos
    filtros; ``limite_medio_novo`` é a média entre os aprovados.
    """
    pd_arr = _coluna_float(dataset_df, "pd_produto")
    limite_atual = _coluna_float(dataset_df, "limite_ofertado")
    flag_filtros = _coluna_float(dataset_df, "flag_filtros")
    flag_contrato = _coluna_float(dataset_df, "flag_contrato")
    over30 = _coluna_float(dataset_df, "over30mob3")
    delta_cap = _coluna_float(dataset_df, "delta_capacidade_pagamento")
    novo_limite = _novo_limite_arr(dataset_df, novo_limite)

    n = len(dataset_df)
    aprovados = novo_limite >= LIMITE_MINIMO
    n_aprovados = int(aprovados.sum())
    n_elegiveis = int(calcular_mascara_elegivel(flag_filtros, delta_cap).sum())

    baseline_limite_total = float(limite_atual.sum())
    baseline_receita = float((limite_atual * taxa_uso * INTERCHANGE * tempo_medio_meses).sum())
    baseline_perda = float((limite_atual * pd_arr * lgd).sum())

    limite_total_novo = float(novo_limite.sum())
    receita_total = float((novo_limite * taxa_uso * INTERCHANGE * tempo_medio_meses).sum())
    perda_total = float((novo_limite * pd_arr * lgd).sum())

    # Inadimplência da carteira otimizada: só aprovados, escala ρ (igual ao solver).
    inad_fisica = calcular_inadimplencia_fisica(pd_arr, novo_limite, RHO_INADIMPLENCIA)
    soma_aprovados = float(novo_limite[aprovados].sum())
    inad_financeira = RHO_INADIMPLENCIA * _safe_div(
        float((pd_arr[aprovados] * novo_limite[aprovados]).sum()), soma_aprovados
    )

    # Baselines históricos: over30mob3 entre contratos ativos (flag_contrato==1).
    try:
        bases = calcular_bases(flag_contrato.astype(np.int64), over30, limite_atual)
        base_inad_fisica = bases["base_inad_fisica"]
        base_inad_financeira = bases["base_inad_financeira"]
    except ValueError:
        base_inad_fisica = 0.0
        base_inad_financeira = 0.0

    return {
        "publico_elegivel": n_elegiveis,
        "limite_total": limite_total_novo,
        "limite_medio_novo": _safe_div(limite_total_novo, n_aprovados or 1),
        "limite_medio_atual": _safe_div(baseline_limite_total, n or 1),
        "receita_projetada": receita_total,
        "perda_esperada": perda_total,
        "rentabilidade_esperada": receita_total - perda_total,
        "inadimplencia_fisica": inad_fisica,
        "inadimplencia_financeira": inad_financeira,
        "baseline_limite_total": baseline_limite_total,
        "baseline_limite_medio": _safe_div(baseline_limite_total, n or 1),
        "baseline_receita": baseline_receita,
        "baseline_perda": baseline_perda,
        "baseline_inadimplencia_fisica": base_inad_fisica,
        "baseline_inadimplencia_financeira": base_inad_financeira,
    }


def calculate_distributions(
    dataset_df: pd.DataFrame,
    novo_limite,
    lgd: float,
    taxa_uso: float,
    tempo_medio_meses: int = 1,
) -> Dict[str, List[Dict[str, Any]]]:
    """Compute bucket distributions for each dimension."""
    renda = _coluna_float(dataset_df, "renda_estimada")
    pd_arr = _coluna_float(dataset_df, "pd_produto")
    limite_atual = _coluna_float(dataset_df, "limite_ofertado")
    novo_limite = _novo_limite_arr(dataset_df, novo_limite)

    if "safra_ref_uso" in dataset_df.columns:
        serie = dataset_df["safra_ref_uso"]
        em_branco = serie.isna() | (serie.astype(str) == "")
        safra = serie.astype(str).mask(em_branco, "Desconhecida").to_numpy()
    else:
        safra = np.full(len(dataset_df), "Desconhecida", dtype=object)

    decisao = _decisao_arr(limite_atual, novo_limite)

    renda_key = np.where(
        renda < 2000, "< 2k",
        np.where(renda < 5000, "2k–5k", np.where(renda < 10000, "5k–10k", "> 10k")),
    )
    risco_key = np.where(pd_arr < 0.05, "Baixo", np.where(pd_arr < 0.15, "Médio", "Alto"))

    def _build(chaves) -> List[Dict[str, Any]]:
        agg = (
            pd.DataFrame({"chave": chaves, "novo_limite": novo_limite})
            .groupby("chave", sort=True)["novo_limite"]
            .agg(["size", "sum"])
        )
        buckets = []
        for chave, linha in agg.iterrows():
            count = int(linha["size"])
            limite_sum = float(linha["sum"])
            buckets.append({
                "label": chave,
                "count": count,
                "limite_medio": _safe_div(limite_sum, count),
                "receita": limite_sum * taxa_uso * INTERCHANGE * tempo_medio_meses,
            })
        return buckets

    return {
        "renda": _build(renda_key),
        "risco": _build(risco_key),
        "safra": _build(safra),
        "decisao": _build(decisao),
    }


def calculate_risk_return_points(
    dataset_df: pd.DataFrame,
    novo_limite,
    lgd: float,
    taxa_uso: float,
    tempo_medio_meses: int = 1,
) -> List[Dict[str, Any]]:
    """Group clients into decils by pd_produto and return risk-return pairs."""
    n = len(dataset_df)
    if n == 0:
        return []

    pd_arr = _coluna_float(dataset_df, "pd_produto")
    novo_limite = _novo_limite_arr(dataset_df, novo_limite)

    ordem = np.argsort(pd_arr, kind="stable")
    pd_ord = pd_arr[ordem]
    nl_ord = novo_limite[ordem]

    decil_size = max(1, n // 10)
    points = []
    for i in range(0, n, decil_size):
        sl = slice(i, i + decil_size)
        pd_values = pd_ord[sl].tolist()
        nl_values = nl_ord[sl].tolist()
        decil_num = i // decil_size + 1
        receita = sum(l * taxa_uso * INTERCHANGE * tempo_medio_meses for l in nl_values)
        perda = sum(nl_values[j] * pd_values[j] * lgd for j in range(len(pd_values)))
        points.append({
            "pd_medio": sum(pd_values) / len(pd_values),
            "rentabilidade": receita - perda,
            "decil": str(decil_num),
            "client_count": len(pd_values),
        })

    return points


def calculate_cluster_impact(
    dataset_df: pd.DataFrame,
    novo_limite,
) -> List[Dict[str, Any]]:
    """Return per-decil impact metrics comparing baseline vs optimized limits."""
    n = len(dataset_df)
    if n == 0:
        return []

    pd_arr = _coluna_float(dataset_df, "pd_produto")
    limite_atual = _coluna_float(dataset_df, "limite_ofertado")
    novo_limite = _novo_limite_arr(dataset_df, novo_limite)

    ordem = np.argsort(pd_arr, kind="stable")
    pd_ord = pd_arr[ordem]
    atual_ord = limite_atual[ordem]
    nl_ord = novo_limite[ordem]

    decil_size = max(1, n // 10)
    clusters = []
    for i in range(0, n, decil_size):
        sl = slice(i, i + decil_size)
        limite_atuais = atual_ord[sl].tolist()
        novo_limites = nl_ord[sl].tolist()
        pd_values = pd_ord[sl].tolist()
        decil_num = i // decil_size + 1

        count = len(pd_values)
        media_atual = sum(limite_atuais) / count
        media_novo = sum(novo_limites) / count
        variacao = _safe_div(media_novo - media_atual, media_atual)
        # Inadimplência física do decil: ρ·média(PD), mesma escala dos cards e do modelo.
        inadimplencia = RHO_INADIMPLENCIA * (sum(pd_values) / count)

        clusters.append({
            "decil": f"D{decil_num}",
            "client_count": count,
            "limite_medio_atual": media_atual,
            "limite_medio_novo": media_novo,
            "variacao_percentual": variacao,
            "inadimplencia_media": inadimplencia,
        })

    return clusters
