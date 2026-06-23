"""Golden-snapshots da saida ATUAL do solver e dos 4 calculadores de metrica.

Esta task congela o contrato ANTES da vetorizacao. Os snapshots em
``tests/golden/*.json`` sao gerados na primeira execucao a partir da
implementacao atual e comparados nas seguintes. O solver e os calculadores
ainda tem a assinatura antiga (recebem ``rows`` List[Dict]).

Serializacao estavel: ``json.dumps(..., default=str, sort_keys=True)``.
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
from app.modules.simulacao.metrics import (  # noqa: E402
    calculate_aggregate_metrics,
    calculate_cluster_impact,
    calculate_distributions,
    calculate_risk_return_points,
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


def _carregar_rows():
    df = pd.read_csv(FIXTURE_CSV)
    rows = [
        {c: (None if pd.isna(v) else v) for c, v in row.items()}
        for row in df.to_dict("records")
    ]
    return df, rows


def _client_results(df, out):
    return [r for chunk in iter_client_results(df, out) for r in chunk]


def _estavel(obj):
    return json.loads(json.dumps(obj, default=str, sort_keys=True))


def _gerar_ou_carregar(nome, atual):
    caminho = GOLDEN_DIR / f"{nome}.json"
    estavel = _estavel(atual)
    if not caminho.exists():
        caminho.write_text(
            json.dumps(estavel, sort_keys=True, indent=2),
            encoding="utf-8",
        )
    return json.loads(caminho.read_text(encoding="utf-8")), estavel


def test_golden_solver():
    df, rows = _carregar_rows()
    out = run_dw_solver(dataset_df=df, parameters=PARAMS)
    cr = [r for chunk in iter_client_results(df, out) for r in chunk]
    atual = {
        "objective_value": out.objective_value,
        "metadata": out.metadata,
        "client_results": [
            {k: v for k, v in c.items() if k != "raw_data"}
            for c in cr
        ],
    }
    esperado, estavel = _gerar_ou_carregar("solver", atual)
    assert estavel == esperado


def test_golden_aggregate():
    df, rows = _carregar_rows()
    out = run_dw_solver(dataset_df=df, parameters=PARAMS)
    m = calculate_aggregate_metrics(
        dataset_df=df,
        novo_limite=out.novo_limite,
        lgd=PARAMS["lgd"],
        taxa_uso=PARAMS["taxa_uso"],
        tempo_medio_meses=PARAMS["tempo_medio_meses"],
    )
    esperado, estavel = _gerar_ou_carregar("aggregate", m)
    assert estavel == esperado


def test_golden_distributions():
    df, rows = _carregar_rows()
    out = run_dw_solver(dataset_df=df, parameters=PARAMS)
    d = calculate_distributions(
        dataset_df=df,
        novo_limite=out.novo_limite,
        lgd=PARAMS["lgd"],
        taxa_uso=PARAMS["taxa_uso"],
        tempo_medio_meses=PARAMS["tempo_medio_meses"],
    )
    esperado, estavel = _gerar_ou_carregar("distributions", d)
    assert estavel == esperado


def test_golden_risk_return():
    df, rows = _carregar_rows()
    out = run_dw_solver(dataset_df=df, parameters=PARAMS)
    pts = calculate_risk_return_points(
        dataset_df=df,
        novo_limite=out.novo_limite,
        lgd=PARAMS["lgd"],
        taxa_uso=PARAMS["taxa_uso"],
        tempo_medio_meses=PARAMS["tempo_medio_meses"],
    )
    esperado, estavel = _gerar_ou_carregar("risk_return", pts)
    assert estavel == esperado


def test_golden_cluster():
    df, rows = _carregar_rows()
    out = run_dw_solver(dataset_df=df, parameters=PARAMS)
    c = calculate_cluster_impact(dataset_df=df, novo_limite=out.novo_limite)
    esperado, estavel = _gerar_ou_carregar("cluster", c)
    assert estavel == esperado
