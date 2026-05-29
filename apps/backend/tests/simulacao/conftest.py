import os

# Must be set before any app module is imported so the lru_cached get_settings()
# picks up the in-memory URL and the global engine is created against it.
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["STORAGE_DIR"] = "/tmp/test-simulacao-storage"

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

# Register all ORM models with Base before create_all is called.
import app.modules.simulacao.models  # noqa: F401
from app.core.database import Base, get_db
from app.main import app


def _make_engine():
    """Create a fresh in-memory SQLite engine with a shared static connection."""
    return create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )


@pytest.fixture()
def engine():
    """Fresh in-memory SQLite engine per test — complete isolation."""
    eng = _make_engine()
    Base.metadata.create_all(eng)
    yield eng
    Base.metadata.drop_all(eng)
    eng.dispose()


@pytest.fixture()
def db(engine):
    """SQLAlchemy session bound to the test engine."""
    SessionFactory = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    session = SessionFactory()
    yield session
    session.close()


@pytest.fixture()
def client(engine):
    """FastAPI TestClient with get_db overridden to use the isolated test engine."""
    SessionFactory = sessionmaker(bind=engine, autocommit=False, autoflush=False)

    def _override_get_db():
        session = SessionFactory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
