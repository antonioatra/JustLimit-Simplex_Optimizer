"""Script auxiliar (NAO entra no fluxo principal).

Resolve o LP do modelo com scipy.linprog, extrai precos-sombra (variaveis duais)
e roda perturbacoes em coeficientes da funcao objetivo e nos lados direitos
das restricoes para gerar numeros usados na secao de Analise de Sensibilidade
do artefato modelagem_matematica.md.

Uso:
    python analise_sensibilidade.py
"""

import os

import numpy as np
from scipy.optimize import linprog

from algoritmo_simplex import (
    PARAMS_FO,
    RHO_INADIMPLENCIA,
    VOLUME_TOTAL_MAXIMO,
    calcular_baselines_inadimplencia,
    calcular_score_min_max_global,
    escolher_clientes,
    ler_clientes,
    montar_modelo,
)


CSV_PADRAO = os.path.normpath(
    os.path.join(os.path.dirname(__file__), os.pardir, "csv_teste.csv")
)

TOL_X = 1e-4
TOL_DUAL = 1e-5
LIMITE_INF = 1e9


def resolver(A, b, c, com_duais=False):
    res = linprog(
        c=-np.array(c, dtype=float),
        A_ub=np.array(A, dtype=float),
        b_ub=np.array(b, dtype=float),
        bounds=[(0, None)] * len(c),
        method="highs",
    )
    if not res.success:
        raise RuntimeError(res.message)
    x = np.array(res.x, dtype=float)
    z = float(np.array(c) @ x)
    duais = -np.array(res.ineqlin.marginals, dtype=float)
    if com_duais:
        custos_reduzidos = -np.array(res.lower.marginals, dtype=float)
        return x, z, duais, custos_reduzidos
    return x, z, duais


def _faixa_bisecao(testar, escala):
    """Encontra o maior delta >= 0 tal que testar(delta) == True.

    Faz bracket por dobramento e depois bissecao.
    Retorna float('inf') se passar de LIMITE_INF.
    """
    passo = max(abs(escala) * 0.1, 1e-3)
    if not testar(passo):
        baixo, alto = 0.0, passo
    else:
        baixo, alto = passo, passo * 2
        while testar(alto):
            baixo = alto
            alto *= 2
            if alto > LIMITE_INF:
                return float("inf")
    for _ in range(50):
        meio = (baixo + alto) / 2
        if testar(meio):
            baixo = meio
        else:
            alto = meio
        if alto - baixo < 1e-7:
            break
    return baixo


def faixa_coef_objetivo(idx, A, b, c, x_ref, sentido):
    """Permitido Aumentar (sentido='+') ou Diminuir (sentido='-') do c[idx]."""
    sinal = 1.0 if sentido == "+" else -1.0
    x_ref_arr = np.asarray(x_ref, dtype=float)

    def testar(delta):
        c_teste = list(c)
        c_teste[idx] = c[idx] + sinal * delta
        try:
            x_t, _, _ = resolver(A, b, c_teste)
        except RuntimeError:
            return False
        return float(np.max(np.abs(x_t - x_ref_arr))) < TOL_X

    return _faixa_bisecao(testar, c[idx] if c[idx] != 0 else 1.0)


def faixa_rhs(idx_rest, A, b, c, duais_ref, sentido):
    """Permitido Aumentar (sentido='+') ou Diminuir (sentido='-') do b[idx_rest].

    Mantem a mesma base otima (mesmos precos-sombra) e a viabilidade do LP.
    """
    sinal = 1.0 if sentido == "+" else -1.0
    duais_ref_arr = np.asarray(duais_ref, dtype=float)

    def testar(delta):
        b_teste = list(b)
        b_teste[idx_rest] = b[idx_rest] + sinal * delta
        try:
            _, _, duais_t = resolver(A, b_teste, c)
        except RuntimeError:
            return False
        return float(np.max(np.abs(duais_t - duais_ref_arr))) < TOL_DUAL

    return _faixa_bisecao(testar, b[idx_rest] if b[idx_rest] != 0 else 1.0)


def _fmt(valor, casas=6):
    if not np.isfinite(valor) or valor >= LIMITE_INF:
        return "1E+30"
    return f"{valor:.{casas}f}"


def main():
    clientes_base = ler_clientes(CSV_PADRAO)
    score_min, score_max = calcular_score_min_max_global(clientes_base)
    baselines = calcular_baselines_inadimplencia(clientes_base)
    clientes = escolher_clientes(clientes_base)
    n = len(clientes)

    A, b, c = montar_modelo(clientes, score_min, score_max, baselines=baselines)
    x, z, duais, custos_reduzidos = resolver(A, b, c, com_duais=True)

    print()
    print("CUSTOS REDUZIDOS")
    for i, cli in enumerate(clientes):
        print(
            f"L{i+1:>2} token={cli['token']} custo_reduzido={custos_reduzidos[i]:.6f}"
        )

    print("=" * 70)
    print("PRIMAL")
    print("=" * 70)
    print(f"n clientes = {n}")
    print(f"Z* = {z:.6f}")
    for i, cli in enumerate(clientes):
        print(
            f"L{i+1:>2} token={cli['token']} pd={cli['pd_produto']:.3f} "
            f"p_contrato={cli['p_contrato']:.4f} c_i={c[i]:.6f} "
            f"L*={x[i]:.4f} limite_superior={cli['limite_superior']:.2f}"
        )

    print()
    print("=" * 70)
    print("DUAL / PRECOS-SOMBRA")
    print("=" * 70)
    # estrutura de A: n restricoes individuais (L_i <= limite_superior),
    # depois 1 restricao de volume total, depois 1 restricao de risco financeiro.
    for i, cli in enumerate(clientes):
        ativo = "ATIVA" if abs(x[i] - cli["limite_superior"]) < 1e-6 else "folga"
        print(
            f"y_indiv L{i+1:>2} (token={cli['token']}): "
            f"shadow={duais[i]:.6f} | {ativo}"
        )

    idx_volume = n
    idx_risco = n + 1
    folga_volume = b[idx_volume] - sum(x)
    folga_risco = b[idx_risco] - float(np.array(A[idx_risco]) @ x)
    print(
        f"y_volume (sum L_i <= {b[idx_volume]:.2f}): "
        f"shadow={duais[idx_volume]:.6f} | folga={folga_volume:.4f}"
    )
    print(
        f"y_risco (sum (rho*PD - InadFinBase) L_i <= 0): "
        f"shadow={duais[idx_risco]:.6f} | folga={folga_risco:.6f}"
    )
    print(f"InadFinBase = {baselines['inad_fin_base']:.6f}")
    print(f"InadFisBase = {baselines['inad_fis_base']:.6f}")
    print(f"VOLUME_TOTAL_MAXIMO = {VOLUME_TOTAL_MAXIMO}")
    print(f"RHO = {RHO_INADIMPLENCIA}")
    print(f"PARAMS_FO = {PARAMS_FO}")

    print()
    print("=" * 70)
    print("SENSIBILIDADE - FUNCAO OBJETIVO (perturbar LGD)")
    print("=" * 70)
    lgd_base = PARAMS_FO["lgd"]
    receita_unit = (
        PARAMS_FO["tempo_medio_meses"]
        * PARAMS_FO["taxa_utilizacao"]
        * PARAMS_FO["taxa_interchange"]
    )
    for delta in (-0.10, -0.05, 0.0, 0.05, 0.10):
        lgd_novo = lgd_base * (1 + delta)
        c_novo = [
            cli["p_contrato"] * (receita_unit - cli["pd_produto"] * lgd_novo)
            for cli in clientes
        ]
        x2, z2, _ = resolver(A, b, c_novo)
        aprovados = sum(1 for v in x2 if v >= 200)
        print(
            f"LGD={lgd_novo:.4f} (Δ={delta*100:+.0f}%) "
            f"Z={z2:.4f} ΔZ={(z2-z):+.4f} ({(z2-z)/z*100:+.2f}%) "
            f"aprovados>=200: {aprovados}/{n}"
        )

    print()
    print("=" * 70)
    print("SENSIBILIDADE - FUNCAO OBJETIVO (perturbar taxa_interchange)")
    print("=" * 70)
    r_base = PARAMS_FO["taxa_interchange"]
    for delta in (-0.10, -0.05, 0.0, 0.05, 0.10):
        r_novo = r_base * (1 + delta)
        receita_unit_novo = (
            PARAMS_FO["tempo_medio_meses"] * PARAMS_FO["taxa_utilizacao"] * r_novo
        )
        c_novo = [
            cli["p_contrato"]
            * (receita_unit_novo - cli["pd_produto"] * PARAMS_FO["lgd"])
            for cli in clientes
        ]
        x2, z2, _ = resolver(A, b, c_novo)
        print(
            f"r_ic={r_novo:.5f} (Δ={delta*100:+.0f}%) "
            f"Z={z2:.4f} ΔZ={(z2-z):+.4f} ({(z2-z)/z*100:+.2f}%)"
        )

    print()
    print("=" * 70)
    print("SENSIBILIDADE - LADO DIREITO (RHS)")
    print("=" * 70)
    # subida unitaria do limite superior de um cliente especifico (escolho i=0)
    for i_alvo in range(min(3, n)):
        b_novo = list(b)
        b_novo[i_alvo] = b_novo[i_alvo] + 1.0
        _, z2, _ = resolver(A, b_novo, c)
        print(
            f"+R$1 em limite_superior do cliente {i_alvo+1} "
            f"(token={clientes[i_alvo]['token']}): "
            f"ΔZ={z2-z:.6f} | shadow esperado={duais[i_alvo]:.6f}"
        )

    # afrouxar restricao de risco em 1e-4
    b_novo = list(b)
    b_novo[idx_risco] = 1e-4
    _, z2, _ = resolver(A, b_novo, c)
    print(
        f"+1e-4 na RHS da restricao de risco: ΔZ={z2-z:.6f} | "
        f"shadow esperado * 1e-4 = {duais[idx_risco]*1e-4:.6f}"
    )

    # apertar restricao de risco em -1e-4
    b_novo = list(b)
    b_novo[idx_risco] = -1e-4
    _, z2, _ = resolver(A, b_novo, c)
    print(
        f"-1e-4 na RHS da restricao de risco: ΔZ={z2-z:.6f}"
    )

    print()
    print("=" * 96)
    print("RELATORIO ESTILO SOLVER - CELULAS VARIAVEIS (faixa de validade do c_i)")
    print("=" * 96)
    cab = (
        f"{'Celula':<6} {'token':>5} {'Valor Final':>12} {'Custo Reduz.':>13} "
        f"{'Coef. Objet.':>13} {'Perm. Aumentar':>15} {'Perm. Diminuir':>15}"
    )
    print(cab)
    print("-" * len(cab))
    for i, cli in enumerate(clientes):
        pa = faixa_coef_objetivo(i, A, b, c, x, "+")
        pd_ = faixa_coef_objetivo(i, A, b, c, x, "-")
        print(
            f"L_{i+1:<4} {cli['token']:>5} {x[i]:>12.4f} "
            f"{custos_reduzidos[i]:>+13.6f} {c[i]:>+13.6f} "
            f"{_fmt(pa):>15} {_fmt(pd_):>15}"
        )

    print()
    print("=" * 96)
    print("RELATORIO ESTILO SOLVER - RESTRICOES (faixa de validade da RHS)")
    print("=" * 96)
    nomes_rest = [
        f"C_{j+1} teto cli {clientes[j]['token']}" for j in range(n)
    ] + [
        f"C_{idx_volume+1} volume total",
        f"C_{idx_risco+1} risco financeiro",
    ]
    cab2 = (
        f"{'Celula':<6} {'Restricao':<28} {'LHS otimo':>11} {'RHS':>10} "
        f"{'Folga':>10} {'Preco-sombra':>13} {'Perm. Aumentar':>15} {'Perm. Diminuir':>15}"
    )
    print(cab2)
    print("-" * len(cab2))
    A_arr = np.array(A, dtype=float)
    for j in range(len(b)):
        lhs = float(A_arr[j] @ x)
        folga = b[j] - lhs
        pa = faixa_rhs(j, A, b, c, duais, "+")
        pd_ = faixa_rhs(j, A, b, c, duais, "-")
        print(
            f"C_{j+1:<4} {nomes_rest[j]:<28} {lhs:>11.4f} {b[j]:>10.4f} "
            f"{folga:>10.4f} {duais[j]:>+13.6f} "
            f"{_fmt(pa):>15} {_fmt(pd_):>15}"
        )


if __name__ == "__main__":
    main()
