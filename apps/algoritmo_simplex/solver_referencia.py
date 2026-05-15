"""Solver de referencia: resolve o LP via scipy.optimize.linprog (HiGHS).

Serve pra validar restricoes, baselines, funcao objetivo com horizonte T e
pos-processamento contra um solver consolidado.

Fallback: se SciPy nao estiver instalado, enumera vertices do politopo com NumPy.
"""

import argparse
import csv
from itertools import combinations

import numpy as np

from algoritmo_simplex import (
    achar_arquivo,
    calcular_baselines_inadimplencia,
    calcular_score_min_max_global,
    escolher_clientes,
    finalizar_resultados,
    imprimir_modelo,
    imprimir_tabela,
    ler_clientes,
    montar_modelo,
    salvar_resultados,
    resumir_status_console,
)


TOLERANCIA = 1e-7
TEMPO_MEDIO_PERMANENCIA = 22
TAXA_UTILIZACAO = 0.75
TAXA_INTERCHANGE = 0.0175
LGD = 0.80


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


def normalizar_p_contrato_referencia(clientes, score_min, score_max):
    if not clientes:
        return []
    if score_max == score_min:
        return [1.0 for _ in clientes]

    amplitude = score_max - score_min
    return [
        (float(cliente["score_propensao_contrato"]) - score_min) / amplitude
        for cliente in clientes
    ]


def calcular_coeficientes_objetivo_referencia(clientes, score_min, score_max):
    """Funcao objetivo correta da referencia: T*u*r_ic - PD*LGD."""
    receita_unitaria = (
        TEMPO_MEDIO_PERMANENCIA
        * TAXA_UTILIZACAO
        * TAXA_INTERCHANGE
    )
    p_contratos = normalizar_p_contrato_referencia(clientes, score_min, score_max)

    coeficientes = []
    for cliente, p_contrato in zip(clientes, p_contratos):
        pd = float(cliente["pd_produto"])
        retorno_liquido = receita_unitaria - pd * LGD
        coeficientes.append(
            {
                "token": cliente["token"],
                "p_contrato": p_contrato,
                "c_i": p_contrato * retorno_liquido,
            }
        )

    return coeficientes


def montar_modelo_referencia(clientes, score_min, score_max, baselines):
    A, b, _ = montar_modelo(clientes, score_min, score_max, baselines=baselines)
    coeficientes = calcular_coeficientes_objetivo_referencia(
        clientes,
        score_min,
        score_max,
    )
    c = [item["c_i"] for item in coeficientes]

    for cliente, item in zip(clientes, coeficientes):
        cliente["p_contrato"] = item["p_contrato"]
        cliente["coef_objetivo"] = item["c_i"]

    return A, b, c


def finalizar_resultados_referencia(clientes, solucao, baselines):
    resultados = finalizar_resultados(clientes, solucao, baselines=baselines)

    for item in resultados:
        cliente = item["cliente"]
        limite_final = item["limite_final"]
        receita = (
            limite_final
            * cliente["p_contrato"]
            * TEMPO_MEDIO_PERMANENCIA
            * TAXA_UTILIZACAO
            * TAXA_INTERCHANGE
        )
        perda = limite_final * cliente["p_contrato"] * cliente["pd_produto"] * LGD
        item["receita"] = receita
        item["perda"] = perda
        item["resultado"] = receita - perda

    return resultados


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
                "status": linha.get("status", ""),
                "controle_inad_fisica": linha.get("controle_inad_fisica", ""),
                "inad_fis_resultado": float(
                    linha.get("inad_fis_resultado", 0) or 0
                ),
                "inad_fin_base": float(linha.get("inad_fin_base", 0) or 0),
            }

    return limites


def comparar_com_manual(resultados, caminho_manual):
    limites_manual = ler_limites_manual(caminho_manual)

    print("\nCOMPARACAO COM SIMPLEX MANUAL")
    print("-" * 60)

    linhas = []
    maior_diff_continuo = 0.0
    maior_diff_final = 0.0
    divergencias_status = 0
    divergencias_controle = 0

    for item in resultados:
        cliente = item["cliente"]
        token = str(cliente["token"])
        manual = limites_manual.get(token)

        if manual is None:
            linhas.append([token, "-", "-", "-", "-", "-", "sem manual", "-"])
            continue

        diff_continuo = item["limite_continuo"] - manual["limite_continuo"]
        diff_final = item["limite_final"] - manual["limite_final"]

        status_ok = item["status"] == manual["status"]
        controle_ok = (
            item["controle_inad_fisica"] == manual["controle_inad_fisica"]
        )

        maior_diff_continuo = max(maior_diff_continuo, abs(diff_continuo))
        maior_diff_final = max(maior_diff_final, abs(diff_final))
        divergencias_status += 0 if status_ok else 1
        divergencias_controle += 0 if controle_ok else 1

        linhas.append(
            [
                token,
                f"{item['limite_continuo']:.2f}",
                f"{manual['limite_continuo']:.2f}",
                f"{diff_continuo:.6f}",
                f"{item['limite_final']:.2f}",
                f"{manual['limite_final']:.2f}",
                "OK" if status_ok else "DIF",
                "OK" if controle_ok else "DIF",
            ]
        )

    imprimir_tabela(
        [
            "Token",
            "Ref cont.",
            "Manual cont.",
            "Diff cont.",
            "Ref final",
            "Manual final",
            "Status",
            "Controle",
        ],
        linhas,
    )

    print(
        f"Resumo: maior diff continuo={maior_diff_continuo:.6f} | "
        f"maior diff final={maior_diff_final:.2f} | "
        f"status divergentes={divergencias_status} | "
        f"controles divergentes={divergencias_controle}"
    )


def imprimir_resultado_referencia(
    resultados,
    valor_otimo,
    nome_solver,
    tentativas_controle,
    baselines,
    saida,
):
    print("\nRESULTADO SOLVER DE REFERENCIA")
    print("-" * 60)
    aprovados = [
        item
        for item in resultados
        if item["limite_final"] > 0
    ]
    volume_final = sum(item["limite_final"] for item in resultados)
    inad_fis = resultados[0]["inad_fis_resultado"] if resultados else 0.0
    controle = resultados[0]["controle_inad_fisica"] if resultados else "Aprovado"

    print(f"Solver: {nome_solver}")
    print(f"Valor otimo continuo: {valor_otimo:.8f}")
    print(f"Tentativas controle fisico: {tentativas_controle}")
    print(f"Clientes aprovados: {len(aprovados)}/{len(resultados)}")
    print(f"Volume final aprovado: {volume_final:.2f}")
    print(
        f"Inadimplencia fisica: {inad_fis:.6f} <= "
        f"{baselines['inad_fis_base']:.6f} ({controle})"
    )
    print(f"Arquivo salvo em: {saida}")

    linhas = []
    for indice, item in enumerate(resultados, 1):
        cliente = item["cliente"]
        linhas.append(
            [
                f"L{indice}",
                cliente["token"],
                f"{item['limite_continuo']:.2f}",
                f"{item['limite_final']:.2f}",
                f"{item['resultado']:.2f}",
                resumir_status_console(item["status"]),
            ]
        )

    print("\nLimites finais:")
    imprimir_tabela(
        ["Var", "Token", "Continuo", "Final", "Resultado", "Status"],
        linhas,
        alinhamentos=["<", ">", ">", ">", ">", "<"],
    )


def resolver_referencia_com_controle_inadimplencia_fisica(
    clientes,
    score_min,
    score_max,
    baselines,
    permitir_fallback=True,
):
    """Resolve com o mesmo controle fisico do Simplex manual."""
    inad_fin_inicial = baselines["inad_fin_base"]
    passo = min(0.01, inad_fin_inicial) if inad_fin_inicial > 0 else 0.0
    tentativa = 0
    inad_fin_atual = inad_fin_inicial

    while True:
        baselines_tentativa = dict(baselines)
        baselines_tentativa["inad_fin_base"] = inad_fin_atual

        A, b, c = montar_modelo_referencia(
            clientes,
            score_min,
            score_max,
            baselines=baselines_tentativa,
        )
        solucao, valor_otimo, nome_solver = resolver_referencia(
            A,
            b,
            c,
            permitir_fallback=permitir_fallback,
        )
        resultados = finalizar_resultados_referencia(
            clientes,
            solucao,
            baselines_tentativa,
        )
        controle_ok = all(
            item["controle_inad_fisica"] == "Aprovado"
            for item in resultados
        )

        if controle_ok or passo == 0.0 or inad_fin_atual == 0.0:
            return (
                A,
                b,
                c,
                solucao,
                valor_otimo,
                nome_solver,
                resultados,
                baselines_tentativa,
                tentativa,
            )

        tentativa += 1
        inad_fin_atual = max(0.0, inad_fin_atual - passo)


def processar(
    entrada,
    saida,
    manual_csv=None,
    permitir_fallback=True,
    detalhado=False,
):
    entrada = achar_arquivo(entrada)

    clientes_base = ler_clientes(entrada)
    score_min, score_max = calcular_score_min_max_global(clientes_base)
    baselines = calcular_baselines_inadimplencia(clientes_base)
    clientes = escolher_clientes(clientes_base)

    (
        A,
        b,
        c,
        solucao,
        valor_otimo,
        nome_solver,
        resultados,
        baselines_modelo,
        tentativas_controle,
    ) = resolver_referencia_com_controle_inadimplencia_fisica(
        clientes,
        score_min,
        score_max,
        baselines,
        permitir_fallback=permitir_fallback,
    )

    imprimir_modelo(
        clientes,
        A,
        b,
        c,
        baselines=baselines_modelo,
        detalhado=detalhado,
    )
    salvar_resultados(resultados, saida)
    imprimir_resultado_referencia(
        resultados,
        valor_otimo,
        nome_solver,
        tentativas_controle,
        baselines_modelo,
        saida,
    )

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
    parser.add_argument(
        "--detalhado",
        action="store_true",
        help="Imprime matriz A, vetor b e vetor c.",
    )
    args = parser.parse_args()

    processar(
        args.entrada,
        args.saida,
        manual_csv=args.manual_csv,
        permitir_fallback=not args.sem_fallback,
        detalhado=args.detalhado,
    )


if __name__ == "__main__":
    main()
