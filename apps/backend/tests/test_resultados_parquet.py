"""Resultados lidos do parquet (run.results_prefix) em vez do Postgres.

Monta um parquet de resultados via ``escrever_resultados``, cria um
``OptimizationRun`` apontando para ele e exercita as leituras do repository.
"""

import sys
import tempfile
from pathlib import Path

import pyarrow as pa
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

import app.modules.resultados.models  # noqa: F401,E402 — registra models no Base
import app.modules.simulacao.models  # noqa: F401,E402 — alvos das FKs (scenarios/datasets)
from app.core.database import Base  # noqa: E402
from app.modules.otimizador.models import OptimizationRun  # noqa: E402
from app.modules.resultados.repository import results_repository  # noqa: E402
from app.modules.resultados.filters import build_client_filters  # noqa: E402
from app.shared.storage import escrever_resultados  # noqa: E402


RUN_ID = "run-parquet-test"

# pd_produto crescente para casar com a ordenação por token na escrita/leitura.
_LINHAS = [
    {
        "token": "TK-1",
        "safra_ref_uso": "M1",
        "score_interno": 800,
        "pd_produto": 0.05,
        "renda_estimada": 5000.0,
        "delta_capacidade_pagamento": 2000.0,
        "limite_atual": 1000.0,
        "novo_limite": 1500.0,
        "variacao_absoluta": 500.0,
        "variacao_percentual": 0.5,
        "decil_risco": "D1",
        "perfil_risco": "baixo",
        "decisao": "Aprovado",
        "receita_esperada": 100.0,
        "perda_esperada": 20.0,
        "rentabilidade_esperada": 80.0,
    },
    {
        "token": "TK-2",
        "safra_ref_uso": "M1",
        "score_interno": 700,
        "pd_produto": 0.20,
        "renda_estimada": 3000.0,
        "delta_capacidade_pagamento": 900.0,
        "limite_atual": 800.0,
        "novo_limite": 800.0,
        "variacao_absoluta": 0.0,
        "variacao_percentual": 0.0,
        "decil_risco": "D5",
        "perfil_risco": "medio",
        "decisao": "Mantido",
        "receita_esperada": 50.0,
        "perda_esperada": 10.0,
        "rentabilidade_esperada": 40.0,
    },
    {
        "token": "TK-3",
        "safra_ref_uso": "M2",
        "score_interno": 600,
        "pd_produto": 0.40,
        "renda_estimada": 2000.0,
        "delta_capacidade_pagamento": 300.0,
        "limite_atual": 700.0,
        "novo_limite": 0.0,
        "variacao_absoluta": -700.0,
        "variacao_percentual": -1.0,
        "decil_risco": "D9",
        "perfil_risco": "alto",
        "decisao": "Reprovado",
        "receita_esperada": 0.0,
        "perda_esperada": 0.0,
        "rentabilidade_esperada": 0.0,
    },
]


@pytest.fixture()
def parquet_path():
    tmp = Path(tempfile.mkdtemp(prefix="resultados-parquet-")) / f"{RUN_ID}.parquet"
    escrever_resultados(str(tmp), pa.Table.from_pylist(_LINHAS))
    yield str(tmp)


@pytest.fixture()
def db(parquet_path):
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    session = Session()
    session.add(
        OptimizationRun(
            id=RUN_ID,
            job_id="job-parquet-test",
            scenario_id=1,
            dataset_id=1,
            status="COMPLETED",
            results_prefix=parquet_path,
        )
    )
    session.commit()
    yield session
    session.close()
    Base.metadata.drop_all(engine)
    engine.dispose()


def _empty_filters():
    return build_client_filters()


def test_count_client_results(db):
    assert results_repository.count_client_results(db, RUN_ID) == 3


def test_list_client_results_ordenacao_e_shape(db):
    items, total = results_repository.list_client_results(
        db, RUN_ID, _empty_filters(), offset=0, limit=50
    )
    assert total == 3
    assert [item["token"] for item in items] == ["TK-1", "TK-2", "TK-3"]
    first = items[0]
    assert first["safra_ref_uso"] == "M1"
    assert first["novo_limite"] == 1500.0
    assert first["decisao"] == "Aprovado"


def test_list_client_results_paginacao(db):
    page1, total = results_repository.list_client_results(
        db, RUN_ID, _empty_filters(), offset=0, limit=2
    )
    page2, _ = results_repository.list_client_results(
        db, RUN_ID, _empty_filters(), offset=2, limit=2
    )
    assert total == 3
    assert [item["token"] for item in page1] == ["TK-1", "TK-2"]
    assert [item["token"] for item in page2] == ["TK-3"]


def test_list_client_results_filtro_token(db):
    filtros = build_client_filters(search="TK-2")
    items, total = results_repository.list_client_results(
        db, RUN_ID, filtros, offset=0, limit=50
    )
    assert total == 1
    assert items[0]["token"] == "TK-2"


def test_list_client_results_filtro_faixa_pd(db):
    filtros = build_client_filters(pd_min=0.10, pd_max=0.30)
    items, total = results_repository.list_client_results(
        db, RUN_ID, filtros, offset=0, limit=50
    )
    assert total == 1
    assert items[0]["token"] == "TK-2"


def test_list_client_results_filtro_variacao_reducao(db):
    filtros = build_client_filters(variacao="reducao")
    items, total = results_repository.list_client_results(
        db, RUN_ID, filtros, offset=0, limit=50
    )
    assert total == 1
    assert items[0]["token"] == "TK-3"


def test_get_client_result(db):
    row = results_repository.get_client_result(db, RUN_ID, "TK-3")
    assert row is not None
    assert row["token"] == "TK-3"
    assert row["decil_risco"] == "D9"
    assert row["variacao_absoluta"] == -700.0


def test_get_client_result_ausente(db):
    assert results_repository.get_client_result(db, RUN_ID, "INEXISTENTE") is None


def test_list_all_client_results_ordenado_por_token(db):
    rows = results_repository.list_all_client_results(db, RUN_ID)
    assert [row["token"] for row in rows] == ["TK-1", "TK-2", "TK-3"]
