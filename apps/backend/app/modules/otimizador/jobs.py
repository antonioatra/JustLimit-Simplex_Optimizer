from typing import Any, Dict

from celery.result import AsyncResult

from app.workers.optimization_worker import process_simulation_requested


def enqueue_simulation_requested(payload: Dict[str, Any]) -> AsyncResult:
    return process_simulation_requested.delay(payload)