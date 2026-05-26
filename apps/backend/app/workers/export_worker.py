from typing import Any, Dict

from app.core.celery_app import celery_app


@celery_app.task(
    bind=True,
    name="workers.export.process_export_requested",
)
def process_export_requested(self, payload: Dict[str, Any]) -> Dict[str, Any]:
    from app.modules.resultados.consumers import handle_export_requested

    result = handle_export_requested(payload)
    result["task_id"] = self.request.id
    return result
