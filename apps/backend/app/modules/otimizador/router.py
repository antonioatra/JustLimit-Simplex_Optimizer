from typing import Any, Dict

from fastapi import APIRouter, Depends, Path as PathParam, status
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


NOT_FOUND_RESPONSE = {404: {"description": "Run de otimização ou cenário não encontrado."}}
VALIDATION_ERROR_RESPONSE = {422: {"description": "Parâmetros inválidos ou payload fora do contrato."}}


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
        "results_ready": bool(run.results_ready),
        "metadata": run.solver_metadata or {},
    }


@router.post(
    "",
    response_model=OptimizationRunResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Criar e enfileirar otimização",
    description=(
        "Cria um registro de run para o cenário informado, publica a tarefa Celery "
        "e retorna o status inicial para polling."
    ),
    response_description="Run criado e enfileirado para processamento assíncrono.",
    responses={
        400: {"description": "Cenário inválido ou dataset associado inválido."},
        **NOT_FOUND_RESPONSE,
        **VALIDATION_ERROR_RESPONSE,
        202: {"description": "Otimização aceita e enfileirada."},
    },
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


@router.get(
    "/{run_id}",
    response_model=OptimizationRunResponse,
    summary="Consultar run de otimização",
    description="Retorna dados completos do run, incluindo status, objetivo, erro e metadados do solver.",
    response_description="Run de otimização encontrado.",
    responses={**NOT_FOUND_RESPONSE, **VALIDATION_ERROR_RESPONSE},
)
def get_optimization(
    run_id: str = PathParam(..., description="UUID do run de otimização."),
    db: Session = Depends(get_db),
):
    return serialize_run(optimization_service.get_run_or_404(db, run_id))


@router.get(
    "/{run_id}/status",
    response_model=OptimizationStatusResponse,
    summary="Consultar status do run",
    description="Endpoint leve para polling de status de uma otimização em andamento ou finalizada.",
    response_description="Status atual do run.",
    responses={**NOT_FOUND_RESPONSE, **VALIDATION_ERROR_RESPONSE},
)
def get_status(
    run_id: str = PathParam(..., description="UUID do run de otimização."),
    db: Session = Depends(get_db),
):
    run = optimization_service.get_status(db, run_id)
    return {
        "run_id": run.id,
        "job_id": run.job_id,
        "status": run.status,
        "error_message": run.error_message,
        "results_ready": bool(run.results_ready),
    }


@router.post(
    "/{run_id}/cancel",
    response_model=OptimizationStatusResponse,
    summary="Cancelar run de otimização",
    description="Marca o run como cancelado quando ele ainda não está em estado final.",
    response_description="Status do run após tentativa de cancelamento.",
    responses={
        409: {"description": "Run já está finalizado e não pode ser cancelado."},
        **NOT_FOUND_RESPONSE,
        **VALIDATION_ERROR_RESPONSE,
    },
)
def cancel(
    run_id: str = PathParam(..., description="UUID do run de otimização."),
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


@router.post(
    "/{run_id}/retry",
    response_model=RetryResponse,
    summary="Reprocessar run com falha",
    description="Reenfileira uma otimização que terminou em `FAILED` e retorna o novo task id do Celery.",
    response_description="Run reenfileirado para retentativa.",
    responses={
        409: {"description": "Somente runs com status FAILED podem ser reprocessados."},
        **NOT_FOUND_RESPONSE,
        **VALIDATION_ERROR_RESPONSE,
    },
)
def retry(
    run_id: str = PathParam(..., description="UUID do run de otimização."),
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
