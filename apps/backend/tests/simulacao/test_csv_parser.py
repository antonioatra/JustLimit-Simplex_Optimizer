"""Unit tests for app/shared/csv_parser.py."""

import pytest

from app.shared.csv_parser import REQUIRED_COLUMNS, parse_csv_bytes
from tests.simulacao.helpers import CSV_HEADERS, default_row, make_csv


# --------------------------------------------------------------------------- #
# Valid CSV
# --------------------------------------------------------------------------- #


class TestValidCsv:
    def test_single_row_no_errors(self):
        rows, errors, warnings = parse_csv_bytes(make_csv(default_row()))
        assert len(rows) == 1
        assert errors == []
        assert warnings == []

    def test_multiple_rows_all_parsed(self):
        csv_bytes = make_csv(default_row(token="A"), default_row(token="B"), default_row(token="C"))
        rows, errors, _ = parse_csv_bytes(csv_bytes)
        assert len(rows) == 3
        assert errors == []

    def test_pd_at_boundary_zero_is_valid(self):
        _, errors, _ = parse_csv_bytes(make_csv(default_row(pd_produto="0.0")))
        assert not any(e["field"] == "pd_produto" for e in errors)

    def test_pd_at_boundary_one_is_valid(self):
        _, errors, _ = parse_csv_bytes(make_csv(default_row(pd_produto="1.0")))
        assert not any(e["field"] == "pd_produto" for e in errors)

    def test_binary_flags_zero_and_one_valid(self):
        csv_bytes = make_csv(
            default_row(flag_filtros="0", flag_contrato="0", flag_ativacao="0", token="A"),
            default_row(flag_filtros="1", flag_contrato="1", flag_ativacao="1", token="B"),
        )
        _, errors, _ = parse_csv_bytes(csv_bytes)
        binary_fields = {"flag_filtros", "flag_contrato", "flag_ativacao"}
        assert not any(e["field"] in binary_fields for e in errors)

    def test_same_token_different_safra_is_valid(self):
        csv_bytes = make_csv(
            default_row(token="same", safra_ref_uso="2024-01"),
            default_row(token="same", safra_ref_uso="2024-02"),
        )
        _, errors, _ = parse_csv_bytes(csv_bytes)
        assert not any(e["field"] == "token" for e in errors)


# --------------------------------------------------------------------------- #
# Missing columns
# --------------------------------------------------------------------------- #


class TestMissingColumns:
    def test_missing_token_column_reports_error(self):
        headers_no_token = [h for h in CSV_HEADERS if h != "token"]
        line = ",".join(headers_no_token) + "\n"
        line += "2024-01,700,0.05,600,550,3000,100,0,0.8,0.7,5000,25-35,10000,1,1,0.0\n"
        rows, errors, _ = parse_csv_bytes(line.encode("utf-8"))
        assert rows == []
        assert any(e["field"] == "token" for e in errors)

    def test_unrelated_header_reports_all_missing_columns(self):
        csv_bytes = b"irrelevant_col\nvalue\n"
        rows, errors, _ = parse_csv_bytes(csv_bytes)
        assert rows == []
        assert len(errors) == len(REQUIRED_COLUMNS)


# --------------------------------------------------------------------------- #
# pd_produto validation
# --------------------------------------------------------------------------- #


class TestPdProduto:
    def test_above_one_is_error(self):
        _, errors, _ = parse_csv_bytes(make_csv(default_row(pd_produto="1.5")))
        assert any(e["field"] == "pd_produto" for e in errors)

    def test_negative_is_error(self):
        _, errors, _ = parse_csv_bytes(make_csv(default_row(pd_produto="-0.01")))
        assert any(e["field"] == "pd_produto" for e in errors)

    def test_non_numeric_is_error(self):
        _, errors, _ = parse_csv_bytes(make_csv(default_row(pd_produto="abc")))
        assert any(e["field"] == "pd_produto" for e in errors)


# --------------------------------------------------------------------------- #
# Non-negative columns
# --------------------------------------------------------------------------- #


class TestNonNegativeColumns:
    def test_negative_limite_ofertado_is_error(self):
        _, errors, _ = parse_csv_bytes(make_csv(default_row(limite_ofertado="-100")))
        assert any(e["field"] == "limite_ofertado" for e in errors)

    def test_negative_renda_estimada_is_error(self):
        _, errors, _ = parse_csv_bytes(make_csv(default_row(renda_estimada="-1")))
        assert any(e["field"] == "renda_estimada" for e in errors)

    def test_negative_capacidade_pagamento_is_error(self):
        _, errors, _ = parse_csv_bytes(make_csv(default_row(capacidade_pagamento="-500")))
        assert any(e["field"] == "capacidade_pagamento" for e in errors)


# --------------------------------------------------------------------------- #
# Binary flag columns
# --------------------------------------------------------------------------- #


class TestBinaryColumns:
    def test_flag_filtros_value_two_is_error(self):
        _, errors, _ = parse_csv_bytes(make_csv(default_row(flag_filtros="2")))
        assert any(e["field"] == "flag_filtros" for e in errors)

    def test_flag_contrato_non_numeric_is_error(self):
        _, errors, _ = parse_csv_bytes(make_csv(default_row(flag_contrato="yes")))
        assert any(e["field"] == "flag_contrato" for e in errors)

    def test_flag_ativacao_negative_is_error(self):
        _, errors, _ = parse_csv_bytes(make_csv(default_row(flag_ativacao="-1")))
        assert any(e["field"] == "flag_ativacao" for e in errors)


# --------------------------------------------------------------------------- #
# Token validation
# --------------------------------------------------------------------------- #


class TestTokenValidation:
    def test_empty_token_is_error(self):
        _, errors, _ = parse_csv_bytes(make_csv(default_row(token="")))
        assert any(e["field"] == "token" for e in errors)

    def test_duplicate_token_same_safra_is_error(self):
        csv_bytes = make_csv(
            default_row(token="dup", safra_ref_uso="2024-01"),
            default_row(token="dup", safra_ref_uso="2024-01"),
        )
        _, errors, _ = parse_csv_bytes(csv_bytes)
        assert any(e["field"] == "token" and "Duplicated" in e["message"] for e in errors)

    def test_only_second_duplicate_triggers_error(self):
        csv_bytes = make_csv(
            default_row(token="dup", safra_ref_uso="2024-01"),
            default_row(token="dup", safra_ref_uso="2024-01"),
        )
        _, errors, _ = parse_csv_bytes(csv_bytes)
        dup_errors = [e for e in errors if "Duplicated" in e["message"]]
        assert len(dup_errors) == 1
        assert dup_errors[0]["row"] == 2


# --------------------------------------------------------------------------- #
# Empty CSV
# --------------------------------------------------------------------------- #


class TestEmptyCsv:
    def test_header_only_produces_warning(self):
        csv_bytes = (",".join(CSV_HEADERS) + "\n").encode("utf-8")
        rows, errors, warnings = parse_csv_bytes(csv_bytes)
        assert rows == []
        assert errors == []
        assert any(w["field"] == "file" for w in warnings)
