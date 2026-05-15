"""Testes da funcao objetivo. Stdlib unittest, fixtures hand-built, zero I/O."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import funcao_objetivo as fo


def cliente(token, pd, score_propensao):
    return {
        "token": token,
        "pd_produto": pd,
        "score_propensao_contrato": score_propensao,
    }


class TestNormalizarPContrato(unittest.TestCase):

    def test_scores_distintos_mapeia_para_zero_um(self):
        clientes = [
            cliente(0, 0.3, 100.0),
            cliente(1, 0.3, 300.0),
            cliente(2, 0.3, 500.0),
        ]
        resultado = fo.normalizar_p_contrato(clientes, score_min=100.0, score_max=500.0)
        self.assertTrue(math.isclose(resultado[0], 0.0, abs_tol=1e-9))
        self.assertTrue(math.isclose(resultado[1], 0.5, abs_tol=1e-9))
        self.assertTrue(math.isclose(resultado[2], 1.0, abs_tol=1e-9))

    def test_max_igual_min_retorna_um(self):
        clientes = [cliente(i, 0.3, 250.0) for i in range(3)]
        resultado = fo.normalizar_p_contrato(clientes, score_min=250.0, score_max=250.0)
        for valor in resultado:
            self.assertTrue(math.isclose(valor, 1.0, abs_tol=1e-9))

    def test_nao_muta_input(self):
        clientes = [cliente(0, 0.3, 100.0), cliente(1, 0.3, 500.0)]
        snapshot = [dict(c) for c in clientes]
        fo.normalizar_p_contrato(clientes, score_min=100.0, score_max=500.0)
        self.assertEqual(clientes, snapshot)

    def test_min_max_globais_excedem_amostra(self):
        clientes = [cliente(0, 0.3, 100.0), cliente(1, 0.3, 500.0)]
        resultado = fo.normalizar_p_contrato(clientes, score_min=0.0, score_max=1000.0)
        self.assertTrue(math.isclose(resultado[0], 0.1, abs_tol=1e-9))
        self.assertTrue(math.isclose(resultado[1], 0.5, abs_tol=1e-9))

    def test_aceita_score_como_string(self):
        clientes = [
            {"token": 0, "pd_produto": 0.3, "score_propensao_contrato": "100.0"},
            {"token": 1, "pd_produto": 0.3, "score_propensao_contrato": "500.0"},
        ]
        resultado = fo.normalizar_p_contrato(clientes, score_min=100.0, score_max=500.0)
        self.assertTrue(math.isclose(resultado[0], 0.0, abs_tol=1e-9))
        self.assertTrue(math.isclose(resultado[1], 1.0, abs_tol=1e-9))


class TestCalcularCoeficientes(unittest.TestCase):

    def test_pd_baixo_gera_c_positivo(self):
        # T*u*r_ic = 22*0.75*0.0175 = 0.28875; PD=0.01 * LGD=0.80 = 0.008 < 0.28875
        clientes = [
            cliente(0, 0.01, 100.0),
            cliente(1, 0.01, 200.0),
            cliente(2, 0.01, 300.0),
        ]
        resultado = fo.calcular_coeficientes(clientes, score_min=100.0, score_max=300.0)
        # cliente 0 tem p_contrato=0 (no minimo da escala), entao c_i=0 mesmo com retorno positivo
        self.assertGreater(resultado[1]["c_i"], 0.0)
        self.assertGreater(resultado[2]["c_i"], 0.0)

    def test_pd_alto_gera_c_negativo(self):
        # PD=0.80 * LGD=0.80 = 0.64 > T*u*r_ic = 0.28875 -> retorno liquido negativo
        clientes = [
            cliente(0, 0.80, 100.0),
            cliente(1, 0.80, 500.0),
        ]
        resultado = fo.calcular_coeficientes(clientes, score_min=100.0, score_max=500.0)
        self.assertLess(resultado[1]["c_i"], 0.0)

    def test_preserva_ordem_de_entrada(self):
        clientes = [cliente(t, 0.3, float(t * 100)) for t in [7, 2, 9, 4]]
        resultado = fo.calcular_coeficientes(clientes, score_min=200.0, score_max=900.0)
        tokens_saida = [item["token"] for item in resultado]
        self.assertEqual(tokens_saida, [7, 2, 9, 4])

    def test_tokens_e_campos_preservados(self):
        clientes = [
            cliente(42, 0.3, 100.0),
            cliente(99, 0.3, 200.0),
        ]
        resultado = fo.calcular_coeficientes(clientes, score_min=100.0, score_max=200.0)
        self.assertEqual(resultado[0]["token"], 42)
        self.assertEqual(resultado[1]["token"], 99)
        self.assertIn("p_contrato", resultado[0])
        self.assertIn("c_i", resultado[0])

    def test_params_custom_sobrescreve_default(self):
        clientes = [cliente(0, 0.01, 100.0), cliente(1, 0.01, 500.0)]
        c_default = fo.calcular_coeficientes(clientes, 100.0, 500.0)
        c_pessimista = fo.calcular_coeficientes(clientes, 100.0, 500.0, params={"lgd": 0.95})
        self.assertLess(c_pessimista[1]["c_i"], c_default[1]["c_i"])

    def test_tempo_medio_amplifica_receita(self):
        # PD=0.30 perto da fronteira: com T=22 vira positivo, com T=10 vira negativo
        clientes = [cliente(0, 0.30, 100.0), cliente(1, 0.30, 500.0)]
        c_22 = fo.calcular_coeficientes(clientes, 100.0, 500.0, params={"tempo_medio_meses": 22})
        c_10 = fo.calcular_coeficientes(clientes, 100.0, 500.0, params={"tempo_medio_meses": 10})
        self.assertGreater(c_22[1]["c_i"], 0.0)
        self.assertLess(c_10[1]["c_i"], 0.0)

    def test_default_t_22_meses(self):
        # Coeficiente unitario com PD=0 e p_contrato=1 deve ser T*u*r_ic = 0.28875
        clientes = [cliente(0, 0.0, 100.0), cliente(1, 0.0, 500.0)]
        resultado = fo.calcular_coeficientes(clientes, 100.0, 500.0)
        self.assertTrue(math.isclose(resultado[1]["c_i"], 0.28875, abs_tol=1e-9))

    def test_aceita_pd_e_score_como_string(self):
        clientes = [
            {"token": 0, "pd_produto": "0.01", "score_propensao_contrato": "100.0"},
            {"token": 1, "pd_produto": "0.01", "score_propensao_contrato": "500.0"},
        ]
        resultado = fo.calcular_coeficientes(clientes, score_min=100.0, score_max=500.0)
        self.assertGreater(resultado[1]["c_i"], 0.0)


class TestObterVetorC(unittest.TestCase):

    def test_extrai_so_c_i_mesmo_tamanho(self):
        coefs = [
            {"token": 0, "p_contrato": 0.5, "c_i": 1.23},
            {"token": 1, "p_contrato": 0.8, "c_i": -0.45},
            {"token": 2, "p_contrato": 1.0, "c_i": 2.10},
        ]
        resultado = fo.obter_vetor_c(coefs)
        self.assertEqual(resultado, [1.23, -0.45, 2.10])
        self.assertEqual(len(resultado), len(coefs))


class TestCalcularZ(unittest.TestCase):

    def test_z_com_valores_hand_calc(self):
        coefs = [
            {"token": 0, "p_contrato": 0.5, "c_i": 0.005},
            {"token": 1, "p_contrato": 1.0, "c_i": 0.010},
            {"token": 2, "p_contrato": 0.8, "c_i": -0.002},
        ]
        # Z = 0.005*1000 + 0.010*2000 + (-0.002)*500 = 5 + 20 - 1 = 24
        limites = [1000.0, 2000.0, 500.0]
        self.assertTrue(math.isclose(fo.calcular_z(coefs, limites), 24.0, abs_tol=1e-9))

    def test_len_mismatch_levanta_value_error(self):
        coefs = [{"token": 0, "p_contrato": 1.0, "c_i": 0.01}]
        with self.assertRaises(ValueError):
            fo.calcular_z(coefs, [1000.0, 2000.0])

    def test_limites_zerados_z_zero(self):
        coefs = [
            {"token": 0, "p_contrato": 0.5, "c_i": 0.005},
            {"token": 1, "p_contrato": 1.0, "c_i": 0.010},
        ]
        self.assertTrue(math.isclose(fo.calcular_z(coefs, [0.0, 0.0]), 0.0, abs_tol=1e-9))

    def test_linearidade_z_duplicado(self):
        coefs = [
            {"token": 0, "p_contrato": 0.5, "c_i": 0.005},
            {"token": 1, "p_contrato": 1.0, "c_i": 0.010},
            {"token": 2, "p_contrato": 0.8, "c_i": -0.002},
        ]
        l = [1000.0, 2000.0, 500.0]
        l2 = [2 * v for v in l]
        z = fo.calcular_z(coefs, l)
        z2 = fo.calcular_z(coefs, l2)
        self.assertTrue(math.isclose(z2, 2 * z, abs_tol=1e-9))


if __name__ == "__main__":
    unittest.main()
