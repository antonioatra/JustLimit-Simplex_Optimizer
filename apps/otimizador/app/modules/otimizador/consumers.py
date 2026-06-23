from typing import Any, Dict

from app.core.database import SessionLocal
from app.modules.otimizador.service import optimization_service


def handle_simulation_requested(payload: Dict[str, Any]) -> Dict[str, Any]:
    db = SessionLocal()
    try:
        run = optimization_service.process_requested_simulation(
            db=db,
            payload=payload,
        )
        return {
            "status": run.status,
            "run_id": run.id,
            "job_id": run.job_id,
        }
    finally:
        db.close()