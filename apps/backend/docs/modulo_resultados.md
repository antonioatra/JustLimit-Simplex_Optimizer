# Modulo de Resultados

Este documento e uma referencia de implementacao manual para o modulo
`app/modules/resultados`.

Ele contem codigo completo para todos os arquivos do modulo. O modulo cobre
consulta de resultados individuais, filtros, historico, exportacao e auditoria.

## Arquivos do modulo

```text
app/modules/resultados/
  __init__.py
  router.py
  schemas.py
  service.py
  repository.py
  models.py
  filters.py
  exporter.py
  audit.py
  consumers.py
```

## Fluxo principal

```text
GET /resultados/{run_id}/clientes
  -> router.py
  -> filters.py
  -> service.py
  -> repository.py

POST /resultados/{run_id}/exports
  -> router.py
  -> service.py cria Export
  -> Celery task workers.export.process_export_requested
  -> consumers.py
  -> exporter.py
  -> repository.py atualiza Export
```

## `__init__.py`

```python
"""Results domain module."""
```

## `models.py`

```python
import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text

from app.core.database import Base


def new_uuid() -> str:
    return str(uuid.uuid4())


class OptimizationClientResult(Base):
    __tablename__ = "optimization_client_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String, ForeignKey("optimization_runs.id"), nullable=False, index=True)
    token = Column(String, nullable=False, index=True)
    safra_ref_uso = Column(String, nullable=True, index=True)
    score_interno = Column(Integer, nullable=True)
    pd_produto = Column(Float, nullable=True, index=True)
    renda_estimada = Column(Float, nullable=True, index=True)
    delta_capacidade_pagamento = Column(Float, nullable=True)
    limite_atual = Column(Float, nullable=False, default=0.0)
    novo_limite = Column(Float, nullable=False, default=0.0)
    variacao_absoluta = Column(Float, nullable=False, default=0.0)
    variacao_percentual = Column(Float, nullable=False, default=0.0)
    decil_risco = Column(String, nullable=True, index=True)
    perfil_risco = Column(String, nullable=True, index=True)
    decisao = Column(String, nullable=False)
    receita_esperada = Column(Float, nullable=False, default=0.0)
    perda_esperada = Column(Float, nullable=False, default=0.0)
    rentabilidade_esperada = Column(Float, nullable=False, default=0.0)
    raw_data = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class Export(Base):
    __tablename__ = "exports"

    id = Column(String, primary_key=True, default=new_uuid)
    run_id = Column(String, ForeignKey("optimization_runs.id"), nullable=False, index=True)
    job_id = Column(String, nullable=False, index=True)
    export_type = Column(String, nullable=False)
    status = Column(String, nullable=False)
    storage_path = Column(String, nullable=True)
    download_url = Column(String, nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String, ForeignKey("optimization_runs.id"), nullable=True, index=True)
    event_type = Column(String, nullable=False, index=True)
    actor_id = Column(String, nullable=False, default="system")
    details = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class MaterializedMetric(Base):
    __tablename__ = "materialized_metrics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String, ForeignKey("optimization_runs.id"), nullable=False, index=True)
    metric_key = Column(String, nullable=False)
    metric_value = Column(Float, nullable=False)
    dimension = Column(String, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
```

## `schemas.py`

```python
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ClientResultResponse(BaseModel):
    token: str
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
    scenario_id: str
    dataset_id: str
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
```

## `filters.py`

```python
from typing import Any, Dict, Optional


def build_client_filters(
    search: Optional[str] = None,
    decil_risco: Optional[str] = None,
    perfil_risco: Optional[str] = None,
    variacao: Optional[str] = None,
    safra: Optional[str] = None,
    score_min: Optional[int] = None,
    score_max: Optional[int] = None,
    pd_min: Optional[float] = None,
    pd_max: Optional[float] = None,
    renda_min: Optional[float] = None,
    renda_max: Optional[float] = None,
) -> Dict[str, Any]:
    return {
        "search": search,
        "decil_risco": decil_risco,
        "perfil_risco": perfil_risco,
        "variacao": variacao,
        "safra": safra,
        "score_min": score_min,
        "score_max": score_max,
        "pd_min": pd_min,
        "pd_max": pd_max,
        "renda_min": renda_min,
        "renda_max": renda_max,
    }
```

## `exporter.py`

Para usar a funcao de Excel, adicione `openpyxl` nas dependencias do backend.

```python
import csv
from pathlib import Path
from typing import Iterable

from openpyxl import Workbook

from app.modules.resultados.models import OptimizationClientResult


EXPORT_COLUMNS = [
    "token",
    "safra_ref_uso",
    "score_interno",
    "pd_produto",
    "limite_atual",
    "novo_limite",
    "variacao_absoluta",
    "variacao_percentual",
    "decil_risco",
    "perfil_risco",
    "decisao",
]


def write_results_csv(path: Path, rows: Iterable[OptimizationClientResult]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=EXPORT_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow({column: getattr(row, column) for column in EXPORT_COLUMNS})


def write_results_excel(path: Path, rows: Iterable[OptimizationClientResult]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    workbook = Workbook()

    summary_sheet = workbook.active
    summary_sheet.title = "Resumo Executivo"
    rows_list = list(rows)
    total_clients = len(rows_list)
    total_current_limit = sum(row.limite_atual for row in rows_list)
    total_new_limit = sum(row.novo_limite for row in rows_list)
    total_profitability = sum(row.rentabilidade_esperada for row in rows_list)

    summary_sheet.append(["Metrica", "Valor"])
    summary_sheet.append(["Clientes", total_clients])
    summary_sheet.append(["Limite atual total", total_current_limit])
    summary_sheet.append(["Novo limite total", total_new_limit])
    summary_sheet.append(["Variacao total", total_new_limit - total_current_limit])
    summary_sheet.append(["Rentabilidade esperada", total_profitability])

    results_sheet = workbook.create_sheet("Resultados Individuais")
    results_sheet.append(EXPORT_COLUMNS)
    for row in rows_list:
        results_sheet.append([getattr(row, column) for column in EXPORT_COLUMNS])

    decile_sheet = workbook.create_sheet("Impacto por Decil")
    decile_sheet.append(["decil_risco", "limite_atual_medio", "novo_limite_medio", "variacao_media"])
    grouped = {}
    for row in rows_list:
        grouped.setdefault(row.decil_risco or "NA", []).append(row)

    for decile, decile_rows in sorted(grouped.items()):
        count = len(decile_rows)
        current_avg = sum(row.limite_atual for row in decile_rows) / count
        new_avg = sum(row.novo_limite for row in decile_rows) / count
        decile_sheet.append([decile, current_avg, new_avg, new_avg - current_avg])

    workbook.save(path)
```

## `audit.py`

```python
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.modules.resultados.repository import results_repository


def record_audit(
    db: Session,
    event_type: str,
    actor_id: str = "system",
    run_id: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
) -> None:
    results_repository.create_audit(
        db=db,
        event_type=event_type,
        actor_id=actor_id,
        run_id=run_id,
        details=details or {},
    )
```

## `repository.py`

```python
from datetime import datetime
from typing import Any, Dict, Iterable, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.modules.otimizador.models import OptimizationRun
from app.modules.resultados.models import (
    AuditLog,
    Export,
    MaterializedMetric,
    OptimizationClientResult,
)


class ResultsRepository:
    def replace_client_results(
        self,
        db: Session,
        run_id: str,
        results: Iterable[Dict[str, Any]],
    ) -> None:
        db.query(OptimizationClientResult).filter(
            OptimizationClientResult.run_id == run_id
        ).delete()

        for item in results:
            db.add(OptimizationClientResult(run_id=run_id, **item))

        db.commit()

    def list_client_results(
        self,
        db: Session,
        run_id: str,
        filters: Dict[str, Any],
        offset: int,
        limit: int,
    ) -> Tuple[List[OptimizationClientResult], int]:
        query = db.query(OptimizationClientResult).filter(
            OptimizationClientResult.run_id == run_id
        )

        if filters.get("search"):
            query = query.filter(
                OptimizationClientResult.token.ilike(f"%{filters['search']}%")
            )
        if filters.get("decil_risco"):
            query = query.filter(
                OptimizationClientResult.decil_risco == filters["decil_risco"]
            )
        if filters.get("perfil_risco"):
            query = query.filter(
                OptimizationClientResult.perfil_risco == filters["perfil_risco"]
            )
        if filters.get("safra"):
            query = query.filter(OptimizationClientResult.safra_ref_uso == filters["safra"])
        if filters.get("variacao") == "aumento":
            query = query.filter(OptimizationClientResult.variacao_absoluta > 0)
        if filters.get("variacao") == "reducao":
            query = query.filter(OptimizationClientResult.variacao_absoluta < 0)
        if filters.get("variacao") == "manutencao":
            query = query.filter(OptimizationClientResult.variacao_absoluta == 0)
        if filters.get("score_min") is not None:
            query = query.filter(OptimizationClientResult.score_interno >= filters["score_min"])
        if filters.get("score_max") is not None:
            query = query.filter(OptimizationClientResult.score_interno <= filters["score_max"])
        if filters.get("pd_min") is not None:
            query = query.filter(OptimizationClientResult.pd_produto >= filters["pd_min"])
        if filters.get("pd_max") is not None:
            query = query.filter(OptimizationClientResult.pd_produto <= filters["pd_max"])
        if filters.get("renda_min") is not None:
            query = query.filter(OptimizationClientResult.renda_estimada >= filters["renda_min"])
        if filters.get("renda_max") is not None:
            query = query.filter(OptimizationClientResult.renda_estimada <= filters["renda_max"])

        total = query.count()
        items = (
            query.order_by(
                OptimizationClientResult.pd_produto.asc(),
                OptimizationClientResult.token.asc(),
            )
            .offset(offset)
            .limit(limit)
            .all()
        )
        return items, total

    def get_client_result(
        self,
        db: Session,
        run_id: str,
        token: str,
    ) -> Optional[OptimizationClientResult]:
        return (
            db.query(OptimizationClientResult)
            .filter(OptimizationClientResult.run_id == run_id)
            .filter(OptimizationClientResult.token == token)
            .first()
        )

    def list_history(self, db: Session, limit: int = 50) -> List[OptimizationRun]:
        return (
            db.query(OptimizationRun)
            .order_by(OptimizationRun.created_at.desc())
            .limit(limit)
            .all()
        )

    def create_export(
        self,
        db: Session,
        run_id: str,
        job_id: str,
        export_type: str,
    ) -> Export:
        export = Export(
            run_id=run_id,
            job_id=job_id,
            export_type=export_type,
            status="QUEUED",
        )
        db.add(export)
        db.commit()
        db.refresh(export)
        return export

    def get_export(self, db: Session, export_id: str) -> Optional[Export]:
        return db.query(Export).filter(Export.id == export_id).first()

    def mark_export_completed(
        self,
        db: Session,
        export: Export,
        storage_path: str,
    ) -> Export:
        export.status = "COMPLETED"
        export.storage_path = storage_path
        export.download_url = storage_path
        export.completed_at = datetime.utcnow()
        db.add(export)
        db.commit()
        db.refresh(export)
        return export

    def mark_export_failed(
        self,
        db: Session,
        export: Export,
        error_message: str,
    ) -> Export:
        export.status = "FAILED"
        export.error_message = error_message
        export.completed_at = datetime.utcnow()
        db.add(export)
        db.commit()
        db.refresh(export)
        return export

    def create_audit(
        self,
        db: Session,
        event_type: str,
        actor_id: str = "system",
        run_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditLog:
        log = AuditLog(
            run_id=run_id,
            event_type=event_type,
            actor_id=actor_id,
            details=details or {},
        )
        db.add(log)
        db.commit()
        db.refresh(log)
        return log

    def list_audit_logs(
        self,
        db: Session,
        run_id: Optional[str] = None,
        limit: int = 100,
    ) -> List[AuditLog]:
        query = db.query(AuditLog)
        if run_id:
            query = query.filter(AuditLog.run_id == run_id)
        return query.order_by(AuditLog.created_at.desc()).limit(limit).all()

    def replace_materialized_metrics(
        self,
        db: Session,
        run_id: str,
        metrics: Dict[str, float],
    ) -> None:
        db.query(MaterializedMetric).filter(
            MaterializedMetric.run_id == run_id
        ).delete()

        for key, value in metrics.items():
            db.add(
                MaterializedMetric(
                    run_id=run_id,
                    metric_key=key,
                    metric_value=float(value or 0.0),
                )
            )

        db.commit()


results_repository = ResultsRepository()
```

## `service.py`

```python
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import bad_request, not_found
from app.modules.resultados.exporter import write_results_csv, write_results_excel
from app.modules.resultados.repository import results_repository
from app.workers.export_worker import process_export_requested


class ResultsService:
    def serialize_client(self, item: Any) -> Dict[str, Any]:
        return {
            "token": item.token,
            "score_interno": item.score_interno,
            "pd_produto": item.pd_produto,
            "renda_estimada": item.renda_estimada,
            "delta_capacidade_pagamento": item.delta_capacidade_pagamento,
            "limite_atual": item.limite_atual,
            "novo_limite": item.novo_limite,
            "variacao_absoluta": item.variacao_absoluta,
            "variacao_percentual": item.variacao_percentual,
            "decil_risco": item.decil_risco,
            "perfil_risco": item.perfil_risco,
            "decisao": item.decisao,
        }

    def list_clients(
        self,
        db: Session,
        run_id: str,
        filters: Dict[str, Any],
        page: int,
        page_size: int,
    ) -> Dict[str, Any]:
        offset = (page - 1) * page_size
        items, total = results_repository.list_client_results(
            db=db,
            run_id=run_id,
            filters=filters,
            offset=offset,
            limit=page_size,
        )
        return {
            "items": [self.serialize_client(item) for item in items],
            "pagination": {
                "page": page,
                "page_size": page_size,
                "total": total,
            },
        }

    def get_client(
        self,
        db: Session,
        run_id: str,
        token: str,
        actor_id: str,
    ) -> Dict[str, Any]:
        item = results_repository.get_client_result(db, run_id, token)
        if not item:
            raise not_found("Client result not found.")

        results_repository.create_audit(
            db=db,
            event_type="CLIENT_DETAIL_VIEWED",
            actor_id=actor_id,
            run_id=run_id,
            details={"token": token},
        )

        response = self.serialize_client(item)
        response["raw_data"] = item.raw_data
        return response

    def history(self, db: Session, limit: int = 50) -> List[Dict[str, Any]]:
        runs = results_repository.list_history(db, limit=limit)
        return [
            {
                "run_id": run.id,
                "job_id": run.job_id,
                "scenario_id": run.scenario_id,
                "dataset_id": run.dataset_id,
                "status": run.status,
                "objective_value": run.objective_value,
                "created_at": run.created_at.isoformat(),
                "completed_at": run.completed_at.isoformat() if run.completed_at else None,
            }
            for run in runs
        ]

    def request_export(
        self,
        db: Session,
        run_id: str,
        export_type: str,
        actor_id: str,
    ) -> Any:
        if export_type not in {"csv", "excel"}:
            raise bad_request("Invalid export type.")

        export = results_repository.create_export(
            db=db,
            run_id=run_id,
            job_id=str(uuid.uuid4()),
            export_type=export_type,
        )

        celery_result = process_export_requested.delay(
            {
                "event_name": "export.requested",
                "run_id": run_id,
                "export_id": export.id,
                "export_type": export_type,
                "job_id": export.job_id,
                "user_id": actor_id,
            }
        )

        results_repository.create_audit(
            db=db,
            event_type="EXPORT_REQUESTED",
            actor_id=actor_id,
            run_id=run_id,
            details={
                "export_id": export.id,
                "celery_task_id": celery_result.id,
            },
        )
        return export

    def get_export(self, db: Session, export_id: str) -> Any:
        export = results_repository.get_export(db, export_id)
        if not export:
            raise not_found("Export not found.")
        return export

    def process_export_requested(
        self,
        db: Session,
        payload: Dict[str, Any],
    ) -> Any:
        export = self.get_export(db, payload["export_id"])

        from app.modules.resultados.models import OptimizationClientResult

        try:
            rows = (
                db.query(OptimizationClientResult)
                .filter(OptimizationClientResult.run_id == export.run_id)
                .order_by(OptimizationClientResult.token.asc())
                .all()
            )

            settings = get_settings()
            extension = "csv" if export.export_type == "csv" else "xlsx"
            path = (
                Path(settings.storage_dir)
                / "exports"
                / f"{export.run_id}-{export.id}.{extension}"
            )

            if export.export_type == "csv":
                write_results_csv(path, rows)
            else:
                write_results_excel(path, rows)

            completed = results_repository.mark_export_completed(
                db=db,
                export=export,
                storage_path=str(path),
            )
            results_repository.create_audit(
                db=db,
                event_type="EXPORT_COMPLETED",
                actor_id="worker",
                run_id=export.run_id,
                details={"export_id": export.id, "storage_path": str(path)},
            )
            return completed
        except Exception as exc:
            results_repository.mark_export_failed(db, export, str(exc))
            raise

    def materialize_simulation_completed(
        self,
        db: Session,
        payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        from app.modules.simulacao.metrics import compute_summary
        from app.modules.resultados.models import OptimizationClientResult

        run_id = payload["run_id"]
        rows = (
            db.query(OptimizationClientResult)
            .filter(OptimizationClientResult.run_id == run_id)
            .all()
        )
        summary = compute_summary(rows)
        results_repository.replace_materialized_metrics(db, run_id, summary)
        results_repository.create_audit(
            db=db,
            event_type="OPTIMIZATION_COMPLETED",
            actor_id="worker",
            run_id=run_id,
            details={"metrics": summary},
        )
        return summary

    def list_audit_logs(
        self,
        db: Session,
        run_id: Optional[str] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        logs = results_repository.list_audit_logs(db, run_id=run_id, limit=limit)
        return [
            {
                "id": log.id,
                "run_id": log.run_id,
                "event_type": log.event_type,
                "actor_id": log.actor_id,
                "details": log.details,
                "created_at": log.created_at.isoformat(),
            }
            for log in logs
        ]


results_service = ResultsService()
```

## `consumers.py`

```python
from typing import Any, Dict

from app.core.database import SessionLocal
from app.modules.resultados.service import results_service


def handle_simulation_completed(payload: Dict[str, Any]) -> Dict[str, Any]:
    db = SessionLocal()
    try:
        metrics = results_service.materialize_simulation_completed(
            db=db,
            payload=payload,
        )
        return {
            "status": "completed",
            "run_id": payload["run_id"],
            "metrics": metrics,
        }
    finally:
        db.close()


def handle_export_requested(payload: Dict[str, Any]) -> Dict[str, Any]:
    db = SessionLocal()
    try:
        export = results_service.process_export_requested(
            db=db,
            payload=payload,
        )
        return {
            "status": export.status,
            "run_id": export.run_id,
            "export_id": export.id,
            "download_url": export.download_url,
        }
    finally:
        db.close()
```

## `router.py`

```python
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


@router.get("/{run_id}/clientes", response_model=ClientResultsPage)
def list_clients(
    run_id: str,
    search: Optional[str] = None,
    decil_risco: Optional[str] = None,
    perfil_risco: Optional[str] = None,
    variacao: Optional[str] = Query(default=None, pattern="^(aumento|reducao|manutencao)$"),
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


@router.get("/historico", response_model=List[HistoryItem])
def history(
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    return results_service.history(db, limit=limit)


@router.get("/historico/{run_id}")
def history_detail(
    run_id: str,
    db: Session = Depends(get_db),
):
    from app.modules.otimizador.service import optimization_service
    from app.modules.otimizador.router import serialize_run

    return serialize_run(optimization_service.get_run_or_404(db, run_id))


@router.post("/{run_id}/exports", response_model=ExportResponse, status_code=status.HTTP_202_ACCEPTED)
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


@router.get("/exports/{export_id}", response_model=ExportResponse)
def get_export(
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
```

## Celery tasks em `app/workers`

### `app/workers/results_worker.py`

```python
from typing import Any, Dict

from app.core.celery_app import celery_app


@celery_app.task(
    bind=True,
    name="workers.results.materialize_simulation_completed",
)
def materialize_simulation_completed(self, payload: Dict[str, Any]) -> Dict[str, Any]:
    from app.modules.resultados.consumers import handle_simulation_completed

    result = handle_simulation_completed(payload)
    result["task_id"] = self.request.id
    return result
```

### `app/workers/export_worker.py`

```python
from typing import Any, Dict

from app.core.celery_app import celery_app


@celery_app.task(
    bind=True,
    name="workers.export.process_export_requested",
)
def process_export_requested(self, payload: Dict[str, Any]) -> Dict[str, Any]:
    from app.modules.resultados.consumers import handle_export_requested

    result = handle_export_requested(payload)
    result["task_id"] = self.request.id
    return result
```

## Como registrar o router no `app/main.py`

```python
from app.modules.resultados.router import router as resultados_router

app.include_router(resultados_router)
```
