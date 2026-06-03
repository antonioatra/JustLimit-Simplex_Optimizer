import sys
from pathlib import Path

import pandas as pd
import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.shared.dataset_validation import validar_dataset  # noqa: E402
from app.shared.csv_parser import REQUIRED_COLUMNS  # noqa: E402

CSV_FIXTURE = BACKEND_ROOT / "tests" / "integration" / "fixtures" / "base_ref_M1_v2_amostra.csv"


def _linha_valida(**over):
    base = {c: "" for c in REQUIRED_COLUMNS}
    base.update({
        "safra_ref_uso": "M1", "score_interno": "700", "pd_produto": "0.3",
        "score_generico_1": "600", "score_generico_2": "600",
        "capacidade_pagamento": "1000", "delta_capacidade_pagamento": "100",
        "flag_filtros": "0", "score_propensao_contrato": "300",
        "score_credito_cross": "800", "renda_estimada": "2000", "fx_idade": "21-30",
        "limite_ofertado": "500", "flag_contrato": "0", "flag_ativacao": "0",
        "over30mob3": "0", "token": "t1",
    })
    base.update(over)
    return base


def _escrever_csv(path, linhas):
    cab = ",".join(REQUIRED_COLUMNS)
    corpo = "\n".join(",".join(str(l[c]) for c in REQUIRED_COLUMNS) for l in linhas)
    path.write_text(f"{cab}\n{corpo}\n", encoding="utf-8")


def test_fixture_real_sem_erros(tmp_path):
    r = validar_dataset(str(CSV_FIXTURE))
    assert r.row_count == 1000
    assert r.error_count == 0
    assert r.warning_count == 0


def test_pd_fora_de_faixa(tmp_path):
    p = tmp_path / "d.csv"
    _escrever_csv(p, [_linha_valida(token="a", pd_produto="1.5")])
    r = validar_dataset(str(p))
    assert r.error_count == 1
    assert any(e["field"] == "pd_produto" and "between 0 and 1" in e["message"] for e in r.errors)


def test_pd_nos_limites_zero_e_um_ok(tmp_path):
    p = tmp_path / "d.csv"
    _escrever_csv(p, [_linha_valida(token="a", pd_produto="0.0"),
                      _linha_valida(token="b", pd_produto="1.0")])
    r = validar_dataset(str(p))
    assert not any(e["field"] == "pd_produto" for e in r.errors)


def test_pd_nao_numerico(tmp_path):
    p = tmp_path / "d.csv"
    _escrever_csv(p, [_linha_valida(token="a", pd_produto="abc")])
    r = validar_dataset(str(p))
    assert any(e["field"] == "pd_produto" and "numeric" in e["message"] for e in r.errors)


def test_negativo_em_nao_negativa(tmp_path):
    p = tmp_path / "d.csv"
    _escrever_csv(p, [_linha_valida(token="a", limite_ofertado="-100")])
    r = validar_dataset(str(p))
    assert any(e["field"] == "limite_ofertado" and "negative" in e["message"] for e in r.errors)


def test_binario_invalido(tmp_path):
    p = tmp_path / "d.csv"
    _escrever_csv(p, [_linha_valida(token="a", flag_filtros="2")])
    r = validar_dataset(str(p))
    assert any(e["field"] == "flag_filtros" and "0 or 1" in e["message"] for e in r.errors)


def test_token_branco(tmp_path):
    p = tmp_path / "d.csv"
    _escrever_csv(p, [_linha_valida(token="")])
    r = validar_dataset(str(p))
    assert any(e["field"] == "token" and "required" in e["message"] for e in r.errors)


def test_token_duplicado_por_safra(tmp_path):
    p = tmp_path / "d.csv"
    _escrever_csv(p, [_linha_valida(token="x", safra_ref_uso="M1"),
                      _linha_valida(token="x", safra_ref_uso="M1")])
    r = validar_dataset(str(p))
    assert any(e["field"] == "token" and "Duplicated" in e["message"] for e in r.errors)


def test_duplicata_conta_apenas_a_segunda_ocorrencia(tmp_path):
    # Contagem exata: só a 2ª+ ocorrência é erro (1 erro por par, 2 por trio),
    # igual ao parser linha-a-linha original.
    p = tmp_path / "d.csv"
    _escrever_csv(p, [_linha_valida(token="dup", safra_ref_uso="M1"),
                      _linha_valida(token="dup", safra_ref_uso="M1")])
    r = validar_dataset(str(p))
    dups = [e for e in r.errors if "Duplicated" in e["message"]]
    assert len(dups) == 1

    p3 = tmp_path / "d3.csv"
    _escrever_csv(p3, [_linha_valida(token="t", safra_ref_uso="M1"),
                       _linha_valida(token="t", safra_ref_uso="M1"),
                       _linha_valida(token="t", safra_ref_uso="M1")])
    r3 = validar_dataset(str(p3))
    assert len([e for e in r3.errors if "Duplicated" in e["message"]]) == 2


def test_capacidade_pagamento_negativa(tmp_path):
    p = tmp_path / "d.csv"
    _escrever_csv(p, [_linha_valida(token="a", capacidade_pagamento="-500")])
    r = validar_dataset(str(p))
    assert any(e["field"] == "capacidade_pagamento" and "negative" in e["message"] for e in r.errors)


def test_flag_contrato_e_ativacao_invalidos(tmp_path):
    p = tmp_path / "d.csv"
    _escrever_csv(p, [_linha_valida(token="a", flag_contrato="yes"),
                      _linha_valida(token="b", flag_ativacao="2")])
    r = validar_dataset(str(p))
    assert any(e["field"] == "flag_contrato" and "0 or 1" in e["message"] for e in r.errors)
    assert any(e["field"] == "flag_ativacao" and "0 or 1" in e["message"] for e in r.errors)


def test_token_igual_em_safras_diferentes_ok(tmp_path):
    p = tmp_path / "d.csv"
    _escrever_csv(p, [_linha_valida(token="x", safra_ref_uso="M1"),
                      _linha_valida(token="x", safra_ref_uso="M2")])
    r = validar_dataset(str(p))
    assert r.error_count == 0


def test_coluna_obrigatoria_ausente(tmp_path):
    p = tmp_path / "d.csv"
    p.write_text("token,pd_produto\nx,0.3\n", encoding="utf-8")
    r = validar_dataset(str(p))
    assert r.error_count >= 1
    assert any("missing" in e["message"].lower() for e in r.errors)
    assert r.row_count == 0


def test_arquivo_vazio_gera_warning(tmp_path):
    p = tmp_path / "d.csv"
    p.write_text(",".join(REQUIRED_COLUMNS) + "\n", encoding="utf-8")
    r = validar_dataset(str(p))
    assert r.warning_count == 1
    assert any("no data rows" in w["message"] for w in r.warnings)


def test_parquet_valida_igual(tmp_path):
    df = pd.read_csv(CSV_FIXTURE)
    pq = tmp_path / "amostra.parquet"
    df.to_parquet(pq)
    r = validar_dataset(str(pq))
    assert r.row_count == 1000
    assert r.error_count == 0


def test_csv_nao_utf8(tmp_path):
    p = tmp_path / "bad.csv"
    p.write_bytes(b"\xff\xfe\x00bad")
    r = validar_dataset(str(p))
    assert r.error_count >= 1
    assert any("UTF-8" in e["message"] for e in r.errors)
