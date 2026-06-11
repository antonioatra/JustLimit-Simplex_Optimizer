from typing import Any, Dict, List, Optional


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


class ParseResult:
    """Accumulates validation outcomes without holding every issue in memory.

    Counts are always exact; only the first ``max_stored_issues`` of each kind
    are kept so a multi-million-row file with pervasive errors cannot exhaust
    memory. ``max_stored_issues=None`` keeps everything.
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
