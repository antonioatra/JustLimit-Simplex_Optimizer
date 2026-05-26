"""Utilitários de restrições: elegibilidade, limites superiores, bases, pós-processamento."""

import numpy as np

RHO_INADIMPLENCIA: float = 0.25
LIMITE_MINIMO: float = 200.0
LIMITE_MAXIMO: float = 25_000.0
MULTIPLO_LIMITE: float = 50.0


def calcular_mascara_elegivel(
    flag_filtros: np.ndarray,
    delta_capacidade_pagamento: np.ndarray,
) -> np.ndarray:
    return (flag_filtros == 0) & (delta_capacidade_pagamento > 0)


def _multiplicador_risco(pd_produto: np.ndarray) -> np.ndarray:
    return np.where(pd_produto <= 0.30, 3.0, np.where(pd_produto <= 0.45, 2.0, 1.0))


def calcular_limites_superiores(
    delta_capacidade_pagamento: np.ndarray,
    pd_produto: np.ndarray,
) -> np.ndarray:
    """Limite superior individual u_i = min(delta_cap * mult_risco, LIMITE_MAXIMO).

    Assume que as entradas já foram filtradas para clientes elegíveis.
    """
    mult = _multiplicador_risco(pd_produto)
    u = np.minimum(np.maximum(delta_capacidade_pagamento * mult, 0.0), LIMITE_MAXIMO)
    return u


def calcular_bases(
    flag_contrato: np.ndarray,
    over30mob3: np.ndarray,
    limite_ofertado: np.ndarray,
) -> dict:
    """Calcula base_inad_fisica e base_inad_financeira a partir de contratos históricos.

    over30mob3 e limite_ofertado podem conter NaN; tratados como 0.
    """
    mascara = flag_contrato == 1
    if not mascara.any():
        raise ValueError(
            "Nenhum cliente com flag_contrato=1; não é possível calcular as bases históricas."
        )

    o30 = np.where(np.isnan(over30mob3.astype(float)), 0.0, over30mob3.astype(float))
    lim = np.where(np.isnan(limite_ofertado.astype(float)), 0.0, limite_ofertado.astype(float))

    o30_c = o30[mascara]
    lim_c = lim[mascara]

    base_inad_fisica = float(o30_c.mean())

    volume_concedido = float(lim_c.sum())
    if volume_concedido <= 0:
        raise ValueError(
            "A soma de limite_ofertado para contratos deve ser > 0 para calcular base_inad_financeira."
        )

    base_inad_financeira = float((o30_c * lim_c).sum() / volume_concedido)

    return {
        "base_inad_fisica": base_inad_fisica,
        "base_inad_financeira": base_inad_financeira,
        "n_contratos": int(mascara.sum()),
        "volume_concedido": volume_concedido,
    }


def pos_processar_limites(l_continuo: np.ndarray) -> np.ndarray:
    """Arredonda para o múltiplo de R$50 mais próximo; define como 0 se abaixo do mínimo de R$200."""
    l = np.maximum(l_continuo, 0.0)
    l = np.floor(l / MULTIPLO_LIMITE) * MULTIPLO_LIMITE
    return np.where(l < LIMITE_MINIMO, 0.0, l)


def calcular_inadimplencia_fisica(
    pd_produto: np.ndarray,
    l_final: np.ndarray,
    rho: float,
) -> float:
    """Taxa de inadimplência física: rho * média(PD_i) entre clientes aprovados."""
    aprovados = l_final >= LIMITE_MINIMO
    if not aprovados.any():
        return 0.0
    return float(rho * pd_produto[aprovados].mean())
