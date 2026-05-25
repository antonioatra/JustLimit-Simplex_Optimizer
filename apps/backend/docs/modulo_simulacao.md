# Modulo de Simulacao

Este documento e uma referencia de implementacao manual para o modulo
`app/modules/simulacao`.

Ele contem codigo completo para todos os arquivos do modulo. A ideia e voce
usar este documento como guia e copiar/adaptar cada bloco para o arquivo real
quando for implementar.

## Arquivos do modulo

```text
app/modules/simulacao/
  __init__.py
  router.py
  schemas.py
  service.py
  repository.py
  models.py
  validators.py
  metrics.py
```

## Fluxo principal

```text
POST /simulacoes/datasets/upload
  -> router.py
  -> service.py
  -> validators.py
  -> repository.py
  -> models.py

POST /simulacoes/cenarios
  -> router.py
  -> schemas.py
  -> service.py
  -> repository.py
  -> models.py

GET /simulacoes/{run_id}/summary
  -> router.py
  -> service.py
  -> metrics.py
```

## `__init__.py`

```python
"""Simulation domain module."""
```

## `models.py`

```python
import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import relationship

from app.core.database import Base


def new_uuid() -> str:
    return str(uuid.uuid4())


class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(String, primary_key=True, default=new_uuid)
    file_name = Column(String, nullable=False)
    storage_path = Column(String, nullable=False)
    status = Column(String, nullable=False)
    row_count = Column(Integer, nullable=False, default=0)
    validation_errors = Column(JSON, nullable=False, default=list)
    validation_warnings = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    rows = relationship(
        "DatasetRow",
        back_populates="dataset",
        cascade="all, delete-orphan",
    )
    scenarios = relationship("Scenario", back_populates="dataset")


class DatasetRow(Base):
    __tablename__ = "dataset_rows"

    id = Column(Integer, primary_key=True, autoincrement=True)
    dataset_id = Column(String, ForeignKey("datasets.id"), nullable=False, index=True)
    row_index = Column(Integer, nullable=False)
    data = Column(JSON, nullable=False)

    dataset = relationship("Dataset", back_populates="rows")


class Scenario(Base):
    __tablename__ = "scenarios"

    id = Column(String, primary_key=True, default=new_uuid)
    dataset_id = Column(String, ForeignKey("datasets.id"), nullable=False, index=True)
    name = Column(String, nullable=False)
    user_id = Column(String, nullable=False, default="anonymous")
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    dataset = relationship("Dataset", back_populates="scenarios")
    parameters = relationship(
        "ScenarioParameter",
        back_populates="scenario",
        cascade="all, delete-orphan",
        uselist=False,
    )


class ScenarioParameter(Base):
    __tablename__ = "scenario_parameters"

    id = Column(Integer, primary_key=True, autoincrement=True)
    scenario_id = Column(String, ForeignKey("scenarios.id"), nullable=False, unique=True)
    lgd = Column(Float, nullable=False)
    taxa_uso = Column(Float, nullable=False)
    taxa_interchange = Column(Float, nullable=False, default=0.0175)
    tempo_medio_meses = Column(Integer, nullable=False, default=22)
    multiplo_limite = Column(Integer, nullable=False)
    limite_minimo = Column(Float, nullable=False)
    limite_maximo = Column(Float, nullable=False)
    piso_operacionalizacao = Column(Float, nullable=True)
    tolerancia_risco_fisico = Column(Integer, nullable=False)
    tolerancia_risco_financeiro = Column(Integer, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    scenario = relationship("Scenario", back_populates="parameters")


class SimulationMetric(Base):
    __tablename__ = "simulation_metrics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String, ForeignKey("optimization_runs.id"), nullable=False, index=True)
    metric_name = Column(String, nullable=False)
    metric_value = Column(Float, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class DistributionMetric(Base):
    __tablename__ = "distribution_metrics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String, ForeignKey("optimization_runs.id"), nullable=False, index=True)
    dimension = Column(String, nullable=False)
    bucket = Column(String, nullable=False)
    value = Column(Float, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class ClusterMetric(Base):
    __tablename__ = "cluster_metrics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String, ForeignKey("optimization_runs.id"), nullable=False, index=True)
    cluster = Column(String, nullable=False)
    metric_name = Column(String, nullable=False)
    metric_value = Column(Float, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
```

## `schemas.py`

```python
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, model_validator


class ValidationIssue(BaseModel):
    row: int
    field: str
    message: str


class DatasetUploadResponse(BaseModel):
    dataset_id: str
    file_name: str
    status: str
    row_count: int
    errors: List[ValidationIssue]
    warnings: List[ValidationIssue]


class DatasetPreviewResponse(BaseModel):
    dataset_id: str
    items: List[Dict[str, Any]]


class DatasetValidationResponse(BaseModel):
    dataset_id: str
    status: str
    errors: List[ValidationIssue]
    warnings: List[ValidationIssue]


class SimulationParametersInput(BaseModel):
    lgd: float = Field(..., ge=0, le=1)
    taxa_uso: float = Field(..., ge=0, le=1)
    multiplo_limite: int = Field(..., ge=1)
    limite_minimo: float = Field(..., ge=0)
    limite_maximo: float = Field(..., gt=0)
    piso_operacionalizacao: Optional[float] = None
    tolerancia_risco_fisico: int = Field(..., ge=0, le=10)
    tolerancia_risco_financeiro: int = Field(..., ge=0, le=10)
    taxa_interchange: float = Field(0.0175, ge=0)
    tempo_medio_meses: int = Field(22, ge=1)

    @model_validator(mode="after")
    def validate_limits(self) -> "SimulationParametersInput":
        if self.limite_maximo < self.limite_minimo:
            raise ValueError("limite_maximo must be greater than limite_minimo")
        return self


class ScenarioCreateRequest(BaseModel):
    dataset_id: str
    name: str = Field(default="Cenario de simulacao")
    user_id: Optional[str] = None
    parameters: SimulationParametersInput


class ScenarioResponse(BaseModel):
    scenario_id: str
    dataset_id: str
    name: str
    user_id: str
    parameters: SimulationParametersInput


class SummaryResponse(BaseModel):
    run_id: str
    publico_elegivel_estimado: int
    limite_total_a_conceder: float
    limite_medio_atual: float
    limite_medio_novo: float
    receita_projetada: float
    perda_esperada: float
    rentabilidade_esperada: float
    inadimplencia_fisica: float
    inadimplencia_financeira: float


class ComparisonResponse(BaseModel):
    run_id: str
    baseline: Dict[str, float]
    otimizado: Dict[str, float]
    delta: Dict[str, float]


class DistributionItem(BaseModel):
    dimension: str
    bucket: str
    value: float


class DistributionResponse(BaseModel):
    run_id: str
    items: List[DistributionItem]


class RiskReturnPoint(BaseModel):
    risk: float
    return_value: float
    limit_value: float


class RiskReturnCurveResponse(BaseModel):
    run_id: str
    items: List[RiskReturnPoint]


class ClusterImpactItem(BaseModel):
    cluster: str
    limite_atual_medio: float
    novo_limite_medio: float
    variacao_media: float


class ClusterImpactResponse(BaseModel):
    run_id: str
    items: List[ClusterImpactItem]
```

## `validators.py`

```python
import csv
import io
from collections import defaultdict
from typing import Any, Dict, List, Tuple


REQUIRED_COLUMNS = [
    "safra_ref_uso",
    "score_interno",
    "pd_produto",
    "score_generico_1",
    "score_generico_2",
    "capacidade_pagamento",
    "delta_capacidade_pagamento",
    "flag_filtros",
    "score_propensao_contrato",
    "score_credito_cross",
    "renda_estimada",
    "fx_idade",
    "limite_ofertado",
    "flag_contrato",
    "flag_ativacao",
    "over30mob3",
    "token",
]

NON_NEGATIVE_COLUMNS = [
    "limite_ofertado",
    "capacidade_pagamento",
    "renda_estimada",
]

BINARY_COLUMNS = [
    "flag_filtros",
    "flag_contrato",
    "flag_ativacao",
]


def issue(row_number: int, field: str, message: str) -> Dict[str, Any]:
    return {
        "row": row_number,
        "field": field,
        "message": message,
    }


def is_blank(value: Any) -> bool:
    return value is None or str(value).strip().lower() in {"", "null", "none", "nan"}


def to_float(value: Any) -> float:
    if is_blank(value):
        return 0.0
    return float(str(value).replace(",", "."))


def to_int(value: Any) -> int:
    if is_blank(value):
        return 0
    return int(float(str(value).replace(",", ".")))


def normalize_row(row: Dict[str, Any]) -> Dict[str, Any]:
    normalized = {column: row.get(column) for column in REQUIRED_COLUMNS}

    normalized["score_interno"] = to_int(normalized["score_interno"])
    normalized["pd_produto"] = to_float(normalized["pd_produto"])
    normalized["score_generico_1"] = to_int(normalized["score_generico_1"])
    normalized["score_generico_2"] = to_int(normalized["score_generico_2"])
    normalized["capacidade_pagamento"] = to_float(normalized["capacidade_pagamento"])
    normalized["delta_capacidade_pagamento"] = to_float(
        normalized["delta_capacidade_pagamento"]
    )
    normalized["flag_filtros"] = to_int(normalized["flag_filtros"])
    normalized["score_propensao_contrato"] = to_float(
        normalized["score_propensao_contrato"]
    )
    normalized["score_credito_cross"] = to_int(normalized["score_credito_cross"])
    normalized["renda_estimada"] = to_float(normalized["renda_estimada"])
    normalized["limite_ofertado"] = to_float(normalized["limite_ofertado"])
    normalized["flag_contrato"] = to_int(normalized["flag_contrato"])
    normalized["flag_ativacao"] = to_int(normalized["flag_ativacao"])
    normalized["over30mob3"] = to_int(normalized["over30mob3"])
    normalized["token"] = str(normalized["token"] or "").strip()
    normalized["safra_ref_uso"] = str(normalized["safra_ref_uso"] or "").strip()
    normalized["fx_idade"] = str(normalized["fx_idade"] or "").strip()

    return normalized


def parse_csv_bytes(
    content: bytes,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]]]:
    text = content.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    fieldnames = reader.fieldnames or []

    errors: List[Dict[str, Any]] = []
    warnings: List[Dict[str, Any]] = []
    rows: List[Dict[str, Any]] = []
    tokens_by_safra: Dict[str, set] = defaultdict(set)

    missing_columns = [column for column in REQUIRED_COLUMNS if column not in fieldnames]
    if missing_columns:
        for column in missing_columns:
            errors.append(issue(0, column, "Required column is missing."))
        return rows, errors, warnings

    for row_number, raw_row in enumerate(reader, start=1):
        try:
            row = normalize_row(raw_row)
        except ValueError as exc:
            errors.append(issue(row_number, "row", f"Invalid numeric value: {exc}"))
            continue

        rows.append(row)

        if row["pd_produto"] < 0 or row["pd_produto"] > 1:
            errors.append(issue(row_number, "pd_produto", "Value must be between 0 and 1."))

        for column in NON_NEGATIVE_COLUMNS:
            if row[column] < 0:
                errors.append(issue(row_number, column, "Value cannot be negative."))

        for column in BINARY_COLUMNS:
            if row[column] not in {0, 1}:
                errors.append(issue(row_number, column, "Value must be 0 or 1."))

        token = row["token"]
        safra = row["safra_ref_uso"]

        if not token:
            errors.append(issue(row_number, "token", "Token is required."))
        elif token in tokens_by_safra[safra]:
            errors.append(issue(row_number, "token", "Duplicated token in the same safra."))
        else:
            tokens_by_safra[safra].add(token)

    if not rows:
        warnings.append(issue(0, "file", "CSV has no data rows."))

    return rows, errors, warnings


def validate_csv(content: bytes):
    return parse_csv_bytes(content)
```

## `metrics.py`

```python
from collections import defaultdict
from typing import Any, Dict, Iterable, List


def get_value(item: Any, field: str, default: Any = None) -> Any:
    if isinstance(item, dict):
        return item.get(field, default)
    return getattr(item, field, default)


def as_float(value: Any) -> float:
    if value is None:
        return 0.0
    return float(value)


def compute_summary(results: Iterable[Any]) -> Dict[str, float]:
    items = list(results)
    total = len(items)

    if total == 0:
        return {
            "publico_elegivel_estimado": 0,
            "limite_total_a_conceder": 0.0,
            "limite_medio_atual": 0.0,
            "limite_medio_novo": 0.0,
            "receita_projetada": 0.0,
            "perda_esperada": 0.0,
            "rentabilidade_esperada": 0.0,
            "inadimplencia_fisica": 0.0,
            "inadimplencia_financeira": 0.0,
        }

    approved = [item for item in items if as_float(get_value(item, "novo_limite")) > 0]
    total_new_limit = sum(as_float(get_value(item, "novo_limite")) for item in items)
    total_current_limit = sum(as_float(get_value(item, "limite_atual")) for item in items)
    receita = sum(as_float(get_value(item, "receita_esperada")) for item in items)
    perda = sum(as_float(get_value(item, "perda_esperada")) for item in items)
    rentabilidade = sum(as_float(get_value(item, "rentabilidade_esperada")) for item in items)

    inad_fisica = (
        sum(as_float(get_value(item, "pd_produto")) for item in approved) / len(approved)
        if approved
        else 0.0
    )
    inad_financeira = (
        sum(
            as_float(get_value(item, "pd_produto")) * as_float(get_value(item, "novo_limite"))
            for item in approved
        )
        / total_new_limit
        if total_new_limit > 0
        else 0.0
    )

    return {
        "publico_elegivel_estimado": len(approved),
        "limite_total_a_conceder": round(total_new_limit, 2),
        "limite_medio_atual": round(total_current_limit / total, 2),
        "limite_medio_novo": round(total_new_limit / total, 2),
        "receita_projetada": round(receita, 2),
        "perda_esperada": round(perda, 2),
        "rentabilidade_esperada": round(rentabilidade, 2),
        "inadimplencia_fisica": round(inad_fisica, 6),
        "inadimplencia_financeira": round(inad_financeira, 6),
    }


def compute_comparison(results: Iterable[Any]) -> Dict[str, Dict[str, float]]:
    items = list(results)
    total = len(items)

    current_total = sum(as_float(get_value(item, "limite_atual")) for item in items)
    new_total = sum(as_float(get_value(item, "novo_limite")) for item in items)

    baseline = {
        "limite_total": round(current_total, 2),
        "limite_medio": round(current_total / total, 2) if total else 0.0,
    }
    optimized = {
        "limite_total": round(new_total, 2),
        "limite_medio": round(new_total / total, 2) if total else 0.0,
    }

    return {
        "baseline": baseline,
        "otimizado": optimized,
        "delta": {
            "limite_total": round(optimized["limite_total"] - baseline["limite_total"], 2),
            "limite_medio": round(optimized["limite_medio"] - baseline["limite_medio"], 2),
        },
    }


def compute_distribution(results: Iterable[Any], dimension: str) -> List[Dict[str, Any]]:
    buckets: Dict[str, float] = defaultdict(float)

    for item in results:
        bucket = str(get_value(item, dimension, "NA"))
        buckets[bucket] += as_float(get_value(item, "novo_limite"))

    return [
        {
            "dimension": dimension,
            "bucket": bucket,
            "value": round(value, 2),
        }
        for bucket, value in sorted(buckets.items())
    ]


def compute_risk_return_curve(results: Iterable[Any]) -> List[Dict[str, float]]:
    points = []
    for item in results:
        points.append(
            {
                "risk": as_float(get_value(item, "pd_produto")),
                "return_value": as_float(get_value(item, "rentabilidade_esperada")),
                "limit_value": as_float(get_value(item, "novo_limite")),
            }
        )
    return sorted(points, key=lambda point: point["risk"])


def compute_cluster_impact(results: Iterable[Any]) -> List[Dict[str, Any]]:
    grouped: Dict[str, List[Any]] = defaultdict(list)
    for item in results:
        grouped[str(get_value(item, "decil_risco", "NA"))].append(item)

    output = []
    for cluster, items in sorted(grouped.items()):
        total = len(items)
        current_avg = sum(as_float(get_value(item, "limite_atual")) for item in items) / total
        new_avg = sum(as_float(get_value(item, "novo_limite")) for item in items) / total
        output.append(
            {
                "cluster": cluster,
                "limite_atual_medio": round(current_avg, 2),
                "novo_limite_medio": round(new_avg, 2),
                "variacao_media": round(new_avg - current_avg, 2),
            }
        )
    return output
```

## `repository.py`

```python
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session, joinedload

from app.modules.simulacao.models import Dataset, DatasetRow, Scenario, ScenarioParameter


class SimulationRepository:
    def create_dataset(
        self,
        db: Session,
        file_name: str,
        storage_path: str,
        rows: List[Dict[str, Any]],
        errors: List[Dict[str, Any]],
        warnings: List[Dict[str, Any]],
    ) -> Dataset:
        dataset = Dataset(
            file_name=file_name,
            storage_path=storage_path,
            status="INVALID" if errors else "VALID",
            row_count=len(rows),
            validation_errors=errors,
            validation_warnings=warnings,
        )
        db.add(dataset)
        db.flush()

        for index, row in enumerate(rows, start=1):
            db.add(DatasetRow(dataset_id=dataset.id, row_index=index, data=row))

        db.commit()
        db.refresh(dataset)
        return dataset

    def get_dataset(self, db: Session, dataset_id: str) -> Optional[Dataset]:
        return db.query(Dataset).filter(Dataset.id == dataset_id).first()

    def get_dataset_rows(
        self,
        db: Session,
        dataset_id: str,
        limit: int = 20,
    ) -> List[DatasetRow]:
        return (
            db.query(DatasetRow)
            .filter(DatasetRow.dataset_id == dataset_id)
            .order_by(DatasetRow.row_index.asc())
            .limit(limit)
            .all()
        )

    def get_all_dataset_rows(self, db: Session, dataset_id: str) -> List[DatasetRow]:
        return (
            db.query(DatasetRow)
            .filter(DatasetRow.dataset_id == dataset_id)
            .order_by(DatasetRow.row_index.asc())
            .all()
        )

    def create_scenario(
        self,
        db: Session,
        dataset_id: str,
        name: str,
        user_id: str,
        parameters: Dict[str, Any],
    ) -> Scenario:
        scenario = Scenario(dataset_id=dataset_id, name=name, user_id=user_id)
        db.add(scenario)
        db.flush()

        db.add(ScenarioParameter(scenario_id=scenario.id, **parameters))
        db.commit()

        return self.get_scenario(db, scenario.id)

    def get_scenario(self, db: Session, scenario_id: str) -> Optional[Scenario]:
        return (
            db.query(Scenario)
            .options(joinedload(Scenario.parameters), joinedload(Scenario.dataset))
            .filter(Scenario.id == scenario_id)
            .first()
        )

    def list_scenarios(self, db: Session, dataset_id: Optional[str] = None) -> List[Scenario]:
        query = db.query(Scenario).options(joinedload(Scenario.parameters))
        if dataset_id:
            query = query.filter(Scenario.dataset_id == dataset_id)
        return query.order_by(Scenario.created_at.desc()).all()


simulation_repository = SimulationRepository()
```

## `service.py`

```python
import uuid
from pathlib import Path
from typing import Any, Dict, List

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import bad_request, not_found
from app.modules.simulacao.metrics import (
    compute_cluster_impact,
    compute_comparison,
    compute_distribution,
    compute_risk_return_curve,
    compute_summary,
)
from app.modules.simulacao.repository import simulation_repository
from app.modules.simulacao.schemas import ScenarioCreateRequest
from app.modules.simulacao.validators import parse_csv_bytes


class SimulationService:
    async def upload_dataset(
        self,
        db: Session,
        file: UploadFile,
        actor_id: str,
    ) -> Any:
        settings = get_settings()
        content = await file.read()
        rows, errors, warnings = parse_csv_bytes(content)

        original_name = Path(file.filename or "dataset.csv").name
        storage_path = settings.storage_dir / "datasets" / f"{uuid.uuid4()}-{original_name}"
        storage_path.parent.mkdir(parents=True, exist_ok=True)
        storage_path.write_bytes(content)

        return simulation_repository.create_dataset(
            db=db,
            file_name=original_name,
            storage_path=str(storage_path),
            rows=rows,
            errors=errors,
            warnings=warnings,
        )

    def get_preview(
        self,
        db: Session,
        dataset_id: str,
        limit: int,
    ) -> List[Dict[str, Any]]:
        dataset = simulation_repository.get_dataset(db, dataset_id)
        if not dataset:
            raise not_found("Dataset not found.")

        rows = simulation_repository.get_dataset_rows(db, dataset_id, limit=limit)
        return [row.data for row in rows]

    def get_validation(self, db: Session, dataset_id: str) -> Any:
        dataset = simulation_repository.get_dataset(db, dataset_id)
        if not dataset:
            raise not_found("Dataset not found.")
        return dataset

    def create_scenario(
        self,
        db: Session,
        payload: ScenarioCreateRequest,
        actor_id: str,
    ) -> Any:
        dataset = simulation_repository.get_dataset(db, payload.dataset_id)
        if not dataset:
            raise not_found("Dataset not found.")
        if dataset.status != "VALID":
            raise bad_request("Dataset is invalid and cannot be used in a scenario.")

        user_id = payload.user_id or actor_id
        return simulation_repository.create_scenario(
            db=db,
            dataset_id=payload.dataset_id,
            name=payload.name,
            user_id=user_id,
            parameters=payload.parameters.model_dump(),
        )

    def get_scenario(self, db: Session, scenario_id: str) -> Any:
        scenario = simulation_repository.get_scenario(db, scenario_id)
        if not scenario:
            raise not_found("Scenario not found.")
        return scenario

    def get_run_results(self, db: Session, run_id: str) -> List[Any]:
        from app.modules.resultados.models import OptimizationClientResult

        return (
            db.query(OptimizationClientResult)
            .filter(OptimizationClientResult.run_id == run_id)
            .all()
        )

    def get_summary(self, db: Session, run_id: str) -> Dict[str, Any]:
        return compute_summary(self.get_run_results(db, run_id))

    def get_comparison(self, db: Session, run_id: str) -> Dict[str, Any]:
        return compute_comparison(self.get_run_results(db, run_id))

    def get_distributions(
        self,
        db: Session,
        run_id: str,
        dimension: str,
    ) -> List[Dict[str, Any]]:
        return compute_distribution(self.get_run_results(db, run_id), dimension)

    def get_risk_return_curve(self, db: Session, run_id: str) -> List[Dict[str, Any]]:
        return compute_risk_return_curve(self.get_run_results(db, run_id))

    def get_cluster_impact(self, db: Session, run_id: str) -> List[Dict[str, Any]]:
        return compute_cluster_impact(self.get_run_results(db, run_id))


simulation_service = SimulationService()
```

## `router.py`

```python
from typing import Any, Dict

from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user_id
from app.modules.simulacao.schemas import (
    ComparisonResponse,
    DatasetPreviewResponse,
    DatasetUploadResponse,
    DatasetValidationResponse,
    DistributionResponse,
    RiskReturnCurveResponse,
    ScenarioCreateRequest,
    ScenarioResponse,
    SummaryResponse,
)
from app.modules.simulacao.service import simulation_service


router = APIRouter(prefix="/simulacoes", tags=["Simulacao"])


def serialize_parameters(parameters: Any) -> Dict[str, Any]:
    return {
        "lgd": parameters.lgd,
        "taxa_uso": parameters.taxa_uso,
        "multiplo_limite": parameters.multiplo_limite,
        "limite_minimo": parameters.limite_minimo,
        "limite_maximo": parameters.limite_maximo,
        "piso_operacionalizacao": parameters.piso_operacionalizacao,
        "tolerancia_risco_fisico": parameters.tolerancia_risco_fisico,
        "tolerancia_risco_financeiro": parameters.tolerancia_risco_financeiro,
        "taxa_interchange": parameters.taxa_interchange,
        "tempo_medio_meses": parameters.tempo_medio_meses,
    }


def serialize_scenario(scenario: Any) -> Dict[str, Any]:
    return {
        "scenario_id": scenario.id,
        "dataset_id": scenario.dataset_id,
        "name": scenario.name,
        "user_id": scenario.user_id,
        "parameters": serialize_parameters(scenario.parameters),
    }


@router.post(
    "/datasets/upload",
    response_model=DatasetUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_dataset(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    actor_id: str = Depends(get_current_user_id),
):
    dataset = await simulation_service.upload_dataset(
        db=db,
        file=file,
        actor_id=actor_id,
    )
    return {
        "dataset_id": dataset.id,
        "file_name": dataset.file_name,
        "status": dataset.status,
        "row_count": dataset.row_count,
        "errors": dataset.validation_errors,
        "warnings": dataset.validation_warnings,
    }


@router.get(
    "/datasets/{dataset_id}/preview",
    response_model=DatasetPreviewResponse,
)
def dataset_preview(
    dataset_id: str,
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return {
        "dataset_id": dataset_id,
        "items": simulation_service.get_preview(db, dataset_id, limit),
    }


@router.get(
    "/datasets/{dataset_id}/validation",
    response_model=DatasetValidationResponse,
)
def dataset_validation(
    dataset_id: str,
    db: Session = Depends(get_db),
):
    dataset = simulation_service.get_validation(db, dataset_id)
    return {
        "dataset_id": dataset.id,
        "status": dataset.status,
        "errors": dataset.validation_errors,
        "warnings": dataset.validation_warnings,
    }


@router.post(
    "/cenarios",
    response_model=ScenarioResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_scenario(
    payload: ScenarioCreateRequest,
    db: Session = Depends(get_db),
    actor_id: str = Depends(get_current_user_id),
):
    scenario = simulation_service.create_scenario(
        db=db,
        payload=payload,
        actor_id=actor_id,
    )
    return serialize_scenario(scenario)


@router.get(
    "/cenarios/{scenario_id}",
    response_model=ScenarioResponse,
)
def get_scenario(
    scenario_id: str,
    db: Session = Depends(get_db),
):
    scenario = simulation_service.get_scenario(db, scenario_id)
    return serialize_scenario(scenario)


@router.get("/{run_id}/summary", response_model=SummaryResponse)
def simulation_summary(
    run_id: str,
    db: Session = Depends(get_db),
):
    summary = simulation_service.get_summary(db, run_id)
    return {"run_id": run_id, **summary}


@router.get("/{run_id}/comparison", response_model=ComparisonResponse)
def simulation_comparison(
    run_id: str,
    db: Session = Depends(get_db),
):
    comparison = simulation_service.get_comparison(db, run_id)
    return {"run_id": run_id, **comparison}


@router.get("/{run_id}/distributions", response_model=DistributionResponse)
def simulation_distributions(
    run_id: str,
    dimension: str = Query("decil_risco"),
    db: Session = Depends(get_db),
):
    return {
        "run_id": run_id,
        "items": simulation_service.get_distributions(db, run_id, dimension),
    }


@router.get("/{run_id}/risk-return-curve", response_model=RiskReturnCurveResponse)
def risk_return_curve(
    run_id: str,
    db: Session = Depends(get_db),
):
    return {
        "run_id": run_id,
        "items": simulation_service.get_risk_return_curve(db, run_id),
    }


@router.get("/{run_id}/cluster-impact")
def cluster_impact(
    run_id: str,
    db: Session = Depends(get_db),
):
    return {
        "run_id": run_id,
        "items": simulation_service.get_cluster_impact(db, run_id),
    }
```

## Como registrar o router no `app/main.py`

```python
from app.modules.simulacao.router import router as simulacao_router

app.include_router(simulacao_router)
```

---

## Testes

### Estrutura

Os testes ficam em `tests/simulacao/` e cobrem o modulo em quatro niveis:

```text
tests/
  simulacao/
    helpers.py          # utilitarios compartilhados (make_csv, default_row)
    conftest.py         # fixtures pytest (engine, db, client)
    test_csv_parser.py  # unit: parse e validacao do CSV
    test_schemas.py     # unit: validacao dos schemas Pydantic
    test_metrics.py     # unit: calculos de metricas e distribuicoes
    test_validators.py  # unit: assert_dataset_valid
    test_service.py     # integracao: service.py contra SQLite em memoria
    test_router.py      # integracao HTTP: endpoints via TestClient
```

### Descricao dos arquivos de teste

**`test_csv_parser.py`** — testa `app/shared/csv_parser.py`

- CSV valido de uma e multiplas linhas
- Colunas obrigatorias faltando (uma ou todas)
- `pd_produto` fora do intervalo [0, 1] e nao numerico
- Campos nao-negativos (`limite_ofertado`, `renda_estimada`, `capacidade_pagamento`) com valores negativos
- Flags binarias (`flag_filtros`, `flag_contrato`, `flag_ativacao`) com valores invalidos
- Token vazio, token duplicado na mesma safra, token duplicado em safras diferentes
- CSV sem linhas de dados (apenas cabecalho)

**`test_schemas.py`** — testa `SimulationParametersInput`

- Parametros validos e valores padrao aplicados corretamente
- Limites de borda: `lgd` e `taxa_uso` em 0.0 e 1.0
- Rejeicao de `lgd > 1`, `taxa_uso < 0`, `multiplo_limite = 0`
- Validacao cruzada: `limite_maximo < limite_minimo` deve falhar
- `tolerancia_risco_fisico` e `tolerancia_risco_financeiro` fora do intervalo [0, 10]
- Campo opcional `piso_operacionalizacao`

**`test_metrics.py`** — testa `app/modules/simulacao/metrics.py`

- `_safe_div`: divisao normal, denominador zero, default customizado
- `calculate_aggregate_metrics`: publico elegivel, limite total/medio, receita, perda, rentabilidade, inadimplencias fisica e financeira, metricas de baseline, token sem resultado, `novo_limite = 0`
- `calculate_distributions`: buckets de renda (`< 2k`, `2k-5k`, `5k-10k`, `> 10k`), risco (`Baixo`/`Medio`/`Alto`), safra, decisao; cliente sem resultado vai para `SEM_RESULTADO`
- `calculate_risk_return_points`: lista vazia, campos obrigatorios, decil comeca em "1", ordenacao por `pd_produto` crescente, soma de clientes
- `calculate_cluster_impact`: lista vazia, formato do campo `decil` (prefixo "D"), calculo de `variacao_percentual`, divisao por zero no baseline

**`test_validators.py`** — testa `assert_dataset_valid`

- Dataset com status `VALID` nao levanta excecao
- Dataset `None` levanta `HTTPException 404`
- Dataset `INVALID` levanta `HTTPException 422`
- Mensagem de erro contem o numero de erros

**`test_service.py`** — testes de integracao com banco SQLite em memoria

Cada funcao de teste recebe uma sessao isolada e banco zerado via fixture `db`.

| Grupo | Casos cobertos |
|---|---|
| `upload_dataset` | CSV valido e invalido, contagem de linhas, status, nome do arquivo, timestamp |
| `get_dataset_preview` | Linhas retornadas, paginacao (`limit`), dataset inexistente → 404 |
| `get_dataset_validation` | Zero erros em dataset valido, erros listados em dataset invalido, 404 |
| `create_scenario` | Parametros salvos corretamente, dataset INVALID → 422, dataset inexistente → 404 |
| `get_scenario` | Cenario existente, 404 |
| `get_run_summary` | 8 cards, valor de "Publico elegivel", run_id, 404 |
| `get_run_comparison` | Delta de limite total, baseline e otimizado presentes, 404 |
| `get_run_distributions` | Buckets retornados, dimensao invalida → 400, 404 |
| `get_risk_return_curve` | Pontos retornados com campos corretos, 404 |
| `get_cluster_impact` | Clusters retornados com campos corretos, 404 |

**`test_router.py`** — testes HTTP via `TestClient`

Cada funcao de teste recebe um `client` com `get_db` sobrescrito para usar banco isolado.

| Grupo | Casos cobertos |
|---|---|
| `POST /simulacoes/datasets/upload` | Status 201, `dataset_id`, contagem de linhas, erros reportados |
| `GET /datasets/{id}/preview` | 404, linhas retornadas, `limit` e `offset` |
| `GET /datasets/{id}/validation` | 404, zero erros, lista de erros |
| `POST /simulacoes/cenarios` | 201, campos salvos, dataset INVALID → 422, 404, `lgd > 1` → 422 |
| `GET /simulacoes/cenarios/{id}` | 404, campos na resposta |
| `GET /{run_id}/summary` | 404 |
| `GET /{run_id}/comparison` | 404 |
| `GET /{run_id}/distributions` | `by` invalido → 400, todas as dimensoes validas retornam 404 (nao 400) |
| `GET /{run_id}/risk-return-curve` | 404 |
| `GET /{run_id}/cluster-impact` | 404 |

### Isolamento

Cada teste recebe um banco SQLite em memoria totalmente novo, criado pela fixture
`engine` com escopo de funcao. Nenhum estado persiste entre testes. O `client`
sobrescreve a dependencia `get_db` do FastAPI para usar esse banco isolado.

### Como rodar

```bash
# a partir de apps/backend/
python3 -m pytest tests/simulacao/ -v
```

Filtros uteis:

```bash
# apenas testes unitarios (sem banco, rapidos)
python3 -m pytest tests/simulacao/test_csv_parser.py tests/simulacao/test_schemas.py tests/simulacao/test_metrics.py tests/simulacao/test_validators.py -v

# apenas testes de integracao
python3 -m pytest tests/simulacao/test_service.py tests/simulacao/test_router.py -v

# um arquivo especifico
python3 -m pytest tests/simulacao/test_metrics.py -v

# um teste especifico pelo nome
python3 -m pytest tests/simulacao/ -k "test_aggregate_publico_elegivel" -v
```

### Dependencias para rodar os testes

As dependencias de producao (`fastapi`, `sqlalchemy`, `pydantic`) ja sao suficientes
para os testes unitarios. Para os testes de integracao HTTP e necessario `httpx`,
que o `starlette.testclient` usa internamente:

```bash
pip install pytest httpx
```

