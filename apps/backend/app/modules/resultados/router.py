from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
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


@router.get("/historico", response_model=List[HistoryItem])
def history(
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    return results_service.history(db, limit=limit)


@router.get("/historico/{run_id}", response_model=HistoryItem)
def history_detail(
    run_id: str,
    db: Session = Depends(get_db),
):
    return results_service.history_detail(db, run_id)


@router.get("/exports/{export_id}", response_model=ExportResponse)
def get_export_by_id(
    export_id: str,
    db: Session = Depends(get_db),
):
    return serialize_export(results_service.get_export(db, export_id))


@router.get("/auditoria", response_model=List[AuditLogResponse])
def audit_logs(
    run_id: Optional[str] = None,
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    return results_service.list_audit_logs(db, run_id=run_id, limit=limit)


@router.get("/{run_id}/clientes", response_model=ClientResultsPage)
def list_clients(
    run_id: str,
    search: Optional[str] = None,
    decil_risco: Optional[str] = None,
    perfil_risco: Optional[str] = None,
    variacao: Optional[str] = Query(
        default=None,
        pattern="^(aumento|reducao|manutencao)$",
    ),
    safra: Optional[str] = None,
    score_min: Optional[int] = None,
    score_max: Optional[int] = None,
    pd_min: Optional[float] = None,
    pd_max: Optional[float] = None,
    renda_min: Optional[float] = None,
    renda_max: Optional[float] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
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


@router.get("/{run_id}/clientes/{token}", response_model=ClientDetailResponse)
def get_client(
    run_id: str,
    token: str,
    db: Session = Depends(get_db),
    actor_id: str = Depends(get_current_user_id),
):
    return results_service.get_client(
        db=db,
        run_id=run_id,
        token=token,
        actor_id=actor_id,
    )


@router.get("/{run_id}/comparison", response_model=ComparisonResponse)
def comparison(
    run_id: str,
    db: Session = Depends(get_db),
):
    return results_service.comparison(db, run_id)


@router.get("/{run_id}/distributions", response_model=DistributionResponse)
def distributions(
    run_id: str,
    dimension: str = Query("decil_risco", pattern="^(decil_risco|perfil_risco|safra|decisao)$"),
    db: Session = Depends(get_db),
):
    return results_service.distributions(db, run_id, dimension)


@router.post(
    "/{run_id}/exports",
    response_model=ExportResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def request_export(
    run_id: str,
    payload: ExportRequest,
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


@router.get("/{run_id}/exports/{export_id}", response_model=ExportResponse)
def get_export_for_run(
    run_id: str,
    export_id: str,
    db: Session = Depends(get_db),
):
    return serialize_export(results_service.get_export(db, export_id, run_id=run_id))
