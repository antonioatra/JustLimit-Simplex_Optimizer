"""Leitura agnóstica de formato (CSV ou Parquet).

Responsabilidade única: I/O. Lê apenas as colunas pedidas de um arquivo .csv ou
.parquet e devolve um DataFrame pandas. Não conhece regras de negócio nem
preenche valores ausentes — isso fica com quem consome.

Parquet é lido via pandas (`read_parquet`), que é mais rápido para o formato
columnar. CSV é lido via DuckDB, com tipos fixos por coluna para tratar valores
em branco de forma determinística.
"""

import re
from pathlib import Path
from typing import Optional

import duckdb
import pandas as pd

_EXTENSOES_SUPORTADAS = {".csv", ".parquet"}
_TIPOS_PERMITIDOS = {"DOUBLE", "INTEGER", "VARCHAR"}
_IDENTIFICADOR = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class FormatoNaoSuportadoError(ValueError):
    """Extensão de arquivo fora da whitelist {.csv, .parquet}."""


class ArquivoNaoEncontradoError(FileNotFoundError):
    """Caminho informado não aponta para um arquivo existente."""


def _validar_identificador(nome: str) -> str:
    if not _IDENTIFICADOR.match(nome):
        raise ValueError(f"Nome de coluna inválido: {nome!r}")
    return nome


def ler_dataset(
    caminho: str,
    colunas: list[str],
    tipos_csv: Optional[dict[str, str]] = None,
    limite: Optional[int] = None,
) -> pd.DataFrame:
    """Lê `colunas` de um arquivo .csv ou .parquet e devolve um DataFrame.

    `tipos_csv` (opcional) fixa o tipo de colunas do CSV por nome, garantindo que
    colunas potencialmente 100% em branco virem NULL→NaN de forma determinística,
    sem depender da inferência heurística do leitor de CSV.

    `limite` (opcional) lê no máximo essa quantidade de linhas, empurrando o corte
    para o leitor (não materializa o arquivo inteiro): no parquet, lê só os
    primeiros lotes via ``iter_batches``; no CSV, aplica ``LIMIT``.
    """
    p = Path(caminho)
    extensao = p.suffix.lower()
    if extensao not in _EXTENSOES_SUPORTADAS:
        raise FormatoNaoSuportadoError(
            f"Extensão não suportada: {extensao!r}. Use .csv ou .parquet."
        )
    if not p.is_file():
        raise ArquivoNaoEncontradoError(f"Arquivo não encontrado: {caminho}")

    for coluna in colunas:
        _validar_identificador(coluna)

    if extensao == ".parquet":
        if limite is not None:
            import pyarrow.parquet as pq

            lote = next(
                pq.ParquetFile(p).iter_batches(batch_size=limite, columns=colunas),
                None,
            )
            if lote is not None:
                return lote.to_pandas()[colunas]
        return pd.read_parquet(p, columns=colunas)[colunas]

    projecao = ", ".join(f'"{c}"' for c in colunas)
    conexao = duckdb.connect()
    try:
        leitor = "read_csv(?, header = true"
        if tipos_csv:
            pares = []
            for coluna, tipo in tipos_csv.items():
                _validar_identificador(coluna)
                if tipo not in _TIPOS_PERMITIDOS:
                    raise ValueError(f"Tipo CSV não permitido: {tipo!r}")
                pares.append(f"'{coluna}': '{tipo}'")
            leitor += f", types = {{{', '.join(pares)}}}"
        leitor += ")"
        consulta = f"SELECT {projecao} FROM {leitor}"
        if limite is not None:
            consulta += f" LIMIT {int(limite)}"
        return conexao.execute(consulta, [str(p)]).df()
    finally:
        conexao.close()
