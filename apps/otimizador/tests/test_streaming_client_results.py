"""Testes do gerador iter_client_results (streaming por lotes).

O gerador rende lotes de dicts em ordem de linha, com memória limitada. O
conjunto/ordem de dicts deve ser idêntico ao de uma materialização única,
independentemente do chunk_size — é o que permite persistir 14,5M sem OOM.
"""

import json
import sys
from pathlib import Path

import pandas as pd

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.modules.otimizador.dw_pipeline import (  # noqa: E402
    iter_client_results,
    run_dw_solver,
)

GOLDEN_DIR = BACKEND_ROOT / "tests" / "golden"
FIXTURE_CSV = GOLDEN_DIR / "fixture.csv"

PARAMS = {
    "lgd": 0.8,
    "taxa_uso": 0.75,
    "taxa_interchange": 0.0175,
    "tempo_medio_meses": 22,
    "multiplo_limite": 50,
    "limite_minimo": 200,
    "limite_maximo": 25000,
    "volume_max": 0,
}


def _carregar():
    df = pd.read_csv(FIXTURE_CSV)
    out = run_dw_solver(dataset_df=df, parameters=PARAMS)
    return df, out


def test_chunk_pequeno_produz_mesmo_conjunto_e_ordem():
    df, out = _carregar()
    de_uma_vez = [r for chunk in iter_client_results(df, out, chunk_size=len(df)) for r in chunk]
    em_lotes = [r for chunk in iter_client_results(df, out, chunk_size=37) for r in chunk]
    assert em_lotes == de_uma_vez


def test_soma_dos_tamanhos_e_numero_de_linhas():
    df, out = _carregar()
    tamanhos = [len(chunk) for chunk in iter_client_results(df, out, chunk_size=37)]
    assert sum(tamanhos) == len(df)
    # com chunk_size=37 e 200 linhas, todos menos o último têm 37
    assert all(t == 37 for t in tamanhos[:-1])


def test_raw_data_sem_nan_serializa_em_json_estrito():
    df, out = _carregar()
    for chunk in iter_client_results(df, out, chunk_size=37):
        for r in chunk:
            json.dumps(r["raw_data"], allow_nan=False)
