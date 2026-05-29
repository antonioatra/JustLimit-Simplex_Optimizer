# Backend FastAPI - Banco Pan

Setup inicial do backend FastAPI para a arquitetura proposta no documento
`divisao_backend_fastapi_banco_pan_event_driven.docx`.

Este backend ainda esta em fase de scaffold. A estrutura de pastas, arquivos
base, dependencias e comandos de execucao ja foram inicializados, mas os
modulos de dominio dentro de `app/modules` ainda nao possuem regras de negocio
implementadas.

## Objetivo

Preparar a base do backend para uma aplicacao FastAPI modular, com separacao
clara entre:

- API HTTP.
- Configuracao e infraestrutura.
- Modulos de dominio.
- Workers de processamento assincrono.
- Componentes compartilhados.

A implementacao futura deve seguir a divisao definida no documento:

- `simulacao`: ingestao de CSV, validacao de dataset, cenarios e metricas.
- `otimizador`: controle de runs, solver, restricoes, jobs e consumidores.
- `resultados`: consultas, filtros, historico, exportacao e auditoria.

## Estado atual

O setup atual entrega:

- Projeto Python configurado com `uv`.
- Aplicacao FastAPI inicial.
- Endpoint de saude em `GET /health`.
- Configuracao centralizada em `app/core/config.py`.
- Base SQLAlchemy em `app/core/database.py`.
- Aplicacao Celery centralizada em `app/core/celery_app.py`.
- Workers Celery inicializados por fila.
- Arquivos de infraestrutura inicializados em `app/core`.
- Estrutura completa dos tres modulos em `app/modules`.
- Workers inicializados em `app/workers`.
- Helpers compartilhados inicializados em `app/shared`.
- Smoke test simples em `tests/smoke_flow.py`.

Os arquivos em `app/modules` estao intencionalmente vazios, contendo apenas
docstrings de scaffold. Eles devem ser preenchidos nas proximas etapas.

## Requisitos

- Python `>=3.9`.
- `uv` instalado.
- Redis local ou remoto para atuar como broker/result backend do Celery.

Verifique a instalacao do `uv`:

```bash
uv --version
```

## Instalacao

Entre na pasta do backend:

```bash
cd apps/backend
```

Instale as dependencias:

```bash
uv sync
```

Crie o arquivo de ambiente local:

```bash
cp .env.example .env
```

## Executando a API

Inicie o servidor de desenvolvimento:

```bash
uv run uvicorn app.main:app --reload --port 8000
```

Depois acesse:

```text
http://localhost:8000/health
```

Resposta esperada:

```json
{
  "status": "ok"
}
```

A documentacao interativa do FastAPI fica em:

```text
http://localhost:8000/docs
```

## Executando com Docker

O backend tambem pode ser executado com Docker Compose. Este modo sobe:

- `backend`: aplicacao FastAPI em Uvicorn.
- `celery-worker`: worker Celery consumindo as filas da aplicacao.
- `postgres`: banco PostgreSQL usado pela aplicacao.
- `redis`: broker/backend usado pelo Celery.

Entre na pasta do backend:

```bash
cd apps/backend
```

Suba os servicos:

```bash
docker compose up --build
```

Depois acesse:

```text
http://localhost:8000/health
http://localhost:8000/docs
```

Por padrao, o Compose configura a aplicacao com:

```text
DATABASE_URL=postgresql+psycopg://banco_pan:banco_pan@postgres:5432/banco_pan
STORAGE_DIR=/app/storage
```

Os dados do PostgreSQL ficam no volume Docker `postgres_data`, e os arquivos
gerados pelo backend ficam no volume `backend_storage`.

O worker Celery usa a mesma imagem do backend e consome as filas:

```text
optimization,results,exports,default
```

## Executando Redis para Celery

O setup usa Redis como broker e backend de resultados do Celery por padrao.

Com Docker:

```bash
docker run --rm --name banco-pan-redis -p 6379:6379 redis:7
```

Ou aponte `CELERY_BROKER_URL` e `CELERY_RESULT_BACKEND` para uma instancia Redis
ja existente.

## Executando os workers Celery

Inicie um worker consumindo todas as filas planejadas:

```bash
uv run celery -A app.core.celery_app:celery_app worker \
  --loglevel=INFO \
  -Q optimization,results,exports,default
```

Tambem e possivel subir workers separados por fila:

```bash
uv run celery -A app.core.celery_app:celery_app worker --loglevel=INFO -Q optimization
uv run celery -A app.core.celery_app:celery_app worker --loglevel=INFO -Q results
uv run celery -A app.core.celery_app:celery_app worker --loglevel=INFO -Q exports
```

Tasks Celery registradas no scaffold:

| Task | Fila | Responsabilidade futura |
| --- | --- | --- |
| `workers.optimization.process_simulation_requested` | `optimization` | Consumir `simulation.requested` e executar o solver. |
| `workers.results.materialize_simulation_completed` | `results` | Consumir `simulation.completed` e materializar metricas. |
| `workers.export.process_export_requested` | `exports` | Consumir `export.requested` e gerar arquivos. |

Exemplo de chamada futura por codigo:

```python
from app.workers.optimization_worker import process_simulation_requested

process_simulation_requested.delay({
    "event_id": "uuid",
    "job_id": "job-id",
    "run_id": "run-id",
    "scenario_id": "scenario-id",
    "dataset_id": "dataset-id",
})
```

## Verificacao

Rode o smoke test:

```bash
uv run python tests/smoke_flow.py
```

Saida esperada:

```text
smoke ok: health endpoint and celery task registry
```

Para validar a sintaxe dos arquivos Python:

```bash
uv run python -m compileall app tests
```

Em ambientes com sandbox que bloqueiam cache global, use:

```bash
UV_CACHE_DIR=/tmp/uv-cache PYTHONPYCACHEPREFIX=/tmp/pycache-backend uv run python -m compileall app tests
```

## Variaveis de ambiente

As variaveis ficam em `.env.example`.

| Variavel | Exemplo | Uso |
| --- | --- | --- |
| `APP_NAME` | `Banco Pan Optimization Backend` | Nome exibido na aplicacao FastAPI. |
| `DATABASE_URL` | `postgresql+psycopg://banco_pan:banco_pan@localhost:5432/banco_pan` | URL de conexao com o banco. |
| `STORAGE_DIR` | `./storage` | Pasta local para arquivos gerados ou recebidos. |
| `EVENT_RETRY_LIMIT` | `3` | Limite planejado de tentativas para eventos. |
| `MAX_OPTIMIZATION_CLIENTS` | `250` | Limite planejado de clientes por execucao do solver. |
| `CORS_ORIGINS` | `http://localhost:5173,http://localhost:3000` | Origens permitidas para o frontend. |
| `CELERY_BROKER_URL` | `redis://localhost:6379/0` | Broker usado pelos workers Celery. |
| `CELERY_RESULT_BACKEND` | `redis://localhost:6379/1` | Backend de resultados do Celery. |
| `CELERY_TIMEZONE` | `America/Sao_Paulo` | Timezone configurado no Celery. |

Por padrao, o setup usa PostgreSQL. Para rodar a API localmente fora do Docker,
mantenha o servico `postgres` do Compose ativo ou aponte `DATABASE_URL` para
outra instancia PostgreSQL disponivel.

## Estrutura de pastas

```text
apps/backend/
  .env.example
  .gitignore
  pyproject.toml
  uv.lock
  README.md
  app/
    main.py
    core/
      config.py
      database.py
      security.py
      exceptions.py
      events.py
      broker.py
      celery_app.py
      observability.py
    modules/
      simulacao/
      otimizador/
      resultados/
    shared/
      pagination.py
      csv_parser.py
      money.py
      enums.py
    workers/
      optimization_worker.py
      results_worker.py
      export_worker.py
  storage/
    datasets/
    exports/
  tests/
    smoke_flow.py
```

## Documentacao complementar

Os documentos abaixo detalham a estrutura e a implementacao futura dos modulos:

| Documento | Conteudo |
| --- | --- |
| `docs/estrutura_backend.md` | Explica a arquitetura de pastas, camadas, fluxo de dependencia e papel de cada tipo de arquivo. |
| `docs/modulo_simulacao.md` | Especifica endpoints, fluxo, models, schemas, controller, service, repository, validadores e metricas do modulo de simulacao. |
| `docs/modulo_otimizador.md` | Especifica ciclo de vida da otimizacao, estados, Celery task, solver, constraints, objective, service e repository. |
| `docs/modulo_resultados.md` | Especifica resultados individuais, filtros, exportacao, auditoria, materializacao, Celery tasks e modelos do modulo de resultados. |

## Codigo completo do setup atual

Esta secao documenta o codigo completo dos arquivos de infraestrutura que ja
existem no scaffold. Os codigos completos dos modulos de dominio ficam nos
arquivos `docs/modulo_*.md`.

### `.env.example`

```dotenv
APP_NAME="Banco Pan Optimization Backend"
DATABASE_URL="postgresql+psycopg://banco_pan:banco_pan@localhost:5432/banco_pan"
STORAGE_DIR="./storage"
EVENT_RETRY_LIMIT=3
MAX_OPTIMIZATION_CLIENTS=250
CORS_ORIGINS="http://localhost:5173,http://localhost:3000"
CELERY_BROKER_URL="redis://localhost:6379/0"
CELERY_RESULT_BACKEND="redis://localhost:6379/1"
CELERY_TIMEZONE="America/Sao_Paulo"
```

### `pyproject.toml`

```toml
[project]
name = "banco-pan-optimization-backend"
version = "0.1.0"
description = "FastAPI backend for the Banco Pan event-driven optimization MVP."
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

### `app/main.py`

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
        self.app_name = os.getenv("APP_NAME", "Banco Pan Optimization Backend")
        self.database_url = os.getenv(
            "DATABASE_URL",
            "postgresql+psycopg://banco_pan:banco_pan@localhost:5432/banco_pan",
        )
        self.storage_dir = Path(os.getenv("STORAGE_DIR", "./storage"))
        if not self.storage_dir.is_absolute():
            self.storage_dir = BACKEND_DIR / self.storage_dir
        self.event_retry_limit = int(os.getenv("EVENT_RETRY_LIMIT", "3"))
        self.max_optimization_clients = int(os.getenv("MAX_OPTIMIZATION_CLIENTS", "250"))
        origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000")
        self.cors_origins = [origin.strip() for origin in origins.split(",") if origin.strip()]
        self.celery_broker_url = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
        self.celery_result_backend = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/1")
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

### `app/workers/optimization_worker.py`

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

### `app/workers/results_worker.py`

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

### `app/workers/export_worker.py`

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

## Papel dos arquivos principais

### `app/main.py`

Ponto de entrada da aplicacao FastAPI.

Hoje ele:

- Cria a instancia `FastAPI`.
- Configura CORS.
- Inicializa o banco no startup.
- Expoe `GET /health`.

Quando os modulos forem implementados, os routers devem ser incluidos aqui.

### `app/core/config.py`

Centraliza leitura de variaveis de ambiente e configuracoes globais.

Use este arquivo para configuracoes como:

- URL do banco.
- Pasta de storage.
- Limites operacionais.
- Origens CORS.
- Parametros gerais de infraestrutura.

### `app/core/database.py`

Configura SQLAlchemy:

- `engine`.
- `SessionLocal`.
- `Base`.
- dependencia `get_db`.
- funcao `init_db`.

Quando os modelos ORM forem implementados, eles devem herdar de `Base`.

### `app/core/events.py`

Define nomes e contratos basicos dos eventos planejados:

- `simulation.requested`
- `simulation.processing`
- `simulation.completed`
- `simulation.failed`
- `export.requested`
- `export.completed`
- `audit.event.recorded`

### `app/core/broker.py`

Arquivo reservado para um adapter de publicacao de eventos em nivel de dominio.

No setup atual, a execucao assincrona fica preparada via Celery em
`app/core/celery_app.py`. Se o projeto precisar de uma camada propria de event
bus alem do Celery, este arquivo deve concentrar essa abstracao.

### `app/core/celery_app.py`

Configura a aplicacao Celery usada pelos workers.

Hoje ele define:

- Broker e result backend via variaveis de ambiente.
- Serializacao JSON.
- Rotas de tasks para as filas `optimization`, `results` e `exports`.
- Registro dos modulos em `app/workers`.

### `app/core/security.py`

Arquivo reservado para autenticacao/autorizacao.

No MVP, pode comecar com identificacao simples por header. Depois pode evoluir
para JWT, OAuth ou integracao com provedor externo.

### `app/core/exceptions.py`

Arquivo reservado para excecoes HTTP e handlers padronizados.

### `app/core/observability.py`

Arquivo reservado para logs, metricas e tracing por `job_id` ou `run_id`.

## Modulos de dominio

Os modulos seguem o desenho do documento original. Cada modulo possui a mesma
organizacao geral: `router`, `schemas`, `service`, `repository` e `models`.

### `app/modules/simulacao`

Responsavel por tudo que acontece antes do solver.

Arquivos:

| Arquivo | Responsabilidade futura |
| --- | --- |
| `router.py` | Rotas HTTP de datasets, preview, validacao, cenarios e metricas. |
| `schemas.py` | Contratos Pydantic de entrada e saida. |
| `service.py` | Regras de aplicacao e orquestracao do modulo. |
| `repository.py` | Persistencia de datasets, linhas e cenarios. |
| `models.py` | Modelos ORM de datasets, linhas, cenarios e metricas. |
| `validators.py` | Validacoes estruturais e de qualidade do CSV. |
| `metrics.py` | Calculo de metricas agregadas de simulacao. |

Endpoints planejados:

```text
POST /simulacoes/datasets/upload
GET  /simulacoes/datasets/{dataset_id}/preview
GET  /simulacoes/datasets/{dataset_id}/validation
POST /simulacoes/cenarios
GET  /simulacoes/cenarios/{scenario_id}
GET  /simulacoes/{run_id}/summary
GET  /simulacoes/{run_id}/comparison
GET  /simulacoes/{run_id}/distributions
GET  /simulacoes/{run_id}/risk-return-curve
GET  /simulacoes/{run_id}/cluster-impact
```

### `app/modules/otimizador`

Responsavel pelo ciclo de vida da otimizacao e integracao com o solver.

Arquivos:

| Arquivo | Responsabilidade futura |
| --- | --- |
| `router.py` | Rotas de criacao, status, cancelamento e retry. |
| `schemas.py` | Contratos Pydantic de runs, status e retry. |
| `service.py` | Orquestracao da run e publicacao de eventos. |
| `repository.py` | Persistencia de runs, erros, logs e eventos. |
| `models.py` | Modelos ORM de `optimization_runs`, logs, erros e eventos. |
| `solver.py` | Integracao com o motor de otimizacao linear. |
| `constraints.py` | Montagem das restricoes matematicas. |
| `objective.py` | Funcao objetivo da otimizacao. |
| `jobs.py` | Execucao de jobs assincronos. |
| `consumers.py` | Consumo de eventos como `simulation.requested`. |

Endpoints planejados:

```text
POST /otimizacoes
GET  /otimizacoes/{run_id}
GET  /otimizacoes/{run_id}/status
POST /otimizacoes/{run_id}/cancel
POST /otimizacoes/{run_id}/retry
```

Estados planejados da run:

```text
PENDING
QUEUED
VALIDATING_DATASET
RUNNING_OPTIMIZATION
SAVING_RESULTS
CALCULATING_METRICS
MATERIALIZING_RESULTS
COMPLETED
FAILED
CANCELED
```

### `app/modules/resultados`

Responsavel pelas consultas feitas depois da otimizacao.

Arquivos:

| Arquivo | Responsabilidade futura |
| --- | --- |
| `router.py` | Rotas de resultados, historico, exportacao e auditoria. |
| `schemas.py` | Contratos Pydantic de respostas e filtros. |
| `service.py` | Regras de consulta, duplicacao, exportacao e auditoria. |
| `repository.py` | Persistencia e consultas dos resultados. |
| `models.py` | Modelos ORM de resultados, exports, auditoria e metricas. |
| `filters.py` | Montagem e validacao de filtros da tabela individual. |
| `exporter.py` | Geracao de CSV/Excel. |
| `audit.py` | Registro de eventos auditaveis. |
| `consumers.py` | Consumo de eventos de resultados e exportacao. |

Endpoints planejados:

```text
GET  /resultados/{run_id}/clientes
GET  /resultados/{run_id}/clientes/{token}
GET  /resultados/historico
GET  /resultados/historico/{run_id}
POST /resultados/historico/{run_id}/duplicar
POST /resultados/{run_id}/exports
GET  /resultados/exports/{export_id}
GET  /resultados/auditoria
```

## Workers

Os arquivos em `app/workers` registram tasks Celery placeholder.

Eles ja podem ser importados e aparecem no registry do Celery, mas ainda nao
executam regras de negocio.

| Worker | Evento principal planejado |
| --- | --- |
| `optimization_worker.py` | `simulation.requested` |
| `results_worker.py` | `simulation.completed` |
| `export_worker.py` | `export.requested` |

Cada task deve chamar os services correspondentes quando a regra de dominio for
implementada.

## Shared

Arquivos compartilhados entre modulos:

| Arquivo | Uso planejado |
| --- | --- |
| `pagination.py` | Helpers de paginacao. |
| `csv_parser.py` | Parsing e normalizacao de CSV. |
| `money.py` | Formatacao e calculos monetarios. |
| `enums.py` | Enums comuns de status, eventos e auditoria. |

## Convencoes de implementacao

Ao preencher os modulos, mantenha a separacao:

- `router.py`: apenas HTTP, dependencias FastAPI e traducao request/response.
- `schemas.py`: modelos Pydantic.
- `service.py`: regra de aplicacao e orquestracao.
- `repository.py`: acesso ao banco.
- `models.py`: SQLAlchemy ORM.
- `consumers.py`: entrada de eventos.
- `jobs.py`: despacho/processamento assincrono.

Evite colocar regra de negocio diretamente nos routers.

## Fluxo event-driven planejado

O frontend deve continuar usando REST na borda. O processamento pesado deve ser
feito internamente por eventos e workers.

Fluxo esperado:

```text
Frontend
  -> FastAPI REST
    -> Simulacao cria dataset/cenario
    -> Otimizador cria run e publica simulation.requested
  -> Worker de otimizacao consome simulation.requested
    -> Executa solver
    -> Salva resultados
    -> Publica simulation.completed ou simulation.failed
  -> Worker de resultados materializa metricas
  -> Frontend consulta status e resultados via REST
  -> Exportacao publica export.requested
  -> Worker de exportacao gera arquivo
```

## Ordem sugerida para proximas entregas

1. Implementar modelos ORM minimos.
2. Implementar upload e validacao de CSV no modulo `simulacao`.
3. Implementar criacao de cenario e persistencia de parametros.
4. Implementar criacao de `optimization_run`.
5. Publicar tasks Celery a partir dos services.
6. Implementar worker de otimizacao em `optimization_worker.py`.
7. Integrar solver existente em `apps/algoritmo_simplex`.
8. Persistir resultados individuais.
9. Implementar listagem, filtros e paginacao em `resultados`.
10. Implementar exportacao CSV.
11. Implementar auditoria minima.

## Observacoes

- Este README descreve o estado atual do setup, nao uma API de dominio pronta.
- Os modulos existem para orientar a implementacao futura.
- O unico endpoint ativo neste momento e `GET /health`.
- Os workers estao prontos como Celery tasks, mas ainda sao placeholders.
- O arquivo `.env` local e a pasta `.venv` nao devem ser versionados.
