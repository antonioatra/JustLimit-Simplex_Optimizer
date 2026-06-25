from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Path as PathParam, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user_id
from app.modules.otimizador.schemas import (
    BenchmarkValidationRequest,
    BenchmarkValidationResponse,
    OptimizationCompareRequest,
    OptimizationCompareResponse,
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
    metadata = run.solver_metadata or {}
    return {
        "run_id": run.id,
        "job_id": run.job_id,
        "scenario_id": run.scenario_id,
        "dataset_id": run.dataset_id,
        "status": run.status,
        "solver_name": run.solver_name,
        "objective_value": run.objective_value,
        "objective_function_value": metadata.get("objective_function_value"),
        "objective_function_value_current_bank": metadata.get("objective_function_value_current_bank"),
        "objective_function_value_current_bank_eligible": metadata.get(
            "objective_function_value_current_bank_eligible"
        ),
        "objective_function_value_current_bank_all_clients": metadata.get(
            "objective_function_value_current_bank_all_clients"
        ),
        "objective_function_value_final_solution": metadata.get("objective_function_value_final_solution"),
        "requested_solver": metadata.get("requested_solver"),
        "execution_time_ms": metadata.get("execution_time_ms"),
        "feasible": metadata.get("feasible"),
        "error_message": run.error_message,
        "results_ready": bool(run.results_ready),
        "metadata": metadata,
    }


@router.post(
    "",
    response_model=OptimizationRunResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Criar e enfileirar otimização",
    description=(
        "Cria um registro de run para o cenário informado, publica a tarefa Celery "
        "e retorna o status inicial para polling. O corpo aceita `solver=dantzig_wolfe` "
        "(padrão) ou `solver=highs` para usar o solver de referência SciPy HiGHS."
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
        solver_name=payload.solver,
    )
    return serialize_run(run)


@router.post(
    "/comparar",
    response_model=OptimizationCompareResponse,
    summary="Comparar Dantzig-Wolfe e HiGHS no mesmo cenário",
    description=(
        "Executa o mesmo cenário nos dois otimizadores em uma única chamada e retorna "
        "as soluções, métricas, tempos, viabilidade e diferenças lado a lado. "
        "Esta execução é síncrona, não persiste um run de otimização, mas salva "
        "um snapshot JSON completo da comparação no storage do backend."
    ),
    response_description="Comparação lado a lado dos dois solvers.",
    responses={
        400: {"description": "Cenário inválido ou dataset associado inválido."},
        **NOT_FOUND_RESPONSE,
        **VALIDATION_ERROR_RESPONSE,
    },
)
def compare_solvers(
    payload: OptimizationCompareRequest,
    db: Session = Depends(get_db),
    actor_id: str = Depends(get_current_user_id),
):
    return optimization_service.compare_solvers(
        db=db,
        scenario_id=payload.scenario_id,
        include_client_results=payload.include_client_results,
        max_client_results=payload.max_client_results,
        actor_id=actor_id,
    )


@router.get(
    "/comparar/{scenario_id}",
    response_model=OptimizationCompareResponse,
    summary="Recuperar comparação salva de solvers",
    description=(
        "Recupera do storage do backend a última comparação salva para um cenário, "
        "ou uma comparação específica quando `comparison_id` é informado."
    ),
    response_description="Comparação previamente persistida no storage.",
    responses={**NOT_FOUND_RESPONSE, **VALIDATION_ERROR_RESPONSE},
)
def get_solver_comparison(
    scenario_id: int = PathParam(..., ge=1, description="ID do cenário comparado."),
    comparison_id: Optional[str] = Query(None, description="ID da comparação. Se omitido, retorna a última."),
    include_client_results: bool = Query(True, description="Inclui soluções por cliente."),
    max_client_results: Optional[int] = Query(None, ge=1, description="Limita clientes retornados."),
    db: Session = Depends(get_db),
):
    return optimization_service.get_solver_comparison(
        db=db,
        scenario_id=scenario_id,
        comparison_id=comparison_id,
        include_client_results=include_client_results,
        max_client_results=max_client_results,
    )


@router.post(
    "/benchmark/validar",
    response_model=BenchmarkValidationResponse,
    summary="Validar cenários essenciais contra benchmark",
    description=(
        "Executa os cenários essenciais versionados no backend, compara a FO do "
        "Dantzig-Wolfe contra o benchmark do parceiro/HiGHS, verifica a viabilidade "
        "das restrições e registra os ajustes de modelagem necessários por cenário. "
        "O relatório completo é salvo no storage do backend."
    ),
    response_description="Relatório de validação de benchmark.",
    responses={
        400: {"description": "Cenário essencial desconhecido ou parâmetro inválido."},
        **VALIDATION_ERROR_RESPONSE,
    },
)
def validate_partner_benchmarks(
    payload: BenchmarkValidationRequest,
    actor_id: str = Depends(get_current_user_id),
):
    return optimization_service.validate_partner_benchmarks(
        scenario_ids=payload.scenario_ids,
        objective_tolerance=payload.objective_tolerance,
        actor_id=actor_id,
    )


@router.get(
    "/benchmark/validacoes/{validation_id}",
    response_model=BenchmarkValidationResponse,
    summary="Recuperar validação de benchmark",
    description=(
        "Recupera do storage uma validação de benchmark já persistida. Use "
        "`latest` como validation_id para consultar o relatório mais recente."
    ),
    response_description="Relatório de validação de benchmark persistido.",
    responses={**NOT_FOUND_RESPONSE, **VALIDATION_ERROR_RESPONSE},
)
def get_benchmark_validation(
    validation_id: str = PathParam(..., description="ID da validação ou latest."),
):
    return optimization_service.get_benchmark_validation(
        validation_id=None if validation_id == "latest" else validation_id,
    )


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
