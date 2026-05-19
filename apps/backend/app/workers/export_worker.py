from typing import Any, Dict

from app.core.celery_app import celery_app


@celery_app.task(
    bind=True,
    name="workers.export.process_export_requested",
)
def process_export_requested(self, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Placeholder task for asynchronous exports."""
    return {
        "status": "not_implemented",
        "task_id": self.request.id,
        "event": "export.requested",
        "payload": payload,
    }
