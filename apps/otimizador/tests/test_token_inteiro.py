"""Regressão: datasets com token inteiro (.parquet) não podem quebrar o contrato.

O contrato expõe ``token`` como string. Datasets .parquet trazem token como int64;
a tabela de resultados e a serialização precisam devolver string, senão a resposta
de /resultados/{run_id}/clientes falha na validação (ResponseValidationError → 500).
"""

import sys
from pathlib import Path

import pandas as pd

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.modules.otimizador.dw_pipeline import (  # noqa: E402
    construir_tabela_resultados,
    run_dw_solver,
)
from app.modules.resultados.service import results_service  # noqa: E402

PARAMS = {
    "lgd": 0.8, "taxa_uso": 0.75, "taxa_interchange": 0.0175, "tempo_medio_meses": 22,
    "multiplo_limite": 50, "limite_minimo": 200, "limite_maximo": 25000, "volume_max": 0,
}


def _dataset_token_inteiro() -> pd.DataFrame:
    return pd.DataFrame({
        "safra_ref_uso": ["202401", "202401", "202401"],
        "score_interno": [700, 650, 800],
        "pd_produto": [0.10, 0.40, 0.05],
        "score_generico_1": [1, 1, 1],
        "score_generico_2": [1, 1, 1],
        "capacidade_pagamento": [1000.0, 500.0, 2000.0],
        "delta_capacidade_pagamento": [1000.0, 500.0, 2000.0],
        "flag_filtros": [0, 0, 0],
        "score_propensao_contrato": [0.5, 0.5, 0.9],
        "score_credito_cross": [1, 1, 1],
        "renda_estimada": [3000.0, 2000.0, 8000.0],
        "fx_idade": ["21-30", "31-40", "41-50"],
        "limite_ofertado": [1000.0, 1000.0, 1000.0],
        "flag_contrato": [1, 1, 1],
        "flag_ativacao": [1, 1, 1],
        "over30mob3": [0.0, 1.0, 0.0],
        "token": [0, 1, 2],  # int64 — caso do .parquet real
    })


def test_tabela_resultados_token_vira_string():
    df = _dataset_token_inteiro()
    out = run_dw_solver(dataset_df=df, parameters=PARAMS)
    tabela = construir_tabela_resultados(df, out)
    tokens = tabela.column("token").to_pylist()
    assert tokens == ["0", "1", "2"]
    assert all(isinstance(t, str) for t in tokens)


def test_serialize_client_coage_token_inteiro():
    serializado = results_service.serialize_client({"token": 7, "novo_limite": 500.0})
    assert serializado["token"] == "7"
    assert isinstance(serializado["token"], str)
