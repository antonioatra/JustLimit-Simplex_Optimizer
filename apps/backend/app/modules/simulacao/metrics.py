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
    """Coluna como float64 com semântica de float(x or 0) (branco/NaN→0).

    Coluna já numérica (caso do .parquet e do CSV via DuckDB) dispensa pd.to_numeric:
    materializa em float64 (NA→NaN) e zera os NaN, mantendo ``inf`` intacto como
    fillna(0.0). Object/string caem no caminho coercivo original.
    """
    if coluna not in df.columns:
        return np.zeros(len(df), dtype=np.float64)
    serie = df[coluna]
    if pd.api.types.is_numeric_dtype(serie.dtype) and not pd.api.types.is_bool_dtype(serie.dtype):
        arr = serie.to_numpy(dtype=np.float64, na_value=np.nan)
        return np.where(np.isnan(arr), 0.0, arr)
    return pd.to_numeric(serie, errors="coerce").fillna(0.0).to_numpy(dtype=np.float64)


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
    limite_minimo: float = LIMITE_MINIMO,
) -> Dict[str, List[Dict[str, Any]]]:
    """Compute bucket distributions for each dimension."""
    renda = _coluna_float(dataset_df, "renda_estimada")
    pd_arr = _coluna_float(dataset_df, "pd_produto")
    limite_atual = _coluna_float(dataset_df, "limite_ofertado")
    novo_limite = _novo_limite_arr(dataset_df, novo_limite)
    aprovado = (novo_limite >= limite_minimo).astype(np.float64)

    def _build(
        codigos: np.ndarray,
        rotulos: List[str],
        valor_medio: np.ndarray = None,
    ) -> List[Dict[str, Any]]:
        """Agrega por código inteiro com np.bincount (O(N), sem groupby de strings).

        ``np.bincount`` acumula os pesos na ordem crescente das linhas — idêntico ao
        ``groupby(...).sum()`` —, então as somas float batem bit a bit. Só entram os
        grupos não-vazios e a ordem final é por rótulo (igual a ``sort=True``).
        ``valor_medio`` pondera o ``limite_medio`` (default = ``novo_limite``); a
        ``receita`` segue sempre baseada em ``novo_limite``.
        """
        if valor_medio is None:
            valor_medio = novo_limite
        k = len(rotulos)
        counts = np.bincount(codigos, minlength=k)
        soma_valor = np.bincount(codigos, weights=valor_medio, minlength=k)
        soma_receita = soma_valor if valor_medio is novo_limite else np.bincount(codigos, weights=novo_limite, minlength=k)
        soma_aprov = np.bincount(codigos, weights=aprovado, minlength=k)
        buckets = []
        for code in range(k):
            count = int(counts[code])
            if count == 0:
                continue
            buckets.append({
                "label": rotulos[code],
                "count": count,
                "aprovados": int(round(float(soma_aprov[code]))),
                "limite_medio": _safe_div(float(soma_valor[code]), count),
                "receita": float(soma_receita[code]) * taxa_uso * INTERCHANGE * tempo_medio_meses,
            })
        buckets.sort(key=lambda b: b["label"])
        return buckets

    renda_cod = np.where(
        renda < 2000, 0, np.where(renda < 5000, 1, np.where(renda < 10000, 2, 3))
    ).astype(np.intp)
    risco_cod = np.where(pd_arr < 0.05, 0, np.where(pd_arr < 0.15, 1, 2)).astype(np.intp)
    decisao_cod = np.where(
        novo_limite > limite_atual, 0, np.where(novo_limite < limite_atual, 1, 2)
    ).astype(np.intp)

    edges_limite = [200.0, 500.0, 1000.0, 2000.0, 5000.0]
    rotulos_limite = ["0–200", "200–500", "500–1k", "1k–2k", "2k–5k", ">5k"]
    limite_atual_cod = np.digitize(limite_atual, edges_limite, right=False).astype(np.intp)
    limite_novo_cod = np.digitize(novo_limite, edges_limite, right=False).astype(np.intp)

    if "safra_ref_uso" in dataset_df.columns:
        serie = dataset_df["safra_ref_uso"]
        em_branco = serie.isna() | (serie.astype(str) == "")
        safra = serie.astype(str).mask(em_branco, "Desconhecida").to_numpy()
    else:
        safra = np.full(len(dataset_df), "Desconhecida", dtype=object)
    safra_cod, safra_rotulos = pd.factorize(safra)

    return {
        "renda": _build(renda_cod, ["< 2k", "2k–5k", "5k–10k", "> 10k"]),
        "risco": _build(risco_cod, ["Baixo", "Médio", "Alto"]),
        "safra": _build(safra_cod.astype(np.intp), list(safra_rotulos)),
        "decisao": _build(
            decisao_cod, ["AUMENTAR_LIMITE", "REDUZIR_LIMITE", "MANTER_LIMITE"]
        ),
        "limite_atual": _build(limite_atual_cod, rotulos_limite, valor_medio=limite_atual),
        "limite_novo": _build(limite_novo_cod, rotulos_limite),
    }


def calculate_risk_return_points(
    dataset_df: pd.DataFrame,
    novo_limite,
    lgd: float,
    taxa_uso: float,
    tempo_medio_meses: int = 1,
    ordem=None,
) -> List[Dict[str, Any]]:
    """Group clients into decils by pd_produto and return risk-return pairs.

    ``ordem`` (argsort estável de pd_produto) pode ser passado pronto pelo chamador
    para evitar reordenar 14,5M linhas de novo; se None, é calculado aqui.
    """
    n = len(dataset_df)
    if n == 0:
        return []

    pd_arr = _coluna_float(dataset_df, "pd_produto")
    novo_limite = _novo_limite_arr(dataset_df, novo_limite)

    if ordem is None:
        ordem = np.argsort(pd_arr, kind="stable")
    pd_ord = pd_arr[ordem]
    nl_ord = novo_limite[ordem]

    decil_size = max(1, n // 10)
    inicios = np.arange(0, n, decil_size)
    counts = np.diff(np.append(inicios, n))

    receita_elem = nl_ord * taxa_uso * INTERCHANGE * tempo_medio_meses
    perda_elem = nl_ord * pd_ord * lgd
    receita_seg = np.add.reduceat(receita_elem, inicios)
    perda_seg = np.add.reduceat(perda_elem, inicios)
    pd_seg = np.add.reduceat(pd_ord, inicios)

    return [
        {
            "pd_medio": float(pd_seg[k]) / int(counts[k]),
            "rentabilidade": float(receita_seg[k]) - float(perda_seg[k]),
            "decil": str(k + 1),
            "client_count": int(counts[k]),
        }
        for k in range(len(inicios))
    ]


def calculate_cluster_impact(
    dataset_df: pd.DataFrame,
    novo_limite,
    ordem=None,
) -> List[Dict[str, Any]]:
    """Return per-decil impact metrics comparing baseline vs optimized limits.

    ``ordem`` (argsort estável de pd_produto) pode ser passado pronto pelo chamador
    para evitar reordenar 14,5M linhas de novo; se None, é calculado aqui.
    """
    n = len(dataset_df)
    if n == 0:
        return []

    pd_arr = _coluna_float(dataset_df, "pd_produto")
    limite_atual = _coluna_float(dataset_df, "limite_ofertado")
    novo_limite = _novo_limite_arr(dataset_df, novo_limite)

    if ordem is None:
        ordem = np.argsort(pd_arr, kind="stable")
    pd_ord = pd_arr[ordem]
    atual_ord = limite_atual[ordem]
    nl_ord = novo_limite[ordem]

    decil_size = max(1, n // 10)
    inicios = np.arange(0, n, decil_size)
    counts = np.diff(np.append(inicios, n))

    soma_atual = np.add.reduceat(atual_ord, inicios)
    soma_novo = np.add.reduceat(nl_ord, inicios)
    soma_pd = np.add.reduceat(pd_ord, inicios)

    clusters = []
    for k in range(len(inicios)):
        count = int(counts[k])
        media_atual = float(soma_atual[k]) / count
        media_novo = float(soma_novo[k]) / count
        variacao = _safe_div(media_novo - media_atual, media_atual)
        # Inadimplência física do decil: ρ·média(PD), mesma escala dos cards e do modelo.
        inadimplencia = RHO_INADIMPLENCIA * (float(soma_pd[k]) / count)

        clusters.append({
            "decil": f"D{k + 1}",
            "client_count": count,
            "limite_medio_atual": media_atual,
            "limite_medio_novo": media_novo,
            "variacao_percentual": variacao,
            "inadimplencia_media": inadimplencia,
        })

    return clusters
