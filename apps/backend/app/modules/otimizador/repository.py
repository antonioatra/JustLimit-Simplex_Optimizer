import uuid
from datetime import datetime
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.modules.otimizador.models import OptimizationError, OptimizationLog, OptimizationRun


FINISHED_STATUSES = {"COMPLETED", "FAILED", "CANCELED"}


class OptimizationRepository:
    def create_run(
        self,
        db: Session,
        scenario_id: str,
        dataset_id: str,
        user_id: str,
    ) -> OptimizationRun:
        run = OptimizationRun(
            job_id=str(uuid.uuid4()),
            scenario_id=scenario_id,
            dataset_id=dataset_id,
            user_id=user_id,
            status="PENDING",
            solver_metadata={},
        )
        db.add(run)
        db.commit()
        db.refresh(run)
        self.add_log(db, run.id, run.status, "Optimization run created.")
        return run

    def get_run(self, db: Session, run_id: str) -> Optional[OptimizationRun]:
        return db.query(OptimizationRun).filter(OptimizationRun.id == run_id).first()

    def set_status(
        self,
        db: Session,
        run: OptimizationRun,
        status: str,
        message: str,
    ) -> OptimizationRun:
        run.status = status
        run.updated_at = datetime.utcnow()
        if status in FINISHED_STATUSES:
            run.completed_at = datetime.utcnow()
        db.add(run)
        db.commit()
        db.refresh(run)
        self.add_log(db, run.id, status, message)
        return run

    def mark_completed(
        self,
        db: Session,
        run: OptimizationRun,
        solver_name: str,
        objective_value: float,
        metadata: Dict[str, Any],
    ) -> OptimizationRun:
        run.solver_name = solver_name
        run.objective_value = objective_value
        run.solver_metadata = metadata
        return self.set_status(db, run, "COMPLETED", "Optimization completed.")

    def mark_failed(
        self,
        db: Session,
        run: OptimizationRun,
        error_code: str,
        error_message: str,
    ) -> OptimizationRun:
        run.error_message = error_message
        db.add(
            OptimizationError(
                run_id=run.id,
                error_code=error_code,
                error_message=error_message,
            )
        )
        db.commit()
        return self.set_status(db, run, "FAILED", error_message)

    def add_log(
        self,
        db: Session,
        run_id: str,
        status: str,
        message: str,
    ) -> OptimizationLog:
        log = OptimizationLog(run_id=run_id, status=status, message=message)
        db.add(log)
        db.commit()
        db.refresh(log)
        return log


optimization_repository = OptimizationRepository()