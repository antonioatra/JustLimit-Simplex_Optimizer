import io
import os
import sys
import tempfile
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

TEMP = Path(tempfile.mkdtemp(prefix="upload-arquivo-"))
os.environ["DATABASE_URL"] = f"sqlite:///{TEMP / 'b.db'}"
os.environ["STORAGE_DIR"] = str(TEMP / "storage")

import pandas as pd  # noqa: E402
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


def test_upload_csv_salva_arquivo_e_valida():
    db = SessionLocal()
    with CSV_FIXTURE.open("rb") as f:
        resp = service.upload_dataset(db, f, "amostra.csv")
    assert resp.row_count == 1000
    assert resp.status == "VALID"
    assert resp.error_count == 0
    ds = service.repo.get_dataset(db, resp.dataset_id)
    assert ds.file_path and Path(ds.file_path).exists()
    db.close()


def test_upload_parquet():
    db = SessionLocal()
    pq = TEMP / "amostra.parquet"
    pd.read_csv(CSV_FIXTURE).to_parquet(pq)
    with pq.open("rb") as f:
        resp = service.upload_dataset(db, f, "amostra.parquet")
    assert resp.row_count == 1000
    assert resp.status == "VALID"
    db.close()


def test_upload_extensao_invalida():
    db = SessionLocal()
    resp = service.upload_dataset(db, io.BytesIO(b"x"), "arquivo.txt")
    assert resp.status == "INVALID"
    assert resp.error_count >= 1
    db.close()
