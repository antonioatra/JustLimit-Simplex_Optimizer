from typing import Any, Dict

from app.core.database import SessionLocal
from app.modules.resultados.service import results_service


def handle_simulation_completed(payload: Dict[str, Any]) -> Dict[str, Any]:
    db = SessionLocal()
    try:
        metrics = results_service.materialize_simulation_completed(
            db=db,
            payload=payload,
        )
        return {
            "status": "completed",
            "run_id": payload["run_id"],
            "metrics": metrics,
        }
    finally:
        db.close()


def handle_export_requested(payload: Dict[str, Any]) -> Dict[str, Any]:
    db = SessionLocal()
    try:
        export = results_service.process_export_requested(
            db=db,
            payload=payload,
        )
        return {
            "status": export.status,
            "run_id": export.run_id,
            "export_id": export.id,
            "download_url": export.download_url,
        }
    finally:
        db.close()
