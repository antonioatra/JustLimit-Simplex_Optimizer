from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.core.config import get_settings
from app.core.database import init_db
from app.core.observability import configure_logging

import app.modules.otimizador.models  # noqa: F401
import app.modules.resultados.models  # noqa: F401
import app.modules.simulacao.models  # noqa: F401

from app.modules.otimizador.router import router as otimizador_router
from app.modules.resultados.router import router as resultados_router
from app.modules.simulacao.router import router as simulacao_router


OPENAPI_TAGS = [
    {
        "name": "Health",
        "description": "Verificações simples de disponibilidade da API.",
    },
    {
        "name": "Simulação",
        "description": "Upload de CSV, validação de datasets, criação de cenários e métricas agregadas.",
    },
    {
        "name": "Otimizador",
        "description": "Criação, acompanhamento, cancelamento e retentativa de runs de otimização.",
    },
    {
        "name": "Resultados",
        "description": "Consulta de resultados individuais, histórico, auditoria, distribuições e exportações.",
    },
]


class HealthResponse(BaseModel):
    status: str


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging()
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description=(
            "API FastAPI para ingestão de CSV, configuração de cenários, "
            "execução assíncrona de otimização e consulta de resultados."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        openapi_tags=OPENAPI_TAGS,
    )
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

    @app.get(
        "/health",
        tags=["Health"],
        response_model=HealthResponse,
        summary="Verificar saúde da API",
        description="Retorna status `ok` quando a aplicação FastAPI está inicializada e respondendo.",
        responses={200: {"description": "API disponível."}},
    )
    def health() -> HealthResponse:
        return {"status": "ok"}

    app.include_router(simulacao_router)
    app.include_router(otimizador_router)
    app.include_router(resultados_router)

    return app


app = create_app()
