"""Funcao objetivo do Simplex: c_i = P_contrato_i * (T * u * r_ic - PD_i * LGD).

Pre-requisito: input ja filtrado (flag_filtros=0, delta_capacidade_pagamento>0).
"""

PARAMS_DEFAULT = {
    "tempo_medio_meses": 22,
    "taxa_utilizacao": 0.75,
    "taxa_interchange": 0.0175,
    "lgd": 0.80,
}


def normalizar_p_contrato(clientes, score_min, score_max):
    """Normaliza score_propensao_contrato em [0, 1] usando min/max globais.

    Retorna 1.0 pra todos se score_max == score_min.
    """
    if not clientes:
        return []
    if score_max == score_min:
        return [1.0 for _ in clientes]
    amplitude = score_max - score_min
    return [
        (float(c["score_propensao_contrato"]) - score_min) / amplitude for c in clientes
    ]


def calcular_coeficientes(clientes, score_min, score_max, params=None):
    """Calcula c_i = P_contrato_i * (T * u * r_ic - PD_i * LGD) por cliente.

    Retorna lista de dicts {token, p_contrato, c_i}, mesma ordem do input.
    params: {tempo_medio_meses, taxa_utilizacao, taxa_interchange, lgd};
    faltantes caem em PARAMS_DEFAULT. O fator T (tempo medio de permanencia
    no produto, em meses) acumula a receita de interchange no mesmo horizonte
    da PD ever-default usada na perda esperada.
    """
    config = {**PARAMS_DEFAULT, **(params or {})}
    receita_unitaria = (
        config["tempo_medio_meses"]
        * config["taxa_utilizacao"]
        * config["taxa_interchange"]
    )
    lgd = config["lgd"]
    p_contratos = normalizar_p_contrato(clientes, score_min, score_max)

    coeficientes = []
    for cli, pc in zip(clientes, p_contratos):
        pd = float(cli["pd_produto"])
        retorno_liquido = receita_unitaria - pd * lgd
        coeficientes.append(
            {
                "token": cli["token"],
                "p_contrato": pc,
                "c_i": pc * retorno_liquido,
            }
        )
    return coeficientes


def obter_vetor_c(coeficientes):
    """Extrai a lista flat de c_i pra alimentar o tableau do Simplex."""
    return [item["c_i"] for item in coeficientes]


def calcular_z(coeficientes, limites):
    """Z = sum(c_i * L_i). Levanta ValueError se tamanhos divergirem."""
    if len(coeficientes) != len(limites):
        raise ValueError(
            f"Tamanhos divergem: {len(coeficientes)} coefs vs {len(limites)} limites"
        )
    return sum(item["c_i"] * l for item, l in zip(coeficientes, limites))
