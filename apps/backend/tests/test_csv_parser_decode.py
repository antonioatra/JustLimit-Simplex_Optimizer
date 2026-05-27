"""Testes do tratamento de CSV não-UTF-8 em parse_csv_bytes."""

from app.shared.csv_parser import parse_csv_bytes


def test_non_utf8_bytes_return_validation_error_not_exception():
    # 0xFF não é UTF-8 válido
    rows, errors, warnings = parse_csv_bytes(b"\xff\xfe\x00bad")
    assert rows == []
    assert any(e["field"] == "file" for e in errors)
