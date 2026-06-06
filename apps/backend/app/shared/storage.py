"""Leitura/escrita dos resultados da otimização em parquet (um arquivo por run).

Único módulo que importa pyarrow.parquet/dataset. Os resultados são ordenados por
token na escrita (pushdown eficiente em lookups por token). Numa máquina só; sem
object storage.
"""

from pathlib import Path
from typing import Optional, Sequence

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.dataset as ds
import pyarrow.parquet as pq


def escrever_resultados(caminho: str, tabela: pa.Table) -> None:
    destino = Path(caminho)
    destino.parent.mkdir(parents=True, exist_ok=True)
    indices = pc.sort_indices(tabela, sort_keys=[("token", "ascending")])
    pq.write_table(tabela.take(indices), destino, compression="snappy")


def _dataset(caminho: str) -> Optional[ds.Dataset]:
    p = Path(caminho)
    if not p.is_file():
        return None
    return ds.dataset(str(p), format="parquet")


def contar_resultados(caminho: str, filtros: Optional[pc.Expression] = None) -> int:
    d = _dataset(caminho)
    if d is None:
        return 0
    return d.count_rows(filter=filtros)


def ler_resultados_slice(
    caminho: str,
    offset: int,
    limit: int,
    filtros: Optional[pc.Expression] = None,
    colunas: Optional[Sequence[str]] = None,
) -> pa.Table:
    d = _dataset(caminho)
    if d is None:
        return pa.table({})
    tabela = d.to_table(filter=filtros, columns=list(colunas) if colunas else None)
    indices = pc.sort_indices(tabela, sort_keys=[("token", "ascending")])
    return tabela.take(indices).slice(offset, limit)


def get_resultado_token(caminho: str, token: str) -> Optional[dict]:
    d = _dataset(caminho)
    if d is None:
        return None
    # Compara como string: o token é string no contrato, mas parquets de resultados
    # antigos podem ter a coluna como inteiro (datasets com token numérico). Sem o cast,
    # o pyarrow levanta ArrowNotImplementedError ao comparar int64 com string.
    tabela = d.to_table(filter=pc.field("token").cast(pa.string()) == token)
    if tabela.num_rows == 0:
        return None
    return tabela.slice(0, 1).to_pylist()[0]


def remover_resultados(caminho: str) -> None:
    p = Path(caminho)
    if p.is_file():
        p.unlink()


def caminho_resultados(run_id: str) -> str:
    from app.core.config import get_settings

    return str(get_settings().storage_dir / "results" / f"{run_id}.parquet")
