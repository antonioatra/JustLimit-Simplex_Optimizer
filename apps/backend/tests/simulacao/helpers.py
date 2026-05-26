"""Shared test helpers for the simulacao test suite."""

CSV_HEADERS = [
    "safra_ref_uso",
    "score_interno",
    "pd_produto",
    "score_generico_1",
    "score_generico_2",
    "capacidade_pagamento",
    "delta_capacidade_pagamento",
    "flag_filtros",
    "score_propensao_contrato",
    "score_credito_cross",
    "renda_estimada",
    "fx_idade",
    "limite_ofertado",
    "flag_contrato",
    "flag_ativacao",
    "over30mob3",
    "token",
]


def make_csv(*rows: dict) -> bytes:
    """Build a minimal CSV bytes payload from one or more row dicts."""
    lines = [",".join(CSV_HEADERS)]
    for row in rows:
        lines.append(",".join(str(row.get(h, "")) for h in CSV_HEADERS))
    return "\n".join(lines).encode("utf-8")


def default_row(**overrides) -> dict:
    """Return a fully-valid CSV row dict with optional field overrides."""
    base = {
        "safra_ref_uso": "2024-01",
        "score_interno": "700",
        "pd_produto": "0.05",
        "score_generico_1": "600",
        "score_generico_2": "550",
        "capacidade_pagamento": "3000.0",
        "delta_capacidade_pagamento": "100.0",
        "flag_filtros": "0",
        "score_propensao_contrato": "0.8",
        "score_credito_cross": "0.7",
        "renda_estimada": "5000.0",
        "fx_idade": "25-35",
        "limite_ofertado": "10000.0",
        "flag_contrato": "1",
        "flag_ativacao": "1",
        "over30mob3": "0.0",
        "token": "tok001",
    }
    base.update(overrides)
    return base
