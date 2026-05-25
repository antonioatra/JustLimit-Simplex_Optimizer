from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.modules.resultados.repository import results_repository


def record_audit(
    db: Session,
    event_type: str,
    actor_id: str = "system",
    run_id: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
) -> None:
    results_repository.create_audit(
        db=db,
        event_type=event_type,
        actor_id=actor_id,
        run_id=run_id,
        details=details or {},
    )
