from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, Field


class ClientResultResponse(BaseModel):
    token: str
    safra_ref_uso: Optional[str] = None
    score_interno: Optional[int] = None
    pd_produto: Optional[float] = None
    renda_estimada: Optional[float] = None
    delta_capacidade_pagamento: Optional[float] = None
    limite_atual: float
    novo_limite: float
    variacao_absoluta: float
    variacao_percentual: float
    decil_risco: Optional[str] = None
    perfil_risco: Optional[str] = None
    decisao: str
    receita_esperada: float = 0.0
    perda_esperada: float = 0.0
    rentabilidade_esperada: float = 0.0


class ClientDetailResponse(ClientResultResponse):
    raw_data: Dict[str, Any]


class PaginationResponse(BaseModel):
    page: int
    page_size: int
    total: int


class ClientResultsPage(BaseModel):
    items: List[ClientResultResponse]
    pagination: PaginationResponse


class ExportRequest(BaseModel):
    export_type: str = Field("csv", pattern="^(csv|excel)$")
    user_id: Optional[str] = None


class ExportResponse(BaseModel):
    export_id: str
    run_id: str
    job_id: str
    export_type: str
    status: str
    storage_path: Optional[str] = None
    download_url: Optional[str] = None
    error_message: Optional[str] = None


class HistoryItem(BaseModel):
    run_id: str
    job_id: str
    scenario_id: Union[int, str]
    dataset_id: Union[int, str]
    status: str
    objective_value: Optional[float] = None
    created_at: str
    completed_at: Optional[str] = None


class AuditLogResponse(BaseModel):
    id: int
    run_id: Optional[str] = None
    event_type: str
    actor_id: str
    details: Dict[str, Any]
    created_at: str
