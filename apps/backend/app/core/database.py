from typing import Generator

from sqlalchemy import create_engine, inspect, text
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
    _ensure_schema_updates()


def _ensure_schema_updates() -> None:
    """Apply small additive schema updates while the project has no migrations."""
    inspector = inspect(engine)
    if "scenarios" not in inspector.get_table_names():
        return

    scenario_columns = {column["name"] for column in inspector.get_columns("scenarios")}
    statements = []

    if "datasets" in inspector.get_table_names():
        dataset_columns = {c["name"] for c in inspector.get_columns("datasets")}
        if "file_path" not in dataset_columns:
            statements.append("ALTER TABLE datasets ADD COLUMN file_path VARCHAR(500)")

    if "volume_max" not in scenario_columns:
        statements.append("ALTER TABLE scenarios ADD COLUMN volume_max FLOAT")

    if "optimization_runs" in inspector.get_table_names():
        run_columns = {c["name"] for c in inspector.get_columns("optimization_runs")}
        if "results_prefix" not in run_columns:
            statements.append(
                "ALTER TABLE optimization_runs ADD COLUMN results_prefix VARCHAR(500)"
            )
        if "results_ready" not in run_columns:
            statements.append(
                "ALTER TABLE optimization_runs ADD COLUMN results_ready BOOLEAN NOT NULL DEFAULT false"
            )

    if not statements:
        return

    with engine.begin() as connection:
        for statement in statements:
            connection.execute(text(statement))
