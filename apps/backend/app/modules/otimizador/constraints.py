"""Restrições do PL de crédito: elegibilidade, limites, baselines e pós-processamento.

O que este arquivo faz
----------------------
Define todas as regras que restringem quais clientes podem receber crédito
e quanto podem receber. São as "paredes" do espaço de busca do otimizador.

Estrutura do arquivo
--------------------
1. FUNÇÕES VETORIZADAS (numpy) — usadas pelo pipeline DW no optimization_worker.py
   Operam sobre arrays inteiros, eficientes para N=1M clientes.

2. FUNÇÕES ESCALARES (Python puro) — usadas pelo solver legado MVP em solver.py
   Operam sobre dicionários de cliente individuais, compatíveis com o fluxo REST.

Restrições modeladas
--------------------
R1 — Elegibilidade:
    flag_filtros == 0  AND  delta_capacidade_pagamento > 0
    → Clientes com restrição de negócio ou sem capacidade de pagamento = fora da oferta.

R2 — Limite superior individual:
    L_i ≤ u_i  =  min(delta_cap_i * multiplicador_risco(PD_i), LIMITE_MAXIMO)
    → Cada cliente tem um teto baseado em capacidade de pagamento e risco.

R3 — Inadimplência financeira (restrição do LP mestre):
    Σ (ρ * PD_i - base_inad_fin) * L_i ≤ 0
    → A carteira otimizada não pode ter inadimplência financeira pior que o histórico.

R4 — Inadimplência física (laço externo, não linear):
    ρ * média(PD_i | aprovados) ≤ base_inad_fisica
    → Verificada pós-arredondamento; se violada, aperta R3 e re-resolve.

R5 — Piso e múltiplo operacional (pós-processamento):
    L_i arredondado para múltiplo de R$50; valores < R$200 → L_i = 0 (não ofertado).
"""

import math
from typing import Any, Dict

import numpy as np

# Constantes operacionais — ajustáveis via parâmetros do cenário no fluxo REST
RHO_INADIMPLENCIA: float = 0.25    # Fator de escala PD → over30mob3 (regra de bolso do parceiro)
LIMITE_MINIMO: float = 200.0        # Piso operacional: limites abaixo disso → descartado
LIMITE_MAXIMO: float = 25_000.0     # Teto absoluto por cliente (R$)
MULTIPLO_LIMITE: float = 50.0       # Limites são arredondados para múltiplos de R$50


# SEÇÃO 1: Funções vetorizadas (numpy) — pipeline DW

def calcular_mascara_elegivel(
    flag_filtros: np.ndarray,
    delta_capacidade_pagamento: np.ndarray,
) -> np.ndarray:
    """Retorna máscara booleana: True para clientes elegíveis.

    Um cliente é elegível se:
    - flag_filtros == 0: não tem restrição de negócio (inadimplência em outros produtos,
      renegociação, restrições regulatórias etc.)
    - delta_capacidade_pagamento > 0: tem capacidade de pagamento positiva após descontar
      dívidas em aberto. Valores negativos indicam estresse financeiro atual.

    Parâmetros
    ----------
    flag_filtros : (N,) array int — 0 = sem restrição, 1 = com restrição
    delta_capacidade_pagamento : (N,) array float — capacidade líquida em R$

    Retorno
    -------
    mascara : (N,) array bool — True = elegível
    """
    return (flag_filtros == 0) & (delta_capacidade_pagamento > 0)


def _multiplicador_risco(pd_produto: np.ndarray) -> np.ndarray:
    """Retorna o multiplicador de alavancagem por faixa de PD.

    Clientes de menor risco podem receber limites maiores em relação
    à sua capacidade de pagamento (maior alavancagem permitida).

    Faixas:
        PD ≤ 0.30 → multiplicador 3x (baixo risco)
        PD ≤ 0.45 → multiplicador 2x (médio risco)
        PD > 0.45 → multiplicador 1x (alto risco)
    """
    return np.where(pd_produto <= 0.30, 3.0, np.where(pd_produto <= 0.45, 2.0, 1.0))


def calcular_limites_superiores(
    delta_capacidade_pagamento: np.ndarray,
    pd_produto: np.ndarray,
    limite_maximo: float = LIMITE_MAXIMO,
) -> np.ndarray:
    """Calcula o teto individual u_i para cada cliente elegível.

    u_i = min(delta_cap_i * multiplicador_risco(PD_i), LIMITE_MAXIMO)

    Por que multiplicar a capacidade de pagamento por um fator?
    -----------------------------------------------------------
    A capacidade de pagamento mede o fluxo mensal disponível, mas o limite de
    cartão é um estoque de crédito renovável. Um cliente com R$1.000/mês de
    capacidade pode ter um limite de R$3.000 (3x) sem risco excessivo se tiver
    PD baixa, pois ele usará o crédito de forma responsável. Já um cliente
    de alto risco fica restrito a 1x para minimizar a exposição.

    Parâmetros
    ----------
    delta_capacidade_pagamento : (n,) array dos clientes ELEGÍVEIS (já filtrados)
    pd_produto : (n,) array de PDs dos clientes ELEGÍVEIS
    limite_maximo : teto absoluto por cliente (default: LIMITE_MAXIMO). O fluxo REST
        passa o limite_maximo configurado no cenário.

    Retorno
    -------
    u : (n,) limites superiores individuais em R$ (≥ 0, ≤ LIMITE_MAXIMO)
    """
    mult = _multiplicador_risco(pd_produto)
    return np.minimum(np.maximum(delta_capacidade_pagamento * mult, 0.0), limite_maximo)


def calcular_bases(
    flag_contrato: np.ndarray,
    over30mob3: np.ndarray,
    limite_ofertado: np.ndarray,
) -> dict:
    """Calcula os baselines históricos de inadimplência a partir da carteira atual.

    Os baselines são calculados APENAS sobre clientes que já contrataram
    (flag_contrato == 1), pois só esses têm histórico de pagamento observado.

    Por que esses dois baselines?
    -----------------------------
    - base_inad_fisica: % de clientes inadimplentes na carteira atual.
      É uma taxa de CONTAGEM — mede "quantos" defaultaram.
      Calculada como: média(over30mob3) entre contratos ativos.

    - base_inad_financeira: % do VOLUME de crédito exposto à inadimplência.
      Mede "quanto dinheiro" está em risco.
      Calculada como: Σ(over30mob3 * limite) / Σ(limite) entre contratos ativos.
      Essa métrica pondera mais clientes que receberam limites maiores.

    Exemplo intuitivo:
      Se 10% dos clientes inadimpliram mas eram todos de limite R$200,
      a inad. financeira será menor que 10% (pouco dinheiro em risco).
      Se os mesmos 10% tinham limites de R$20.000, a inad. financeira
      pode ser bem maior que 10% (muito dinheiro em risco).

    Parâmetros
    ----------
    flag_contrato : (N,) int — 1 se o cliente tem contrato ativo
    over30mob3 : (N,) float — 1 se inadimpliu nos primeiros 3 meses, 0 caso contrário
    limite_ofertado : (N,) float — limite concedido ao cliente (R$)

    Retorno
    -------
    dict com:
        "base_inad_fisica"     : float — % médio de inadimplência física
        "base_inad_financeira" : float — % ponderado pelo volume
        "n_contratos"          : int   — número de contratos usados no cálculo
        "volume_concedido"     : float — volume total de crédito dos contratos (R$)

    Raises
    ------
    ValueError se não há nenhum cliente com flag_contrato=1 ou se o volume é zero.
    """
    mascara = flag_contrato == 1
    if not mascara.any():
        raise ValueError(
            "Nenhum cliente com flag_contrato=1; "
            "não é possível calcular as bases históricas de inadimplência."
        )

    # Substitui NaN por 0 (clientes sem registro = não inadimpliram / sem limite)
    o30 = np.where(np.isnan(over30mob3.astype(float)), 0.0, over30mob3.astype(float))
    lim = np.where(np.isnan(limite_ofertado.astype(float)), 0.0, limite_ofertado.astype(float))

    o30_c = o30[mascara]
    lim_c = lim[mascara]

    base_inad_fisica = float(o30_c.mean())

    volume_concedido = float(lim_c.sum())
    if volume_concedido <= 0:
        raise ValueError(
            "A soma de limite_ofertado para contratos deve ser > 0 "
            "para calcular base_inad_financeira."
        )

    base_inad_financeira = float((o30_c * lim_c).sum() / volume_concedido)

    return {
        "base_inad_fisica": base_inad_fisica,
        "base_inad_financeira": base_inad_financeira,
        "n_contratos": int(mascara.sum()),
        "volume_concedido": volume_concedido,
    }


def pos_processar_limites(
    l_continuo: np.ndarray,
    multiplo_limite: float = MULTIPLO_LIMITE,
    limite_minimo: float = LIMITE_MINIMO,
) -> np.ndarray:
    """Converte os limites contínuos do LP em limites operacionais discretos.

    O LP resolve para valores contínuos (ex: R$1.247,83). Essa função aplica:
    1. Clipa negativos para zero (por segurança numérica)
    2. Arredonda para o múltiplo de ``multiplo_limite`` imediatamente INFERIOR
       (ex: com múltiplo R$50, R$1.247 → R$1.200, R$1.250 → R$1.250)
    3. Zera limites abaixo do piso ``limite_minimo`` (descarte operacional)

    O múltiplo e o piso vêm do cenário (default: as constantes R$50/R$200), de modo
    que o grid usado aqui é o MESMO que a checagem de viabilidade valida — senão uma
    solução válida do solver seria reprovada como inviável.

    Por que arredondar para baixo e não para o mais próximo?
    --------------------------------------------------------
    Arredondar para baixo garante que as restrições do LP (tetos individuais,
    volume máximo) continuem satisfeitas após a discretização.
    Arredondar para cima poderia violar o teto u_i ou estourar o orçamento.

    Parâmetros
    ----------
    l_continuo : (n,) array de limites contínuos (saída do solver DW)
    multiplo_limite : passo do grid operacional (R$). Default: MULTIPLO_LIMITE.
    limite_minimo : piso operacional (R$); abaixo dele o limite é zerado.
        Default: LIMITE_MINIMO.

    Retorno
    -------
    (n,) array de limites discretizados (múltiplos de ``multiplo_limite`` ou zero)
    """
    l = np.maximum(l_continuo, 0.0)
    l = np.floor(l / multiplo_limite) * multiplo_limite
    return np.where(l < limite_minimo, 0.0, l)


def calcular_inadimplencia_fisica(
    pd_produto: np.ndarray,
    l_final: np.ndarray,
    rho: float,
) -> float:
    """Calcula a taxa de inadimplência física esperada da carteira pós-processada.

    Apenas clientes APROVADOS (limite ≥ R$200) entram no cálculo.
    A fórmula é: rho * média(PD_i) entre aprovados.

    Por que multiplicar por rho?
    ----------------------------
    O baseline histórico foi calculado com over30mob3 (evento binário observado),
    mas a carteira nova está em escala PD (probabilidade). A regra de bolso do
    parceiro é: over30mob3 ≈ rho * PD, com rho = 0.25. Sem esse fator, a comparação
    seria entre grandezas em escalas diferentes (~4x de diferença).

    Parâmetros
    ----------
    pd_produto : (n,) PDs dos clientes elegíveis (antes de filtrar aprovados)
    l_final : (n,) limites pós-processados (alguns podem ser zero = não aprovados)
    rho : fator de escala (padrão 0.25)

    Retorno
    -------
    float — taxa de inadimplência física. Zero se nenhum cliente foi aprovado.
    """
    aprovados = l_final >= LIMITE_MINIMO
    if not aprovados.any():
        return 0.0
    return float(rho * pd_produto[aprovados].mean())

# SEÇÃO 2: Funções escalares — solver legado MVP (run_solver, baseline de referência)
# Obs.: o fluxo REST usa as funções vetorizadas da Seção 1 via dw_pipeline.run_dw_solver.

def as_float(value: Any) -> float:
    """Converte um valor arbitrário para float, retornando 0.0 se nulo/vazio/NaN."""
    if value is None or str(value).strip() == "":
        return 0.0
    try:
        resultado = float(value)
    except TypeError:
        return 0.0
    return 0.0 if math.isnan(resultado) else resultado


def as_int(value: Any) -> int:
    """Converte um valor arbitrário para int, retornando 0 se nulo/vazio/NaN."""
    if value is None or str(value).strip() == "":
        return 0
    try:
        convertido = float(value)
    except TypeError:
        return 0
    return 0 if math.isnan(convertido) else int(convertido)


def is_client_eligible(client: Dict[str, Any]) -> bool:
    """Verifica se um cliente (dicionário) é elegível para receber crédito.

    Equivalente escalar de calcular_mascara_elegivel(), para uso no solver MVP.
    """
    if as_int(client.get("flag_filtros")) == 1:
        return False
    if as_float(client.get("delta_capacidade_pagamento")) <= 0:
        return False
    return True


def rejection_reason(client: Dict[str, Any]) -> str:
    """Retorna a razão de inelegibilidade ou "Elegivel" se aprovado nos filtros."""
    if as_int(client.get("flag_filtros")) == 1:
        return "Reprovado por filtro de negocio"
    if as_float(client.get("delta_capacidade_pagamento")) <= 0:
        return "Reprovado por capacidade de pagamento insuficiente"
    return "Elegivel"


def risk_multiplier(pd_produto: float) -> float:
    """Versão escalar do multiplicador de risco. Usado pelo solver MVP."""
    if pd_produto <= 0.30:
        return 3.0
    if pd_produto <= 0.45:
        return 2.0
    return 1.0


def max_limit_for_client(client: Dict[str, Any], parameters: Dict[str, Any]) -> float:
    """Calcula o teto individual para um cliente. Retorna 0.0 se inelegível.

    Versão escalar de calcular_limites_superiores(), para uso no solver MVP.
    """
    if not is_client_eligible(client):
        return 0.0
    pd_produto = as_float(client.get("pd_produto"))
    capacidade = as_float(client.get("delta_capacidade_pagamento"))
    limite_maximo = as_float(parameters["limite_maximo"])
    return min(capacidade * risk_multiplier(pd_produto), limite_maximo)


def discretize_limit(value: float, multiple: int) -> float:
    """Arredonda um limite para o múltiplo imediatamente inferior.

    Versão escalar de pos_processar_limites(), para uso no solver MVP.
    """
    if multiple <= 0:
        return value
    return math.floor(value / multiple) * multiple


def apply_minimum_limit(value: float, minimum: float) -> float:
    """Zera o limite se estiver abaixo do piso mínimo. Versão escalar."""
    if value < minimum:
        return 0.0
    return value


def decision(current_limit: float, new_limit: float) -> str:
    """Classifica a mudança de limite em relação ao atual.

    Retorna "AUMENTAR_LIMITE", "REDUZIR_LIMITE" ou "MANTER_LIMITE".
    Usado para montar o campo "decisao" no relatório do solver MVP.
    """
    if new_limit > current_limit:
        return "AUMENTAR_LIMITE"
    if new_limit < current_limit:
        return "REDUZIR_LIMITE"
    return "MANTER_LIMITE"
