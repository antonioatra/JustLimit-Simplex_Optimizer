# Modulo Otimizador

Este documento e uma referencia de implementacao manual para o modulo
`app/modules/otimizador`.

Ele contem codigo completo para todos os arquivos do modulo. O modulo foi
desenhado para trabalhar com Celery: a API cria a run e enfileira a task; o
worker executa a otimizacao fora do ciclo HTTP.

## Arquivos do modulo

```text
app/modules/otimizador/
  __init__.py
  router.py
  schemas.py
  service.py
  repository.py
  models.py
  solver.py
  constraints.py
  objective.py
  jobs.py
  consumers.py
```

## Fluxo principal

```text
POST /otimizacoes
  -> router.py
  -> service.py
  -> repository.py cria optimization_run
  -> jobs.py publica task Celery
  -> worker optimization executa consumers.py
  -> service.py processa solver
  -> resultados/repository.py salva resultados
```

## `__init__.py`

```python
"""Optimization domain module."""
```

## `models.py`

```python
import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text

from app.core.database import Base


def new_uuid() -> str:
    return str(uuid.uuid4())


class OptimizationRun(Base):
    __tablename__ = "optimization_runs"

    id = Column(String, primary_key=True, default=new_uuid)
    job_id = Column(String, nullable=False, unique=True, index=True)
    scenario_id = Column(String, ForeignKey("scenarios.id"), nullable=False, index=True)
    dataset_id = Column(String, ForeignKey("datasets.id"), nullable=False, index=True)
    user_id = Column(String, nullable=False, default="anonymous")
    status = Column(String, nullable=False)
    solver_name = Column(String, nullable=True)
    objective_value = Column(Float, nullable=True)
    error_message = Column(Text, nullable=True)
    solver_metadata = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)


class OptimizationError(Base):
    __tablename__ = "optimization_errors"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String, ForeignKey("optimization_runs.id"), nullable=False, index=True)
    error_code = Column(String, nullable=False)
    error_message = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class OptimizationLog(Base):
    __tablename__ = "optimization_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String, ForeignKey("optimization_runs.id"), nullable=False, index=True)
    status = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class EventMessage(Base):
    __tablename__ = "event_messages"

    id = Column(String, primary_key=True, default=new_uuid)
    event_name = Column(String, nullable=False, index=True)
    event_version = Column(Integer, nullable=False, default=1)
    payload = Column(JSON, nullable=False)
    job_id = Column(String, nullable=True, index=True)
    run_id = Column(String, nullable=True, index=True)
    status = Column(String, nullable=False)
    attempts = Column(Integer, nullable=False, default=0)
    last_error = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    consumed_at = Column(DateTime, nullable=True)


class DeadLetterEvent(Base):
    __tablename__ = "dead_letter_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    event_message_id = Column(String, ForeignKey("event_messages.id"), nullable=False)
    event_name = Column(String, nullable=False)
    payload = Column(JSON, nullable=False)
    error_message = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
```

## `schemas.py`

```python
from typing import Any, Dict, Optional

from pydantic import BaseModel


class OptimizationCreateRequest(BaseModel):
    scenario_id: str
    user_id: Optional[str] = None


class OptimizationRunResponse(BaseModel):
    run_id: str
    job_id: str
    scenario_id: str
    dataset_id: str
    status: str
    solver_name: Optional[str] = None
    objective_value: Optional[float] = None
    error_message: Optional[str] = None
    metadata: Dict[str, Any]


class OptimizationStatusResponse(BaseModel):
    run_id: str
    job_id: str
    status: str
    error_message: Optional[str] = None


class RetryResponse(BaseModel):
    run_id: str
    job_id: str
    status: str
    celery_task_id: str
```

## `objective.py`

```python
from typing import Dict


def expected_profitability(
    limit_value: float,
    pd_produto: float,
    lgd: float,
    taxa_uso: float,
    taxa_interchange: float,
    tempo_medio_meses: int,
) -> Dict[str, float]:
    receita = limit_value * taxa_uso * taxa_interchange * tempo_medio_meses
    perda = limit_value * pd_produto * lgd
    rentabilidade = receita - perda
    return {
        "receita_esperada": round(receita, 2),
        "perda_esperada": round(perda, 2),
        "rentabilidade_esperada": round(rentabilidade, 2),
    }


def objective_coefficient(
    pd_produto: float,
    lgd: float,
    taxa_uso: float,
    taxa_interchange: float,
    tempo_medio_meses: int,
    p_contrato: float = 1.0,
) -> float:
    receita_unitaria = taxa_uso * taxa_interchange * tempo_medio_meses
    perda_unitaria = pd_produto * lgd
    return p_contrato * (receita_unitaria - perda_unitaria)
```

## `constraints.py`

```python
import math
from typing import Any, Dict


def as_float(value: Any) -> float:
    if value is None or str(value).strip() == "":
        return 0.0
    return float(value)


def as_int(value: Any) -> int:
    if value is None or str(value).strip() == "":
        return 0
    return int(float(value))


def is_client_eligible(client: Dict[str, Any]) -> bool:
    if as_int(client.get("flag_filtros")) == 1:
        return False
    if as_float(client.get("delta_capacidade_pagamento")) <= 0:
        return False
    return True


def rejection_reason(client: Dict[str, Any]) -> str:
    if as_int(client.get("flag_filtros")) == 1:
        return "Reprovado por filtro de negocio"
    if as_float(client.get("delta_capacidade_pagamento")) <= 0:
        return "Reprovado por capacidade de pagamento insuficiente"
    return "Elegivel"


def risk_multiplier(pd_produto: float) -> float:
    if pd_produto <= 0.30:
        return 3.0
    if pd_produto <= 0.45:
        return 2.0
    return 1.0


def max_limit_for_client(client: Dict[str, Any], parameters: Dict[str, Any]) -> float:
    if not is_client_eligible(client):
        return 0.0

    pd_produto = as_float(client.get("pd_produto"))
    capacidade = as_float(client.get("delta_capacidade_pagamento"))
    limite_maximo = as_float(parameters["limite_maximo"])
    return min(capacidade * risk_multiplier(pd_produto), limite_maximo)


def discretize_limit(value: float, multiple: int) -> float:
    if multiple <= 0:
        return value
    return math.floor(value / multiple) * multiple


def apply_minimum_limit(value: float, minimum: float) -> float:
    if value < minimum:
        return 0.0
    return value


def decision(current_limit: float, new_limit: float) -> str:
    if new_limit > current_limit:
        return "AUMENTAR_LIMITE"
    if new_limit < current_limit:
        return "REDUZIR_LIMITE"
    return "MANTER_LIMITE"
```

## `solver.py`

```python
from dataclasses import dataclass
from typing import Any, Dict, List

from app.modules.otimizador.constraints import (
    apply_minimum_limit,
    as_float,
    decision,
    discretize_limit,
    max_limit_for_client,
    rejection_reason,
)
from app.modules.otimizador.objective import expected_profitability, objective_coefficient


@dataclass
class SolverOutput:
    solver_name: str
    objective_value: float
    metadata: Dict[str, Any]
    client_results: List[Dict[str, Any]]


def normalize_risk_buckets(clients: List[Dict[str, Any]]) -> Dict[str, Dict[str, str]]:
    ordered = sorted(clients, key=lambda item: as_float(item.get("pd_produto")))
    total = len(ordered) or 1
    buckets: Dict[str, Dict[str, str]] = {}

    for index, client in enumerate(ordered, start=1):
        decile = min(10, int(((index - 1) / total) * 10) + 1)
        start = ((decile - 1) // 2) * 2 + 1
        end = min(start + 1, 10)

        if decile <= 2:
            profile = "Baixo Risco"
        elif decile <= 6:
            profile = "Medio Risco"
        else:
            profile = "Alto Risco"

        buckets[str(client["token"])] = {
            "decil_risco": f"{start}-{end}",
            "perfil_risco": profile,
        }

    return buckets


def run_solver(dataset_rows: List[Dict[str, Any]], parameters: Dict[str, Any]) -> SolverOutput:
    """MVP deterministic solver.

    Esta versao e uma referencia funcional para o primeiro backend.
    Depois, substitua o miolo por um adapter para `apps/algoritmo_simplex`.
    """
    multiple = int(parameters["multiplo_limite"])
    minimum = as_float(parameters["limite_minimo"])
    lgd = as_float(parameters["lgd"])
    taxa_uso = as_float(parameters["taxa_uso"])
    taxa_interchange = as_float(parameters.get("taxa_interchange", 0.0175))
    tempo_medio_meses = int(parameters.get("tempo_medio_meses", 22))

    risk_buckets = normalize_risk_buckets(dataset_rows)
    client_results: List[Dict[str, Any]] = []
    objective_value = 0.0

    for client in dataset_rows:
        token = str(client.get("token", ""))
        current_limit = as_float(client.get("limite_ofertado"))
        pd_produto = as_float(client.get("pd_produto"))
        upper_limit = max_limit_for_client(client, parameters)

        coefficient = objective_coefficient(
            pd_produto=pd_produto,
            lgd=lgd,
            taxa_uso=taxa_uso,
            taxa_interchange=taxa_interchange,
            tempo_medio_meses=tempo_medio_meses,
        )

        if coefficient > 0:
            proposed_limit = upper_limit
        else:
            proposed_limit = 0.0

        new_limit = discretize_limit(proposed_limit, multiple)
        new_limit = apply_minimum_limit(new_limit, minimum)

        if rejection_reason(client) != "Elegivel":
            new_limit = 0.0

        profitability = expected_profitability(
            limit_value=new_limit,
            pd_produto=pd_produto,
            lgd=lgd,
            taxa_uso=taxa_uso,
            taxa_interchange=taxa_interchange,
            tempo_medio_meses=tempo_medio_meses,
        )
        objective_value += profitability["rentabilidade_esperada"]

        bucket = risk_buckets.get(token, {"decil_risco": None, "perfil_risco": None})
        variation_absolute = new_limit - current_limit
        variation_percent = variation_absolute / current_limit if current_limit else 0.0

        client_results.append(
            {
                "token": token,
                "safra_ref_uso": client.get("safra_ref_uso"),
                "score_interno": client.get("score_interno"),
                "pd_produto": pd_produto,
                "renda_estimada": as_float(client.get("renda_estimada")),
                "delta_capacidade_pagamento": as_float(
                    client.get("delta_capacidade_pagamento")
                ),
                "limite_atual": round(current_limit, 2),
                "novo_limite": round(new_limit, 2),
                "variacao_absoluta": round(variation_absolute, 2),
                "variacao_percentual": round(variation_percent, 6),
                "decil_risco": bucket["decil_risco"],
                "perfil_risco": bucket["perfil_risco"],
                "decisao": decision(current_limit, new_limit),
                "receita_esperada": profitability["receita_esperada"],
                "perda_esperada": profitability["perda_esperada"],
                "rentabilidade_esperada": profitability["rentabilidade_esperada"],
                "raw_data": client,
            }
        )

    return SolverOutput(
        solver_name="deterministic_mvp_solver",
        objective_value=round(objective_value, 2),
        metadata={
            "source_rows": len(dataset_rows),
            "selected_clients": len(client_results),
        },
        client_results=client_results,
    )
```

## `repository.py`

```python
import uuid
from datetime import datetime
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.modules.otimizador.models import OptimizationError, OptimizationLog, OptimizationRun


FINISHED_STATUSES = {"COMPLETED", "FAILED", "CANCELED"}


class OptimizationRepository:
    def create_run(
        self,
        db: Session,
        scenario_id: str,
        dataset_id: str,
        user_id: str,
    ) -> OptimizationRun:
        run = OptimizationRun(
            job_id=str(uuid.uuid4()),
            scenario_id=scenario_id,
            dataset_id=dataset_id,
            user_id=user_id,
            status="PENDING",
            solver_metadata={},
        )
        db.add(run)
        db.commit()
        db.refresh(run)
        self.add_log(db, run.id, run.status, "Optimization run created.")
        return run

    def get_run(self, db: Session, run_id: str) -> Optional[OptimizationRun]:
        return db.query(OptimizationRun).filter(OptimizationRun.id == run_id).first()

    def set_status(
        self,
        db: Session,
        run: OptimizationRun,
        status: str,
        message: str,
    ) -> OptimizationRun:
        run.status = status
        run.updated_at = datetime.utcnow()
        if status in FINISHED_STATUSES:
            run.completed_at = datetime.utcnow()
        db.add(run)
        db.commit()
        db.refresh(run)
        self.add_log(db, run.id, status, message)
        return run

    def mark_completed(
        self,
        db: Session,
        run: OptimizationRun,
        solver_name: str,
        objective_value: float,
        metadata: Dict[str, Any],
    ) -> OptimizationRun:
        run.solver_name = solver_name
        run.objective_value = objective_value
        run.solver_metadata = metadata
        return self.set_status(db, run, "COMPLETED", "Optimization completed.")

    def mark_failed(
        self,
        db: Session,
        run: OptimizationRun,
        error_code: str,
        error_message: str,
    ) -> OptimizationRun:
        run.error_message = error_message
        db.add(
            OptimizationError(
                run_id=run.id,
                error_code=error_code,
                error_message=error_message,
            )
        )
        db.commit()
        return self.set_status(db, run, "FAILED", error_message)

    def add_log(
        self,
        db: Session,
        run_id: str,
        status: str,
        message: str,
    ) -> OptimizationLog:
        log = OptimizationLog(run_id=run_id, status=status, message=message)
        db.add(log)
        db.commit()
        db.refresh(log)
        return log


optimization_repository = OptimizationRepository()
```

## `jobs.py`

```python
from typing import Any, Dict

from celery.result import AsyncResult

from app.workers.optimization_worker import process_simulation_requested


def enqueue_simulation_requested(payload: Dict[str, Any]) -> AsyncResult:
    return process_simulation_requested.delay(payload)
```

## `service.py`

```python
from typing import Any, Dict

from sqlalchemy.orm import Session

from app.core.exceptions import bad_request, conflict, not_found
from app.modules.otimizador.jobs import enqueue_simulation_requested
from app.modules.otimizador.repository import optimization_repository
from app.modules.otimizador.solver import run_solver
from app.modules.simulacao.repository import simulation_repository


class OptimizationService:
    def create_optimization(
        self,
        db: Session,
        scenario_id: str,
        actor_id: str,
    ) -> Any:
        scenario = simulation_repository.get_scenario(db, scenario_id)
        if not scenario:
            raise not_found("Scenario not found.")
        if scenario.dataset.status != "VALID":
            raise bad_request("Scenario dataset is invalid.")

        run = optimization_repository.create_run(
            db=db,
            scenario_id=scenario.id,
            dataset_id=scenario.dataset_id,
            user_id=actor_id,
        )

        payload = {
            "event_name": "simulation.requested",
            "job_id": run.job_id,
            "run_id": run.id,
            "scenario_id": scenario.id,
            "dataset_id": scenario.dataset_id,
            "user_id": actor_id,
        }
        celery_result = enqueue_simulation_requested(payload)
        run.solver_metadata = {"celery_task_id": celery_result.id}
        db.add(run)
        db.commit()
        db.refresh(run)

        return optimization_repository.set_status(
            db=db,
            run=run,
            status="QUEUED",
            message="Optimization task queued.",
        )

    def get_run_or_404(self, db: Session, run_id: str) -> Any:
        run = optimization_repository.get_run(db, run_id)
        if not run:
            raise not_found("Optimization run not found.")
        return run

    def get_status(self, db: Session, run_id: str) -> Any:
        return self.get_run_or_404(db, run_id)

    def cancel_run(self, db: Session, run_id: str, actor_id: str) -> Any:
        run = self.get_run_or_404(db, run_id)
        if run.status in {"COMPLETED", "FAILED", "CANCELED"}:
            raise conflict("Run is already finished.")
        return optimization_repository.set_status(
            db=db,
            run=run,
            status="CANCELED",
            message=f"Run canceled by {actor_id}.",
        )

    def retry_run(self, db: Session, run_id: str, actor_id: str) -> Dict[str, Any]:
        run = self.get_run_or_404(db, run_id)
        if run.status != "FAILED":
            raise conflict("Only failed runs can be retried.")

        run.error_message = None
        optimization_repository.set_status(
            db=db,
            run=run,
            status="QUEUED",
            message="Run queued for retry.",
        )

        payload = {
            "event_name": "simulation.requested",
            "job_id": run.job_id,
            "run_id": run.id,
            "scenario_id": run.scenario_id,
            "dataset_id": run.dataset_id,
            "user_id": actor_id,
            "retry": True,
        }
        celery_result = enqueue_simulation_requested(payload)
        run.solver_metadata = {
            **(run.solver_metadata or {}),
            "retry_celery_task_id": celery_result.id,
        }
        db.add(run)
        db.commit()
        db.refresh(run)

        return {"run": run, "celery_task_id": celery_result.id}

    def process_requested_simulation(
        self,
        db: Session,
        payload: Dict[str, Any],
    ) -> Any:
        run = self.get_run_or_404(db, payload["run_id"])
        if run.status == "CANCELED":
            return run

        scenario = simulation_repository.get_scenario(db, run.scenario_id)
        if not scenario:
            raise ValueError("Scenario not found for run.")

        try:
            optimization_repository.set_status(
                db,
                run,
                "VALIDATING_DATASET",
                "Validating dataset before solver execution.",
            )

            rows = [
                row.data
                for row in simulation_repository.get_all_dataset_rows(db, scenario.dataset_id)
            ]
            parameters = {
                "lgd": scenario.parameters.lgd,
                "taxa_uso": scenario.parameters.taxa_uso,
                "taxa_interchange": scenario.parameters.taxa_interchange,
                "tempo_medio_meses": scenario.parameters.tempo_medio_meses,
                "multiplo_limite": scenario.parameters.multiplo_limite,
                "limite_minimo": scenario.parameters.limite_minimo,
                "limite_maximo": scenario.parameters.limite_maximo,
                "piso_operacionalizacao": scenario.parameters.piso_operacionalizacao,
                "tolerancia_risco_fisico": scenario.parameters.tolerancia_risco_fisico,
                "tolerancia_risco_financeiro": scenario.parameters.tolerancia_risco_financeiro,
            }

            optimization_repository.set_status(
                db,
                run,
                "RUNNING_OPTIMIZATION",
                "Running optimization solver.",
            )

            output = run_solver(dataset_rows=rows, parameters=parameters)

            optimization_repository.set_status(
                db,
                run,
                "SAVING_RESULTS",
                "Saving optimization results.",
            )

            from app.modules.resultados.repository import results_repository
            from app.workers.results_worker import materialize_simulation_completed

            results_repository.replace_client_results(
                db=db,
                run_id=run.id,
                results=output.client_results,
            )

            completed = optimization_repository.mark_completed(
                db=db,
                run=run,
                solver_name=output.solver_name,
                objective_value=output.objective_value,
                metadata=output.metadata,
            )

            materialize_simulation_completed.delay(
                {
                    "event_name": "simulation.completed",
                    "job_id": run.job_id,
                    "run_id": run.id,
                }
            )
            return completed
        except Exception as exc:
            optimization_repository.mark_failed(
                db=db,
                run=run,
                error_code="OPTIMIZATION_ERROR",
                error_message=str(exc),
            )
            raise


optimization_service = OptimizationService()
```

## `consumers.py`

```python
from typing import Any, Dict

from app.core.database import SessionLocal
from app.modules.otimizador.service import optimization_service


def handle_simulation_requested(payload: Dict[str, Any]) -> Dict[str, Any]:
    db = SessionLocal()
    try:
        run = optimization_service.process_requested_simulation(
            db=db,
            payload=payload,
        )
        return {
            "status": run.status,
            "run_id": run.id,
            "job_id": run.job_id,
        }
    finally:
        db.close()
```

## `router.py`

```python
from typing import Any, Dict

from fastapi import APIRouter, Depends, status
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
        "metadata": run.solver_metadata or {},
    }


@router.post(
    "",
    response_model=OptimizationRunResponse,
    status_code=status.HTTP_202_ACCEPTED,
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


@router.get("/{run_id}", response_model=OptimizationRunResponse)
def get_optimization(
    run_id: str,
    db: Session = Depends(get_db),
):
    return serialize_run(optimization_service.get_run_or_404(db, run_id))


@router.get("/{run_id}/status", response_model=OptimizationStatusResponse)
def get_status(
    run_id: str,
    db: Session = Depends(get_db),
):
    run = optimization_service.get_status(db, run_id)
    return {
        "run_id": run.id,
        "job_id": run.job_id,
        "status": run.status,
        "error_message": run.error_message,
    }


@router.post("/{run_id}/cancel", response_model=OptimizationStatusResponse)
def cancel(
    run_id: str,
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


@router.post("/{run_id}/retry", response_model=RetryResponse)
def retry(
    run_id: str,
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
```

## Celery task em `app/workers/optimization_worker.py`

Este arquivo fica fora do modulo, mas e parte do fluxo do otimizador.

```python
from typing import Any, Dict

from app.core.celery_app import celery_app


@celery_app.task(
    bind=True,
    name="workers.optimization.process_simulation_requested",
)
def process_simulation_requested(self, payload: Dict[str, Any]) -> Dict[str, Any]:
    from app.modules.otimizador.consumers import handle_simulation_requested

    result = handle_simulation_requested(payload)
    result["task_id"] = self.request.id
    return result
```

## Como registrar o router no `app/main.py`

```python
from app.modules.otimizador.router import router as otimizador_router

app.include_router(otimizador_router)
```

