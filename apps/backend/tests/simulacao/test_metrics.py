"""Unit tests for app/modules/simulacao/metrics.py."""

import pandas as pd

from app.modules.simulacao import metrics as _metrics
from app.modules.simulacao.metrics import (
    INTERCHANGE,
    _safe_div,
)


def _novo_limite(rows, results):
    """Array novo_limite alinhado às linhas, derivado de results por token (0 se ausente)."""
    por_token = {r["token"]: r for r in results}
    return [
        float((por_token.get(row.get("token")) or {}).get("novo_limite") or 0.0)
        for row in rows
    ]


def calculate_aggregate_metrics(rows, results, *args, **kwargs):
    return _metrics.calculate_aggregate_metrics(
        pd.DataFrame(rows), _novo_limite(rows, results), *args, **kwargs
    )


def calculate_distributions(rows, results, *args, **kwargs):
    return _metrics.calculate_distributions(
        pd.DataFrame(rows), _novo_limite(rows, results), *args, **kwargs
    )


def calculate_risk_return_points(rows, results, *args, **kwargs):
    return _metrics.calculate_risk_return_points(
        pd.DataFrame(rows), _novo_limite(rows, results), *args, **kwargs
    )


def calculate_cluster_impact(rows, results, *args, **kwargs):
    return _metrics.calculate_cluster_impact(
        pd.DataFrame(rows), _novo_limite(rows, results), *args, **kwargs
    )


# --------------------------------------------------------------------------- #
# _safe_div
# --------------------------------------------------------------------------- #


def test_safe_div_normal_division():
    assert _safe_div(10.0, 2.0) == 5.0


def test_safe_div_zero_denominator_returns_default():
    assert _safe_div(10.0, 0.0) == 0.0


def test_safe_div_zero_denominator_custom_default():
    assert _safe_div(10.0, 0.0, default=99.0) == 99.0


def test_safe_div_both_zero():
    assert _safe_div(0.0, 0.0) == 0.0


def test_safe_div_zero_numerator():
    assert _safe_div(0.0, 5.0) == 0.0


# --------------------------------------------------------------------------- #
# calculate_aggregate_metrics
# --------------------------------------------------------------------------- #


_ROWS = [{
    "token": "A", "pd_produto": 0.1, "limite_ofertado": 1000.0,
    "flag_filtros": 0, "delta_capacidade_pagamento": 500.0,
    "flag_contrato": 1, "over30mob3": 0.0,
}]
_RESULTS = [{"token": "A", "novo_limite": 1200.0, "decisao": "APROVADO"}]
_LGD = 0.5
_TAXA = 0.3


def test_aggregate_publico_elegivel():
    # Público elegível = quem passou nos filtros (flag_filtros==0 e delta_cap>0).
    m = calculate_aggregate_metrics(_ROWS, _RESULTS, _LGD, _TAXA)
    assert m["publico_elegivel"] == 1


def test_aggregate_limite_total():
    m = calculate_aggregate_metrics(_ROWS, _RESULTS, _LGD, _TAXA)
    assert m["limite_total"] == 1200.0


def test_aggregate_limite_medio_novo():
    m = calculate_aggregate_metrics(_ROWS, _RESULTS, _LGD, _TAXA)
    assert m["limite_medio_novo"] == 1200.0


def test_aggregate_receita_projetada():
    m = calculate_aggregate_metrics(_ROWS, _RESULTS, _LGD, _TAXA)
    expected = 1200.0 * _TAXA * INTERCHANGE
    assert abs(m["receita_projetada"] - expected) < 1e-9


def test_aggregate_perda_esperada():
    m = calculate_aggregate_metrics(_ROWS, _RESULTS, _LGD, _TAXA)
    expected = 1200.0 * 0.1 * _LGD
    assert abs(m["perda_esperada"] - expected) < 1e-9


def test_aggregate_rentabilidade_is_receita_minus_perda():
    m = calculate_aggregate_metrics(_ROWS, _RESULTS, _LGD, _TAXA)
    expected = m["receita_projetada"] - m["perda_esperada"]
    assert abs(m["rentabilidade_esperada"] - expected) < 1e-9


def test_aggregate_baseline_limite_total():
    m = calculate_aggregate_metrics(_ROWS, _RESULTS, _LGD, _TAXA)
    assert m["baseline_limite_total"] == 1000.0


def test_aggregate_baseline_receita():
    m = calculate_aggregate_metrics(_ROWS, _RESULTS, _LGD, _TAXA)
    expected = 1000.0 * _TAXA * INTERCHANGE
    assert abs(m["baseline_receita"] - expected) < 1e-9


def test_aggregate_baseline_perda():
    m = calculate_aggregate_metrics(_ROWS, _RESULTS, _LGD, _TAXA)
    expected = 1000.0 * 0.1 * _LGD
    assert abs(m["baseline_perda"] - expected) < 1e-9


def test_aggregate_inadimplencia_fisica():
    # ρ · média(PD entre aprovados) = 0.25 * 0.1.
    m = calculate_aggregate_metrics(_ROWS, _RESULTS, _LGD, _TAXA)
    assert abs(m["inadimplencia_fisica"] - 0.025) < 1e-9


def test_aggregate_inadimplencia_financeira():
    # ρ · Σ(pd·L)/Σ(L) entre aprovados = 0.25 * (0.1*1200/1200).
    m = calculate_aggregate_metrics(_ROWS, _RESULTS, _LGD, _TAXA)
    assert abs(m["inadimplencia_financeira"] - 0.025) < 1e-9


def test_aggregate_baseline_inadimplencia_usa_over30_entre_contratos():
    # base física = média(over30mob3) entre flag_contrato==1; base financeira ponderada por limite.
    rows = [
        {"token": "A", "pd_produto": 0.1, "limite_ofertado": 1000.0,
         "flag_contrato": 1, "over30mob3": 1.0},
        {"token": "B", "pd_produto": 0.2, "limite_ofertado": 3000.0,
         "flag_contrato": 1, "over30mob3": 0.0},
    ]
    results = [{"token": "A", "novo_limite": 0.0}, {"token": "B", "novo_limite": 0.0}]
    m = calculate_aggregate_metrics(rows, results, _LGD, _TAXA)
    assert abs(m["baseline_inadimplencia_fisica"] - 0.5) < 1e-9         # (1+0)/2
    assert abs(m["baseline_inadimplencia_financeira"] - 0.25) < 1e-9    # 1*1000/(1000+3000)


def test_aggregate_empty_rows_returns_zeros():
    m = calculate_aggregate_metrics([], [], _LGD, _TAXA)
    assert m["publico_elegivel"] == 0
    assert m["limite_total"] == 0.0
    assert m["receita_projetada"] == 0.0
    assert m["perda_esperada"] == 0.0


def test_aggregate_unmatched_result_token_da_limite_zero():
    # Token sem correspondência → novo_limite 0 → sem limite concedido.
    # A elegibilidade é por filtros (não por aprovação), então segue 1.
    results_wrong = [{"token": "UNKNOWN", "novo_limite": 9999.0}]
    m = calculate_aggregate_metrics(_ROWS, results_wrong, _LGD, _TAXA)
    assert m["limite_total"] == 0.0
    assert m["publico_elegivel"] == 1


def test_aggregate_zero_novo_limite_nao_e_aprovado():
    # novo_limite 0 = não aprovado: sem limite e média entre aprovados = 0;
    # mas o cliente continua elegível (passou nos filtros).
    results_zero = [{"token": "A", "novo_limite": 0.0, "decisao": "NEGADO"}]
    m = calculate_aggregate_metrics(_ROWS, results_zero, _LGD, _TAXA)
    assert m["limite_total"] == 0.0
    assert m["limite_medio_novo"] == 0.0
    assert m["publico_elegivel"] == 1


def test_aggregate_multiple_rows_sums_correctly():
    rows = [
        {"token": "A", "pd_produto": 0.1, "limite_ofertado": 1000.0,
         "flag_filtros": 0, "delta_capacidade_pagamento": 500.0},
        {"token": "B", "pd_produto": 0.2, "limite_ofertado": 2000.0,
         "flag_filtros": 0, "delta_capacidade_pagamento": 800.0},
    ]
    results = [
        {"token": "A", "novo_limite": 500.0},
        {"token": "B", "novo_limite": 1000.0},
    ]
    m = calculate_aggregate_metrics(rows, results, _LGD, _TAXA)
    assert m["publico_elegivel"] == 2
    assert m["limite_total"] == 1500.0
    assert m["baseline_limite_total"] == 3000.0


# --------------------------------------------------------------------------- #
# calculate_distributions
# --------------------------------------------------------------------------- #


_DIST_ROWS = [
    {"token": "low", "pd_produto": 0.03, "renda_estimada": 1500.0, "safra_ref_uso": "2024-01"},
    {"token": "med", "pd_produto": 0.08, "renda_estimada": 3000.0, "safra_ref_uso": "2024-01"},
    {"token": "high", "pd_produto": 0.20, "renda_estimada": 15000.0, "safra_ref_uso": "2024-02"},
]
_DIST_RESULTS = [
    {"token": "low", "novo_limite": 500.0, "decisao": "APROVADO"},
    {"token": "med", "novo_limite": 1000.0, "decisao": "APROVADO"},
    {"token": "high", "novo_limite": 2000.0, "decisao": "NEGADO"},
]


def test_distributions_renda_bucket_labels():
    dists = calculate_distributions(_DIST_ROWS, _DIST_RESULTS, _LGD, _TAXA)
    labels = {b["label"] for b in dists["renda"]}
    assert "< 2k" in labels
    assert "2k–5k" in labels
    assert "> 10k" in labels


def test_distributions_renda_bucket_counts():
    dists = calculate_distributions(_DIST_ROWS, _DIST_RESULTS, _LGD, _TAXA)
    by_label = {b["label"]: b for b in dists["renda"]}
    assert by_label["< 2k"]["count"] == 1
    assert by_label["2k–5k"]["count"] == 1
    assert by_label["> 10k"]["count"] == 1


def test_distributions_renda_limite_medio_calculation():
    dists = calculate_distributions(_DIST_ROWS, _DIST_RESULTS, _LGD, _TAXA)
    by_label = {b["label"]: b for b in dists["renda"]}
    assert by_label["< 2k"]["limite_medio"] == 500.0


def test_distributions_risco_bucket_labels():
    dists = calculate_distributions(_DIST_ROWS, _DIST_RESULTS, _LGD, _TAXA)
    labels = {b["label"] for b in dists["risco"]}
    assert "Baixo" in labels   # pd < 0.05
    assert "Médio" in labels   # 0.05 <= pd < 0.15
    assert "Alto" in labels    # pd >= 0.15


def test_distributions_safra_buckets():
    dists = calculate_distributions(_DIST_ROWS, _DIST_RESULTS, _LGD, _TAXA)
    labels = {b["label"] for b in dists["safra"]}
    assert "2024-01" in labels
    assert "2024-02" in labels


def test_distributions_safra_2024_01_has_two_clients():
    dists = calculate_distributions(_DIST_ROWS, _DIST_RESULTS, _LGD, _TAXA)
    by_label = {b["label"]: b for b in dists["safra"]}
    assert by_label["2024-01"]["count"] == 2


def test_distributions_decisao_buckets():
    # decisao derivada de novo_limite vs limite_ofertado (ausente → 0):
    # novo_limite > 0 para os três → AUMENTAR_LIMITE.
    dists = calculate_distributions(_DIST_ROWS, _DIST_RESULTS, _LGD, _TAXA)
    labels = {b["label"] for b in dists["decisao"]}
    assert "AUMENTAR_LIMITE" in labels


def test_distributions_decisao_reduzir_e_manter():
    rows = [
        {"token": "aumenta", "pd_produto": 0.1, "renda_estimada": 5000.0, "safra_ref_uso": "2024-01", "limite_ofertado": 1000.0},
        {"token": "reduz", "pd_produto": 0.1, "renda_estimada": 5000.0, "safra_ref_uso": "2024-01", "limite_ofertado": 1000.0},
        {"token": "mantem", "pd_produto": 0.1, "renda_estimada": 5000.0, "safra_ref_uso": "2024-01", "limite_ofertado": 1000.0},
    ]
    results = [
        {"token": "aumenta", "novo_limite": 1500.0},
        {"token": "reduz", "novo_limite": 500.0},
        {"token": "mantem", "novo_limite": 1000.0},
    ]
    dists = calculate_distributions(rows, results, _LGD, _TAXA)
    labels = {b["label"] for b in dists["decisao"]}
    assert "AUMENTAR_LIMITE" in labels
    assert "REDUZIR_LIMITE" in labels
    assert "MANTER_LIMITE" in labels


def test_distributions_row_without_result_is_manter():
    # Sem resultado → novo_limite=0; limite_ofertado ausente → 0; 0 == 0 → MANTER_LIMITE.
    rows = [{"token": "X", "pd_produto": 0.1, "renda_estimada": 5000.0, "safra_ref_uso": "2024-01"}]
    dists = calculate_distributions(rows, [], _LGD, _TAXA)
    labels = {b["label"] for b in dists["decisao"]}
    assert "MANTER_LIMITE" in labels


def test_distributions_inclui_dimensoes_de_limite():
    dists = calculate_distributions(_DIST_ROWS, _DIST_RESULTS, _LGD, _TAXA)
    assert "limite_atual" in dists
    assert "limite_novo" in dists


def test_distributions_buckets_tem_campo_aprovados():
    dists = calculate_distributions(_DIST_ROWS, _DIST_RESULTS, _LGD, _TAXA)
    for dimensao in ("renda", "risco", "safra", "decisao", "limite_atual", "limite_novo"):
        assert all("aprovados" in b for b in dists[dimensao])


def test_distributions_limite_novo_faixa_por_novo_limite():
    # novo_limite: low=500 -> "500–1k", med=1000 -> "1k–2k", high=2000 -> "2k–5k"
    dists = calculate_distributions(_DIST_ROWS, _DIST_RESULTS, _LGD, _TAXA)
    by_label = {b["label"]: b for b in dists["limite_novo"]}
    assert by_label["500–1k"]["count"] == 1
    assert by_label["1k–2k"]["count"] == 1
    assert by_label["2k–5k"]["count"] == 1


def test_distributions_limite_novo_aprovados_acima_do_minimo():
    # default limite_minimo (LIMITE_MINIMO=200); 500/1000/2000 todos aprovados
    dists = calculate_distributions(_DIST_ROWS, _DIST_RESULTS, _LGD, _TAXA)
    by_label = {b["label"]: b for b in dists["limite_novo"]}
    assert by_label["500–1k"]["aprovados"] == 1


def test_distributions_limite_novo_abaixo_do_minimo_nao_aprovado():
    rows = [{"token": "baixo", "pd_produto": 0.1, "renda_estimada": 3000.0, "safra_ref_uso": "2024-01"}]
    results = [{"token": "baixo", "novo_limite": 100.0}]
    dists = calculate_distributions(rows, results, _LGD, _TAXA, limite_minimo=200.0)
    by_label = {b["label"]: b for b in dists["limite_novo"]}
    assert by_label["0–200"]["count"] == 1
    assert by_label["0–200"]["aprovados"] == 0


def test_distributions_limite_fronteira_no_edge_vai_para_faixa_superior():
    # valor exatamente igual a um edge (200) cai na faixa "200–500", não em "0–200"
    rows = [{"token": "edge", "pd_produto": 0.1, "renda_estimada": 3000.0, "safra_ref_uso": "2024-01"}]
    results = [{"token": "edge", "novo_limite": 200.0}]
    dists = calculate_distributions(rows, results, _LGD, _TAXA)
    labels = {b["label"] for b in dists["limite_novo"]}
    assert "200–500" in labels
    assert "0–200" not in labels


def test_distributions_limite_atual_usa_limite_ofertado_no_limite_medio():
    rows = [{"token": "a", "pd_produto": 0.1, "renda_estimada": 3000.0, "safra_ref_uso": "2024-01", "limite_ofertado": 1500.0}]
    results = [{"token": "a", "novo_limite": 800.0}]
    dists = calculate_distributions(rows, results, _LGD, _TAXA)
    by_label = {b["label"]: b for b in dists["limite_atual"]}
    assert by_label["1k–2k"]["count"] == 1
    assert by_label["1k–2k"]["limite_medio"] == 1500.0  # média do ofertado, não do novo (800)


def test_distributions_limite_novo_bucket_misto_conta_so_aprovados():
    # Dois clientes na MESMA faixa "500–1k", mas só um acima do limite_minimo.
    rows = [
        {"token": "ok", "pd_produto": 0.1, "renda_estimada": 3000.0, "safra_ref_uso": "2024-01"},
        {"token": "ruim", "pd_produto": 0.1, "renda_estimada": 3000.0, "safra_ref_uso": "2024-01"},
    ]
    results = [
        {"token": "ok", "novo_limite": 800.0},
        {"token": "ruim", "novo_limite": 600.0},
    ]
    dists = calculate_distributions(rows, results, _LGD, _TAXA, limite_minimo=700.0)
    by_label = {b["label"]: b for b in dists["limite_novo"]}
    assert by_label["500–1k"]["count"] == 2
    assert by_label["500–1k"]["aprovados"] == 1


# --------------------------------------------------------------------------- #
# calculate_risk_return_points
# --------------------------------------------------------------------------- #


_RR_ROWS = [
    {"token": "A", "pd_produto": 0.05},
    {"token": "B", "pd_produto": 0.10},
]
_RR_RESULTS = [
    {"token": "A", "novo_limite": 1000.0},
    {"token": "B", "novo_limite": 2000.0},
]


def test_risk_return_empty_input_returns_empty_list():
    assert calculate_risk_return_points([], [], _LGD, _TAXA) == []


def test_risk_return_returns_points():
    points = calculate_risk_return_points(_RR_ROWS, _RR_RESULTS, _LGD, _TAXA)
    assert len(points) >= 1


def test_risk_return_point_has_required_fields():
    points = calculate_risk_return_points(_RR_ROWS, _RR_RESULTS, _LGD, _TAXA)
    first = points[0]
    assert "pd_medio" in first
    assert "rentabilidade" in first
    assert "decil" in first
    assert "client_count" in first


def test_risk_return_first_decil_label():
    points = calculate_risk_return_points(_RR_ROWS, _RR_RESULTS, _LGD, _TAXA)
    assert points[0]["decil"] == "1"


def test_risk_return_pd_medio_non_negative():
    points = calculate_risk_return_points(_RR_ROWS, _RR_RESULTS, _LGD, _TAXA)
    for p in points:
        assert p["pd_medio"] >= 0.0


def test_risk_return_client_count_sums_to_total():
    points = calculate_risk_return_points(_RR_ROWS, _RR_RESULTS, _LGD, _TAXA)
    assert sum(p["client_count"] for p in points) == len(_RR_ROWS)


def test_risk_return_rows_sorted_by_pd_ascending():
    # Row with lower pd should appear in decil "1"
    rows = [
        {"token": "high_pd", "pd_produto": 0.9},
        {"token": "low_pd", "pd_produto": 0.01},
    ]
    results = [
        {"token": "high_pd", "novo_limite": 100.0},
        {"token": "low_pd", "novo_limite": 100.0},
    ]
    points = calculate_risk_return_points(rows, results, _LGD, _TAXA)
    assert points[0]["pd_medio"] < points[-1]["pd_medio"]


# --------------------------------------------------------------------------- #
# calculate_cluster_impact
# --------------------------------------------------------------------------- #


_CI_ROWS = [
    {"token": "A", "pd_produto": 0.03, "limite_ofertado": 1000.0},
    {"token": "B", "pd_produto": 0.12, "limite_ofertado": 2000.0},
]
_CI_RESULTS = [
    {"token": "A", "novo_limite": 1200.0},
    {"token": "B", "novo_limite": 1800.0},
]


def test_cluster_impact_empty_input_returns_empty():
    assert calculate_cluster_impact([], []) == []


def test_cluster_impact_returns_clusters():
    clusters = calculate_cluster_impact(_CI_ROWS, _CI_RESULTS)
    assert len(clusters) >= 1


def test_cluster_impact_decil_field_starts_with_d():
    clusters = calculate_cluster_impact(_CI_ROWS, _CI_RESULTS)
    for c in clusters:
        assert c["decil"].startswith("D")


def test_cluster_impact_has_all_required_fields():
    clusters = calculate_cluster_impact(_CI_ROWS, _CI_RESULTS)
    c = clusters[0]
    assert "decil" in c
    assert "client_count" in c
    assert "limite_medio_atual" in c
    assert "limite_medio_novo" in c
    assert "variacao_percentual" in c
    assert "inadimplencia_media" in c


def test_cluster_impact_variacao_calculation():
    # Single row: baseline=1000, novo=1200 → variacao=(1200-1000)/1000=0.2
    rows = [{"token": "A", "pd_produto": 0.05, "limite_ofertado": 1000.0}]
    results = [{"token": "A", "novo_limite": 1200.0}]
    clusters = calculate_cluster_impact(rows, results)
    assert abs(clusters[0]["variacao_percentual"] - 0.2) < 1e-9


def test_cluster_impact_zero_baseline_no_division_error():
    rows = [{"token": "A", "pd_produto": 0.05, "limite_ofertado": 0.0}]
    results = [{"token": "A", "novo_limite": 500.0}]
    clusters = calculate_cluster_impact(rows, results)
    assert clusters[0]["variacao_percentual"] == 0.0


def test_cluster_impact_client_count_sums_to_total():
    clusters = calculate_cluster_impact(_CI_ROWS, _CI_RESULTS)
    assert sum(c["client_count"] for c in clusters) == len(_CI_ROWS)
