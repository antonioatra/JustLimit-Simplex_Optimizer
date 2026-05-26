from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.database import init_db
from app.core.observability import configure_logging
from app.modules.resultados.router import router as resultados_router

# Import models so SQLAlchemy registers them before init_db runs
import app.modules.simulacao.models  # noqa: F401

from app.modules.simulacao.router import router as simulacao_router

from app.modules.otimizador.router import router as otimizador_router

# Import models so SQLAlchemy registers them before init_db runs
import app.modules.simulacao.models  # noqa: F401

from app.modules.simulacao.router import router as simulacao_router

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

    app.include_router(simulacao_router)

    @app.on_event("startup")
    def on_startup() -> None:
        init_db()

    @app.get("/health", tags=["Health"])
    def health() -> dict:
        return {"status": "ok"}

    app.include_router(simulacao_router)
    app.include_router(otimizador_router)
    app.include_router(resultados_router)

    return app


app = create_app()