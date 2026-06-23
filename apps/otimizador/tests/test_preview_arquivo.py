import os
import sys
import tempfile
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

TEMP = Path(tempfile.mkdtemp(prefix="preview-arquivo-"))
os.environ["DATABASE_URL"] = f"sqlite:///{TEMP / 'b.db'}"
os.environ["STORAGE_DIR"] = str(TEMP / "storage")

from sqlalchemy import create_engine  # noqa: E402

import app.core.database as _database  # noqa: E402

# Rebind o engine global ao DB temporário deste módulo: get_settings() é lru_cached,
# então em suíte completa o engine importado primeiro pode apontar para outro DB.
_engine = create_engine(
    os.environ["DATABASE_URL"], connect_args={"check_same_thread": False}
)
_database.engine.dispose()
_database.engine = _engine
_database.SessionLocal.configure(bind=_engine)

from app.core.database import Base, SessionLocal  # noqa: E402
from app.modules.simulacao import service  # noqa: E402

Base.metadata.create_all(bind=_engine)
CSV_FIXTURE = BACKEND_ROOT / "tests" / "integration" / "fixtures" / "base_ref_M1_v2_amostra.csv"


def test_preview_le_do_arquivo():
    db = SessionLocal()
    with CSV_FIXTURE.open("rb") as f:
        resp = service.upload_dataset(db, f, "amostra.csv")
    prev = service.get_dataset_preview(db, resp.dataset_id, limit=3, offset=0)
    assert prev.total_rows == 1000
    assert len(prev.preview_rows) == 3
    assert prev.preview_rows[0].token == "0"
    db.close()
