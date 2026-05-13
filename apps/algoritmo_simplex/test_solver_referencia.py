"""Testes do solver de referencia."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import solver_referencia as ref


def cliente(token, pd_produto):
    return {
        "token": str(token),
        "pd_produto": pd_produto,
        "score_propensao_contrato": 100.0,
        "flag_filtros": 0,
        "delta_capacidade_pagamento": 1000.0,
        "flag_contrato": 0,
        "over30mob3": 0,
        "limite_ofertado": 0.0,
    }


class TestSolverReferenciaComControle(unittest.TestCase):

    def test_objetivo_referencia_usa_horizonte_t(self):
        clientes = [cliente(1, 0.30)]

        coefs = ref.calcular_coeficientes_objetivo_referencia(
            clientes,
            score_min=100.0,
            score_max=100.0,
        )

        esperado = (
            ref.TEMPO_MEDIO_PERMANENCIA
            * ref.TAXA_UTILIZACAO
            * ref.TAXA_INTERCHANGE
            - 0.30 * ref.LGD
        )
        self.assertTrue(math.isclose(coefs[0]["c_i"], esperado, abs_tol=1e-9))
        self.assertGreater(coefs[0]["c_i"], 0.0)

    def test_referencia_resolve_com_objetivo_corrigido_e_controle_fisico(self):
        clientes = [cliente(1, 0.01), cliente(2, 0.01)]
        baselines = {
            "inad_fis_base": 0.01,
            "inad_fin_base": 0.10,
            "qtd_contratos": 2,
            "volume_concedido": 2000.0,
        }

        referencia = ref.resolver_referencia_com_controle_inadimplencia_fisica(
            clientes,
            100.0,
            100.0,
            dict(baselines),
            permitir_fallback=True,
        )

        solucao_referencia = referencia[3]
        valor_referencia = referencia[4]
        baselines_referencia = referencia[7]
        tentativas_referencia = referencia[8]
        resultados = referencia[6]

        self.assertEqual(tentativas_referencia, 0)
        self.assertTrue(
            math.isclose(
                baselines_referencia["inad_fin_base"],
                baselines["inad_fin_base"],
                abs_tol=1e-9,
            )
        )
        self.assertGreater(sum(solucao_referencia), 0.0)
        self.assertGreater(valor_referencia, 0.0)
        self.assertTrue(
            all(item["controle_inad_fisica"] == "Aprovado" for item in resultados)
        )
        self.assertGreater(resultados[0]["receita"], resultados[0]["perda"])


if __name__ == "__main__":
    unittest.main()
