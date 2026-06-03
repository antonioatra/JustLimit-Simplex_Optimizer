#!/usr/bin/env python3
"""Executa A2/B2 alterando LGD e volume_max para analise de sensibilidade."""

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
    parser = argparse.ArgumentParser(
        description=(
            "Roda os cenarios alternativos A2/B2. Os defaults aplicam um "
            "estresse de LGD e expandem volume_max; ajuste apos analisar os "
            "precos sombra dos cenarios base."
        )
    )
    parser.add_argument("--m1", type=Path, default=G02_ROOT / "recorte-M1.parquet")
    parser.add_argument("--m2", type=Path, default=G02_ROOT / "recorte-M2.parquet")
    parser.add_argument("--lgd-alt", type=float, default=0.90)
    parser.add_argument("--volume-max-alt", type=float, default=15_000.0)
    parser.add_argument("--taxa-uso", type=float, default=0.75)
    parser.add_argument("--limite-maximo", type=float, default=25_000.0)
    parser.add_argument("--output-dir", type=Path, default=RESULTS_DIR)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    resultados = [
        executar_cenario(
            nome="A2_sens_M1",
            parquet_path=args.m1,
            lgd=args.lgd_alt,
            volume_max=args.volume_max_alt,
            taxa_uso=args.taxa_uso,
            limite_maximo=args.limite_maximo,
        ),
        executar_cenario(
            nome="B2_sens_M2",
            parquet_path=args.m2,
            lgd=args.lgd_alt,
            volume_max=args.volume_max_alt,
            taxa_uso=args.taxa_uso,
            limite_maximo=args.limite_maximo,
        ),
    ]

    args.output_dir.mkdir(parents=True, exist_ok=True)
    salvar_json(args.output_dir / "cenarios_sensibilidade.json", resultados)
    salvar_csv(args.output_dir / "cenarios_sensibilidade.csv", resultados)
    imprimir_tabela(resultados)
    print(f"\nArquivos salvos em: {args.output_dir}")


if __name__ == "__main__":
    main()
