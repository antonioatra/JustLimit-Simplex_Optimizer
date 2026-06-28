# Estrutura do backend

Este documento e uma referencia completa da estrutura base do backend. Ele
mostra a funcao de cada pasta e inclui codigo completo para os arquivos de
infraestrutura, shared, workers e teste de setup.

Os codigos abaixo sao uma referencia para implementacao manual. Eles refletem o
setup FastAPI + SQLAlchemy + Celery + Redis planejado para o backend.

## Visao geral

```text
apps/backend/
  .env.example
  .gitignore
  pyproject.toml
  uv.lock
  README.md
  app/
    __init__.py
    main.py
    core/
      broker.py
      celery_app.py
      config.py
      database.py
      events.py
      exceptions.py
      observability.py
      security.py
    modules/
      simulacao/
      otimizador/
      resultados/
    shared/
      __init__.py
      csv_parser.py
      enums.py
      money.py
      pagination.py
    workers/
      __init__.py
      optimization_worker.py
      results_worker.py
      export_worker.py
  docs/
    estrutura_backend.md
    modulo_simulacao.md
    modulo_otimizador.md
    modulo_resultados.md
  storage/
    datasets/
    exports/
  tests/
    smoke_flow.py
```

## Camadas da aplicacao

```text
HTTP / FastAPI
  -> app/main.py
    -> modules/*/router.py
      -> modules/*/service.py
        -> modules/*/repository.py
          -> modules/*/models.py

Celery
  -> app/workers/*.py
    -> modules/*/consumers.py
      -> modules/*/service.py
        -> modules/*/repository.py
```

Regras:

- Router/controller nao deve conter regra de negocio.
- Service orquestra regra de aplicacao.
- Repository concentra banco.
- Models concentram ORM.
- Workers Celery recebem payload e chamam consumers/services.

## Arquivos raiz

### `.env.example`

```dotenv
APP_NAME="JustLimit Optimization Backend"
DATABASE_URL="sqlite:///./storage/backend.db"
STORAGE_DIR="./storage"
EVENT_RETRY_LIMIT=3
MAX_OPTIMIZATION_CLIENTS=250
CORS_ORIGINS="http://localhost:5173,http://localhost:3000"
CELERY_BROKER_URL="redis://localhost:6379/0"
CELERY_RESULT_BACKEND="redis://localhost:6379/1"
CELERY_TIMEZONE="America/Sao_Paulo"
```

### `.gitignore`

```gitignore
.env
.venv/
__pycache__/
*.pyc
storage/*.db
storage/**/*.db
```

### `pyproject.toml`

```toml
[project]
name = "banco-pan-optimization-backend"
version = "0.1.0"
description = "FastAPI backend for the JustLimit event-driven optimization MVP."
requires-python = ">=3.9"
dependencies = [
    "celery[redis]==5.4.0",
    "fastapi==0.111.0",
    "python-dotenv==1.0.1",
    "python-multipart==0.0.9",
    "sqlalchemy==2.0.30",
    "uvicorn[standard]==0.30.1",
]

[tool.uv]
package = false

[tool.pytest.ini_options]
pythonpath = ["."]
```

## `app/__init__.py`

```python
"""FastAPI backend for the JustLimit optimization MVP."""
```

## `app/main.py`

Codigo atual do setup:

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.database import init_db
from app.core.observability import configure_logging


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging()
    app = FastAPI(title=settings.app_name, version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.on_event("startup")
    def on_startup() -> None:
        init_db()

    @app.get("/health", tags=["Health"])
    def health() -> dict:
        return {"status": "ok"}

    return app


app = create_app()
```

Quando os modulos forem implementados, registrar routers assim:

```python
from app.modules.otimizador.router import router as otimizador_router
from app.modules.resultados.router import router as resultados_router
from app.modules.simulacao.router import router as simulacao_router

app.include_router(simulacao_router)
app.include_router(otimizador_router)
app.include_router(resultados_router)
```

## `app/core`

### `app/core/config.py`

```python
import os
from functools import lru_cache
from pathlib import Path
from typing import List

from dotenv import load_dotenv


BACKEND_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BACKEND_DIR / ".env")


class Settings:
    app_name: str
    database_url: str
    storage_dir: Path
    event_retry_limit: int
    max_optimization_clients: int
    cors_origins: List[str]
    celery_broker_url: str
    celery_result_backend: str
    celery_timezone: str

    def __init__(self) -> None:
        self.app_name = os.getenv("APP_NAME", "JustLimit Optimization Backend")
        self.database_url = os.getenv(
            "DATABASE_URL",
            "sqlite:///./storage/backend.db",
        )
        self.storage_dir = Path(os.getenv("STORAGE_DIR", "./storage"))
        if not self.storage_dir.is_absolute():
            self.storage_dir = BACKEND_DIR / self.storage_dir
        self.event_retry_limit = int(os.getenv("EVENT_RETRY_LIMIT", "3"))
        self.max_optimization_clients = int(os.getenv("MAX_OPTIMIZATION_CLIENTS", "250"))
        origins = os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://localhost:3000",
        )
        self.cors_origins = [
            origin.strip()
            for origin in origins.split(",")
            if origin.strip()
        ]
        self.celery_broker_url = os.getenv(
            "CELERY_BROKER_URL",
            "redis://localhost:6379/0",
        )
        self.celery_result_backend = os.getenv(
            "CELERY_RESULT_BACKEND",
            "redis://localhost:6379/1",
        )
        self.celery_timezone = os.getenv("CELERY_TIMEZONE", "America/Sao_Paulo")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    (settings.storage_dir / "datasets").mkdir(parents=True, exist_ok=True)
    (settings.storage_dir / "exports").mkdir(parents=True, exist_ok=True)
    return settings
```

### `app/core/database.py`

```python
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from app.core.config import get_settings


settings = get_settings()

connect_args = {}
if settings.database_url.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(settings.database_url, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
```

Quando os models forem implementados, importar os arquivos de model dentro de
`init_db()` antes de `create_all`:

```python
def init_db() -> None:
    from app.modules.otimizador import models as otimizador_models  # noqa: F401
    from app.modules.resultados import models as resultados_models  # noqa: F401
    from app.modules.simulacao import models as simulacao_models  # noqa: F401

    Base.metadata.create_all(bind=engine)
```

### `app/core/celery_app.py`

```python
from celery import Celery

from app.core.config import get_settings


settings = get_settings()

celery_app = Celery(
    "banco_pan_backend",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=[
        "app.workers.optimization_worker",
        "app.workers.results_worker",
        "app.workers.export_worker",
    ],
)

celery_app.conf.update(
    accept_content=["json"],
    result_serializer="json",
    task_acks_late=True,
    task_default_queue="default",
    task_routes={
        "workers.optimization.*": {"queue": "optimization"},
        "workers.results.*": {"queue": "results"},
        "workers.export.*": {"queue": "exports"},
    },
    task_serializer="json",
    task_track_started=True,
    timezone=settings.celery_timezone,
    worker_prefetch_multiplier=1,
)

# Keep the task registry populated when the Celery app is imported by tests,
# scripts or the Celery CLI.
import app.workers.export_worker  # noqa: E402,F401
import app.workers.optimization_worker  # noqa: E402,F401
import app.workers.results_worker  # noqa: E402,F401
```

### `app/core/events.py`

```python
import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Dict


class EventName(str, Enum):
    SIMULATION_REQUESTED = "simulation.requested"
    SIMULATION_PROCESSING = "simulation.processing"
    SIMULATION_COMPLETED = "simulation.completed"
    SIMULATION_FAILED = "simulation.failed"
    EXPORT_REQUESTED = "export.requested"
    EXPORT_COMPLETED = "export.completed"
    AUDIT_EVENT_RECORDED = "audit.event.recorded"


def utc_now_iso() -> str:
    return datetime.utcnow().isoformat(timespec="seconds") + "Z"


def build_event_payload(**values: Any) -> Dict[str, Any]:
    payload = {
        "event_id": str(uuid.uuid4()),
        "timestamp": utc_now_iso(),
        "event_version": 1,
    }
    payload.update(values)
    return payload
```

### `app/core/exceptions.py`

```python
from fastapi import HTTPException, status


def not_found(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)


def bad_request(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)


def conflict(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)
```

### `app/core/security.py`

```python
from typing import Optional

from fastapi import Header


def get_current_user_id(x_user_id: Optional[str] = Header(default=None)) -> str:
    return x_user_id or "anonymous"
```

### `app/core/observability.py`

```python
import logging
from typing import Optional


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )


def get_job_logger(job_id: Optional[str] = None) -> logging.LoggerAdapter:
    logger = logging.getLogger("backend.jobs")
    return logging.LoggerAdapter(logger, {"job_id": job_id or "-"})
```

### `app/core/broker.py`

No setup com Celery, o broker tecnico principal ja esta em `celery_app.py`.
Este arquivo pode ficar como abstracao futura para eventos de dominio.

```python
"""Message broker adapter scaffold."""
```

Se quiser uma abstracao propria depois:

```python
from typing import Any, Dict

from app.workers.export_worker import process_export_requested
from app.workers.optimization_worker import process_simulation_requested
from app.workers.results_worker import materialize_simulation_completed


class DomainEventPublisher:
    def publish(self, event_name: str, payload: Dict[str, Any]) -> str:
        if event_name == "simulation.requested":
            return process_simulation_requested.delay(payload).id
        if event_name == "simulation.completed":
            return materialize_simulation_completed.delay(payload).id
        if event_name == "export.requested":
            return process_export_requested.delay(payload).id
        raise ValueError(f"Unsupported event: {event_name}")


event_publisher = DomainEventPublisher()
```

## `app/shared`

### `app/shared/__init__.py`

```python
"""Shared helpers used by backend modules."""
```

### `app/shared/enums.py`

```python
from enum import Enum


class DatasetStatus(str, Enum):
    VALID = "VALID"
    INVALID = "INVALID"


class OptimizationStatus(str, Enum):
    PENDING = "PENDING"
    QUEUED = "QUEUED"
    VALIDATING_DATASET = "VALIDATING_DATASET"
    RUNNING_OPTIMIZATION = "RUNNING_OPTIMIZATION"
    SAVING_RESULTS = "SAVING_RESULTS"
    CALCULATING_METRICS = "CALCULATING_METRICS"
    MATERIALIZING_RESULTS = "MATERIALIZING_RESULTS"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELED = "CANCELED"


class EventStatus(str, Enum):
    PUBLISHED = "PUBLISHED"
    CONSUMED = "CONSUMED"
    FAILED = "FAILED"
    DLQ = "DLQ"


class ExportStatus(str, Enum):
    PENDING = "PENDING"
    QUEUED = "QUEUED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class AuditEventType(str, Enum):
    DATASET_UPLOADED = "DATASET_UPLOADED"
    SCENARIO_CREATED = "SCENARIO_CREATED"
    OPTIMIZATION_STARTED = "OPTIMIZATION_STARTED"
    OPTIMIZATION_FAILED = "OPTIMIZATION_FAILED"
    OPTIMIZATION_COMPLETED = "OPTIMIZATION_COMPLETED"
    RESULT_EXPORTED = "RESULT_EXPORTED"
    CLIENT_DETAIL_VIEWED = "CLIENT_DETAIL_VIEWED"
    EVENT_PUBLISHED = "EVENT_PUBLISHED"
    EVENT_CONSUMED = "EVENT_CONSUMED"
    EVENT_SENT_TO_DLQ = "EVENT_SENT_TO_DLQ"
    EXPORT_REQUESTED = "EXPORT_REQUESTED"
    EXPORT_COMPLETED = "EXPORT_COMPLETED"
```

### `app/shared/pagination.py`

```python
from typing import Any, Dict


def normalize_pagination(page: int, page_size: int) -> Dict[str, int]:
    safe_page = max(1, page)
    safe_page_size = min(max(1, page_size), 200)
    return {
        "page": safe_page,
        "page_size": safe_page_size,
        "offset": (safe_page - 1) * safe_page_size,
    }


def page_response(items: Any, page: int, page_size: int, total: int) -> Dict[str, Any]:
    return {
        "items": items,
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total": total,
        },
    }
```

### `app/shared/money.py`

```python
def round_money(value: float) -> float:
    return round(float(value or 0.0), 2)


def percent_variation(current_value: float, new_value: float) -> float:
    current = float(current_value or 0.0)
    new = float(new_value or 0.0)
    if current == 0:
        return 0.0 if new == 0 else 1.0
    return (new - current) / current
```

### `app/shared/csv_parser.py`

Este helper pode ser usado diretamente ou substituido pelo `validators.py` do
modulo de simulacao.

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


def _issue(row_number: int, field: str, message: str) -> Dict[str, Any]:
    return {"row": row_number, "field": field, "message": message}


def _is_blank(value: Any) -> bool:
    return value is None or str(value).strip().lower() in {"", "null", "none", "nan"}


def _to_float(value: Any) -> float:
    if _is_blank(value):
        return 0.0
    return float(str(value).replace(",", "."))


def parse_csv_bytes(
    content: bytes,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]]]:
    text = content.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    fieldnames = reader.fieldnames or []
    errors: List[Dict[str, Any]] = []
    warnings: List[Dict[str, Any]] = []

    missing = [column for column in REQUIRED_COLUMNS if column not in fieldnames]
    if missing:
        for column in missing:
            errors.append(_issue(0, column, "Required column is missing."))
        return [], errors, warnings

    rows: List[Dict[str, Any]] = []
    tokens_by_safra: Dict[str, set] = defaultdict(set)

    for row_index, row in enumerate(reader, start=1):
        normalized = {column: row.get(column) for column in REQUIRED_COLUMNS}
        rows.append(normalized)

        pd_value = row.get("pd_produto")
        try:
            pd_float = _to_float(pd_value)
            if pd_float < 0 or pd_float > 1:
                errors.append(
                    _issue(row_index, "pd_produto", "Value must be between 0 and 1.")
                )
        except ValueError:
            errors.append(_issue(row_index, "pd_produto", "Value must be numeric."))

        for column in NON_NEGATIVE_COLUMNS:
            try:
                if _to_float(row.get(column)) < 0:
                    errors.append(_issue(row_index, column, "Value cannot be negative."))
            except ValueError:
                errors.append(_issue(row_index, column, "Value must be numeric."))

        for column in BINARY_COLUMNS:
            value = row.get(column)
            if _is_blank(value):
                continue
            try:
                numeric_value = int(float(str(value)))
            except ValueError:
                errors.append(_issue(row_index, column, "Value must be 0 or 1."))
                continue
            if numeric_value not in {0, 1}:
                errors.append(_issue(row_index, column, "Value must be 0 or 1."))

        token = str(row.get("token") or "").strip()
        safra = str(row.get("safra_ref_uso") or "").strip()
        if not token:
            errors.append(_issue(row_index, "token", "Token is required."))
        elif token in tokens_by_safra[safra]:
            errors.append(_issue(row_index, "token", "Duplicated token in the same safra."))
        else:
            tokens_by_safra[safra].add(token)

    if not rows:
        warnings.append(_issue(0, "file", "CSV has no data rows."))

    return rows, errors, warnings
```

## `app/workers`

### `app/workers/__init__.py`

```python
"""Celery worker task modules."""
```

### `app/workers/optimization_worker.py`

Codigo atual do scaffold:

```python
from typing import Any, Dict

from app.core.celery_app import celery_app


@celery_app.task(
    bind=True,
    name="workers.optimization.process_simulation_requested",
)
def process_simulation_requested(self, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Placeholder task for the future optimization pipeline."""
    return {
        "status": "not_implemented",
        "task_id": self.request.id,
        "event": "simulation.requested",
        "payload": payload,
    }
```

Versao final esperada quando o modulo otimizador estiver implementado:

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

### `app/workers/results_worker.py`

Codigo atual do scaffold:

```python
from typing import Any, Dict

from app.core.celery_app import celery_app


@celery_app.task(
    bind=True,
    name="workers.results.materialize_simulation_completed",
)
def materialize_simulation_completed(self, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Placeholder task for result materialization."""
    return {
        "status": "not_implemented",
        "task_id": self.request.id,
        "event": "simulation.completed",
        "payload": payload,
    }
```

Versao final esperada:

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

Codigo atual do scaffold:

```python
from typing import Any, Dict

from app.core.celery_app import celery_app


@celery_app.task(
    bind=True,
    name="workers.export.process_export_requested",
)
def process_export_requested(self, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Placeholder task for asynchronous exports."""
    return {
        "status": "not_implemented",
        "task_id": self.request.id,
        "event": "export.requested",
        "payload": payload,
    }
```

Versao final esperada:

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

## `tests`

### `tests/smoke_flow.py`

```python
import os
import sys
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

os.environ["DATABASE_URL"] = "sqlite:////tmp/banco-pan-backend-setup-smoke.db"
os.environ["STORAGE_DIR"] = "/tmp/banco-pan-backend-setup-storage"

from fastapi.testclient import TestClient  # noqa: E402

from app.core.celery_app import celery_app  # noqa: E402
from app.main import app  # noqa: E402


def main() -> None:
    with TestClient(app) as client:
        response = client.get("/health")
        assert response.status_code == 200, response.text
        assert response.json() == {"status": "ok"}

    expected_tasks = {
        "workers.optimization.process_simulation_requested",
        "workers.results.materialize_simulation_completed",
        "workers.export.process_export_requested",
    }
    registered_tasks = set(celery_app.tasks.keys())
    missing_tasks = expected_tasks - registered_tasks
    assert not missing_tasks, f"Missing Celery tasks: {sorted(missing_tasks)}"

    print("smoke ok: health endpoint and celery task registry")


if __name__ == "__main__":
    main()
```

## Comandos

Instalar dependencias:

```bash
cd apps/backend
uv sync
```

Rodar API:

```bash
uv run uvicorn app.main:app --reload --port 8000
```

Rodar Redis local com Docker:

```bash
docker run --rm --name banco-pan-redis -p 6379:6379 redis:7
```

Rodar workers Celery:

```bash
uv run celery -A app.core.celery_app:celery_app worker \
  --loglevel=INFO \
  -Q optimization,results,exports,default
```

Rodar smoke test:

```bash
uv run python tests/smoke_flow.py
```

Validar registry Celery:

```bash
uv run celery -A app.core.celery_app:celery_app report
```

## Ordem de implementacao sugerida

1. Copiar os codigos completos de `docs/modulo_simulacao.md`.
2. Copiar os codigos completos de `docs/modulo_otimizador.md`.
3. Copiar os codigos completos de `docs/modulo_resultados.md`.
4. Atualizar `app/main.py` para incluir os routers.
5. Atualizar `app/core/database.py` para importar os models no `init_db`.
6. Trocar workers placeholder pelas versoes finais indicadas neste documento.
7. Rodar `uv run python -m compileall app tests`.
8. Rodar `uv run python tests/smoke_flow.py`.
