from typing import Any, Dict

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user_id
from app.modules.otimizador.schemas import (
    OptimizationCreateRequest,
    OptimizationRunResponse,
    OptimizationStatusResponse,
    RetryResponse,
)
from app.modules.otimizador.service import optimization_service


router = APIRouter(prefix="/otimizacoes", tags=["Otimizador"])


def serialize_run(run: Any) -> Dict[str, Any]:
    return {
        "run_id": run.id,
        "job_id": run.job_id,
        "scenario_id": run.scenario_id,
        "dataset_id": run.dataset_id,
        "status": run.status,
        "solver_name": run.solver_name,
        "objective_value": run.objective_value,
        "error_message": run.error_message,
        "metadata": run.solver_metadata or {},
    }


@router.post(
    "",
    response_model=OptimizationRunResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def create_optimization(
    payload: OptimizationCreateRequest,
    db: Session = Depends(get_db),
    actor_id: str = Depends(get_current_user_id),
):
    run = optimization_service.create_optimization(
        db=db,
        scenario_id=payload.scenario_id,
        actor_id=payload.user_id or actor_id,
    )
    return serialize_run(run)


@router.get("/{run_id}", response_model=OptimizationRunResponse)
def get_optimization(
    run_id: str,
    db: Session = Depends(get_db),
):
    return serialize_run(optimization_service.get_run_or_404(db, run_id))


@router.get("/{run_id}/status", response_model=OptimizationStatusResponse)
def get_status(
    run_id: str,
    db: Session = Depends(get_db),
):
    run = optimization_service.get_status(db, run_id)
    return {
        "run_id": run.id,
        "job_id": run.job_id,
        "status": run.status,
        "error_message": run.error_message,
    }


@router.post("/{run_id}/cancel", response_model=OptimizationStatusResponse)
def cancel(
    run_id: str,
    db: Session = Depends(get_db),
    actor_id: str = Depends(get_current_user_id),
):
    run = optimization_service.cancel_run(db, run_id, actor_id)
    return {
        "run_id": run.id,
        "job_id": run.job_id,
        "status": run.status,
        "error_message": run.error_message,
    }


@router.post("/{run_id}/retry", response_model=RetryResponse)
def retry(
    run_id: str,
    db: Session = Depends(get_db),
    actor_id: str = Depends(get_current_user_id),
):
    result = optimization_service.retry_run(db, run_id, actor_id)
    run = result["run"]
    return {
        "run_id": run.id,
        "job_id": run.job_id,
        "status": run.status,
        "celery_task_id": result["celery_task_id"],
    }