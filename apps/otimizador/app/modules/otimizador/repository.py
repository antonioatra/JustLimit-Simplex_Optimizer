import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.modules.otimizador.models import OptimizationError, OptimizationLog, OptimizationRun


FINISHED_STATUSES = {"COMPLETED", "FAILED", "CANCELED"}


def _now() -> datetime:
    return datetime.now(timezone.utc)


class OptimizationRepository:
    def create_run(
        self,
        db: Session,
        scenario_id: int,
        dataset_id: int,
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
        db.flush()  # atribui run.id antes do commit para o log referenciar corretamente
        db.add(OptimizationLog(run_id=run.id, status="PENDING", message="Optimization run created."))
        db.commit()
        db.refresh(run)
        return run

    def get_run(self, db: Session, run_id: str) -> Optional[OptimizationRun]:
        return db.query(OptimizationRun).filter(OptimizationRun.id == run_id).first()

    def set_results_ready(self, db: Session, run_id: str) -> None:
        """Marca que a tabela de resultados por-cliente terminou de ser gravada."""
        run = self.get_run(db, run_id)
        if run is not None:
            run.results_ready = True
            run.updated_at = _now()
            db.add(run)
            db.commit()

    def set_status(
        self,
        db: Session,
        run: OptimizationRun,
        status: str,
        message: str,
    ) -> OptimizationRun:
        run.status = status
        run.updated_at = _now()
        if status in FINISHED_STATUSES:
            run.completed_at = _now()
        db.add(OptimizationLog(run_id=run.id, status=status, message=message))
        db.commit()
        db.refresh(run)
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
        run.solver_metadata = {
            **(run.solver_metadata or {}),
            **metadata,
        }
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
        return self.set_status(db, run, "FAILED", error_message)


optimization_repository = OptimizationRepository()
