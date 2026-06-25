"""Benchmark do processo completo de upload + otimização sobre um arquivo real.

Soma o tempo de parede de TODO o caminho server-side que o usuário dispara ao
subir o dataset e rodar o otimizador:

  upload (POST /datasets)
  1. validação vetorizada do arquivo (validar_dataset)

  otimização (POST /otimizacoes)
  2. leitura do dataset (.parquet via pandas / .csv via DuckDB)
  3. solver exato Dantzig-Wolfe + Simplex (run_dw_solver)
  4. métricas agregadas, distribuições, curva risco-retorno e impacto por cluster

Não inclui a transferência browser→servidor (bandwidth-bound, não otimizável por
código) nem a escrita da tabela por-cliente (background, fora do tempo "pronto").

Uso
---
    cd apps/backend
    ./.venv/bin/python scripts/bench_upload_otimizar.py [CAMINHO_ARQUIVO]

Saída
-----
Linhas "stage=... s=..." no stderr (diagnóstico) e, na última linha do stdout,
APENAS o tempo total em segundos (número puro) — formato consumível por Verify.
"""

import sys
import threading
import time
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.modules.otimizador.dw_pipeline import run_dw_solver  # noqa: E402
from app.modules.simulacao.metrics import (  # noqa: E402
    calculate_aggregate_metrics,
    calculate_cluster_impact,
    calculate_distributions,
    calculate_risk_return_points,
)
from app.shared.dataset_reader import ler_dataset  # noqa: E402
from app.shared.dataset_validation import validar_dataset  # noqa: E402

ARQUIVO_PADRAO = BACKEND_ROOT.parents[1] / "base_ref_M1_v2.parquet"

_TIPOS_CSV = {
    "safra_ref_uso": "VARCHAR",
    "score_interno": "INTEGER",
    "pd_produto": "DOUBLE",
    "delta_capacidade_pagamento": "DOUBLE",
    "flag_filtros": "INTEGER",
    "score_propensao_contrato": "DOUBLE",
    "renda_estimada": "DOUBLE",
    "limite_ofertado": "DOUBLE",
    "flag_contrato": "INTEGER",
    "over30mob3": "DOUBLE",
    "token": "VARCHAR",
}
_COLUNAS = list(_TIPOS_CSV)

_PARAMETROS = {
    "lgd": 0.8,
    "taxa_uso": 0.75,
    "taxa_interchange": 0.0175,
    "tempo_medio_meses": 22,
    "multiplo_limite": 50,
    "limite_minimo": 200,
    "limite_maximo": 25000,
    "volume_max": 0,
}


def _marco(rotulo, inicio):
    dt = time.perf_counter() - inicio
    print(f"stage={rotulo} s={dt:.3f}", file=sys.stderr)
    return dt


def main():
    arquivo = Path(sys.argv[1]) if len(sys.argv) > 1 else ARQUIVO_PADRAO
    if not arquivo.is_file():
        raise SystemExit(f"arquivo nao encontrado: {arquivo}")

    t0 = time.perf_counter()

    t = time.perf_counter()
    resultado = validar_dataset(str(arquivo))
    _marco(f"validate(rows={resultado.row_count},err={resultado.error_count})", t)

    t = time.perf_counter()
    df = ler_dataset(str(arquivo), _COLUNAS, tipos_csv=_TIPOS_CSV)
    _marco("read", t)

    t = time.perf_counter()
    out = run_dw_solver(dataset_df=df, parameters=_PARAMETROS)
    _marco("solver", t)

    metricas = [
        lambda: calculate_aggregate_metrics(df, out.novo_limite, lgd=0.8, taxa_uso=0.75,
                                            tempo_medio_meses=22),
        lambda: calculate_distributions(df, out.novo_limite, lgd=0.8, taxa_uso=0.75,
                                        tempo_medio_meses=22),
        lambda: calculate_risk_return_points(df, out.novo_limite, lgd=0.8, taxa_uso=0.75,
                                             tempo_medio_meses=22, ordem=out.ordem),
        lambda: calculate_cluster_impact(df, out.novo_limite, ordem=out.ordem),
    ]
    t = time.perf_counter()
    threads = [threading.Thread(target=fn) for fn in metricas]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    _marco("metrics", t)

    total = time.perf_counter() - t0
    print(f"stage=TOTAL s={total:.3f} rows={len(df)} "
          f"objetivo={out.objective_value} n_aprovados={out.metadata['n_aprovados']}",
          file=sys.stderr)
    print(f"{total:.3f}")


if __name__ == "__main__":
    main()
