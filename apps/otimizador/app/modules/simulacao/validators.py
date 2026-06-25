from fastapi import HTTPException, status

from app.modules.simulacao.models import Dataset
from app.shared.enums import DatasetStatus


def assert_dataset_valid(dataset: Dataset) -> None:
    """Raise 422 if the dataset has validation errors blocking optimization."""
    if dataset is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dataset not found.",
        )
    if dataset.status != DatasetStatus.VALID:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Dataset has {dataset.error_count} validation error(s). Fix the CSV before running.",
        )
