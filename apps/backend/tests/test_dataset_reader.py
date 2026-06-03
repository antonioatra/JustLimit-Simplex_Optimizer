import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.shared.dataset_reader import (  # noqa: E402
    ArquivoNaoEncontradoError,
    FormatoNaoSuportadoError,
    ler_dataset,
)

COLUNAS = ["pd_produto", "fx_idade", "limite_ofertado"]
TIPOS_CSV = {"pd_produto": "DOUBLE", "fx_idade": "VARCHAR", "limite_ofertado": "DOUBLE"}


def _escrever_csv(path: Path) -> None:
    path.write_text(
        "pd_produto,fx_idade,limite_ofertado,extra\n"
        "0.25,21-30,,99\n"
        "0.40,31-40,,98\n",
        encoding="utf-8",
    )


def test_le_csv_projeta_apenas_colunas_pedidas(tmp_path):
    csv_path = tmp_path / "d.csv"
    _escrever_csv(csv_path)
    df = ler_dataset(str(csv_path), COLUNAS, tipos_csv=TIPOS_CSV)
    assert list(df.columns) == COLUNAS
    assert len(df) == 2


def test_coluna_em_branco_vira_nan_no_csv(tmp_path):
    csv_path = tmp_path / "d.csv"
    _escrever_csv(csv_path)
    df = ler_dataset(str(csv_path), COLUNAS, tipos_csv=TIPOS_CSV)
    assert df["limite_ofertado"].isna().all()
    assert df["fx_idade"].tolist() == ["21-30", "31-40"]


def test_le_parquet_projeta_apenas_colunas_pedidas(tmp_path):
    parquet_path = tmp_path / "d.parquet"
    pd.DataFrame(
        {
            "pd_produto": [0.25, 0.40],
            "fx_idade": ["21-30", "31-40"],
            "limite_ofertado": [np.nan, np.nan],
            "extra": [99, 98],
        }
    ).to_parquet(parquet_path)
    df = ler_dataset(str(parquet_path), COLUNAS)
    assert list(df.columns) == COLUNAS
    assert len(df) == 2


def test_extensao_desconhecida_levanta_erro(tmp_path):
    ruim = tmp_path / "d.txt"
    ruim.write_text("x", encoding="utf-8")
    with pytest.raises(FormatoNaoSuportadoError):
        ler_dataset(str(ruim), COLUNAS)


def test_arquivo_inexistente_levanta_erro(tmp_path):
    with pytest.raises(ArquivoNaoEncontradoError):
        ler_dataset(str(tmp_path / "nao_existe.parquet"), COLUNAS)


def test_coluna_invalida_levanta_erro(tmp_path):
    parquet_path = tmp_path / "d.parquet"
    pd.DataFrame({"pd_produto": [0.1]}).to_parquet(parquet_path)
    with pytest.raises(ValueError):
        ler_dataset(str(parquet_path), ["pd_produto; DROP TABLE x"])


def test_coluna_ausente_no_csv_levanta_erro(tmp_path):
    csv_path = tmp_path / "d.csv"
    _escrever_csv(csv_path)
    with pytest.raises(Exception):
        ler_dataset(str(csv_path), ["coluna_inexistente"])


def test_coluna_ausente_no_parquet_levanta_erro(tmp_path):
    parquet_path = tmp_path / "d.parquet"
    pd.DataFrame({"pd_produto": [0.1]}).to_parquet(parquet_path)
    with pytest.raises(Exception):
        ler_dataset(str(parquet_path), ["coluna_inexistente"])
