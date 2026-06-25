import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.modules.otimizador.models import OptimizationRun  # noqa: E402


def test_run_tem_results_prefix():
    assert "results_prefix" in OptimizationRun.__table__.columns
