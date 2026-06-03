import json
import sys
from pathlib import Path

import pandas as pd

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.modules.otimizador.dw_pipeline import (  # noqa: E402
    run_dw_solver, iter_client_results, construir_tabela_resultados,
)

GOLDEN = BACKEND_ROOT / "tests" / "golden"
PARAMS = {"lgd":0.8,"taxa_uso":0.75,"taxa_interchange":0.0175,"tempo_medio_meses":22,
          "multiplo_limite":50,"limite_minimo":200,"limite_maximo":25000,"volume_max":0}


def _norm(rows):
    # sem raw_data; ordenado por token; via JSON p/ normalizar tipos numpy
    limpos = [{k: v for k, v in r.items() if k != "raw_data"} for r in rows]
    return json.loads(json.dumps(sorted(limpos, key=lambda r: r["token"]), default=str))


def test_tabela_columnar_igual_ao_por_cliente():
    df = pd.read_csv(GOLDEN / "fixture.csv")
    out = run_dw_solver(dataset_df=df, parameters=PARAMS)
    por_cliente = [r for chunk in iter_client_results(df, out) for r in chunk]
    tabela = construir_tabela_resultados(df, out)
    assert _norm(tabela.to_pylist()) == _norm(por_cliente)
