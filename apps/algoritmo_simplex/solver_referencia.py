"""Solver de referencia: resolve o mesmo LP via scipy.optimize.linprog (HiGHS).

Serve pra validar a implementacao manual do Simplex em algoritmo_simplex.py.
Reaproveita ler_clientes, escolher_5_clientes, montar_modelo, finalizar_resultados
e salvar_resultados, garantindo que o LP montado seja identico nas duas vias.

Fallback: se SciPy nao estiver instalado, enumera vertices do politopo com NumPy.
"""

import argparse
import csv
from itertools import combinations

import numpy as np

from algoritmo_simplex import (
    achar_arquivo,
    calcular_score_min_max_global,
    escolher_5_clientes,
    finalizar_resultados,
    imprimir_modelo,
    ler_clientes,
    montar_modelo,
    salvar_resultados,
)


TOLERANCIA = 1e-7


def resolver_com_scipy_highs(A, b, c):
    try:
        from scipy.optimize import linprog
    except ImportError as erro:
        raise RuntimeError(
            "SciPy nao esta instalado. Instale com: python -m pip install scipy"
        ) from erro

    A_np = np.array(A, dtype=float)
    b_np = np.array(b, dtype=float)
    c_np = np.array(c, dtype=float)

    resultado = linprog(
        c=-c_np,
        A_ub=A_np,
        b_ub=b_np,
        bounds=[(0, None)] * len(c),
        method="highs",
    )

    if not resultado.success:
        raise RuntimeError(f"HiGHS nao encontrou solucao: {resultado.message}")

    solucao = [float(valor) for valor in resultado.x]
    valor_otimo = float(c_np @ resultado.x)

    return solucao, valor_otimo, "SciPy linprog HiGHS"


def resolver_por_enumeracao_vertices(A, b, c):
    A_np = np.array(A, dtype=float)
    b_np = np.array(b, dtype=float)
    c_np = np.array(c, dtype=float)

    qtd_variaveis = len(c)
    identidade_negativa = -np.eye(qtd_variaveis)
    zeros = np.zeros(qtd_variaveis)

    A_total = np.vstack([A_np, identidade_negativa])
    b_total = np.concatenate([b_np, zeros])

    melhor_solucao = np.zeros(qtd_variaveis)
    melhor_valor = float(c_np @ melhor_solucao)
    encontrou_vertice = bool(
        np.all(A_total @ melhor_solucao - b_total <= TOLERANCIA)
    )

    for indices in combinations(range(len(A_total)), qtd_variaveis):
        A_ativo = A_total[list(indices)]
        b_ativo = b_total[list(indices)]

        try:
            solucao = np.linalg.solve(A_ativo, b_ativo)
        except np.linalg.LinAlgError:
            continue

        if np.any(A_total @ solucao - b_total > TOLERANCIA):
            continue

        valor = float(c_np @ solucao)
        if not encontrou_vertice or valor > melhor_valor + TOLERANCIA:
            melhor_solucao = solucao
            melhor_valor = valor
            encontrou_vertice = True

    if not encontrou_vertice:
        raise RuntimeError("Enumeracao de vertices nao encontrou ponto viavel.")

    return (
        [float(max(0.0, valor)) for valor in melhor_solucao],
        float(melhor_valor),
        "enumeracao de vertices com NumPy",
    )


def resolver_referencia(A, b, c, permitir_fallback=True):
    try:
        return resolver_com_scipy_highs(A, b, c)
    except RuntimeError as erro:
        if not permitir_fallback:
            raise

        print("Aviso:", erro)
        print(
            "Usando fallback por enumeracao de vertices para este problema pequeno."
        )
        return resolver_por_enumeracao_vertices(A, b, c)


def ler_limites_manual(caminho):
    limites = {}

    with open(caminho, "r", encoding="utf-8", newline="") as arquivo:
        leitor = csv.DictReader(arquivo)
        for linha in leitor:
            token = str(linha.get("token", "")).strip()
            if not token:
                continue

            limite_continuo = float(linha.get("limite_continuo", 0) or 0)
            limite_final = float(linha.get("limite_final", 0) or 0)
            limites[token] = {
                "limite_continuo": limite_continuo,
                "limite_final": limite_final,
            }

    return limites


def comparar_com_manual(resultados, caminho_manual):
    limites_manual = ler_limites_manual(caminho_manual)

    print("\nCOMPARACAO COM SIMPLEX MANUAL")
    print("-" * 60)

    for item in resultados:
        cliente = item["cliente"]
        token = str(cliente["token"])
        manual = limites_manual.get(token)

        if manual is None:
            print(f"token={token} | sem resultado manual para comparar")
            continue

        diff_continuo = item["limite_continuo"] - manual["limite_continuo"]
        diff_final = item["limite_final"] - manual["limite_final"]

        print(
            f"token={token} | "
            f"continuo_ref={item['limite_continuo']:.6f} | "
            f"continuo_manual={manual['limite_continuo']:.6f} | "
            f"diff={diff_continuo:.6f} | "
            f"final_ref={item['limite_final']:.2f} | "
            f"final_manual={manual['limite_final']:.2f} | "
            f"diff_final={diff_final:.2f}"
        )


def imprimir_resultado_referencia(clientes, solucao, valor_otimo, nome_solver):
    print("\nRESULTADO SOLVER DE REFERENCIA")
    print("-" * 60)
    print("Solver:", nome_solver)
    print(f"Valor otimo continuo: {valor_otimo:.8f}")

    for indice, (cliente, limite) in enumerate(zip(clientes, solucao), 1):
        print(
            f"L{indice} | token={cliente['token']} | "
            f"limite_continuo={limite:.6f}"
        )


def processar(entrada, saida, manual_csv=None, permitir_fallback=True):
    entrada = achar_arquivo(entrada)

    clientes_base = ler_clientes(entrada)
    score_min, score_max = calcular_score_min_max_global(clientes_base)
    clientes = escolher_5_clientes(clientes_base)

    A, b, c = montar_modelo(clientes, score_min, score_max)
    imprimir_modelo(clientes, A, b, c)

    solucao, valor_otimo, nome_solver = resolver_referencia(
        A,
        b,
        c,
        permitir_fallback=permitir_fallback,
    )
    resultados = finalizar_resultados(clientes, solucao)
    salvar_resultados(resultados, saida)

    imprimir_resultado_referencia(clientes, solucao, valor_otimo, nome_solver)
    print("Arquivo salvo em:", saida)

    if manual_csv:
        comparar_com_manual(resultados, manual_csv)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Resolve o mesmo modelo do algoritmo Simplex com um solver de "
            "referencia para validar a implementacao manual."
        )
    )
    parser.add_argument(
        "entrada",
        nargs="?",
        default="apps/base_ref_M1_v2_amostra.csv",
        help="Arquivo CSV de entrada.",
    )
    parser.add_argument(
        "-o",
        "--saida",
        default="resultado_solver_referencia.csv",
        help="Arquivo CSV de saida.",
    )
    parser.add_argument(
        "--manual-csv",
        default=None,
        help="CSV gerado pelo Simplex manual para comparar os limites.",
    )
    parser.add_argument(
        "--sem-fallback",
        action="store_true",
        help="Falha se SciPy/HiGHS nao estiver instalado.",
    )
    args = parser.parse_args()

    processar(
        args.entrada,
        args.saida,
        manual_csv=args.manual_csv,
        permitir_fallback=not args.sem_fallback,
    )


if __name__ == "__main__":
    main()
