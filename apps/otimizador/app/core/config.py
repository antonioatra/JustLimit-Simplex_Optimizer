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
            "postgresql+psycopg://justlimit:justlimit@localhost:5432/justlimit",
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
        self.cors_origins = [origin.strip() for origin in origins.split(",") if origin.strip()]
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
    (settings.storage_dir / "results").mkdir(parents=True, exist_ok=True)
    return settings
