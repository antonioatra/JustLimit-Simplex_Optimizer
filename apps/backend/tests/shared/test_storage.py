import sys
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.shared.storage import (  # noqa: E402
    escrever_resultados,
    ler_resultados_slice,
    contar_resultados,
    get_resultado_token,
    remover_resultados,
)


def _tab(tokens, pd_vals):
    return pa.table({"token": tokens, "pd_produto": pd_vals, "novo_limite": [0.0] * len(tokens)})


def test_escreve_conta_e_ordena(tmp_path):
    caminho = str(tmp_path / "r.parquet")
    escrever_resultados(caminho, _tab(["b", "a", "c"], [0.2, 0.1, 0.3]))
    assert contar_resultados(caminho) == 3
    tab = ler_resultados_slice(caminho, offset=0, limit=10)
    assert tab.column("token").to_pylist() == ["a", "b", "c"]


def test_slice_e_filtro(tmp_path):
    caminho = str(tmp_path / "r.parquet")
    escrever_resultados(caminho, _tab(["a", "b", "c"], [0.05, 0.2, 0.4]))
    assert contar_resultados(caminho, pc.field("pd_produto") > 0.15) == 2
    tab = ler_resultados_slice(caminho, offset=1, limit=1)
    assert tab.num_rows == 1


def test_get_token_e_remover(tmp_path):
    caminho = str(tmp_path / "r.parquet")
    escrever_resultados(caminho, _tab(["a", "b"], [0.1, 0.2]))
    assert get_resultado_token(caminho, "b")["token"] == "b"
    assert get_resultado_token(caminho, "z") is None
    remover_resultados(caminho)
    assert contar_resultados(caminho) == 0
