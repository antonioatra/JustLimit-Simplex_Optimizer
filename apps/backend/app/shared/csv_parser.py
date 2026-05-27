import csv
import io
from collections import defaultdict
from typing import Any, Dict, List, Tuple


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


def _issue(row_number: int, field: str, message: str) -> Dict[str, Any]:
    return {"row": row_number, "field": field, "message": message}


def _is_blank(value: Any) -> bool:
    return value is None or str(value).strip().lower() in {"", "null", "none", "nan"}


def _to_float(value: Any) -> float:
    if _is_blank(value):
        return 0.0
    return float(str(value).replace(",", "."))


def parse_csv_bytes(content: bytes) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]]]:
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        return [], [_issue(0, "file", "Arquivo não é um CSV de texto UTF-8 válido.")], []
    reader = csv.DictReader(io.StringIO(text))
    fieldnames = reader.fieldnames or []
    errors: List[Dict[str, Any]] = []
    warnings: List[Dict[str, Any]] = []

    missing = [column for column in REQUIRED_COLUMNS if column not in fieldnames]
    if missing:
        for column in missing:
            errors.append(_issue(0, column, "Required column is missing."))
        return [], errors, warnings

    rows: List[Dict[str, Any]] = []
    tokens_by_safra: Dict[str, set] = defaultdict(set)

    for row_index, row in enumerate(reader, start=1):
        normalized = {column: row.get(column) for column in REQUIRED_COLUMNS}
        rows.append(normalized)

        pd_value = row.get("pd_produto")
        try:
            pd_float = _to_float(pd_value)
            if pd_float < 0 or pd_float > 1:
                errors.append(_issue(row_index, "pd_produto", "Value must be between 0 and 1."))
        except ValueError:
            errors.append(_issue(row_index, "pd_produto", "Value must be numeric."))

        for column in NON_NEGATIVE_COLUMNS:
            try:
                if _to_float(row.get(column)) < 0:
                    errors.append(_issue(row_index, column, "Value cannot be negative."))
            except ValueError:
                errors.append(_issue(row_index, column, "Value must be numeric."))

        for column in BINARY_COLUMNS:
            value = row.get(column)
            if _is_blank(value):
                continue
            try:
                numeric_value = int(float(str(value)))
            except ValueError:
                errors.append(_issue(row_index, column, "Value must be 0 or 1."))
                continue
            if numeric_value not in {0, 1}:
                errors.append(_issue(row_index, column, "Value must be 0 or 1."))

        token = str(row.get("token") or "").strip()
        safra = str(row.get("safra_ref_uso") or "").strip()
        if not token:
            errors.append(_issue(row_index, "token", "Token is required."))
        elif token in tokens_by_safra[safra]:
            errors.append(_issue(row_index, "token", "Duplicated token in the same safra."))
        else:
            tokens_by_safra[safra].add(token)

    if not rows:
        warnings.append(_issue(0, "file", "CSV has no data rows."))

    return rows, errors, warnings
