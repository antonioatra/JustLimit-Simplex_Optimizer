from typing import Optional

from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.simulacao import service
from app.modules.simulacao.schemas import (
    ClusterImpactResponse,
    ComparisonResponse,
    DatasetPreviewResponse,
    DatasetUploadResponse,
    DatasetValidationResponse,
    DistributionResponse,
    RiskReturnCurveResponse,
    ScenarioResponse,
    SimulationParametersInput,
    SimulationSummaryResponse,
)

router = APIRouter(prefix="/simulacoes", tags=["Simulação"])


@router.post(
    "/datasets/upload",
    response_model=DatasetUploadResponse,
    status_code=201,
    summary="Importar CSV e criar dataset",
)
async def upload_dataset(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> DatasetUploadResponse:
    content = await file.read()
    return service.upload_dataset(db, content, file.filename or "upload.csv")


@router.get(
    "/datasets/{dataset_id}/preview",
    response_model=DatasetPreviewResponse,
    summary="Retornar amostra das linhas importadas",
)
def preview_dataset(
    dataset_id: int,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> DatasetPreviewResponse:
    return service.get_dataset_preview(db, dataset_id, limit=limit, offset=offset)


@router.get(
    "/datasets/{dataset_id}/validation",
    response_model=DatasetValidationResponse,
    summary="Retornar erros, avisos e status de validação",
)
def validate_dataset(
    dataset_id: int,
    db: Session = Depends(get_db),
) -> DatasetValidationResponse:
    return service.get_dataset_validation(db, dataset_id)


@router.post(
    "/cenarios",
    response_model=ScenarioResponse,
    status_code=201,
    summary="Criar cenário com parâmetros do modelo",
)
def create_scenario(
    params: SimulationParametersInput,
    db: Session = Depends(get_db),
) -> ScenarioResponse:
    return service.create_scenario(db, params)


@router.get(
    "/cenarios/{scenario_id}",
    response_model=ScenarioResponse,
    summary="Consultar um cenário salvo",
)
def get_scenario(
    scenario_id: int,
    db: Session = Depends(get_db),
) -> ScenarioResponse:
    return service.get_scenario(db, scenario_id)


@router.get(
    "/{run_id}/summary",
    response_model=SimulationSummaryResponse,
    summary="Cards principais do cenário otimizado",
)
def get_summary(
    run_id: str,
    db: Session = Depends(get_db),
) -> SimulationSummaryResponse:
    return service.get_run_summary(db, run_id)


@router.get(
    "/{run_id}/comparison",
    response_model=ComparisonResponse,
    summary="Comparar baseline e cenário otimizado",
)
def get_comparison(
    run_id: str,
    db: Session = Depends(get_db),
) -> ComparisonResponse:
    return service.get_run_comparison(db, run_id)


@router.get(
    "/{run_id}/distributions",
    response_model=DistributionResponse,
    summary="Distribuições por renda, risco, safra ou decisão",
)
def get_distributions(
    run_id: str,
    by: str = Query("renda", description="Dimension: renda | risco | safra | decisao"),
    db: Session = Depends(get_db),
) -> DistributionResponse:
    return service.get_run_distributions(db, run_id, by=by)


@router.get(
    "/{run_id}/risk-return-curve",
    response_model=RiskReturnCurveResponse,
    summary="Pontos para curva risco vs retorno",
)
def get_risk_return_curve(
    run_id: str,
    db: Session = Depends(get_db),
) -> RiskReturnCurveResponse:
    return service.get_risk_return_curve(db, run_id)


@router.get(
    "/{run_id}/cluster-impact",
    response_model=ClusterImpactResponse,
    summary="Impacto por decil ou cluster de risco",
)
def get_cluster_impact(
    run_id: str,
    db: Session = Depends(get_db),
) -> ClusterImpactResponse:
    return service.get_cluster_impact(db, run_id)
