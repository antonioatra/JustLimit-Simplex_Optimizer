"""Testes das funcoes do Simplex em algoritmo_simplex.py."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import algoritmo_simplex as alg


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

        # Linha objetivo nega todos os coefs: -(-0.5)=0.5, -(2.0)=-2.0
        self.assertTrue(math.isclose(tableau[-1][0], 0.5, abs_tol=1e-9))
        self.assertTrue(math.isclose(tableau[-1][1], -2.0, abs_tol=1e-9))


if __name__ == "__main__":
    unittest.main()
