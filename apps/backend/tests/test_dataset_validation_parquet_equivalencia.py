"""Equivalência da validação parquet-nativa × caminho VARCHAR legado.

A validação de parquet passou a usar os tipos nativos das colunas (DOUBLE/INTEGER)
em vez do ciclo CAST→VARCHAR→replace→TRY_CAST. Este teste garante, sobre um parquet
com casos de borda (NaN, NULL, negativo, fora de faixa, não-binário, token nulo e
duplicado), que o caminho nativo produz EXATAMENTE o mesmo ParseResult que o legado.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.shared.csv_parser import REQUIRED_COLUMNS  # noqa: E402
from app.shared.dataset_validation import validar_dataset  # noqa: E402

_NA = pd.NA


def _coluna(valores, dtype):
    return pd.array(valores, dtype=dtype) if dtype == "Int64" else pd.Series(valores, dtype=dtype)


def _parquet_casos_borda(path: Path) -> int:
    safra = ["M1", "M1", "M2", "M2", "M1", "M2", "M1", "M2", "M1", "M1", "M2", "M2"]
    pd_produto = [0.3, np.nan, 0.5, 1.5, 0.4, 0.6, 0.2, 0.7, 0.1, 0.3, 0.0, 1.0]
    renda = [2000.0, 2000.0, 2000.0, 2000.0, -100.0, 2000.0, 2000.0, 2000.0, 2000.0, 2000.0, 2000.0, 2000.0]
    capacidade = [1000.0, 1000.0, 1000.0, 1000.0, 1000.0, 1000.0, 1000.0, 1000.0, 1000.0, 1000.0, -5.0, 1000.0]
    limite = [500.0, 500.0, 500.0, 500.0, 500.0, np.nan, 500.0, 500.0, 500.0, 500.0, 500.0, 500.0]
    flag_filtros = [0, 0, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0]
    flag_contrato = [0, 0, 0, 0, 0, 0, 0, _NA, 0, 0, 0, 0]
    token = [1, 2, 3, 4, 5, 6, 7, 8, _NA, 1, 10, 11]  # token 1 em M1 repetido -> duplicado

    n = len(safra)
    dados = {c: pd.Series([0] * n, dtype="Int64") for c in REQUIRED_COLUMNS}
    dados.update({
        "safra_ref_uso": pd.Series(safra, dtype="string"),
        "pd_produto": pd.Series(pd_produto, dtype="float64"),
        "capacidade_pagamento": pd.Series(capacidade, dtype="float64"),
        "delta_capacidade_pagamento": pd.Series([100.0] * n, dtype="float64"),
        "renda_estimada": pd.Series(renda, dtype="float64"),
        "limite_ofertado": pd.Series(limite, dtype="float64"),
        "score_propensao_contrato": pd.Series([300.0] * n, dtype="float64"),
        "over30mob3": pd.Series([0.0] * n, dtype="float64"),
        "flag_filtros": pd.array(flag_filtros, dtype="Int64"),
        "flag_contrato": pd.array(flag_contrato, dtype="Int64"),
        "flag_ativacao": pd.array([0] * n, dtype="Int64"),
        "token": pd.array(token, dtype="Int64"),
        "fx_idade": pd.Series(["21-30"] * n, dtype="string"),
    })
    pd.DataFrame(dados, columns=REQUIRED_COLUMNS).to_parquet(path, index=False)
    return n


def _resumo(r):
    return (r.row_count, r.error_count, r.warning_count,
            sorted((e["field"], e["message"]) for e in r.errors))


def test_parquet_nativo_igual_ao_varchar_legado(tmp_path):
    arquivo = tmp_path / "casos_borda.parquet"
    n = _parquet_casos_borda(arquivo)

    nativo = validar_dataset(str(arquivo))
    legado = validar_dataset(str(arquivo), _modo_legado_varchar=True)

    assert nativo.row_count == n
    assert _resumo(nativo) == _resumo(legado)
    # garante que os casos de borda realmente disparam validações (teste não-vazio)
    assert nativo.error_count > 0
