from celery import Celery

from app.core.config import get_settings


settings = get_settings()

celery_app = Celery(
    "banco_pan_backend",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=[
        "app.workers.optimization_worker",
        "app.workers.results_worker",
        "app.workers.export_worker",
    ],
)

celery_app.conf.update(
    accept_content=["json"],
    result_serializer="json",
    task_acks_late=True,
    task_default_queue="default",
    task_routes={
        "workers.optimization.*": {"queue": "optimization"},
        "workers.results.*": {"queue": "results"},
        "workers.export.*": {"queue": "exports"},
    },
    task_serializer="json",
    task_track_started=True,
    timezone=settings.celery_timezone,
    worker_prefetch_multiplier=1,
)

# Keep the task registry populated when the Celery app is imported by tests,
# scripts or the Celery CLI.
import app.workers.export_worker  # noqa: E402,F401
import app.workers.optimization_worker  # noqa: E402,F401
import app.workers.results_worker  # noqa: E402,F401
