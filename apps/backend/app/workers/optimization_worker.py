from typing import Any, Dict

from app.core.celery_app import celery_app


@celery_app.task(
    bind=True,
    name="workers.optimization.process_simulation_requested",
)
def process_simulation_requested(self, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Placeholder task for the future optimization pipeline."""
    return {
        "status": "not_implemented",
        "task_id": self.request.id,
        "event": "simulation.requested",
        "payload": payload,
    }
