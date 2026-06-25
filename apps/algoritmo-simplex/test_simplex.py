"""Testes das funcoes do Simplex em algoritmo_simplex.py."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import algoritmo_simplex as alg


def cliente_modelo(
    token,
    pd_produto,
    score_propensao=100.0,
    flag_contrato=0,
    over30mob3=0,
    limite_ofertado=0.0,
    flag_filtros=0,
    delta_capacidade_pagamento=1000.0,
):
    return {
        "token": str(token),
        "pd_produto": pd_produto,
        "score_propensao_contrato": score_propensao,
        "flag_contrato": flag_contrato,
        "over30mob3": over30mob3,
        "limite_ofertado": limite_ofertado,
        "flag_filtros": flag_filtros,
        "delta_capacidade_pagamento": delta_capacidade_pagamento,
    }


class TestModelagemInadimplencia(unittest.TestCase):

    def test_calcula_baselines_historicos_em_escala_over30(self):
        clientes = [
            cliente_modelo(
                1,
                0.20,
                flag_contrato=1,
                over30mob3=1,
                limite_ofertado=1000.0,
            ),
            cliente_modelo(
                2,
                0.40,
                flag_contrato=1,
                over30mob3=0,
                limite_ofertado=3000.0,
            ),
            cliente_modelo(
                3,
                0.60,
                flag_contrato=0,
                over30mob3=0,
                limite_ofertado=0.0,
            ),
        ]

        baselines = alg.calcular_baselines_inadimplencia(clientes)

        self.assertTrue(math.isclose(baselines["inad_fis_base"], 0.5, abs_tol=1e-9))
        self.assertTrue(math.isclose(baselines["inad_fin_base"], 0.25, abs_tol=1e-9))
        self.assertEqual(baselines["qtd_contratos"], 2)

    def test_baselines_sem_historico_levantam_erro(self):
        clientes = [cliente_modelo(1, 0.20), cliente_modelo(2, 0.40)]

        with self.assertRaises(ValueError):
            alg.calcular_baselines_inadimplencia(clientes)

    def test_baseline_financeiro_sem_volume_levanta_erro(self):
        clientes = [
            cliente_modelo(1, 0.20, flag_contrato=1, over30mob3=0),
            cliente_modelo(2, 0.40, flag_contrato=1, over30mob3=1),
        ]

        with self.assertRaises(ValueError):
            alg.calcular_baselines_inadimplencia(clientes)

    def test_restricao_financeira_usa_rho_vezes_pd_menos_baseline(self):
        clientes = [
            cliente_modelo(1, 0.20, score_propensao=100.0),
            cliente_modelo(2, 0.60, score_propensao=500.0),
        ]
        baselines = {
            "inad_fis_base": 0.30,
            "inad_fin_base": 0.10,
            "qtd_contratos": 2,
            "volume_concedido": 4000.0,
        }

        A, _, _ = alg.montar_modelo(clientes, 100.0, 500.0, baselines=baselines)

        self.assertEqual(
            A[-1],
            [
                alg.RHO_INADIMPLENCIA * 0.20 - 0.10,
                alg.RHO_INADIMPLENCIA * 0.60 - 0.10,
            ],
        )

    def test_inadimplencia_fisica_resultado_usa_apenas_aprovados_e_rho(self):
        resultados = [
            {"cliente": cliente_modelo(1, 0.20), "limite_final": 200.0},
            {"cliente": cliente_modelo(2, 0.60), "limite_final": 0.0},
            {"cliente": cliente_modelo(3, 0.40), "limite_final": 500.0},
        ]

        inad = alg.calcular_inad_fisica_resultado(resultados)

        esperado = alg.RHO_INADIMPLENCIA * (0.20 + 0.40) / 2
        self.assertTrue(math.isclose(inad, esperado, abs_tol=1e-9))


class TestMontarTableau(unittest.TestCase):

    def test_tableau_basico_2x2(self):
        # LP: max 3x + 5y s.a. x + y <= 10, 2x + 3y <= 15, x,y >= 0
        # Tableau esperado (m=2 restricoes, n=2 vars originais, 2 folgas, 1 RHS):
        #   [1, 1, 1, 0, 10]
        #   [2, 3, 0, 1, 15]
        #   [-3, -5, 0, 0, 0]
        A = [[1.0, 1.0], [2.0, 3.0]]
        b = [10.0, 15.0]
        c = [3.0, 5.0]

        tableau = alg.montar_tableau(A, b, c)

        self.assertEqual(len(tableau), 3)
        self.assertEqual(len(tableau[0]), 5)
        self.assertEqual(tableau[0], [1.0, 1.0, 1.0, 0.0, 10.0])
        self.assertEqual(tableau[1], [2.0, 3.0, 0.0, 1.0, 15.0])
        self.assertEqual(tableau[2], [-3.0, -5.0, 0.0, 0.0, 0.0])

    def test_tableau_uma_unica_restricao(self):
        A = [[2.0, 4.0, 1.0]]
        b = [12.0]
        c = [1.0, 2.0, 3.0]

        tableau = alg.montar_tableau(A, b, c)

        self.assertEqual(len(tableau), 2)
        self.assertEqual(len(tableau[0]), 5)
        self.assertEqual(tableau[0], [2.0, 4.0, 1.0, 1.0, 12.0])
        self.assertEqual(tableau[1], [-1.0, -2.0, -3.0, 0.0, 0.0])

    def test_tableau_preserva_coeficientes_negativos_no_c(self):
        A = [[1.0, 1.0]]
        b = [5.0]
        c = [-0.5, 2.0]

        tableau = alg.montar_tableau(A, b, c)

        self.assertTrue(math.isclose(tableau[-1][0], 0.5, abs_tol=1e-9))
        self.assertTrue(math.isclose(tableau[-1][1], -2.0, abs_tol=1e-9))


class TestEncontrarColunaPivo(unittest.TestCase):

    def test_escolhe_coluna_com_coef_mais_negativo(self):
        tableau = [
            [1.0, 0.0, 1.0, 0.0, 10.0],
            [0.0, 1.0, 0.0, 1.0, 5.0],
            [-3.0, -5.0, 0.0, 0.0, 0.0],
        ]
        self.assertEqual(alg.encontrar_coluna_pivo(tableau), 1)

    def test_retorna_none_quando_otimo(self):
        tableau = [
            [1.0, 0.0, 1.0, 0.0, 10.0],
            [0.0, 1.0, 0.0, 1.0, 5.0],
            [0.0, 0.0, 3.0, 2.0, 30.0],
        ]
        self.assertIsNone(alg.encontrar_coluna_pivo(tableau))

    def test_ignora_rhs_negativo(self):
        tableau = [
            [1.0, 1.0, 5.0],
            [-1.0, -2.0, -100.0],
        ]
        self.assertEqual(alg.encontrar_coluna_pivo(tableau), 1)

    def test_empate_pega_primeira_coluna(self):
        tableau = [
            [1.0, 1.0, 1.0, 0.0, 5.0],
            [-3.0, -3.0, 0.0, 0.0, 0.0],
        ]
        self.assertEqual(alg.encontrar_coluna_pivo(tableau), 0)


class TestEncontrarLinhaPivo(unittest.TestCase):

    def test_razao_minima_escolhe_linha_correta(self):
        # Coluna pivo = 0; razoes: linha 0 = 10/1=10, linha 1 = 8/2=4. Vence linha 1.
        tableau = [
            [1.0, 1.0, 1.0, 0.0, 10.0],
            [2.0, 3.0, 0.0, 1.0, 8.0],
            [-3.0, -5.0, 0.0, 0.0, 0.0],
        ]
        self.assertEqual(alg.encontrar_linha_pivo(tableau, coluna_pivo=0), 1)

    def test_ignora_pivos_nao_positivos(self):
        # Linha 0: pivo 0 (ignorada). Linha 1: pivo -2 (ignorada). Linha 2: pivo 4, razao 3.
        tableau = [
            [0.0, 1.0, 1.0, 0.0, 0.0, 5.0],
            [-2.0, 0.0, 0.0, 1.0, 0.0, 8.0],
            [4.0, 1.0, 0.0, 0.0, 1.0, 12.0],
            [-3.0, -5.0, 0.0, 0.0, 0.0, 0.0],
        ]
        self.assertEqual(alg.encontrar_linha_pivo(tableau, coluna_pivo=0), 2)

    def test_retorna_none_quando_ilimitado(self):
        tableau = [
            [0.0, 1.0, 1.0, 0.0, 5.0],
            [-2.0, 3.0, 0.0, 1.0, 8.0],
            [-3.0, -5.0, 0.0, 0.0, 0.0],
        ]
        self.assertIsNone(alg.encontrar_linha_pivo(tableau, coluna_pivo=0))


class TestPivotear(unittest.TestCase):

    def test_pivotear_zera_coluna_pivo_exceto_linha_pivo(self):
        tableau = [
            [2.0, 4.0, 6.0],
            [3.0, 1.0, 5.0],
            [-1.0, -1.0, 0.0],
        ]
        resultado = alg.pivotear(tableau, linha_pivo=0, coluna_pivo=0)

        self.assertTrue(math.isclose(resultado[0][0], 1.0, abs_tol=1e-9))
        self.assertTrue(math.isclose(resultado[1][0], 0.0, abs_tol=1e-9))
        self.assertTrue(math.isclose(resultado[2][0], 0.0, abs_tol=1e-9))

    def test_pivotear_aplica_gauss_jordan_corretamente(self):
        tableau = [
            [2.0, 4.0, 6.0],
            [3.0, 1.0, 5.0],
            [-1.0, -1.0, 0.0],
        ]
        resultado = alg.pivotear(tableau, linha_pivo=0, coluna_pivo=0)

        self.assertEqual(resultado[0], [1.0, 2.0, 3.0])
        self.assertEqual(resultado[1], [0.0, -5.0, -4.0])
        self.assertEqual(resultado[2], [0.0, 1.0, 3.0])

    def test_pivotear_nao_muta_entrada(self):
        original = [
            [2.0, 4.0, 6.0],
            [3.0, 1.0, 5.0],
            [-1.0, -1.0, 0.0],
        ]
        snapshot = [list(linha) for linha in original]
        alg.pivotear(original, linha_pivo=0, coluna_pivo=0)
        self.assertEqual(original, snapshot)

    def test_pivotear_com_pivo_fracionario(self):
        tableau = [
            [0.5, 1.0, 4.0],
            [1.0, 2.0, 6.0],
        ]
        resultado = alg.pivotear(tableau, linha_pivo=0, coluna_pivo=0)

        self.assertTrue(math.isclose(resultado[0][0], 1.0, abs_tol=1e-9))
        self.assertTrue(math.isclose(resultado[0][1], 2.0, abs_tol=1e-9))
        self.assertTrue(math.isclose(resultado[0][2], 8.0, abs_tol=1e-9))
        self.assertTrue(math.isclose(resultado[1][0], 0.0, abs_tol=1e-9))
        self.assertTrue(math.isclose(resultado[1][1], 0.0, abs_tol=1e-9))
        self.assertTrue(math.isclose(resultado[1][2], -2.0, abs_tol=1e-9))


class TestExtrairSolucao(unittest.TestCase):

    def test_coluna_basica_retorna_rhs(self):
        # Tableau final do LP: max 3x+5y s.a. x+y<=10, 2x+3y<=15
        # Apos pivot, y eh basica (col 1 unitaria na linha 1)
        tableau = [
            [1 / 3, 0.0, 1.0, -1 / 3, 5.0],
            [2 / 3, 1.0, 0.0, 1 / 3, 5.0],
            [1 / 3, 0.0, 0.0, 5 / 3, 25.0],
        ]
        solucao = alg.extrair_solucao(tableau, qtd_variaveis=2)
        self.assertTrue(math.isclose(solucao[0], 0.0, abs_tol=1e-9))
        self.assertTrue(math.isclose(solucao[1], 5.0, abs_tol=1e-9))

    def test_nenhuma_variavel_basica_retorna_zeros(self):
        # Tableau onde nenhuma das colunas das variaveis originais e' basica
        tableau = [
            [1.0, 1.0, 1.0, 0.0, 10.0],
            [2.0, 3.0, 0.0, 1.0, 15.0],
            [-3.0, -5.0, 0.0, 0.0, 0.0],
        ]
        solucao = alg.extrair_solucao(tableau, qtd_variaveis=2)
        self.assertEqual(solucao, [0.0, 0.0])

    def test_retorna_apenas_variaveis_originais(self):
        # Tableau com 2 vars originais + 2 folgas; deve retornar apenas as 2 originais
        tableau = [
            [1.0, 0.0, 1.0, 0.0, 7.0],
            [0.0, 1.0, 0.0, 1.0, 3.0],
            [0.0, 0.0, 1.0, 2.0, 21.0],
        ]
        solucao = alg.extrair_solucao(tableau, qtd_variaveis=2)
        self.assertEqual(len(solucao), 2)
        self.assertTrue(math.isclose(solucao[0], 7.0, abs_tol=1e-9))
        self.assertTrue(math.isclose(solucao[1], 3.0, abs_tol=1e-9))


class TestSimplex(unittest.TestCase):

    def test_lp_2d_classico(self):
        # max 3x + 5y s.a. x+y<=10, 2x+3y<=15, x,y>=0
        # Otimo analitico: (0, 5), Z=25
        A = [[1.0, 1.0], [2.0, 3.0]]
        b = [10.0, 15.0]
        c = [3.0, 5.0]

        solucao, valor_otimo, iteracoes = alg.simplex(A, b, c)

        self.assertTrue(math.isclose(solucao[0], 0.0, abs_tol=1e-9))
        self.assertTrue(math.isclose(solucao[1], 5.0, abs_tol=1e-9))
        self.assertTrue(math.isclose(valor_otimo, 25.0, abs_tol=1e-9))
        self.assertGreater(iteracoes, 0)

    def test_lp_1d_simples(self):
        # max x s.a. x <= 10; otimo: x=10, Z=10
        A = [[1.0]]
        b = [10.0]
        c = [1.0]

        solucao, valor_otimo, iteracoes = alg.simplex(A, b, c)

        self.assertTrue(math.isclose(solucao[0], 10.0, abs_tol=1e-9))
        self.assertTrue(math.isclose(valor_otimo, 10.0, abs_tol=1e-9))

    def test_lp_otimo_na_origem(self):
        # max -x s.a. x <= 10; otimo: x=0, Z=0 (todos coefs nao negativos no inicio)
        A = [[1.0]]
        b = [10.0]
        c = [-1.0]

        solucao, valor_otimo, iteracoes = alg.simplex(A, b, c)

        self.assertTrue(math.isclose(solucao[0], 0.0, abs_tol=1e-9))
        self.assertTrue(math.isclose(valor_otimo, 0.0, abs_tol=1e-9))
        self.assertEqual(iteracoes, 0)

    def test_lp_ilimitado_levanta_value_error(self):
        # max x s.a. -x <= 5; x cresce sem limite
        A = [[-1.0]]
        b = [5.0]
        c = [1.0]

        with self.assertRaises(ValueError):
            alg.simplex(A, b, c)

    def test_lp_com_tres_variaveis(self):
        # max 2x + 3y + z s.a. x+y+z<=4, 2x+y<=5, y+2z<=6
        # Otimo em (0, 4, 0): Z = 0 + 12 + 0 = 12. y tem maior coef em c,
        # e x+y+z<=4 limita y a 4 quando x=z=0.
        A = [[1.0, 1.0, 1.0], [2.0, 1.0, 0.0], [0.0, 1.0, 2.0]]
        b = [4.0, 5.0, 6.0]
        c = [2.0, 3.0, 1.0]

        solucao, valor_otimo, iteracoes = alg.simplex(A, b, c)

        self.assertTrue(math.isclose(valor_otimo, 12.0, abs_tol=1e-6))
        self.assertTrue(math.isclose(solucao[0], 0.0, abs_tol=1e-6))
        self.assertTrue(math.isclose(solucao[1], 4.0, abs_tol=1e-6))
        self.assertTrue(math.isclose(solucao[2], 0.0, abs_tol=1e-6))


if __name__ == "__main__":
    unittest.main()
