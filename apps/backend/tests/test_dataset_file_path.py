import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.modules.simulacao.models import Dataset  # noqa: E402


def test_dataset_tem_coluna_file_path():
    assert hasattr(Dataset, "file_path")
    assert "file_path" in Dataset.__table__.columns
