import csv
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, List, Optional

from app.shared.storage import ler_resultados_slice


EXPORT_COLUMNS = [
    "token",
    "safra_ref_uso",
    "score_interno",
    "pd_produto",
    "renda_estimada",
    "delta_capacidade_pagamento",
    "limite_atual",
    "novo_limite",
    "variacao_absoluta",
    "variacao_percentual",
    "decil_risco",
    "perfil_risco",
    "decisao",
    "receita_esperada",
    "perda_esperada",
    "rentabilidade_esperada",
]

_EXPORT_PAGE_SIZE = 50_000


def iter_result_rows(
    results_prefix: str,
    page_size: int = _EXPORT_PAGE_SIZE,
) -> Iterator[Dict[str, Any]]:
    """Itera as linhas do parquet de resultados em páginas (memória limitada)."""
    offset = 0
    while True:
        tabela = ler_resultados_slice(
            results_prefix, offset, page_size, colunas=EXPORT_COLUMNS
        )
        if tabela.num_rows == 0:
            return
        for linha in tabela.to_pylist():
            yield linha
        if tabela.num_rows < page_size:
            return
        offset += page_size


def _as_list(rows: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    if isinstance(rows, list):
        return rows
    return list(rows)


def write_results_csv(path: Path, rows: Iterable[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=EXPORT_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow({column: row.get(column) for column in EXPORT_COLUMNS})


def write_results_excel(path: Path, rows: Iterable[Dict[str, Any]]) -> None:
    try:
        from openpyxl import Workbook
    except ImportError as exc:
        raise RuntimeError("openpyxl is required for Excel exports.") from exc

    path.parent.mkdir(parents=True, exist_ok=True)
    rows_list = _as_list(rows)

    workbook = Workbook()
    summary_sheet = workbook.active
    summary_sheet.title = "Resumo Executivo"

    total_clients = len(rows_list)
    total_current_limit = sum(row["limite_atual"] for row in rows_list)
    total_new_limit = sum(row["novo_limite"] for row in rows_list)
    total_profitability = sum(row["rentabilidade_esperada"] for row in rows_list)

    summary_sheet.append(["Metrica", "Valor"])
    summary_sheet.append(["Clientes", total_clients])
    summary_sheet.append(["Limite atual total", total_current_limit])
    summary_sheet.append(["Novo limite total", total_new_limit])
    summary_sheet.append(["Variacao total", total_new_limit - total_current_limit])
    summary_sheet.append(["Rentabilidade esperada", total_profitability])

    results_sheet = workbook.create_sheet("Resultados Individuais")
    results_sheet.append(EXPORT_COLUMNS)
    for row in rows_list:
        results_sheet.append([row.get(column) for column in EXPORT_COLUMNS])

    decile_sheet = workbook.create_sheet("Impacto por Decil")
    decile_sheet.append(
        ["decil_risco", "limite_atual_medio", "novo_limite_medio", "variacao_media"]
    )
    grouped: Dict[str, List[Dict[str, Any]]] = {}
    for row in rows_list:
        grouped.setdefault(row.get("decil_risco") or "NA", []).append(row)

    for decile, decile_rows in sorted(grouped.items()):
        count = len(decile_rows)
        current_avg = sum(row["limite_atual"] for row in decile_rows) / count
        new_avg = sum(row["novo_limite"] for row in decile_rows) / count
        decile_sheet.append([decile, current_avg, new_avg, new_avg - current_avg])

    workbook.save(path)
