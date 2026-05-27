from typing import Optional

from fastapi import APIRouter, Depends, File, Path as PathParam, Query, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import payload_too_large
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

MAX_UPLOAD_BYTES = 25 * 1024 * 1024  # 25 MB


NOT_FOUND_RESPONSE = {404: {"description": "Recurso não encontrado."}}
VALIDATION_ERROR_RESPONSE = {422: {"description": "Parâmetros inválidos ou payload fora do contrato."}}


@router.post(
    "/datasets/upload",
    response_model=DatasetUploadResponse,
    status_code=201,
    summary="Importar CSV e criar dataset",
    description=(
        "Recebe um arquivo CSV, valida colunas obrigatórias e regras básicas, "
        "normaliza as linhas em `dataset_rows` e retorna o identificador do dataset."
    ),
    response_description="Dataset criado com contagem de linhas, status e totais de validação.",
    responses={
        **VALIDATION_ERROR_RESPONSE,
        201: {"description": "CSV importado e dataset criado."},
    },
)
async def upload_dataset(
    file: UploadFile = File(..., description="Arquivo CSV com as colunas obrigatórias do modelo."),
    db: Session = Depends(get_db),
) -> DatasetUploadResponse:
    if file.size is not None and file.size > MAX_UPLOAD_BYTES:
        raise payload_too_large("Arquivo excede o limite de 25 MB.")
    content = await file.read()
    if len(content) > MAX_UPLOAD_BYTES:
        raise payload_too_large("Arquivo excede o limite de 25 MB.")
    return service.upload_dataset(db, content, file.filename or "upload.csv")


@router.get(
    "/datasets/{dataset_id}/preview",
    response_model=DatasetPreviewResponse,
    summary="Retornar amostra das linhas importadas",
    description=(
        "Retorna uma página de linhas normalizadas do dataset para inspeção "
        "antes da criação do cenário."
    ),
    response_description="Preview paginado das linhas importadas.",
    responses={**NOT_FOUND_RESPONSE, **VALIDATION_ERROR_RESPONSE},
)
def preview_dataset(
    dataset_id: int = PathParam(..., ge=1, description="ID inteiro do dataset importado."),
    limit: int = Query(20, ge=1, le=100, description="Quantidade máxima de linhas no preview."),
    offset: int = Query(0, ge=0, description="Deslocamento inicial para paginação do preview."),
    db: Session = Depends(get_db),
) -> DatasetPreviewResponse:
    return service.get_dataset_preview(db, dataset_id, limit=limit, offset=offset)


@router.get(
    "/datasets/{dataset_id}/validation",
    response_model=DatasetValidationResponse,
    summary="Retornar erros, avisos e status de validação",
    description="Lista erros e avisos de validação associados ao CSV importado.",
    response_description="Status de validação, contadores e detalhes de erros/avisos.",
    responses={**NOT_FOUND_RESPONSE, **VALIDATION_ERROR_RESPONSE},
)
def validate_dataset(
    dataset_id: int = PathParam(..., ge=1, description="ID inteiro do dataset importado."),
    db: Session = Depends(get_db),
) -> DatasetValidationResponse:
    return service.get_dataset_validation(db, dataset_id)


@router.post(
    "/cenarios",
    response_model=ScenarioResponse,
    status_code=201,
    summary="Criar cenário com parâmetros do modelo",
    description=(
        "Cria um cenário de simulação para um dataset válido, registrando LGD, taxa de uso, "
        "limites operacionais e tolerâncias de risco."
    ),
    response_description="Cenário criado e pronto para ser usado em uma otimização.",
    responses={
        400: {"description": "Dataset inválido ou parâmetros inconsistentes."},
        **NOT_FOUND_RESPONSE,
        **VALIDATION_ERROR_RESPONSE,
        201: {"description": "Cenário criado."},
    },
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
    description="Retorna os parâmetros persistidos de um cenário de simulação.",
    response_description="Cenário encontrado.",
    responses={**NOT_FOUND_RESPONSE, **VALIDATION_ERROR_RESPONSE},
)
def get_scenario(
    scenario_id: int = PathParam(..., ge=1, description="ID inteiro do cenário salvo."),
    db: Session = Depends(get_db),
) -> ScenarioResponse:
    return service.get_scenario(db, scenario_id)


@router.get(
    "/{run_id}/summary",
    response_model=SimulationSummaryResponse,
    summary="Cards principais do cenário otimizado",
    description=(
        "Retorna os principais indicadores agregados materializados para um run de otimização, "
        "incluindo limite total, receita, perda esperada e inadimplência."
    ),
    response_description="Cards agregados do run.",
    responses={**NOT_FOUND_RESPONSE, **VALIDATION_ERROR_RESPONSE},
)
def get_summary(
    run_id: str = PathParam(..., description="UUID ou identificador lógico do run de otimização."),
    db: Session = Depends(get_db),
) -> SimulationSummaryResponse:
    return service.get_run_summary(db, run_id)


@router.get(
    "/{run_id}/comparison",
    response_model=ComparisonResponse,
    summary="Comparar baseline e cenário otimizado",
    description="Compara métricas de baseline com métricas do cenário otimizado para o run informado.",
    response_description="Comparação agregada baseline versus otimizado.",
    responses={**NOT_FOUND_RESPONSE, **VALIDATION_ERROR_RESPONSE},
)
def get_comparison(
    run_id: str = PathParam(..., description="UUID ou identificador lógico do run de otimização."),
    db: Session = Depends(get_db),
) -> ComparisonResponse:
    return service.get_run_comparison(db, run_id)


@router.get(
    "/{run_id}/distributions",
    response_model=DistributionResponse,
    summary="Distribuições por renda, risco, safra ou decisão",
    description="Retorna buckets agregados de uma dimensão materializada para o run informado.",
    response_description="Distribuição agregada na dimensão solicitada.",
    responses={
        400: {"description": "Dimensão inválida."},
        **NOT_FOUND_RESPONSE,
        **VALIDATION_ERROR_RESPONSE,
    },
)
def get_distributions(
    run_id: str = PathParam(..., description="UUID ou identificador lógico do run de otimização."),
    by: str = Query("renda", description="Dimensão: renda, risco, safra ou decisao."),
    db: Session = Depends(get_db),
) -> DistributionResponse:
    return service.get_run_distributions(db, run_id, by=by)


@router.get(
    "/{run_id}/risk-return-curve",
    response_model=RiskReturnCurveResponse,
    summary="Pontos para curva risco vs retorno",
    description="Retorna pontos por decil para plotar a curva de risco médio versus rentabilidade.",
    response_description="Pontos da curva risco-retorno.",
    responses={**NOT_FOUND_RESPONSE, **VALIDATION_ERROR_RESPONSE},
)
def get_risk_return_curve(
    run_id: str = PathParam(..., description="UUID ou identificador lógico do run de otimização."),
    db: Session = Depends(get_db),
) -> RiskReturnCurveResponse:
    return service.get_risk_return_curve(db, run_id)


@router.get(
    "/{run_id}/cluster-impact",
    response_model=ClusterImpactResponse,
    summary="Impacto por decil ou cluster de risco",
    description="Retorna variação de limite e inadimplência média por decil materializado.",
    response_description="Impacto por decil/cluster.",
    responses={**NOT_FOUND_RESPONSE, **VALIDATION_ERROR_RESPONSE},
)
def get_cluster_impact(
    run_id: str = PathParam(..., description="UUID ou identificador lógico do run de otimização."),
    db: Session = Depends(get_db),
) -> ClusterImpactResponse:
    return service.get_cluster_impact(db, run_id)
