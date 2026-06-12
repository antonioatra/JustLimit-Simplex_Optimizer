import sys
from pathlib import Path

import numpy as np
import pandas as pd

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.workers.optimization_worker import (  # noqa: E402
    _COLUNAS_NECESSARIAS,
    _carregar_dados,
)

CSV_FIXTURE = (
    BACKEND_ROOT / "tests" / "integration" / "fixtures" / "base_ref_M1_v2_amostra.csv"
)


def test_carregar_dados_csv_e_parquet_equivalentes(tmp_path):
    assert CSV_FIXTURE.exists(), f"Fixture ausente: {CSV_FIXTURE}"
    parquet_path = tmp_path / "amostra.parquet"
    pd.read_csv(CSV_FIXTURE).to_parquet(parquet_path)

    df_csv = _carregar_dados(str(CSV_FIXTURE))
    df_parquet = _carregar_dados(str(parquet_path))

    assert len(df_csv) == len(df_parquet)
    for coluna in _COLUNAS_NECESSARIAS:
        if coluna == "fx_idade":
            assert (
                df_csv[coluna].astype(str).to_numpy()
                == df_parquet[coluna].astype(str).to_numpy()
            ).all()
        else:
            np.testing.assert_allclose(
                df_csv[coluna].to_numpy(dtype=float),
                df_parquet[coluna].to_numpy(dtype=float),
            )


def test_carregar_dados_csv_com_flag_em_branco(tmp_path):
    cabecalho = ",".join(_COLUNAS_NECESSARIAS)
    valores = {
        "pd_produto": "0.3",
        "score_propensao_contrato": "100.0",
        "score_interno": "500",
        "delta_capacidade_pagamento": "200.0",
        "flag_filtros": "",
        "renda_estimada": "1500.0",
        "fx_idade": "21-30",
        "flag_contrato": "",
        "over30mob3": "",
        "limite_ofertado": "",
    }
    linha = ",".join(valores[c] for c in _COLUNAS_NECESSARIAS)
    csv_path = tmp_path / "flags_em_branco.csv"
    csv_path.write_text(f"{cabecalho}\n{linha}\n", encoding="utf-8")

    df = _carregar_dados(str(csv_path))

    assert df["flag_filtros"].to_numpy(dtype=np.int32)[0] == 0
    assert df["flag_contrato"].to_numpy(dtype=np.int32)[0] == 0
