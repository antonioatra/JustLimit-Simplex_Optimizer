import csv
import math
import os
import sys

import funcao_objetivo


TEMPO_MEDIO_MESES = 22
TAXA_UTILIZACAO = 0.75
TAXA_INTERCHANGE = 0.0175
LGD = 0.80
LIMITE_MINIMO = 200
LIMITE_MAXIMO = 25000
MULTIPLO_LIMITE = 50
VOLUME_TOTAL_MAXIMO = 10000
RHO_INADIMPLENCIA = 0.25
QTD_CLIENTES = 10

PARAMS_FO = {
    "tempo_medio_meses": TEMPO_MEDIO_MESES,
    "taxa_utilizacao": TAXA_UTILIZACAO,
    "taxa_interchange": TAXA_INTERCHANGE,
    "lgd": LGD,
}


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


def valor_vazio(valor):
    return valor is None or str(valor).strip().lower() in {"", "null", "none", "nan"}


def para_float(valor):
    if valor_vazio(valor):
        return 0.0
    return float(valor)


def para_int(valor):
    if valor_vazio(valor):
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


def escolher_clientes(clientes):
    """Estratifica elegiveis por pd_produto e pega QTD_CLIENTES em quantis.

    Se houver menos elegiveis, completa com inelegiveis pra manter o tamanho
    do modelo. Determinismo: ordem por pd_produto + indices arredondados.
    """
    elegiveis = [c for c in clientes if cliente_elegivel(c)]

    if len(elegiveis) >= QTD_CLIENTES:
        ordenados = sorted(elegiveis, key=lambda c: c["pd_produto"])
        indices = [
            round(i * (len(ordenados) - 1) / (QTD_CLIENTES - 1))
            for i in range(QTD_CLIENTES)
        ]
        return [ordenados[i] for i in indices]

    inelegiveis = [c for c in clientes if not cliente_elegivel(c)]
    completar = inelegiveis[: QTD_CLIENTES - len(elegiveis)]
    return list(elegiveis) + completar


def calcular_score_min_max_global(clientes):
    """Min/max do score_propensao_contrato na base inteira de elegiveis.

    Necessario porque a normalizacao de P_contrato e' parametro global da modelagem,
    nao deve ser calculado apenas dentro da amostra selecionada.
    """
    elegiveis = [c for c in clientes if cliente_elegivel(c)]
    if not elegiveis:
        return 0.0, 0.0
    scores = [c["score_propensao_contrato"] for c in elegiveis]
    return min(scores), max(scores)


def multiplicador_risco(pd_produto):
    if pd_produto <= 0.30:
        return 3.0
    elif pd_produto <= 0.45:
        return 2.0
    else:
        return 1.0


def calcular_baselines_inadimplencia(clientes):
    """Calcula baselines historicos em escala over30mob3.

    Restricoes 1 e 2 comparam a carteira otimizada em escala PD convertida por
    rho contra os baselines historicos observados em over30mob3.
    """
    contratos = [c for c in clientes if c["flag_contrato"] == 1]

    if not contratos:
        raise ValueError(
            "Nao ha clientes com flag_contrato = 1 para calcular os baselines "
            "historicos de inadimplencia."
        )

    inad_fis_base = sum(c["over30mob3"] for c in contratos) / len(contratos)

    volume_concedido = sum(c["limite_ofertado"] for c in contratos)
    if volume_concedido <= 0:
        raise ValueError(
            "A soma de limite_ofertado dos clientes contratados deve ser maior "
            "que zero para calcular InadFin_base."
        )

    inad_fin_base = (
        sum(c["over30mob3"] * c["limite_ofertado"] for c in contratos)
        / volume_concedido
    )

    return {
        "inad_fis_base": inad_fis_base,
        "inad_fin_base": inad_fin_base,
        "qtd_contratos": len(contratos),
        "volume_concedido": volume_concedido,
    }


def montar_modelo(clientes, score_min_global, score_max_global, baselines=None):
    """Monta A x <= b, vetor c, e propaga p_contrato/coef_objetivo aos clientes.

    Funcao objetivo delegada ao modulo funcao_objetivo (min/max GLOBAL, params
    centralizados em PARAMS_FO).
    """
    coefs = funcao_objetivo.calcular_coeficientes(
        clientes, score_min_global, score_max_global, params=PARAMS_FO
    )
    c = funcao_objetivo.obter_vetor_c(coefs)

    for cliente, item in zip(clientes, coefs):
        cliente["p_contrato"] = item["p_contrato"]
        cliente["coef_objetivo"] = item["c_i"]

    A = []
    b = []
    n = len(clientes)
    baselines = baselines or calcular_baselines_inadimplencia(clientes)
    inad_fin_base = baselines["inad_fin_base"]

    for i, cliente in enumerate(clientes):
        mult = multiplicador_risco(cliente["pd_produto"])
        cliente["multiplicador_risco"] = mult
        cliente["rho_inadimplencia"] = RHO_INADIMPLENCIA
        cliente["inad_fis_base"] = baselines["inad_fis_base"]
        cliente["inad_fin_base"] = inad_fin_base

        if cliente_elegivel(cliente):
            limite_superior = min(
                cliente["delta_capacidade_pagamento"] * mult, LIMITE_MAXIMO
            )
        else:
            limite_superior = 0.0

        cliente["limite_superior"] = limite_superior
        cliente["status_pre_filtro"] = motivo_reprovacao(cliente)

        linha = [0.0] * n
        linha[i] = 1.0
        A.append(linha)
        b.append(limite_superior)

    A.append([1.0] * n)
    b.append(float(VOLUME_TOTAL_MAXIMO))

    linha_risco = [
        RHO_INADIMPLENCIA * cliente["pd_produto"] - inad_fin_base
        for cliente in clientes
    ]
    A.append(linha_risco)
    b.append(0.0)

    return A, b, c


def imprimir_tabela(cabecalhos, linhas, alinhamentos=None):
    if not linhas:
        return

    if alinhamentos is None:
        alinhamentos = ["<"] + [">"] * (len(cabecalhos) - 1)

    linhas_texto = [[str(valor) for valor in linha] for linha in linhas]
    larguras = [
        max(len(str(cabecalho)), *(len(linha[i]) for linha in linhas_texto))
        for i, cabecalho in enumerate(cabecalhos)
    ]

    def formatar_linha(valores):
        partes = []
        for i, valor in enumerate(valores):
            alinhamento = alinhamentos[i] if i < len(alinhamentos) else ">"
            partes.append(f"{str(valor):{alinhamento}{larguras[i]}}")
        return " | ".join(partes)

    print(formatar_linha(cabecalhos))
    print("-+-".join("-" * largura for largura in larguras))
    for linha in linhas_texto:
        print(formatar_linha(linha))


def imprimir_matrizes(A, b, c):
    print("\nMatriz A e vetor b:")
    rotulos = [f"limite L{i + 1}" for i in range(len(c))]
    rotulos.extend(["volume", "risco_fin"])

    for rotulo, linha, limite in zip(rotulos, A, b):
        valores = " ".join(f"{valor:9.4f}" for valor in linha)
        print(f"{rotulo:<12} | [{valores}] <= {limite:.6f}")

    print("\nVetor c:")
    print(" ".join(f"{valor:9.6f}" for valor in c))


def resumir_status_console(status):
    status_resumidos = {
        "Reprovado por limite abaixo do minimo": "Abaixo minimo",
        "Reprovado por filtro de negocio": "Filtro negocio",
        "Reprovado por capacidade de pagamento insuficiente": "Capacidade insuf.",
    }
    return status_resumidos.get(status, status)


def imprimir_modelo(clientes, A, b, c, baselines=None, detalhado=False):
    print("\nMODELO MONTADO")
    print("-" * 60)
    variaveis = [f"L{i + 1}" for i in range(len(clientes))]
    if baselines is None:
        baselines = calcular_baselines_inadimplencia(clientes)

    print(
        f"Variaveis: {len(clientes)} | Restricoes: {len(A)} | "
        f"Volume maximo: {VOLUME_TOTAL_MAXIMO:.2f}"
    )
    print(
        f"Baseline fisico: {baselines['inad_fis_base']:.6f} | "
        f"Baseline financeiro: {baselines['inad_fin_base']:.6f} | "
        f"rho: {RHO_INADIMPLENCIA:.2f}"
    )

    linhas = []
    for i, cliente in enumerate(clientes):
        coef = RHO_INADIMPLENCIA * cliente["pd_produto"] - baselines["inad_fin_base"]
        linhas.append(
            [
                variaveis[i],
                cliente["token"],
                f"{cliente['pd_produto']:.3f}",
                f"{cliente['p_contrato']:.3f}",
                f"{cliente['limite_superior']:.2f}",
                f"{c[i]:.6f}",
                f"{coef:.6f}",
            ]
        )

    print("\nClientes e coeficientes:")
    imprimir_tabela(
        ["Var", "Token", "PD", "P contrato", "Limite sup.", "Coef. obj.", "Coef. risco"],
        linhas,
    )

    print("\nRestricoes globais:")
    print(f"Volume: soma(Li) <= {VOLUME_TOTAL_MAXIMO:.2f}")
    print("Risco financeiro: soma(Coef. risco_i * Li) <= 0")

    if detalhado:
        imprimir_matrizes(A, b, c)
    else:
        print("\nMatrizes A, b e c ocultas. Use --detalhado para imprimir.")


# ================================================================
# DAQUI PARA BAIXO E A PARTE DO SIMPLEX
# ================================================================


def montar_tableau(A, b, c):
    """Constroi tableau inicial pra max c^T x sujeito a A x <= b, x >= 0.

    Formato (m+1) linhas x (n+m+1) colunas:
        [A | I | b]    m restricoes com variaveis de folga (identidade m x m)
        [-c | 0 | 0]   linha objetivo com coefs negados pra maximizacao
    """
    m = len(A)
    n = len(c)

    tableau = []
    for i, linha_a in enumerate(A):
        linha = list(linha_a)
        for j in range(m):
            linha.append(1.0 if j == i else 0.0)
        linha.append(b[i])
        tableau.append(linha)

    linha_objetivo = [-coef for coef in c] + [0.0] * m + [0.0]
    tableau.append(linha_objetivo)

    return tableau


def encontrar_coluna_pivo(tableau):
    """Indice da coluna com coef mais negativo na linha objetivo (regra de Dantzig).

    Ignora a ultima coluna (RHS). Retorna None se nenhum coef e' negativo,
    indicando otimalidade.
    """
    coefs_objetivo = tableau[-1][:-1]
    mais_negativo = min(coefs_objetivo)
    if mais_negativo >= 0:
        return None
    return coefs_objetivo.index(mais_negativo)


def encontrar_linha_pivo(tableau, coluna_pivo):
    """Indice da linha vencedora no teste da razao minima.

    Considera apenas linhas de restricao com tableau[i][coluna_pivo] > 0
    e escolhe a menor razao b_i / a_i,coluna_pivo. Empate vai pra primeira
    linha encontrada. Retorna None se nenhuma linha qualifica (LP ilimitado).
    """
    linhas_restricao = tableau[:-1]
    melhor_razao = None
    linha_escolhida = None
    for i, linha in enumerate(linhas_restricao):
        if linha[coluna_pivo] <= 0:
            continue
        razao = linha[-1] / linha[coluna_pivo]
        if melhor_razao is None or razao < melhor_razao:
            melhor_razao = razao
            linha_escolhida = i
    return linha_escolhida


def pivotear(tableau, linha_pivo, coluna_pivo):
    """Aplica Gauss-Jordan na coluna pivo. Retorna novo tableau, nao muta entrada.

    Linha pivo e' dividida pelo elemento pivo (que vira 1). Outras linhas tem
    a coluna pivo zerada subtraindo multiplo apropriado da linha pivo.
    """
    pivo = tableau[linha_pivo][coluna_pivo]
    nova_linha_pivo = [valor / pivo for valor in tableau[linha_pivo]]

    novo_tableau = []
    for i, linha in enumerate(tableau):
        if i == linha_pivo:
            novo_tableau.append(nova_linha_pivo)
            continue
        fator = linha[coluna_pivo]
        nova_linha = [linha[j] - fator * nova_linha_pivo[j] for j in range(len(linha))]
        novo_tableau.append(nova_linha)
    return novo_tableau


def extrair_solucao(tableau, qtd_variaveis):
    """Extrai os valores das primeiras qtd_variaveis colunas do tableau final.

    Uma coluna e' basica se for um vetor unitario (exatamente um 1.0 numa linha
    de restricao e zeros nas demais, incluindo linha objetivo). Variaveis nao
    basicas valem zero.
    """
    solucao = [0.0] * qtd_variaveis
    n_restricoes = len(tableau) - 1

    for col in range(qtd_variaveis):
        linha_do_um = None
        eh_basica = True
        for i, linha in enumerate(tableau):
            valor = linha[col]
            if math.isclose(valor, 1.0, abs_tol=1e-9):
                if linha_do_um is not None:
                    eh_basica = False
                    break
                linha_do_um = i
            elif not math.isclose(valor, 0.0, abs_tol=1e-9):
                eh_basica = False
                break

        if eh_basica and linha_do_um is not None and linha_do_um < n_restricoes:
            solucao[col] = tableau[linha_do_um][-1]

    return solucao


def simplex(A, b, c, max_iteracoes=1000):
    """Resolve max c^T x sujeito a A x <= b, x >= 0 pelo metodo Simplex.

    Retorna (solucao, valor_otimo, iteracoes).
    Levanta ValueError se o LP for ilimitado, RuntimeError se nao convergir.
    """
    tableau = montar_tableau(A, b, c)
    iteracoes = 0

    while iteracoes < max_iteracoes:
        coluna_pivo = encontrar_coluna_pivo(tableau)
        if coluna_pivo is None:
            break

        linha_pivo = encontrar_linha_pivo(tableau, coluna_pivo)
        if linha_pivo is None:
            raise ValueError("LP ilimitado: nenhuma linha pivo valida")

        tableau = pivotear(tableau, linha_pivo, coluna_pivo)
        iteracoes += 1

    if iteracoes >= max_iteracoes:
        raise RuntimeError(f"Simplex nao convergiu em {max_iteracoes} iteracoes")

    solucao = extrair_solucao(tableau, len(c))
    valor_otimo = tableau[-1][-1]
    return solucao, valor_otimo, iteracoes


def arredondar_50(valor):
    return math.floor(valor / MULTIPLO_LIMITE) * MULTIPLO_LIMITE


def calcular_inad_fisica_resultado(resultados):
    aprovados = [
        item
        for item in resultados
        if item["limite_final"] >= LIMITE_MINIMO
    ]

    if not aprovados:
        return 0.0

    soma_pd = sum(item["cliente"]["pd_produto"] for item in aprovados)
    return RHO_INADIMPLENCIA * soma_pd / len(aprovados)


def anotar_controle_inadimplencia_fisica(resultados, inad_fis_base):
    inad_fis_resultado = calcular_inad_fisica_resultado(resultados)
    controle_ok = inad_fis_resultado <= inad_fis_base + 1e-12
    status_controle = "Aprovado" if controle_ok else "Reprovado"

    for item in resultados:
        item["inad_fis_resultado"] = inad_fis_resultado
        item["inad_fis_base"] = inad_fis_base
        item["rho_inadimplencia"] = RHO_INADIMPLENCIA
        item["controle_inad_fisica"] = status_controle

    return inad_fis_resultado, controle_ok


def finalizar_resultados(clientes, solucao, baselines=None):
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
            * TEMPO_MEDIO_MESES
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

    if baselines is None:
        baselines = calcular_baselines_inadimplencia(clientes)

    anotar_controle_inadimplencia_fisica(resultados, baselines["inad_fis_base"])
    for item in resultados:
        item["inad_fin_base"] = baselines["inad_fin_base"]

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
        "rho_inadimplencia",
        "inad_fis_resultado",
        "inad_fis_base",
        "inad_fin_base",
        "controle_inad_fisica",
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
            linha["rho_inadimplencia"] = round(item["rho_inadimplencia"], 6)
            linha["inad_fis_resultado"] = round(item["inad_fis_resultado"], 6)
            linha["inad_fis_base"] = round(item["inad_fis_base"], 6)
            linha["inad_fin_base"] = round(item["inad_fin_base"], 6)
            linha["controle_inad_fisica"] = item["controle_inad_fisica"]

            escritor.writerow(linha)


def imprimir_resultado_simplex(
    resultados,
    valor_otimo,
    iteracoes,
    tentativas_controle,
    baselines,
    saida,
):
    print("\nRESULTADO SIMPLEX MANUAL")
    print("-" * 60)

    aprovados = [
        item
        for item in resultados
        if item["limite_final"] >= LIMITE_MINIMO
    ]
    volume_final = sum(item["limite_final"] for item in resultados)
    inad_fis = resultados[0]["inad_fis_resultado"] if resultados else 0.0
    controle = resultados[0]["controle_inad_fisica"] if resultados else "Aprovado"

    print(f"Valor otimo continuo: {valor_otimo:.8f}")
    print(f"Iteracoes: {iteracoes}")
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


def resolver_com_controle_inadimplencia_fisica(
    clientes,
    score_min_global,
    score_max_global,
    baselines,
):
    """Resolve o LP e aperta o baseline financeiro se a fisica estourar."""
    inad_fin_inicial = baselines["inad_fin_base"]
    passo = min(0.01, inad_fin_inicial) if inad_fin_inicial > 0 else 0.0
    tentativa = 0
    inad_fin_atual = inad_fin_inicial

    while True:
        baselines_tentativa = dict(baselines)
        baselines_tentativa["inad_fin_base"] = inad_fin_atual

        A, b, c = montar_modelo(
            clientes,
            score_min_global,
            score_max_global,
            baselines=baselines_tentativa,
        )
        solucao, valor_otimo, iteracoes = simplex(A, b, c)
        resultados = finalizar_resultados(clientes, solucao, baselines_tentativa)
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
                iteracoes,
                resultados,
                baselines_tentativa,
                tentativa,
            )

        tentativa += 1
        inad_fin_atual = max(0.0, inad_fin_atual - passo)


def main():
    pasta_script = os.path.dirname(os.path.abspath(__file__))
    entrada = os.path.normpath(
        os.path.join(pasta_script, os.pardir, "base_ref_M1_v2_amostra.csv")
    )
    saida = "resultado_algoritmo_simplex.csv"

    detalhado = False
    argumentos = []
    for argumento in sys.argv[1:]:
        if argumento == "--detalhado":
            detalhado = True
        else:
            argumentos.append(argumento)

    if len(argumentos) >= 1:
        entrada = argumentos[0]

    if len(argumentos) >= 2:
        saida = argumentos[1]

    entrada = achar_arquivo(entrada)

    clientes_base = ler_clientes(entrada)
    score_min_global, score_max_global = calcular_score_min_max_global(clientes_base)
    clientes = escolher_clientes(clientes_base)
    baselines = calcular_baselines_inadimplencia(clientes_base)

    try:
        (
            A,
            b,
            c,
            solucao,
            valor_otimo,
            iteracoes,
            resultados,
            baselines_modelo,
            tentativas_controle,
        ) = resolver_com_controle_inadimplencia_fisica(
            clientes,
            score_min_global,
            score_max_global,
            baselines,
        )
    except NotImplementedError:
        print("\nSIMPLEX PENDENTE")
        print("Minha parte ja monta os clientes, a funcao objetivo e as restricoes.")
        print("O colega deve completar as funcoes marcadas com TODO SIMPLEX.")
        return

    imprimir_modelo(clientes, A, b, c, baselines_modelo, detalhado=detalhado)
    salvar_resultados(resultados, saida)
    imprimir_resultado_simplex(
        resultados,
        valor_otimo,
        iteracoes,
        tentativas_controle,
        baselines_modelo,
        saida,
    )


if __name__ == "__main__":
    main()
