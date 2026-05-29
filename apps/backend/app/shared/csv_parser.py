import csv
import io
from collections import defaultdict
from typing import Any, Dict, Iterable, Iterator, List, Optional, TextIO, Tuple


REQUIRED_COLUMNS = [
    "safra_ref_uso",
    "score_interno",
    "pd_produto",
    "score_generico_1",
    "score_generico_2",
    "capacidade_pagamento",
    "delta_capacidade_pagamento",
    "flag_filtros",
    "score_propensao_contrato",
    "score_credito_cross",
    "renda_estimada",
    "fx_idade",
    "limite_ofertado",
    "flag_contrato",
    "flag_ativacao",
    "over30mob3",
    "token",
]

NON_NEGATIVE_COLUMNS = [
    "limite_ofertado",
    "capacidade_pagamento",
    "renda_estimada",
]

BINARY_COLUMNS = [
    "flag_filtros",
    "flag_contrato",
    "flag_ativacao",
]

DEFAULT_MAX_STORED_ISSUES = 1000


def _issue(row_number: int, field: str, message: str) -> Dict[str, Any]:
    return {"row": row_number, "field": field, "message": message}


def _is_blank(value: Any) -> bool:
    return value is None or str(value).strip().lower() in {"", "null", "none", "nan"}


def _to_float(value: Any) -> float:
    if _is_blank(value):
        return 0.0
    return float(str(value).replace(",", "."))


class ParseResult:
    """Accumulates validation outcomes without holding every issue in memory.

    Counts are always exact; only the first ``max_stored_issues`` of each kind
    are kept so a multi-million-row file with pervasive errors cannot exhaust
    memory. ``max_stored_issues=None`` keeps everything (used by the in-memory
    ``parse_csv_bytes`` path).
    """

    def __init__(self, max_stored_issues: Optional[int] = None) -> None:
        self._max_stored_issues = max_stored_issues
        self.errors: List[Dict[str, Any]] = []
        self.warnings: List[Dict[str, Any]] = []
        self.error_count = 0
        self.warning_count = 0
        self.row_count = 0

    def add_error(self, row_number: int, field: str, message: str) -> None:
        self.error_count += 1
        if self._max_stored_issues is None or len(self.errors) < self._max_stored_issues:
            self.errors.append(_issue(row_number, field, message))

    def add_warning(self, row_number: int, field: str, message: str) -> None:
        self.warning_count += 1
        if self._max_stored_issues is None or len(self.warnings) < self._max_stored_issues:
            self.warnings.append(_issue(row_number, field, message))


def _validate_row(row: Dict[str, Any], row_index: int, tokens_by_safra: Dict[str, set], result: ParseResult) -> None:
    pd_value = row.get("pd_produto")
    try:
        pd_float = _to_float(pd_value)
        if pd_float < 0 or pd_float > 1:
            result.add_error(row_index, "pd_produto", "Value must be between 0 and 1.")
    except ValueError:
        result.add_error(row_index, "pd_produto", "Value must be numeric.")

    for column in NON_NEGATIVE_COLUMNS:
        try:
            if _to_float(row.get(column)) < 0:
                result.add_error(row_index, column, "Value cannot be negative.")
        except ValueError:
            result.add_error(row_index, column, "Value must be numeric.")

    for column in BINARY_COLUMNS:
        value = row.get(column)
        if _is_blank(value):
            continue
        try:
            numeric_value = int(float(str(value)))
        except ValueError:
            result.add_error(row_index, column, "Value must be 0 or 1.")
            continue
        if numeric_value not in {0, 1}:
            result.add_error(row_index, column, "Value must be 0 or 1.")

    token = str(row.get("token") or "").strip()
    safra = str(row.get("safra_ref_uso") or "").strip()
    if not token:
        result.add_error(row_index, "token", "Token is required.")
    elif token in tokens_by_safra[safra]:
        result.add_error(row_index, "token", "Duplicated token in the same safra.")
    else:
        tokens_by_safra[safra].add(token)


def iter_validated_rows(text_stream: TextIO, result: ParseResult) -> Iterator[Dict[str, Any]]:
    """Stream-validate a CSV text stream, yielding one normalized row at a time.

    Validation issues are recorded on ``result``; ``result.row_count`` tracks the
    number of data rows seen. Callers consume rows lazily so the full file is
    never materialized in memory. Reading the stream may raise ``UnicodeDecodeError``
    when the underlying bytes are not valid UTF-8 — callers handle that.
    """
    reader = csv.DictReader(text_stream)
    fieldnames = reader.fieldnames or []

    missing = [column for column in REQUIRED_COLUMNS if column not in fieldnames]
    if missing:
        for column in missing:
            result.add_error(0, column, "Required column is missing.")
        return

    tokens_by_safra: Dict[str, set] = defaultdict(set)

    for row_index, row in enumerate(reader, start=1):
        _validate_row(row, row_index, tokens_by_safra, result)
        result.row_count += 1
        yield {column: row.get(column) for column in REQUIRED_COLUMNS}

    if result.row_count == 0:
        result.add_warning(0, "file", "CSV has no data rows.")


def parse_csv_bytes(content: bytes) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Parse a CSV held fully in memory. Retained for callers/tests that already
    have the bytes; large uploads should stream via ``iter_validated_rows``."""
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        return [], [_issue(0, "file", "Arquivo não é um CSV de texto UTF-8 válido.")], []
    result = ParseResult()
    rows = list(iter_validated_rows(io.StringIO(text), result))
    return rows, result.errors, result.warnings
