import csv
import math
import os
import sys


# Parametros do problema
TAXA_UTILIZACAO = 0.75
TAXA_INTERCHANGE = 0.0175
LGD = 0.80
LIMITE_MINIMO = 200
LIMITE_MAXIMO = 25000
MULTIPLO_LIMITE = 50
VOLUME_TOTAL_MAXIMO = 10000
RISCO_FINANCEIRO_MAXIMO = 0.40
QTD_CLIENTES = 5


COLUNAS = [
    "safra_ref_uso",
    "score_interno",
    "pd_produto",
    "score_generico_1",
    "score_generico_2",
    "capacidade_pagamento",
    "delta_capacidade_pagamento",
    "flag_filtros",
    "score_propensao_contrato",
    "score_credito_cross",
    "renda_estimada",
    "fx_idade",
    "limite_ofertado",
    "flag_contrato",
    "flag_ativacao",
    "over30mob3",
    "token",
]


def para_float(valor):
    if valor is None or str(valor).strip() == "":
        return 0.0
    return float(valor)


def para_int(valor):
    if valor is None or str(valor).strip() == "":
        return 0
    return int(float(valor))


def achar_arquivo(caminho):
    if os.path.exists(caminho):
        return caminho

    pasta_apps = os.path.dirname(os.path.abspath(__file__))
    caminho_dentro_apps = os.path.join(pasta_apps, caminho)

    if os.path.exists(caminho_dentro_apps):
        return caminho_dentro_apps

    return caminho


def ler_clientes(caminho):
    clientes = []

    with open(caminho, "r", encoding="utf-8", newline="") as arquivo:
        leitor = csv.DictReader(arquivo)

        for coluna in COLUNAS:
            if coluna not in leitor.fieldnames:
                raise ValueError(f"Coluna faltando no CSV: {coluna}")

        for linha in leitor:
            cliente = dict(linha)

            cliente["score_interno"] = para_int(cliente["score_interno"])
            cliente["pd_produto"] = para_float(cliente["pd_produto"])
            cliente["score_generico_1"] = para_int(cliente["score_generico_1"])
            cliente["score_generico_2"] = para_int(cliente["score_generico_2"])
            cliente["capacidade_pagamento"] = para_float(
                cliente["capacidade_pagamento"]
            )
            cliente["delta_capacidade_pagamento"] = para_float(
                cliente["delta_capacidade_pagamento"]
            )
            cliente["flag_filtros"] = para_int(cliente["flag_filtros"])
            cliente["score_propensao_contrato"] = para_float(
                cliente["score_propensao_contrato"]
            )
            cliente["score_credito_cross"] = para_int(cliente["score_credito_cross"])
            cliente["renda_estimada"] = para_float(cliente["renda_estimada"])
            cliente["limite_ofertado"] = para_float(cliente["limite_ofertado"])
            cliente["flag_contrato"] = para_int(cliente["flag_contrato"])
            cliente["flag_ativacao"] = para_int(cliente["flag_ativacao"])
            cliente["over30mob3"] = para_int(cliente["over30mob3"])
            cliente["token"] = str(cliente["token"])

            clientes.append(cliente)

    return clientes


def cliente_elegivel(cliente):
    if cliente["flag_filtros"] == 1:
        return False

    if cliente["delta_capacidade_pagamento"] <= 0:
        return False

    return True


def motivo_reprovacao(cliente):
    if cliente["flag_filtros"] == 1:
        return "Reprovado por filtro de negocio"

    if cliente["delta_capacidade_pagamento"] <= 0:
        return "Reprovado por capacidade de pagamento insuficiente"

    return "Elegivel"


def escolher_5_clientes(clientes):
    escolhidos = []
    indices_usados = []

    # Primeiro pego os 5 primeiros elegiveis
    for i, cliente in enumerate(clientes):
        if cliente_elegivel(cliente):
            escolhidos.append(cliente)
            indices_usados.append(i)

        if len(escolhidos) == QTD_CLIENTES:
            return escolhidos

    # Se nao tiver 5 elegiveis, completo com os proximos registros
    for i, cliente in enumerate(clientes):
        if i in indices_usados:
            continue

        escolhidos.append(cliente)

        if len(escolhidos) == QTD_CLIENTES:
            return escolhidos

    return escolhidos


def normalizar_propensao(clientes):
    scores = [cliente["score_propensao_contrato"] for cliente in clientes]
    menor = min(scores)
    maior = max(scores)

    for cliente in clientes:
        if maior == menor:
            cliente["p_contrato"] = 1.0
        else:
            cliente["p_contrato"] = (
                cliente["score_propensao_contrato"] - menor
            ) / (maior - menor)


def multiplicador_risco(pd_produto):
    if pd_produto <= 0.30:
        return 3.0
    elif pd_produto <= 0.45:
        return 2.0
    else:
        return 1.0


def montar_modelo(clientes):
    A = []
    b = []
    c = []
    n = len(clientes)

    for i, cliente in enumerate(clientes):
        mult = multiplicador_risco(cliente["pd_produto"])
        cliente["multiplicador_risco"] = mult

        if cliente_elegivel(cliente):
            limite_superior = cliente["delta_capacidade_pagamento"] * mult
            limite_superior = min(limite_superior, LIMITE_MAXIMO)
        else:
            limite_superior = 0.0

        cliente["limite_superior"] = limite_superior
        cliente["status_pre_filtro"] = motivo_reprovacao(cliente)

        receita_por_real = TAXA_UTILIZACAO * TAXA_INTERCHANGE
        perda_por_real = cliente["pd_produto"] * LGD
        coef_objetivo = cliente["p_contrato"] * (receita_por_real - perda_por_real)
        cliente["coef_objetivo"] = coef_objetivo

        # Restricao individual: Li <= limite_superior_i
        linha = [0.0] * n
        linha[i] = 1.0
        A.append(linha)
        b.append(limite_superior)

        c.append(coef_objetivo)

    # Restricao global de volume: L1 + L2 + ... + L5 <= VOLUME_TOTAL_MAXIMO
    A.append([1.0] * n)
    b.append(float(VOLUME_TOTAL_MAXIMO))

    # Restricao de risco: soma((PD_i - risco_maximo) * Li) <= 0
    linha_risco = []
    for cliente in clientes:
        linha_risco.append(cliente["pd_produto"] - RISCO_FINANCEIRO_MAXIMO)

    A.append(linha_risco)
    b.append(0.0)

    return A, b, c


def imprimir_modelo(clientes, A, b, c):
    print("\nMODELO MONTADO")
    print("-" * 60)
    print("Variaveis: L1, L2, L3, L4, L5")

    print("\nFuncao objetivo:")
    partes = []
    for i, coef in enumerate(c):
        partes.append(f"({coef:.6f})*L{i + 1}")
    print("max Z = " + " + ".join(partes))

    print("\nClientes escolhidos:")
    for i, cliente in enumerate(clientes):
        print(
            f"L{i + 1} | token={cliente['token']} | "
            f"pd={cliente['pd_produto']:.3f} | "
            f"p_contrato={cliente['p_contrato']:.3f} | "
            f"limite_superior={cliente['limite_superior']:.2f}"
        )

    print("\nRestricoes individuais:")
    for i, cliente in enumerate(clientes):
        print(f"L{i + 1} <= {cliente['limite_superior']:.2f}")

    print("\nRestricao de volume:")
    print("L1 + L2 + L3 + L4 + L5 <= " + str(VOLUME_TOTAL_MAXIMO))

    print("\nRestricao de risco financeiro:")
    partes = []
    for i, cliente in enumerate(clientes):
        coef = cliente["pd_produto"] - RISCO_FINANCEIRO_MAXIMO
        partes.append(f"({coef:.6f})*L{i + 1}")
    print(" + ".join(partes) + " <= 0")

    print("\nMatriz A:")
    for linha in A:
        print(linha)
    print("b =", b)
    print("c =", c)


# ================================================================
# DAQUI PARA BAIXO E A PARTE DO SIMPLEX
# ================================================================


def montar_tableau(A, b, c):
    # TODO SIMPLEX:
    # Montar o tableau inicial.
    # Precisa colocar as restricoes A, o vetor b e as variaveis de folga.
    # A ultima linha deve ser a funcao objetivo com os coeficientes negativos de c.
    raise NotImplementedError("Simplex ainda nao implementado: montar_tableau")


def encontrar_coluna_pivo(tableau):
    # TODO SIMPLEX:
    # Procurar na ultima linha do tableau o coeficiente mais negativo.
    # Essa coluna sera a coluna pivo.
    # Se nao tiver valor negativo, o Simplex terminou.
    raise NotImplementedError("Simplex ainda nao implementado: coluna pivo")


def encontrar_linha_pivo(tableau, coluna_pivo):
    # TODO SIMPLEX:
    # Fazer o teste da razao minima.
    # Para cada linha, dividir o lado direito pelo valor positivo da coluna pivo.
    # A menor razao define a linha pivo.
    raise NotImplementedError("Simplex ainda nao implementado: linha pivo")


def pivotear(tableau, linha_pivo, coluna_pivo):
    # TODO SIMPLEX:
    # Dividir a linha pivo pelo elemento pivo.
    # Depois zerar os outros valores da coluna pivo usando operacoes de linha.
    raise NotImplementedError("Simplex ainda nao implementado: pivoteamento")


def extrair_solucao(tableau, qtd_variaveis):
    # TODO SIMPLEX:
    # Depois do tableau final, descobrir quanto vale L1, L2, L3, L4 e L5.
    # Se a coluna for basica, pega o valor da ultima coluna.
    # Se nao for basica, o valor da variavel e zero.
    raise NotImplementedError("Simplex ainda nao implementado: extrair solucao")


def simplex(A, b, c):
    # TODO SIMPLEX:
    # Fluxo esperado:
    # 1. montar_tableau(A, b, c)
    # 2. enquanto existir coluna pivo:
    #    - encontrar coluna pivo
    #    - encontrar linha pivo
    #    - pivotear
    # 3. extrair solucao
    # 4. retornar solucao, valor_otimo e quantidade de iteracoes
    raise NotImplementedError("Simplex ainda nao implementado")


def arredondar_50(valor):
    return math.floor(valor / MULTIPLO_LIMITE) * MULTIPLO_LIMITE


def finalizar_resultados(clientes, solucao):
    resultados = []

    for cliente, limite_continuo in zip(clientes, solucao):
        limite_continuo = max(0.0, limite_continuo)
        limite_final = arredondar_50(limite_continuo)

        if limite_final < LIMITE_MINIMO:
            limite_final = 0.0

        if not cliente_elegivel(cliente):
            limite_final = 0.0

        receita = (
            limite_final
            * cliente["p_contrato"]
            * TAXA_UTILIZACAO
            * TAXA_INTERCHANGE
        )
        perda = limite_final * cliente["p_contrato"] * cliente["pd_produto"] * LGD
        resultado = receita - perda

        if limite_final >= LIMITE_MINIMO:
            status = "Aprovado"
        else:
            status = cliente["status_pre_filtro"]
            if status == "Elegivel":
                status = "Reprovado por limite abaixo do minimo"

        resultados.append(
            {
                "cliente": cliente,
                "limite_continuo": limite_continuo,
                "limite_final": limite_final,
                "receita": receita,
                "perda": perda,
                "resultado": resultado,
                "status": status,
            }
        )

    return resultados


def salvar_resultados(resultados, caminho_saida):
    colunas_saida = COLUNAS + [
        "p_contrato",
        "limite_superior",
        "coef_objetivo",
        "limite_continuo",
        "limite_final",
        "receita",
        "perda",
        "resultado",
        "status",
    ]

    with open(caminho_saida, "w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=colunas_saida)
        escritor.writeheader()

        for item in resultados:
            cliente = item["cliente"]
            linha = {}

            for coluna in COLUNAS:
                linha[coluna] = cliente[coluna]

            linha["p_contrato"] = round(cliente["p_contrato"], 6)
            linha["limite_superior"] = round(cliente["limite_superior"], 2)
            linha["coef_objetivo"] = round(cliente["coef_objetivo"], 6)
            linha["limite_continuo"] = round(item["limite_continuo"], 2)
            linha["limite_final"] = round(item["limite_final"], 2)
            linha["receita"] = round(item["receita"], 2)
            linha["perda"] = round(item["perda"], 2)
            linha["resultado"] = round(item["resultado"], 2)
            linha["status"] = item["status"]

            escritor.writerow(linha)


def main():
    entrada = "algoritmo_simples/clientes_exemplo.csv"
    saida = "resultado_algoritmo_simplex.csv"

    if len(sys.argv) >= 2:
        entrada = sys.argv[1]

    if len(sys.argv) >= 3:
        saida = sys.argv[2]

    entrada = achar_arquivo(entrada)

    clientes = ler_clientes(entrada)
    clientes = escolher_5_clientes(clientes)
    normalizar_propensao(clientes)

    A, b, c = montar_modelo(clientes)
    imprimir_modelo(clientes, A, b, c)

    try:
        solucao, valor_otimo, iteracoes = simplex(A, b, c)
    except NotImplementedError:
        print("\nSIMPLEX PENDENTE")
        print("Minha parte ja monta os clientes, a funcao objetivo e as restricoes.")
        print("O colega deve completar as funcoes marcadas com TODO SIMPLEX.")
        return

    resultados = finalizar_resultados(clientes, solucao)
    salvar_resultados(resultados, saida)

    print("\nRESULTADO")
    print("Valor otimo:", valor_otimo)
    print("Iteracoes:", iteracoes)
    print("Arquivo salvo em:", saida)


if __name__ == "__main__":
    main()
