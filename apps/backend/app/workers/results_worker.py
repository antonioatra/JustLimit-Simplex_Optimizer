from typing import Any, Dict

from app.core.celery_app import celery_app


@celery_app.task(
    bind=True,
    name="workers.results.materialize_simulation_completed",
)
def materialize_simulation_completed(self, payload: Dict[str, Any]) -> Dict[str, Any]:
    from app.modules.resultados.consumers import handle_simulation_completed

    result = handle_simulation_completed(payload)
    result["task_id"] = self.request.id
    return result
