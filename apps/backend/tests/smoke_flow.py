import os
import sys
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

os.environ["DATABASE_URL"] = "sqlite:////tmp/banco-pan-backend-setup-smoke.db"
os.environ["STORAGE_DIR"] = "/tmp/banco-pan-backend-setup-storage"

from fastapi.testclient import TestClient  # noqa: E402

from app.core.celery_app import celery_app  # noqa: E402
from app.main import app  # noqa: E402


def main() -> None:
    with TestClient(app) as client:
        response = client.get("/health")
        assert response.status_code == 200, response.text
        assert response.json() == {"status": "ok"}

    expected_tasks = {
        "workers.optimization.process_simulation_requested",
        "workers.results.materialize_simulation_completed",
        "workers.export.process_export_requested",
    }
    registered_tasks = set(celery_app.tasks.keys())
    missing_tasks = expected_tasks - registered_tasks
    assert not missing_tasks, f"Missing Celery tasks: {sorted(missing_tasks)}"

    print("smoke ok: health endpoint and celery task registry")


if __name__ == "__main__":
    main()
