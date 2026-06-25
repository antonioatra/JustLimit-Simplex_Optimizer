from datetime import datetime
from typing import Any, List, Optional, Union

from pydantic import BaseModel, Field, field_validator


class SimulationParametersInput(BaseModel):
    dataset_id: int
    lgd: float = Field(..., ge=0.0, le=1.0)
    taxa_uso: float = Field(..., ge=0.0, le=1.0)
    multiplo_limite: int = Field(50, ge=1)
    limite_minimo: float = Field(200.0, ge=0.0)
    limite_maximo: float = Field(25000.0, ge=0.0)
    volume_max: Optional[float] = Field(None, ge=0.0)
    piso_operacionalizacao: Optional[float] = None
    tolerancia_risco_fisico: int = Field(5, ge=0, le=10)
    tolerancia_risco_financeiro: int = Field(5, ge=0, le=10)

    @field_validator("limite_maximo")
    @classmethod
    def maximo_maior_que_minimo(cls, v: float, info: Any) -> float:
        minimo = info.data.get("limite_minimo", 0.0)
        if v < minimo:
            raise ValueError("limite_maximo must be >= limite_minimo")
        return v


class DatasetUploadResponse(BaseModel):
    dataset_id: int = Field(validation_alias="id")
    filename: str
    row_count: int
    status: str
    error_count: int
    warning_count: int
    created_at: datetime

    model_config = {"from_attributes": True, "populate_by_name": True}


class DatasetRowPreview(BaseModel):
    row_number: int
    token: Optional[str] = None
    safra_ref_uso: Optional[str]
    score_interno: Optional[int]
    pd_produto: Optional[float]
    capacidade_pagamento: Optional[float]
    delta_capacidade_pagamento: Optional[float]
    renda_estimada: Optional[float]
    limite_ofertado: Optional[float]
    flag_filtros: Optional[int]

    model_config = {"from_attributes": True, "populate_by_name": True}


class DatasetPreviewResponse(BaseModel):
    dataset_id: int
    total_rows: int
    preview_rows: List[DatasetRowPreview]


class ValidationIssue(BaseModel):
    row: int
    field: str
    message: str
    issue_type: str


class DatasetValidationResponse(BaseModel):
    dataset_id: int
    status: str
    error_count: int
    warning_count: int
    errors: List[ValidationIssue]
    warnings: List[ValidationIssue]


class ScenarioResponse(BaseModel):
    id: int
    dataset_id: int
    lgd: float
    taxa_uso: float
    multiplo_limite: int
    limite_minimo: float
    limite_maximo: float
    volume_max: Optional[float]
    piso_operacionalizacao: Optional[float]
    tolerancia_risco_fisico: int
    tolerancia_risco_financeiro: int
    created_at: datetime

    model_config = {"from_attributes": True, "populate_by_name": True}


class SummaryCard(BaseModel):
    label: str
    value: Any
    unit: Optional[str] = None
    delta: Optional[float] = None


class SimulationSummaryResponse(BaseModel):
    run_id: Union[int, str]
    scenario_id: int
    cards: List[SummaryCard]


class BaselineMetrics(BaseModel):
    limite_total: float
    limite_medio: float
    receita_projetada: float
    perda_esperada: float
    inadimplencia_fisica: float
    inadimplencia_financeira: float


class OptimizedMetrics(BaseModel):
    publico_elegivel: int
    limite_total: float
    limite_medio: float
    receita_projetada: float
    perda_esperada: float
    rentabilidade_esperada: float
    inadimplencia_fisica: float
    inadimplencia_financeira: float


class ComparisonResponse(BaseModel):
    run_id: Union[int, str]
    baseline: BaselineMetrics
    optimized: OptimizedMetrics
    delta_limite_total: float
    delta_receita: float
    delta_inadimplencia_fisica: float


class DistributionBucket(BaseModel):
    label: str
    count: int
    aprovados: int = 0
    limite_medio: float
    receita: float


class DistributionResponse(BaseModel):
    run_id: Union[int, str]
    dimension: str
    buckets: List[DistributionBucket]


class RiskReturnPoint(BaseModel):
    pd_medio: float
    rentabilidade: float
    decil: str
    client_count: int


class RiskReturnCurveResponse(BaseModel):
    run_id: Union[int, str]
    points: List[RiskReturnPoint]


class DecilImpact(BaseModel):
    decil: str
    client_count: int
    limite_medio_atual: float
    limite_medio_novo: float
    variacao_percentual: float
    inadimplencia_media: float


class ClusterImpactResponse(BaseModel):
    run_id: Union[int, str]
    clusters: List[DecilImpact]
