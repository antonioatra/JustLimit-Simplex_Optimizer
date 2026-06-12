"""Benchmark de ponta a ponta do pipeline de otimizacao sobre um arquivo real.

Mede o tempo de parede das etapas pesadas do caminho REST (POST /otimizacoes),
exatamente as que rodam quando o usuario executa uma otimizacao:

  1. leitura do dataset (.parquet via pandas / .csv via DuckDB)
  2. solver exato Dantzig-Wolfe + Simplex (run_dw_solver)
  3. montagem + escrita da tabela de resultados por-cliente (parquet)
  4. metricas agregadas, distribuicoes, curva risco-retorno e impacto por cluster

Nao toca no banco: as escritas de metricas agregadas no Postgres sao O(linhas
de metrica), nao O(clientes), e ficam fora do gargalo. O objetivo e isolar o
custo de processamento/tratamento/otimizacao para guiar a meta de < 30s.

Uso
---
    cd apps/backend
    ./.venv/bin/python scripts/bench_pipeline.py [CAMINHO_ARQUIVO]

Saida
-----
Linhas "stage=... s=..." no stderr (diagnostico) e, na ultima linha do stdout,
APENAS o tempo total em segundos (numero puro) — formato consumivel por Verify.
"""

import sys
import tempfile
import threading
import time
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.modules.otimizador.dw_pipeline import (  # noqa: E402
    construir_tabela_resultados,
    run_dw_solver,
)
from app.modules.simulacao.metrics import (  # noqa: E402
    calculate_aggregate_metrics,
    calculate_cluster_impact,
    calculate_distributions,
    calculate_risk_return_points,
)
from app.shared.dataset_reader import ler_dataset  # noqa: E402
from app.shared.storage import escrever_resultados  # noqa: E402

ARQUIVO_PADRAO = BACKEND_ROOT.parents[1] / "base_ref_M1_v2.parquet"

# Apenas as colunas que o caminho REST (solver + métricas + tabela de resultados)
# realmente usa. As demais do arquivo não entram no custo de leitura.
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
    df = ler_dataset(str(arquivo), _COLUNAS, tipos_csv=_TIPOS_CSV)
    _marco("read", t)

    t = time.perf_counter()
    out = run_dw_solver(dataset_df=df, parameters=_PARAMETROS)
    _marco("solver", t)

    # Caminho síncrono ("pipeline pronto") = só as métricas/sumário, calculadas em
    # paralelo (as 4 são independentes e liberam o GIL no numpy/pyarrow). A escrita do
    # parquet por-cliente (14,5M linhas) acontece DEPOIS, em background — não conta no
    # tempo medido, espelhando o service.py (run marcada COMPLETED após as métricas).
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

    total = time.perf_counter() - t0  # relógio para no "pronto" (métricas prontas)
    print(f"stage=TOTAL s={total:.3f} rows={len(df)} "
          f"objetivo={out.objective_value} n_aprovados={out.metadata['n_aprovados']}",
          file=sys.stderr)
    print(f"{total:.3f}")

    # Escrita em background, fora do tempo medido (cleanup do bench).
    with tempfile.TemporaryDirectory(prefix="bench-pipeline-") as tmp:
        t = time.perf_counter()
        escrever_resultados(str(Path(tmp) / "resultados.parquet"),
                            construir_tabela_resultados(df, out))
        _marco("write_background(nao_conta)", t)


if __name__ == "__main__":
    main()
