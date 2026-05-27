from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Path as PathParam, Query, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import conflict
from app.core.security import get_current_user_id
from app.modules.resultados.filters import build_client_filters
from app.modules.resultados.schemas import (
    AuditLogResponse,
    ClientDetailResponse,
    ClientResultsPage,
    ComparisonResponse,
    DistributionResponse,
    ExportRequest,
    ExportResponse,
    HistoryItem,
)
from app.modules.resultados.service import results_service


router = APIRouter(prefix="/resultados", tags=["Resultados"])


NOT_FOUND_RESPONSE = {404: {"description": "Resultado, run, cliente ou exportação não encontrado."}}
VALIDATION_ERROR_RESPONSE = {422: {"description": "Parâmetros inválidos ou payload fora do contrato."}}


def serialize_export(export: Any) -> Dict[str, Any]:
    return {
        "export_id": export.id,
        "run_id": export.run_id,
        "job_id": export.job_id,
        "export_type": export.export_type,
        "status": export.status,
        "storage_path": export.storage_path,
        "download_url": export.download_url,
        "error_message": export.error_message,
    }


@router.get(
    "/historico",
    response_model=List[HistoryItem],
    summary="Listar histórico de runs",
    description="Lista os runs de otimização conhecidos, ordenados pelos mais recentes.",
    response_description="Lista resumida de runs.",
    responses={**VALIDATION_ERROR_RESPONSE},
)
def history(
    limit: int = Query(50, ge=1, le=200, description="Quantidade máxima de runs retornados."),
    db: Session = Depends(get_db),
):
    return results_service.history(db, limit=limit)


@router.get(
    "/historico/{run_id}",
    response_model=HistoryItem,
    summary="Consultar item do histórico",
    description="Retorna metadados históricos de um run específico.",
    response_description="Item de histórico encontrado.",
    responses={**NOT_FOUND_RESPONSE, **VALIDATION_ERROR_RESPONSE},
)
def history_detail(
    run_id: str = PathParam(..., description="UUID ou identificador lógico do run."),
    db: Session = Depends(get_db),
):
    return results_service.history_detail(db, run_id)


@router.get(
    "/exports/{export_id}",
    response_model=ExportResponse,
    summary="Consultar exportação por ID",
    description="Retorna status e metadados de uma exportação independente do run.",
    response_description="Exportação encontrada.",
    responses={**NOT_FOUND_RESPONSE, **VALIDATION_ERROR_RESPONSE},
)
def get_export_by_id(
    export_id: str = PathParam(..., description="UUID da exportação."),
    db: Session = Depends(get_db),
):
    return serialize_export(results_service.get_export(db, export_id))


@router.get(
    "/auditoria",
    response_model=List[AuditLogResponse],
    summary="Listar logs de auditoria",
    description="Lista eventos de auditoria, opcionalmente filtrados por run.",
    response_description="Logs de auditoria.",
    responses={**VALIDATION_ERROR_RESPONSE},
)
def audit_logs(
    run_id: Optional[str] = Query(None, description="Filtra logs por UUID/identificador do run."),
    limit: int = Query(100, ge=1, le=500, description="Quantidade máxima de logs retornados."),
    db: Session = Depends(get_db),
):
    return results_service.list_audit_logs(db, run_id=run_id, limit=limit)


@router.get(
    "/{run_id}/clientes",
    response_model=ClientResultsPage,
    summary="Listar resultados por cliente",
    description=(
        "Retorna resultados individuais da otimização para um run, com filtros por token, "
        "risco, decisão, safra, score, PD e renda."
    ),
    response_description="Página de resultados individuais.",
    responses={**NOT_FOUND_RESPONSE, **VALIDATION_ERROR_RESPONSE},
)
def list_clients(
    run_id: str = PathParam(..., description="UUID ou identificador lógico do run."),
    search: Optional[str] = Query(None, description="Busca textual por token ou campos relevantes."),
    decil_risco: Optional[str] = Query(None, description="Filtra por decil de risco, ex: `1-2`."),
    perfil_risco: Optional[str] = Query(None, description="Filtra por perfil de risco."),
    variacao: Optional[str] = Query(
        default=None,
        pattern="^(aumento|reducao|manutencao)$",
        description="Filtra por tipo de variação de limite.",
    ),
    safra: Optional[str] = Query(None, description="Filtra por safra de referência."),
    score_min: Optional[int] = Query(None, description="Score interno mínimo."),
    score_max: Optional[int] = Query(None, description="Score interno máximo."),
    pd_min: Optional[float] = Query(None, ge=0, le=1, description="PD mínima."),
    pd_max: Optional[float] = Query(None, ge=0, le=1, description="PD máxima."),
    renda_min: Optional[float] = Query(None, ge=0, description="Renda estimada mínima."),
    renda_max: Optional[float] = Query(None, ge=0, description="Renda estimada máxima."),
    page: int = Query(1, ge=1, description="Número da página."),
    page_size: int = Query(20, ge=1, le=200, description="Tamanho da página."),
    db: Session = Depends(get_db),
):
    filters = build_client_filters(
        search=search,
        decil_risco=decil_risco,
        perfil_risco=perfil_risco,
        variacao=variacao,
        safra=safra,
        score_min=score_min,
        score_max=score_max,
        pd_min=pd_min,
        pd_max=pd_max,
        renda_min=renda_min,
        renda_max=renda_max,
    )
    return results_service.list_clients(
        db=db,
        run_id=run_id,
        filters=filters,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{run_id}/clientes/{token}",
    response_model=ClientDetailResponse,
    summary="Consultar detalhe de cliente",
    description="Retorna o resultado individual e os dados brutos de um cliente dentro de um run.",
    response_description="Detalhe do cliente encontrado.",
    responses={**NOT_FOUND_RESPONSE, **VALIDATION_ERROR_RESPONSE},
)
def get_client(
    run_id: str = PathParam(..., description="UUID ou identificador lógico do run."),
    token: str = PathParam(..., description="Token do cliente no CSV."),
    db: Session = Depends(get_db),
    actor_id: str = Depends(get_current_user_id),
):
    return results_service.get_client(
        db=db,
        run_id=run_id,
        token=token,
        actor_id=actor_id,
    )


@router.get(
    "/{run_id}/comparison",
    response_model=ComparisonResponse,
    summary="Comparar resultados do run",
    description="Calcula comparação entre limites atuais e limites otimizados a partir dos resultados individuais.",
    response_description="Comparação baseline versus otimizado.",
    responses={**NOT_FOUND_RESPONSE, **VALIDATION_ERROR_RESPONSE},
)
def comparison(
    run_id: str = PathParam(..., description="UUID ou identificador lógico do run."),
    db: Session = Depends(get_db),
):
    return results_service.comparison(db, run_id)


@router.get(
    "/{run_id}/distributions",
    response_model=DistributionResponse,
    summary="Listar distribuição dos resultados",
    description="Agrupa resultados individuais por decil, perfil de risco, safra ou decisão.",
    response_description="Distribuição agregada dos resultados individuais.",
    responses={
        400: {"description": "Dimensão inválida."},
        **NOT_FOUND_RESPONSE,
        **VALIDATION_ERROR_RESPONSE,
    },
)
def distributions(
    run_id: str = PathParam(..., description="UUID ou identificador lógico do run."),
    dimension: str = Query(
        "decil_risco",
        pattern="^(decil_risco|perfil_risco|safra|decisao)$",
        description="Dimensão de agrupamento dos resultados.",
    ),
    db: Session = Depends(get_db),
):
    return results_service.distributions(db, run_id, dimension)


@router.post(
    "/{run_id}/exports",
    response_model=ExportResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Solicitar exportação de resultados",
    description="Cria uma solicitação assíncrona de exportação dos resultados individuais em CSV ou Excel.",
    response_description="Exportação criada e enfileirada.",
    responses={
        **NOT_FOUND_RESPONSE,
        **VALIDATION_ERROR_RESPONSE,
        202: {"description": "Exportação aceita e enfileirada."},
    },
)
def request_export(
    payload: ExportRequest,
    run_id: str = PathParam(..., description="UUID ou identificador lógico do run."),
    db: Session = Depends(get_db),
    actor_id: str = Depends(get_current_user_id),
):
    export = results_service.request_export(
        db=db,
        run_id=run_id,
        export_type=payload.export_type,
        actor_id=payload.user_id or actor_id,
    )
    return serialize_export(export)


@router.get(
    "/{run_id}/exports/{export_id}",
    response_model=ExportResponse,
    summary="Consultar exportação do run",
    description="Retorna status e caminho de uma exportação associada a um run específico.",
    response_description="Exportação encontrada para o run.",
    responses={**NOT_FOUND_RESPONSE, **VALIDATION_ERROR_RESPONSE},
)
def get_export_for_run(
    run_id: str = PathParam(..., description="UUID ou identificador lógico do run."),
    export_id: str = PathParam(..., description="UUID da exportação."),
    db: Session = Depends(get_db),
):
    return serialize_export(results_service.get_export(db, export_id, run_id=run_id))


_DOWNLOAD_MEDIA = {
    "csv": "text/csv",
    "excel": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}


@router.get(
    "/{run_id}/exports/{export_id}/download",
    summary="Baixar arquivo de exportação",
    description="Retorna o arquivo gerado quando a exportação está COMPLETED.",
    responses={**NOT_FOUND_RESPONSE, 409: {"description": "Exportação ainda não concluída."}},
)
def download_export(
    run_id: str = PathParam(..., description="Identificador do run."),
    export_id: str = PathParam(..., description="UUID da exportação."),
    db: Session = Depends(get_db),
):
    """Baixa o arquivo de uma exportação concluída (409 se ainda não estiver pronta)."""
    export = results_service.get_export(db, export_id, run_id=run_id)
    if export.status != "COMPLETED" or not export.storage_path:
        raise conflict("Exportação ainda não concluída.")
    extension = "csv" if export.export_type == "csv" else "xlsx"
    return FileResponse(
        export.storage_path,
        media_type=_DOWNLOAD_MEDIA.get(export.export_type, "application/octet-stream"),
        filename=f"resultados-{run_id}.{extension}",
    )
