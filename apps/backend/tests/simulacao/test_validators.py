"""Unit tests for app/modules/simulacao/validators.py."""

import types

import pytest
from fastapi import HTTPException

from app.modules.simulacao.validators import assert_dataset_valid
from app.shared.enums import DatasetStatus


def _dataset(status: str, error_count: int = 0) -> types.SimpleNamespace:
    """Build a minimal duck-typed Dataset stub (validator only reads .status and .error_count)."""
    return types.SimpleNamespace(status=status, error_count=error_count)


def test_valid_dataset_does_not_raise():
    assert_dataset_valid(_dataset(DatasetStatus.VALID))


def test_none_dataset_raises_404():
    with pytest.raises(HTTPException) as exc_info:
        assert_dataset_valid(None)
    assert exc_info.value.status_code == 404


def test_invalid_dataset_raises_422():
    with pytest.raises(HTTPException) as exc_info:
        assert_dataset_valid(_dataset(DatasetStatus.INVALID, error_count=2))
    assert exc_info.value.status_code == 422


def test_invalid_dataset_error_count_in_message():
    with pytest.raises(HTTPException) as exc_info:
        assert_dataset_valid(_dataset(DatasetStatus.INVALID, error_count=5))
    assert "5" in exc_info.value.detail


def test_invalid_dataset_with_zero_errors_still_raises_422():
    # Status INVALID even if error_count happens to be 0
    with pytest.raises(HTTPException) as exc_info:
        assert_dataset_valid(_dataset(DatasetStatus.INVALID, error_count=0))
    assert exc_info.value.status_code == 422
