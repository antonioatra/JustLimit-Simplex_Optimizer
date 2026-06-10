#!/usr/bin/env python3
"""Executa os cenarios base A e B e imprime metricas com preco sombra."""

from __future__ import annotations

import argparse
from pathlib import Path

from otimizacao_experimentos import (
    executar_cenario,
    imprimir_tabela,
    salvar_csv,
    salvar_json,
)


G02_ROOT = Path(__file__).resolve().parents[3]
RESULTS_DIR = Path(__file__).resolve().parent / "resultados_otimizacao"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Roda recortes A/M1 e B/M2 com parametros base.")
    parser.add_argument("--m1", type=Path, default=G02_ROOT / "recorte-M1.parquet")
    parser.add_argument("--m2", type=Path, default=G02_ROOT / "recorte-M2.parquet")
    parser.add_argument("--lgd", type=float, default=0.80)
    parser.add_argument("--volume-max", type=float, default=10_000.0)
    parser.add_argument("--taxa-uso", type=float, default=0.75)
    parser.add_argument("--limite-maximo", type=float, default=25_000.0)
    parser.add_argument("--output-dir", type=Path, default=RESULTS_DIR)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    resultados = [
        executar_cenario(
            nome="A_base_M1",
            parquet_path=args.m1,
            lgd=args.lgd,
            volume_max=args.volume_max,
            taxa_uso=args.taxa_uso,
            limite_maximo=args.limite_maximo,
        ),
        executar_cenario(
            nome="B_base_M2",
            parquet_path=args.m2,
            lgd=args.lgd,
            volume_max=args.volume_max,
            taxa_uso=args.taxa_uso,
            limite_maximo=args.limite_maximo,
        ),
    ]

    args.output_dir.mkdir(parents=True, exist_ok=True)
    salvar_json(args.output_dir / "cenarios_base.json", resultados)
    salvar_csv(args.output_dir / "cenarios_base.csv", resultados)
    imprimir_tabela(resultados)
    print(f"\nArquivos salvos em: {args.output_dir}")


if __name__ == "__main__":
    main()
