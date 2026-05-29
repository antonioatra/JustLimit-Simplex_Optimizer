"""Aggregate metric calculations for the simulation module.

Called by the optimization worker after results are saved.
All input lists must be parallel (same index = same client).
"""

import json
from typing import Any, Dict, List, Optional


INTERCHANGE = 0.0175


def _safe_div(numerator: float, denominator: float, default: float = 0.0) -> float:
    return numerator / denominator if denominator != 0 else default


def calculate_aggregate_metrics(
    rows: List[Dict[str, Any]],
    results: List[Dict[str, Any]],
    lgd: float,
    taxa_uso: float,
    tempo_medio_meses: int = 1,
) -> Dict[str, float]:
    """Compute all summary cards from dataset rows and optimization results.

    rows    - list of dicts with raw CSV fields
    results - list of dicts: {token, novo_limite, decisao} from the optimizer
    """
    result_by_token = {r["token"]: r for r in results}

    publico_elegivel = 0
    limite_total_novo = 0.0
    limite_total_atual = 0.0
    receita_total = 0.0
    perda_total = 0.0
    pd_sum_weighted = 0.0
    pd_sum_simples = 0.0

    baseline_limite_total = 0.0
    baseline_receita = 0.0
    baseline_perda = 0.0
    baseline_pd_sum = 0.0

    for row in rows:
        token = str(row.get("token") or "")
        pd = float(row.get("pd_produto") or 0.0)
        limite_atual = float(row.get("limite_ofertado") or 0.0)

        # Baseline (sem otimizacao)
        baseline_limite_total += limite_atual
        baseline_receita += limite_atual * taxa_uso * INTERCHANGE * tempo_medio_meses
        baseline_perda += limite_atual * pd * lgd
        baseline_pd_sum += pd

        result = result_by_token.get(token)
        if result is None:
            continue

        novo_limite = float(result.get("novo_limite") or 0.0)
        if novo_limite > 0:
            publico_elegivel += 1

        limite_total_novo += novo_limite
        receita_total += novo_limite * taxa_uso * INTERCHANGE * tempo_medio_meses
        perda_total += novo_limite * pd * lgd
        pd_sum_weighted += pd * novo_limite
        pd_sum_simples += pd

    n = len(rows)
    n_com_limite = publico_elegivel or 1

    return {
        "publico_elegivel": publico_elegivel,
        "limite_total": limite_total_novo,
        "limite_medio_novo": _safe_div(limite_total_novo, n_com_limite),
        "limite_medio_atual": _safe_div(baseline_limite_total, n or 1),
        "receita_projetada": receita_total,
        "perda_esperada": perda_total,
        "rentabilidade_esperada": receita_total - perda_total,
        "inadimplencia_fisica": _safe_div(pd_sum_simples, n or 1),
        "inadimplencia_financeira": _safe_div(pd_sum_weighted, limite_total_novo),
        "baseline_limite_total": baseline_limite_total,
        "baseline_limite_medio": _safe_div(baseline_limite_total, n or 1),
        "baseline_receita": baseline_receita,
        "baseline_perda": baseline_perda,
        "baseline_inadimplencia_fisica": _safe_div(baseline_pd_sum, n or 1),
        "baseline_inadimplencia_financeira": _safe_div(
            sum(float(r.get("pd_produto") or 0) * float(r.get("limite_ofertado") or 0) for r in rows),
            baseline_limite_total,
        ),
    }


def calculate_distributions(
    rows: List[Dict[str, Any]],
    results: List[Dict[str, Any]],
    lgd: float,
    taxa_uso: float,
    tempo_medio_meses: int = 1,
) -> Dict[str, List[Dict[str, Any]]]:
    """Compute bucket distributions for each dimension."""
    result_by_token = {r["token"]: r for r in results}

    def _make_bucket(label: str, items: List[Dict[str, Any]]) -> Dict[str, Any]:
        novo_limites = [
            float((result_by_token.get(str(i.get("token") or "")) or {}).get("novo_limite") or 0)
            for i in items
        ]
        count = len(items)
        limite_sum = sum(novo_limites)
        return {
            "label": label,
            "count": count,
            "limite_medio": _safe_div(limite_sum, count),
            "receita": limite_sum * taxa_uso * INTERCHANGE * tempo_medio_meses,
        }

    # Group by renda
    renda_buckets: Dict[str, List] = {}
    risco_buckets: Dict[str, List] = {}
    safra_buckets: Dict[str, List] = {}
    decisao_buckets: Dict[str, List] = {}

    for row in rows:
        token = str(row.get("token") or "")
        renda = float(row.get("renda_estimada") or 0)
        pd = float(row.get("pd_produto") or 0)
        safra = str(row.get("safra_ref_uso") or "Desconhecida")
        result = result_by_token.get(token)
        decisao = str((result or {}).get("decisao") or "SEM_RESULTADO")

        # renda faixa
        if renda < 2000:
            renda_key = "< 2k"
        elif renda < 5000:
            renda_key = "2k–5k"
        elif renda < 10000:
            renda_key = "5k–10k"
        else:
            renda_key = "> 10k"
        renda_buckets.setdefault(renda_key, []).append(row)

        # risco faixa por pd
        if pd < 0.05:
            risco_key = "Baixo"
        elif pd < 0.15:
            risco_key = "Médio"
        else:
            risco_key = "Alto"
        risco_buckets.setdefault(risco_key, []).append(row)

        safra_buckets.setdefault(safra, []).append(row)
        decisao_buckets.setdefault(decisao, []).append(row)

    def _build(buckets: Dict[str, list]) -> List[Dict]:
        return [_make_bucket(k, v) for k, v in sorted(buckets.items())]

    return {
        "renda": _build(renda_buckets),
        "risco": _build(risco_buckets),
        "safra": _build(safra_buckets),
        "decisao": _build(decisao_buckets),
    }


def calculate_risk_return_points(
    rows: List[Dict[str, Any]],
    results: List[Dict[str, Any]],
    lgd: float,
    taxa_uso: float,
    tempo_medio_meses: int = 1,
) -> List[Dict[str, Any]]:
    """Group clients into decils by pd_produto and return risk-return pairs."""
    result_by_token = {r["token"]: r for r in results}

    sorted_rows = sorted(rows, key=lambda r: float(r.get("pd_produto") or 0))
    n = len(sorted_rows)
    if n == 0:
        return []

    decil_size = max(1, n // 10)
    points = []
    for i in range(0, n, decil_size):
        chunk = sorted_rows[i: i + decil_size]
        decil_num = i // decil_size + 1
        pd_values = [float(r.get("pd_produto") or 0) for r in chunk]
        novo_limites = [
            float((result_by_token.get(str(r.get("token") or "")) or {}).get("novo_limite") or 0)
            for r in chunk
        ]
        receita = sum(l * taxa_uso * INTERCHANGE * tempo_medio_meses for l in novo_limites)
        perda = sum(novo_limites[j] * pd_values[j] * lgd for j in range(len(chunk)))
        rentabilidade = receita - perda
        points.append({
            "pd_medio": sum(pd_values) / len(pd_values),
            "rentabilidade": rentabilidade,
            "decil": str(decil_num),
            "client_count": len(chunk),
        })

    return points


def calculate_cluster_impact(
    rows: List[Dict[str, Any]],
    results: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Return per-decil impact metrics comparing baseline vs optimized limits."""
    result_by_token = {r["token"]: r for r in results}

    sorted_rows = sorted(rows, key=lambda r: float(r.get("pd_produto") or 0))
    n = len(sorted_rows)
    if n == 0:
        return []

    decil_size = max(1, n // 10)
    clusters = []
    for i in range(0, n, decil_size):
        chunk = sorted_rows[i: i + decil_size]
        decil_num = i // decil_size + 1

        limite_atuais = [float(r.get("limite_ofertado") or 0) for r in chunk]
        novo_limites = [
            float((result_by_token.get(str(r.get("token") or "")) or {}).get("novo_limite") or 0)
            for r in chunk
        ]
        pd_values = [float(r.get("pd_produto") or 0) for r in chunk]

        count = len(chunk)
        media_atual = sum(limite_atuais) / count
        media_novo = sum(novo_limites) / count
        variacao = _safe_div(media_novo - media_atual, media_atual)
        inadimplencia = sum(pd_values) / count

        clusters.append({
            "decil": f"D{decil_num}",
            "client_count": count,
            "limite_medio_atual": media_atual,
            "limite_medio_novo": media_novo,
            "variacao_percentual": variacao,
            "inadimplencia_media": inadimplencia,
        })

    return clusters
