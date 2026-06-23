#!/usr/bin/env python3
"""Cria recortes pareados M1/M2 com os mesmos tokens.

Saida padrao:
    /home/inteli/Documents/g02/recorte-M1.parquet
    /home/inteli/Documents/g02/recorte-M2.parquet
    /home/inteli/Documents/g02/recorte-tokens-150000.csv
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


G02_ROOT = Path(__file__).resolve().parents[3]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Gera recortes pareados de tokens em M1 e M2.")
    parser.add_argument("--m1", type=Path, default=G02_ROOT / "base_ref_M1_v2.parquet")
    parser.add_argument("--m2", type=Path, default=G02_ROOT / "base_ref_M2_v2.parquet")
    parser.add_argument("--output-dir", type=Path, default=G02_ROOT)
    parser.add_argument("--n-tokens", type=int, default=150_000)
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    df_m1 = pd.read_parquet(args.m1)
    df_m2 = pd.read_parquet(args.m2)

    if list(df_m1.columns) != list(df_m2.columns):
        raise SystemExit("M1 e M2 possuem esquemas diferentes; recorte pareado abortado.")

    tokens_m1 = set(df_m1["token"].dropna().astype(str))
    tokens_m2 = set(df_m2["token"].dropna().astype(str))
    tokens_comuns = sorted(tokens_m1 & tokens_m2)
    if len(tokens_comuns) < args.n_tokens:
        raise SystemExit(
            f"Apenas {len(tokens_comuns)} tokens comuns; impossivel sortear {args.n_tokens}."
        )

    tokens = (
        pd.Series(tokens_comuns)
        .sample(n=args.n_tokens, random_state=args.seed)
        .sort_values()
        .reset_index(drop=True)
    )
    token_set = set(tokens)

    recorte_m1 = df_m1[df_m1["token"].astype(str).isin(token_set)].copy()
    recorte_m2 = df_m2[df_m2["token"].astype(str).isin(token_set)].copy()

    args.output_dir.mkdir(parents=True, exist_ok=True)
    path_m1 = args.output_dir / "recorte-M1.parquet"
    path_m2 = args.output_dir / "recorte-M2.parquet"
    path_tokens = args.output_dir / f"recorte-tokens-{args.n_tokens}.csv"

    recorte_m1.to_parquet(path_m1, index=False)
    recorte_m2.to_parquet(path_m2, index=False)
    tokens.to_frame("token").to_csv(path_tokens, index=False)

    print(f"Tokens comuns: {len(tokens_comuns)}")
    print(f"Tokens sorteados: {len(tokens)}")
    print(f"Recorte M1: {path_m1} shape={recorte_m1.shape}")
    print(f"Recorte M2: {path_m2} shape={recorte_m2.shape}")
    print(f"Lista de tokens: {path_tokens}")


if __name__ == "__main__":
    main()
