from typing import Any, Dict

from app.core.celery_app import celery_app


@celery_app.task(
    bind=True,
    name="workers.results.materialize_simulation_completed",
)
def materialize_simulation_completed(self, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Placeholder task for result materialization."""
    return {
        "status": "not_implemented",
        "task_id": self.request.id,
        "event": "simulation.completed",
        "payload": payload,
    }
