"""Testes do pipeline Dantzig-Wolfe ligado ao fluxo REST (dw_pipeline.py).

Como rodar
----------
    cd apps/backend
    pytest tests/test_dw_pipeline.py -v

O que é testado
---------------
1. run_dw_solver — entrada do otimizador exato no fluxo REST (substitui run_solver guloso)
2. executar_dw_com_controle_fisico — laço DW + controle de inadimplência física
3. parametrização de calcular_c (lgd, receita_unitaria) e calcular_limites_superiores (limite_maximo)
"""

import numpy as np
import pandas as pd

from app.modules.otimizador.constraints import (
    LIMITE_MAXIMO,
    LIMITE_MINIMO,
    MULTIPLO_LIMITE,
    RHO_INADIMPLENCIA,
    calcular_limites_superiores,
)
from app.modules.otimizador.dw_pipeline import (
    executar_dw_com_controle_fisico,
    iter_client_results,
    run_dw_solver,
)
from app.modules.otimizador.objective import calcular_c


_PARAMS = {
    "lgd": 0.455,
    "taxa_uso": 0.75,
    "taxa_interchange": 0.0175,
    "tempo_medio_meses": 22,
    "multiplo_limite": 50,
    "limite_minimo": 200.0,
    "limite_maximo": 25000.0,
}


def _solve(rows, params):
    """Roda o solver convertendo a lista de dicts em DataFrame."""
    return run_dw_solver(dataset_df=pd.DataFrame(rows), parameters=params)


def _results(rows, params):
    """Materializa os client_results (via gerador de streaming) para asserções."""
    df = pd.DataFrame(rows)
    out = run_dw_solver(dataset_df=df, parameters=params)
    return [r for chunk in iter_client_results(df, out) for r in chunk]


def make_row(token: str, **overrides):
    """Linha de dataset (dict) com defaults de cliente elegível e lucrativo."""
    row = {
        "token": token,
        "safra_ref_uso": "202401",
        "score_interno": 600,
        "pd_produto": 0.10,
        "delta_capacidade_pagamento": 1000.0,
        "flag_filtros": 0,
        "score_propensao_contrato": 500.0,
        "renda_estimada": 3000.0,
        "fx_idade": "30-40",
        "limite_ofertado": 1000.0,
        "flag_contrato": 1,
        "over30mob3": 0.0,
        "score_generico_1": 0,
        "score_generico_2": 0,
        "capacidade_pagamento": 1200.0,
        "score_credito_cross": 0.0,
        "flag_ativacao": 0,
    }
    row.update(overrides)
    return row


def base_dataset():
    """Dataset com histórico de inadimplência > 0 (R3 não-degenerada)."""
    return [
        make_row("c1", pd_produto=0.10, score_propensao_contrato=900.0, over30mob3=1.0),
        make_row("c2", pd_produto=0.20, score_propensao_contrato=600.0, over30mob3=0.0),
        make_row("c3", pd_produto=0.30, score_propensao_contrato=400.0, over30mob3=1.0),
        make_row("c4", pd_produto=0.15, score_propensao_contrato=700.0, over30mob3=0.0),
    ]


class TestRunDwSolver:
    """run_dw_solver: entrada do otimizador exato no fluxo REST."""

    def test_um_resultado_por_cliente(self):
        rows = base_dataset()
        results = _results(rows, _PARAMS)
        assert len(results) == len(rows)

    def test_solver_name_indica_dantzig_wolfe(self):
        output = _solve(base_dataset(), _PARAMS)
        assert "dantzig" in output.solver_name.lower()

    def test_cliente_inelegivel_por_filtro_recebe_zero(self):
        rows = base_dataset() + [make_row("inelegivel", flag_filtros=1)]
        por_token = {r["token"]: r for r in _results(rows, _PARAMS)}
        assert por_token["inelegivel"]["novo_limite"] == 0.0

    def test_cliente_capacidade_zero_recebe_zero(self):
        rows = base_dataset() + [make_row("sem_cap", delta_capacidade_pagamento=0.0)]
        por_token = {r["token"]: r for r in _results(rows, _PARAMS)}
        assert por_token["sem_cap"]["novo_limite"] == 0.0

    def test_novo_limite_e_zero_ou_multiplo_50_acima_do_piso(self):
        for r in _results(base_dataset(), _PARAMS):
            limite = r["novo_limite"]
            assert limite == 0.0 or (limite >= LIMITE_MINIMO and limite % MULTIPLO_LIMITE == 0)

    def test_novo_limite_respeita_teto_individual(self):
        rows = base_dataset()
        por_token = {r["token"]: r for r in _results(rows, _PARAMS)}
        for row in rows:
            mult = 3.0 if row["pd_produto"] <= 0.30 else (2.0 if row["pd_produto"] <= 0.45 else 1.0)
            teto = min(row["delta_capacidade_pagamento"] * mult, _PARAMS["limite_maximo"])
            assert por_token[row["token"]]["novo_limite"] <= teto + 1e-9

    def test_objective_value_soma_rentabilidades(self):
        output = _solve(base_dataset(), _PARAMS)
        results = _results(base_dataset(), _PARAMS)
        soma = round(sum(r["rentabilidade_esperada"] for r in results), 2)
        assert output.objective_value == soma

    def test_lgd_maior_nao_aumenta_volume_concedido(self):
        rows = base_dataset()
        volume_baixo_lgd = sum(r["novo_limite"] for r in _results(rows, {**_PARAMS, "lgd": 0.30}))
        volume_alto_lgd = sum(r["novo_limite"] for r in _results(rows, {**_PARAMS, "lgd": 0.80}))
        assert volume_alto_lgd <= volume_baixo_lgd + 1e-9

    def test_dataset_vazio_retorna_vazio(self):
        output = _solve([], _PARAMS)
        assert _results([], _PARAMS) == []
        assert output.objective_value == 0.0

    def test_sem_contratos_nao_quebra(self):
        rows = [make_row(f"c{i}", flag_contrato=0) for i in range(3)]
        assert len(_results(rows, _PARAMS)) == 3

    def test_baseline_zero_libera_credito_aos_lucrativos(self):
        # Contratos sem default histórico (over30=0) → base financeira = 0.
        # R3 não-vinculante: clientes lucrativos devem receber limite (não carteira zerada).
        rows = [make_row(f"c{i}", pd_produto=0.10, over30mob3=0.0, flag_contrato=1) for i in range(4)]
        aprovados = [r for r in _results(rows, _PARAMS) if r["novo_limite"] > 0]
        assert len(aprovados) > 0

    def test_resultado_deterministico(self):
        rows = base_dataset()
        a = [r["novo_limite"] for r in _results(rows, _PARAMS)]
        b = [r["novo_limite"] for r in _results(rows, _PARAMS)]
        assert a == b

    def test_client_results_tem_campos_do_contrato(self):
        results = _results(base_dataset(), _PARAMS)
        esperados = {
            "token", "novo_limite", "limite_atual", "variacao_absoluta",
            "variacao_percentual", "decisao", "decil_risco", "perfil_risco",
            "receita_esperada", "perda_esperada", "rentabilidade_esperada", "raw_data",
        }
        assert esperados.issubset(set(results[0].keys()))


class TestExecutarDwComControleFisico:
    """Laço externo DW + controle de inadimplência física."""

    def test_respeita_inadimplencia_fisica_baseline(self):
        n = 5
        c = np.full(n, 0.05)
        u = np.full(n, 1000.0)
        pd_elegiveis = np.array([0.1, 0.2, 0.3, 0.4, 0.5])
        l_final, _, _, _ = executar_dw_com_controle_fisico(
            c=c, u=u, pd_elegiveis=pd_elegiveis,
            volume_max=float(u.sum()), rho=RHO_INADIMPLENCIA,
            base_inad_fisica=0.05, base_inad_financeira=0.10,
        )
        aprovados = l_final >= LIMITE_MINIMO
        if aprovados.any():
            inad = RHO_INADIMPLENCIA * pd_elegiveis[aprovados].mean()
            assert inad <= 0.05 + 1e-9

    def test_limites_sao_multiplos_de_50(self):
        n = 4
        l_final, _, _, _ = executar_dw_com_controle_fisico(
            c=np.full(n, 0.05), u=np.full(n, 1234.0),
            pd_elegiveis=np.full(n, 0.1),
            volume_max=4000.0, rho=RHO_INADIMPLENCIA,
            base_inad_fisica=1.0, base_inad_financeira=0.5,
        )
        for limite in l_final:
            assert limite == 0.0 or limite % MULTIPLO_LIMITE == 0


class TestParametrizacaoEconomica:
    """calcular_c e calcular_limites_superiores devem respeitar params do cenário."""

    def test_calcular_c_usa_lgd_informado(self):
        pd = np.array([0.50])
        score = np.array([500.0])
        c_lgd_baixo = calcular_c(pd, score, 0.0, 1000.0, lgd=0.30)
        c_lgd_alto = calcular_c(pd, score, 0.0, 1000.0, lgd=0.80)
        assert c_lgd_baixo[0] > c_lgd_alto[0]

    def test_calcular_c_usa_receita_unitaria_informada(self):
        pd = np.array([0.10])
        score = np.array([500.0])
        c_padrao = calcular_c(pd, score, 0.0, 1000.0)
        c_receita_maior = calcular_c(pd, score, 0.0, 1000.0, receita_unitaria=1.0)
        assert c_receita_maior[0] > c_padrao[0]

    def test_calcular_c_default_inalterado(self):
        pd = np.array([0.10])
        score = np.array([500.0])
        p = (500.0 - 0.0) / (1000.0 - 0.0)
        esperado = p * (22 * 0.75 * 0.0175 - 0.10 * 0.80)
        assert calcular_c(pd, score, 0.0, 1000.0)[0] == esperado

    def test_calcular_limites_superiores_usa_teto_informado(self):
        delta = np.array([100000.0])
        pd = np.array([0.10])
        assert calcular_limites_superiores(delta, pd, limite_maximo=5000.0)[0] == 5000.0

    def test_calcular_limites_superiores_default_inalterado(self):
        delta = np.array([100000.0])
        pd = np.array([0.10])
        assert calcular_limites_superiores(delta, pd)[0] == LIMITE_MAXIMO


class TestRawDataSemNaN:
    """raw_data deve usar None (não NaN) — JSON estrito do Postgres rejeita NaN."""

    def test_celula_em_branco_vira_none_no_raw_data(self):
        import json

        rows = base_dataset()
        df = pd.DataFrame(rows)
        df.loc[0, "limite_ofertado"] = np.nan  # célula em branco lida do arquivo
        output = run_dw_solver(dataset_df=df, parameters=_PARAMS)
        results = [r for chunk in iter_client_results(df, output) for r in chunk]

        raw = results[0]["raw_data"]
        assert raw["limite_ofertado"] is None
        # serializável em JSON estrito (sem token NaN)
        texto = json.dumps(results[0]["raw_data"], allow_nan=False)
        assert "NaN" not in texto
