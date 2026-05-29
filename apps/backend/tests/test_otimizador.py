"""Testes unitários e de integração do módulo otimizador.

Como rodar
----------
    cd apps/backend
    pytest tests/test_otimizador.py -v

O que é testado
---------------
1. simplex_mestre — algoritmo Simplex puro (solver.py)
2. calcular_c — coeficientes objetivo (objective.py)
3. calcular_mascara_elegivel — filtros de elegibilidade (constraints.py)
4. calcular_limites_superiores — tetos individuais (constraints.py)
5. calcular_bases — baselines históricos de inadimplência (constraints.py)
6. pos_processar_limites — arredondamento e piso (constraints.py)
7. calcular_inadimplencia_fisica — taxa de default física (constraints.py)
8. resolver (Dantzig-Wolfe) — algoritmo completo (dantzig_wolfe.py)
9. construir_ids_cluster — segmentação (clustering.py)
10. big data — performance para N=100k clientes
"""

import time

import numpy as np
import pytest

# Imports dos módulos a testar
from app.modules.otimizador.clustering import construir_ids_cluster
from app.modules.otimizador.constraints import (
    LIMITE_MINIMO,
    MULTIPLO_LIMITE,
    RHO_INADIMPLENCIA,
    calcular_bases,
    calcular_inadimplencia_fisica,
    calcular_limites_superiores,
    calcular_mascara_elegivel,
    pos_processar_limites,
)
from app.modules.otimizador.dantzig_wolfe import resolver as dw_resolver
from app.modules.otimizador.objective import calcular_c
from app.modules.otimizador.solver import simplex_mestre


# 1. Testes do Simplex Mestre

class TestSimplexMestre:
    """Testa o algoritmo Simplex implementado em solver.py."""

    def test_lp_basico_2_variaveis(self):
        """LP clássico com solução analítica conhecida.

        Problema: max 3x + 5y  s.t.  x ≤ 4,  y ≤ 6,  3x + 2y ≤ 18,  x,y ≥ 0
        Solução ótima: x=2, y=6 → objetivo = 3*2 + 5*6 = 36
        """
        A = np.array([[1, 0], [0, 1], [3, 2]], dtype=np.float64)
        b = np.array([4, 6, 18], dtype=np.float64)
        c = np.array([3, 5], dtype=np.float64)

        solucao, valor_otimo, precos_duais = simplex_mestre(A, b, c)

        assert abs(valor_otimo - 36.0) < 1e-6, f"Esperado 36, obtido {valor_otimo}"
        assert abs(solucao[0] - 2.0) < 1e-6, f"x deveria ser 2, obtido {solucao[0]}"
        assert abs(solucao[1] - 6.0) < 1e-6, f"y deveria ser 6, obtido {solucao[1]}"

    def test_precos_duais_positivos_para_restricao_ativa(self):
        """Restrição ativa (sem folga) deve ter preço dual > 0.
        Restrição inativa (com folga) deve ter preço dual = 0.
        """
        # max x  s.t.  x ≤ 5 (ativa no ótimo em x=5)
        A = np.array([[1.0]], dtype=np.float64)
        b = np.array([5.0], dtype=np.float64)
        c = np.array([1.0], dtype=np.float64)

        _, valor_otimo, precos_duais = simplex_mestre(A, b, c)

        assert abs(valor_otimo - 5.0) < 1e-6
        assert precos_duais[0] > 0, "Restrição ativa deve ter preço dual positivo"

    def test_restricao_inativa_preco_dual_zero(self):
        """Restrição inativa (folga positiva) deve ter preço dual = 0."""
        # max x  s.t.  x ≤ 5,  x ≤ 100 (segunda é inativa)
        A = np.array([[1.0], [1.0]], dtype=np.float64)
        b = np.array([5.0, 100.0], dtype=np.float64)
        c = np.array([1.0], dtype=np.float64)

        _, _, precos_duais = simplex_mestre(A, b, c)

        assert abs(precos_duais[1]) < 1e-9, "Restrição inativa deve ter preço dual = 0"

    def test_solucao_nao_negativa(self):
        """A solução deve sempre ter valores ≥ 0."""
        A = np.array([[1.0, 1.0], [2.0, 1.0]], dtype=np.float64)
        b = np.array([10.0, 15.0], dtype=np.float64)
        c = np.array([3.0, 2.0], dtype=np.float64)

        solucao, _, _ = simplex_mestre(A, b, c)

        assert np.all(solucao >= -1e-9), "Solução deve ser não-negativa"

    def test_lp_ilimitado_levanta_excecao(self):
        """LP ilimitado deve levantar ValueError."""
        # max x  sem nenhuma restrição superior (b muito grande simula isso)
        # Usamos: x + y ≤ 10, mas objetivo é max -x + y (y pode crescer ilimitadamente
        # se não houver restrição em y) — na verdade precisamos de problema genuinamente ilimitado
        # max x s.t. -x <= 0 (x >= 0 implícito) e sem upper bound
        A = np.array([[-1.0]], dtype=np.float64)  # -x ≤ 0, i.e. x ≥ 0
        b = np.array([0.0], dtype=np.float64)
        c = np.array([1.0], dtype=np.float64)  # max x sem upper bound

        with pytest.raises(ValueError, match="ilimitado"):
            simplex_mestre(A, b, c)

    def test_lp_trivial_objetivo_zero(self):
        """LP com c=0 deve retornar objetivo zero."""
        A = np.array([[1.0, 0.0], [0.0, 1.0]], dtype=np.float64)
        b = np.array([5.0, 5.0], dtype=np.float64)
        c = np.array([0.0, 0.0], dtype=np.float64)

        _, valor_otimo, _ = simplex_mestre(A, b, c)

        assert abs(valor_otimo) < 1e-9


# 2. Testes da Função Objetivo

class TestCalcularC:
    """Testa o cálculo de coeficientes objetivo em objective.py."""

    def test_cliente_lucrativo_pd_baixa(self):
        """PD < limiar (~0.361) → coeficiente deve ser positivo."""
        pd = np.array([0.20])  # PD bem abaixo do limiar
        score = np.array([500.0])
        c = calcular_c(pd, score, score_min=0.0, score_max=1000.0)

        assert c[0] > 0, f"Cliente com PD=0.20 deveria ter c > 0, obtido {c[0]}"

    def test_cliente_deficitario_pd_alta(self):
        """PD > limiar (~0.361) → coeficiente deve ser negativo."""
        pd = np.array([0.50])  # PD bem acima do limiar
        score = np.array([500.0])
        c = calcular_c(pd, score, score_min=0.0, score_max=1000.0)

        assert c[0] < 0, f"Cliente com PD=0.50 deveria ter c < 0, obtido {c[0]}"

    def test_score_min_igual_max_usa_propensao_uniforme(self):
        """Se todos os scores são iguais, p_contrato = 1 para todos."""
        pd = np.array([0.20, 0.25, 0.30])
        score = np.array([500.0, 500.0, 500.0])  # Todos iguais
        c = calcular_c(pd, score, score_min=500.0, score_max=500.0)

        # Com p_contrato=1, c_i = receita_unitaria - PD_i * LGD
        receita = 22 * 0.75 * 0.0175
        lgd = 0.80
        esperado = receita - pd * lgd
        np.testing.assert_allclose(c, esperado, rtol=1e-6)

    def test_score_mais_alto_implica_c_maior(self):
        """Dois clientes com mesmo PD mas scores diferentes: score maior → c maior."""
        pd = np.array([0.25, 0.25])
        score = np.array([200.0, 800.0])  # Score baixo vs alto
        c = calcular_c(pd, score, score_min=0.0, score_max=1000.0)

        assert c[1] > c[0], "Score mais alto deve gerar coeficiente maior"

    def test_normalizacao_preserva_ordenacao(self):
        """A normalização min-max preserva a ordem relativa dos scores."""
        pd = np.full(5, 0.25)  # Todos com mesma PD
        scores = np.array([100.0, 300.0, 500.0, 700.0, 900.0])
        c = calcular_c(pd, scores, score_min=100.0, score_max=900.0)

        # c deve ser crescente (maior score → maior c)
        assert np.all(np.diff(c) > 0), "Coeficientes devem ser crescentes com o score"


# 3. Testes de Restrições

class TestCalcularMascaraElegivel:
    """Testa a lógica de elegibilidade em constraints.py."""

    def test_cliente_elegivel_flag_zero_e_cap_positiva(self):
        flag = np.array([0])
        delta_cap = np.array([1000.0])
        mascara = calcular_mascara_elegivel(flag, delta_cap)
        assert mascara[0] == True

    def test_cliente_inelegivel_flag_um(self):
        flag = np.array([1])
        delta_cap = np.array([1000.0])
        mascara = calcular_mascara_elegivel(flag, delta_cap)
        assert mascara[0] == False

    def test_cliente_inelegivel_cap_zero(self):
        flag = np.array([0])
        delta_cap = np.array([0.0])
        mascara = calcular_mascara_elegivel(flag, delta_cap)
        assert mascara[0] == False

    def test_cliente_inelegivel_cap_negativa(self):
        """Capacidade negativa = em estresse financeiro → inelegível."""
        flag = np.array([0])
        delta_cap = np.array([-500.0])
        mascara = calcular_mascara_elegivel(flag, delta_cap)
        assert mascara[0] == False

    def test_mix_de_clientes(self):
        """Testa múltiplos clientes com diferentes combinações."""
        flag = np.array([0, 1, 0, 0, 1])
        delta_cap = np.array([1000.0, 500.0, -100.0, 200.0, 0.0])
        mascara = calcular_mascara_elegivel(flag, delta_cap)
        esperado = np.array([True, False, False, True, False])
        np.testing.assert_array_equal(mascara, esperado)


class TestCalcularLimitesSuperiores:
    """Testa os tetos individuais em constraints.py."""

    def test_pd_baixa_multiplicador_3x(self):
        """PD ≤ 0.30 → multiplicador 3x."""
        delta_cap = np.array([1000.0])
        pd = np.array([0.25])
        u = calcular_limites_superiores(delta_cap, pd)
        assert abs(u[0] - 3000.0) < 1e-6

    def test_pd_media_multiplicador_2x(self):
        """0.30 < PD ≤ 0.45 → multiplicador 2x."""
        delta_cap = np.array([1000.0])
        pd = np.array([0.35])
        u = calcular_limites_superiores(delta_cap, pd)
        assert abs(u[0] - 2000.0) < 1e-6

    def test_pd_alta_multiplicador_1x(self):
        """PD > 0.45 → multiplicador 1x."""
        delta_cap = np.array([1000.0])
        pd = np.array([0.60])
        u = calcular_limites_superiores(delta_cap, pd)
        assert abs(u[0] - 1000.0) < 1e-6

    def test_teto_maximo_aplicado(self):
        """Mesmo com multiplicador 3x, teto não passa de LIMITE_MAXIMO (R$25.000)."""
        delta_cap = np.array([100_000.0])  # Capacidade enorme
        pd = np.array([0.10])  # PD baixa → mult 3x
        u = calcular_limites_superiores(delta_cap, pd)
        assert u[0] <= 25_000.0, f"Teto não pode passar de R$25.000, obtido {u[0]}"

    def test_delta_cap_negativa_vira_zero(self):
        """Capacidade de pagamento negativa deve resultar em teto zero."""
        delta_cap = np.array([-500.0])
        pd = np.array([0.20])
        u = calcular_limites_superiores(delta_cap, pd)
        assert u[0] == 0.0


class TestCalcularBases:
    """Testa o cálculo de baselines históricos em constraints.py."""

    def test_base_inad_fisica_media_over30(self):
        """base_inad_fisica = média de over30mob3 nos contratos."""
        flag = np.array([1, 1, 1, 1, 0])  # 4 com contrato
        over30 = np.array([1.0, 0.0, 1.0, 0.0, 1.0])  # 2 de 4 inadimpliram
        limite = np.array([1000.0, 1000.0, 1000.0, 1000.0, 1000.0])

        resultado = calcular_bases(flag, over30, limite)

        assert abs(resultado["base_inad_fisica"] - 0.5) < 1e-9
        assert resultado["n_contratos"] == 4

    def test_base_inad_financeira_ponderada_por_volume(self):
        """base_inad_financeira é a média de over30mob3 ponderada pelo limite."""
        # Cliente A: inadimpliu, limite R$1000
        # Cliente B: não inadimpliu, limite R$9000
        # Inad. financeira = (1*1000 + 0*9000) / (1000+9000) = 0.10
        flag = np.array([1, 1])
        over30 = np.array([1.0, 0.0])
        limite = np.array([1000.0, 9000.0])

        resultado = calcular_bases(flag, over30, limite)

        assert abs(resultado["base_inad_financeira"] - 0.10) < 1e-9

    def test_sem_contratos_levanta_excecao(self):
        """Sem flag_contrato=1, não é possível calcular os baselines."""
        flag = np.array([0, 0, 0])
        over30 = np.array([0.0, 0.0, 0.0])
        limite = np.array([1000.0, 1000.0, 1000.0])

        with pytest.raises(ValueError, match="flag_contrato=1"):
            calcular_bases(flag, over30, limite)

    def test_nan_em_over30_tratado_como_zero(self):
        """NaN em over30mob3 deve ser tratado como 0 (não inadimpliu)."""
        flag = np.array([1, 1])
        over30 = np.array([np.nan, 1.0])
        limite = np.array([1000.0, 1000.0])

        resultado = calcular_bases(flag, over30, limite)

        assert abs(resultado["base_inad_fisica"] - 0.5) < 1e-9


class TestPosProcessarLimites:
    """Testa a discretização de limites em constraints.py."""

    def test_arredonda_para_baixo_multiplo_50(self):
        """R$1.247 deve virar R$1.200 (múltiplo de R$50 para baixo)."""
        l = np.array([1247.0])
        result = pos_processar_limites(l)
        assert abs(result[0] - 1200.0) < 1e-9

    def test_multiplo_exato_nao_muda(self):
        """R$1.250 já é múltiplo de R$50 e deve permanecer."""
        l = np.array([1250.0])
        result = pos_processar_limites(l)
        assert abs(result[0] - 1250.0) < 1e-9

    def test_abaixo_do_minimo_vira_zero(self):
        """R$150 < R$200 (LIMITE_MINIMO) → deve virar R$0 (não ofertado)."""
        l = np.array([150.0])
        result = pos_processar_limites(l)
        assert result[0] == 0.0

    def test_exatamente_no_minimo_aprovado(self):
        """R$200 = LIMITE_MINIMO → deve ser aprovado."""
        l = np.array([200.0])
        result = pos_processar_limites(l)
        assert result[0] == 200.0

    def test_negativos_viram_zero(self):
        """Valores negativos (por arredondamento numérico) devem virar zero."""
        l = np.array([-0.001, -100.0])
        result = pos_processar_limites(l)
        np.testing.assert_array_equal(result, [0.0, 0.0])

    def test_varios_clientes(self):
        """Teste com múltiplos clientes de uma vez."""
        l = np.array([0.0, 150.0, 200.0, 499.0, 500.0, 1247.0, 25000.0])
        result = pos_processar_limites(l)
        esperado = np.array([0.0, 0.0, 200.0, 450.0, 500.0, 1200.0, 25000.0])
        np.testing.assert_allclose(result, esperado, atol=1e-9)


class TestCalcularInadimplenciaFisica:
    """Testa o cálculo de inadimplência física em constraints.py."""

    def test_calculo_basico(self):
        """rho * média(PD) entre aprovados."""
        pd = np.array([0.20, 0.40, 0.60])
        l_final = np.array([1000.0, 0.0, 500.0])  # Clientes 0 e 2 aprovados
        rho = 0.25

        # Aprovados: PD = [0.20, 0.60], média = 0.40
        # inad_fisica = 0.25 * 0.40 = 0.10
        resultado = calcular_inadimplencia_fisica(pd, l_final, rho)
        assert abs(resultado - 0.10) < 1e-9

    def test_nenhum_aprovado_retorna_zero(self):
        """Sem clientes aprovados (todos com limite < R$200), retorna 0."""
        pd = np.array([0.30, 0.40])
        l_final = np.array([0.0, 0.0])
        resultado = calcular_inadimplencia_fisica(pd, l_final, rho=0.25)
        assert resultado == 0.0

    def test_todos_aprovados(self):
        """Todos os clientes aprovados → média de todos os PDs."""
        pd = np.array([0.20, 0.30, 0.40])
        l_final = np.array([200.0, 500.0, 1000.0])
        rho = 0.25

        media_pd = float(pd.mean())  # 0.30
        esperado = rho * media_pd     # 0.075
        resultado = calcular_inadimplencia_fisica(pd, l_final, rho)
        assert abs(resultado - esperado) < 1e-9


# 4. Testes do Dantzig-Wolfe

class TestDantzigWolfe:
    """Testa o algoritmo DW end-to-end em dantzig_wolfe.py."""

    def test_lp_simples_4_clientes(self):
        """LP 4 clientes com solução analítica verificável.

        Problema:
            c = [1, 1, -1, -1]  (clientes 0,1 lucrativos; 2,3 deficitários)
            u = [200, 300, 200, 200]  (tetos individuais)
            coef_risco = [0, 0, 0, 0]  (sem restrição de risco efetiva)
            volume_max = 500

        Solução esperada: L = [200, 300, 0, 0], objetivo = 200+300 = 500
        (os dois lucrativos recebem o teto; os deficitários recebem zero)
        """
        c = np.array([1.0, 1.0, -1.0, -1.0])
        u = np.array([200.0, 300.0, 200.0, 200.0])
        coef_risco = np.zeros(4)
        volume_max = 500.0

        l, val, iters = dw_resolver(c, u, coef_risco, volume_max)

        # Objetivo deve ser ~500 (200+300 × c=1)
        assert abs(val - 500.0) < 1e-4, f"Esperado 500, obtido {val}"
        # Clientes deficitários devem ter limite zero
        assert l[2] < 1e-6, f"Cliente 2 deveria ter L=0, obtido {l[2]}"
        assert l[3] < 1e-6, f"Cliente 3 deveria ter L=0, obtido {l[3]}"

    def test_restricao_de_volume_ativa(self):
        """Quando volume_max < soma dos tetos, o volume total não deve ultrapassar o budget."""
        c = np.array([1.0, 1.0, 1.0])
        u = np.array([1000.0, 1000.0, 1000.0])
        coef_risco = np.zeros(3)
        volume_max = 1500.0  # Menos que os 3000 totais disponíveis

        l, _, _ = dw_resolver(c, u, coef_risco, volume_max)

        volume_alocado = float(l.sum())
        assert volume_alocado <= volume_max + 1e-6, (
            f"Volume total {volume_alocado} excede volume_max {volume_max}"
        )

    def test_converge_em_poucas_iteracoes(self):
        """DW deve convergir em ≤ 20 iterações para casos típicos."""
        rng = np.random.default_rng(42)
        n = 1000
        pd = rng.uniform(0.10, 0.50, n)
        c = 0.28875 - pd * 0.80  # Coeficientes reais do modelo
        u = rng.uniform(200.0, 5000.0, n)
        coef_risco = 0.25 * pd - 0.10  # Base financeira fictícia de 10%
        volume_max = float(u.sum()) * 0.30  # 30% do volume total

        _, _, iters = dw_resolver(c, u, coef_risco, volume_max)

        assert iters <= 20, f"DW demorou {iters} iterações (esperado ≤ 20)"

    def test_sem_clientes_lucrativos_objetivo_zero(self):
        """Todos os coeficientes negativos → DW deve retornar objetivo ≈ 0."""
        c = np.array([-1.0, -2.0, -3.0])
        u = np.array([1000.0, 1000.0, 1000.0])
        coef_risco = np.zeros(3)
        volume_max = 5000.0

        l, val, _ = dw_resolver(c, u, coef_risco, volume_max)

        assert val <= 1e-6, f"Objetivo deve ser ≈ 0 com todos c < 0, obtido {val}"
        assert float(l.sum()) < 1e-6, "Nenhum limite deve ser concedido"

    def test_solucao_respeita_tetos_individuais(self):
        """L_i nunca deve exceder o teto u_i correspondente."""
        rng = np.random.default_rng(123)
        n = 100
        c = rng.uniform(-0.1, 0.3, n)
        u = rng.uniform(500.0, 10000.0, n)
        coef_risco = 0.25 * rng.uniform(0.1, 0.5, n) - 0.08
        volume_max = float(u.sum()) * 0.5

        l, _, _ = dw_resolver(c, u, coef_risco, volume_max)

        violations = l > u + 1e-6
        assert not violations.any(), (
            f"{violations.sum()} clientes têm L_i > u_i"
        )


# 5. Testes de Clustering

class TestConstruirIdsCluster:
    """Testa a geração de IDs de cluster em clustering.py."""

    def test_formato_do_id(self):
        """IDs devem seguir o padrão S{n}|R{n}|{faixa}."""
        score = np.array([500.0, 700.0])
        renda = np.array([2000.0, 5000.0])
        fx = np.array(["21-30", "31-40"])

        ids = construir_ids_cluster(score, renda, fx)

        for id_cluster in ids:
            partes = id_cluster.split("|")
            assert len(partes) == 3, f"ID deveria ter 3 partes: {id_cluster}"
            assert partes[0].startswith("S"), f"Primeira parte deve começar com S: {id_cluster}"
            assert partes[1].startswith("R"), f"Segunda parte deve começar com R: {id_cluster}"

    def test_clientes_identicos_mesmo_cluster(self):
        """Dois clientes com score, renda e idade iguais devem ficar no mesmo cluster."""
        score = np.array([500.0, 500.0])
        renda = np.array([3000.0, 3000.0])
        fx = np.array(["21-30", "21-30"])

        ids = construir_ids_cluster(score, renda, fx)

        assert ids[0] == ids[1], "Clientes idênticos devem ter o mesmo cluster_id"

    def test_faixa_etaria_separada_em_clusters_distintos(self):
        """Mesmos score e renda, faixas etárias diferentes → clusters distintos."""
        score = np.array([500.0, 500.0])
        renda = np.array([3000.0, 3000.0])
        fx = np.array(["21-30", "41-50"])

        ids = construir_ids_cluster(score, renda, fx)

        assert ids[0] != ids[1], "Faixas etárias diferentes devem gerar clusters distintos"

    def test_numero_de_clusters_dentro_do_limite(self):
        """Com 10 bins × 5 bins × categorias etárias, não deve exceder 450."""
        rng = np.random.default_rng(42)
        n = 10_000
        score = rng.uniform(300.0, 900.0, n)
        renda = rng.uniform(1000.0, 20000.0, n)
        fx_opcoes = ["18-20", "21-30", "31-40", "41-50", "51-60", "61-70", "70+"]
        fx = np.array(rng.choice(fx_opcoes, size=n))

        ids = construir_ids_cluster(score, renda, fx)
        n_clusters = len(np.unique(ids))

        assert n_clusters <= 450, f"Mais de 450 clusters: {n_clusters}"
        assert n_clusters >= 1, "Deve haver pelo menos 1 cluster"


# 6. Teste de Performance (Big Data)

class TestBigData:
    """Testa a performance do pipeline DW com grande volume de clientes."""

    def test_dw_100k_clientes_em_tempo_razoavel(self):
        """N=100k clientes deve completar em menos de 30 segundos."""
        rng = np.random.default_rng(2025)
        n = 100_000

        pd_arr = rng.uniform(0.05, 0.70, n)
        score_arr = rng.uniform(100.0, 900.0, n)
        delta_cap = rng.uniform(100.0, 15000.0, n)

        # Normaliza scores para [0,1]
        score_min = float(score_arr.min())
        score_max = float(score_arr.max())

        c = calcular_c(pd_arr, score_arr, score_min, score_max)
        u = calcular_limites_superiores(delta_cap, pd_arr)

        # Simula base financeira de 10%
        coef_risco = RHO_INADIMPLENCIA * pd_arr - 0.10
        volume_max = float(u.sum()) * 0.20  # 20% do volume total disponível

        inicio = time.time()
        l, val, iters = dw_resolver(c, u, coef_risco, volume_max)
        duracao = time.time() - inicio

        assert duracao < 30.0, f"DW com {n} clientes demorou {duracao:.2f}s (limite: 30s)"
        assert val >= 0.0, "Valor ótimo deve ser não-negativo"
        assert iters >= 1, "Deve ter pelo menos 1 iteração"

        # Verifica que as restrições foram respeitadas
        assert float(l.sum()) <= volume_max + 1e-3, "Volume total excede o budget"
        np.testing.assert_array_less(-1e-6, l, err_msg="Limites não podem ser negativos")

    def test_pos_processar_limites_vetorizado_100k(self):
        """pos_processar_limites deve ser rápido para N=100k."""
        rng = np.random.default_rng(999)
        l = rng.uniform(0.0, 25000.0, 100_000)

        inicio = time.time()
        result = pos_processar_limites(l)
        duracao = time.time() - inicio

        assert duracao < 1.0, f"pos_processar_limites demorou {duracao:.3f}s para 100k"
        # Verifica invariantes
        assert np.all((result == 0.0) | (result >= LIMITE_MINIMO)), (
            "Limites entre 0 e R$200 não devem existir (exceto zero)"
        )
        rest_nonzero = result[result > 0]
        if len(rest_nonzero) > 0:
            assert np.all(rest_nonzero % MULTIPLO_LIMITE < 1e-9), (
                "Limites não-zero devem ser múltiplos de R$50"
            )

    def test_calcular_c_vetorizado_1m(self):
        """calcular_c deve processar 1M clientes em menos de 5 segundos."""
        rng = np.random.default_rng(7)
        n = 1_000_000
        pd = rng.uniform(0.05, 0.80, n)
        score = rng.uniform(100.0, 900.0, n)

        inicio = time.time()
        c = calcular_c(pd, score, score_min=100.0, score_max=900.0)
        duracao = time.time() - inicio

        assert duracao < 5.0, f"calcular_c para 1M clientes demorou {duracao:.2f}s"
        assert len(c) == n
