"""Clusterização de clientes elegíveis para o relatório de saída.

IMPORTANTE: Este módulo NÃO é usado dentro do algoritmo Dantzig-Wolfe.
Os clusters servem apenas para o relatório agregado por segmento que é
retornado no output do worker (campo "clusters" do dict de resultado).

Por que clusterizar?
--------------------
A otimização DW trata cada cliente individualmente — o resultado natural é
um limite por cliente. Para o time de políticas, no entanto, é mais útil
ver o resultado resumido por segmento: "clientes jovens de baixa renda com
score médio receberam, em média, R$1.200 de limite e X% foram aprovados."

Dimensões de segmentação
------------------------
Três variáveis formam a chave do cluster (combinação de bins):

1. score_interno: score de crédito interno do banco (discriminativo para risco)
   → dividido em 10 bins de largura igual (score_min até score_max)

2. renda_estimada: renda estimada do cliente (R$)
   → dividida em 5 bins por quantis (cada bin tem ~20% dos clientes)
   → quantis são mais robustos a outliers de renda do que largura fixa

3. fx_idade: faixa etária do cliente (categórica, ex: "18-20", "21-30", etc.)
   → usada diretamente como string

Grade máxima: 10 bins × 5 bins × (até 9 categorias etárias) = até 450 clusters.
Na prática, não todas as células estarão populadas — clusters vazios não aparecem.
O mínimo de 100 clusters populados é garantido pela grade com populações suficientes.

Formato do cluster_id
---------------------
"S{bin_score}|R{bin_renda}|{faixa_etaria}"

Exemplos:
  "S3|R2|21-30"  → score no bin 3, renda no bin 2, idade entre 21 e 30 anos
  "S9|R4|41-50"  → score alto (bin 9), renda alta (bin 4), idade entre 41 e 50
"""

import numpy as np


def _bins_score(score_interno: np.ndarray, n_bins: int = 10) -> np.ndarray:
    """Divide o score interno em n_bins bins de largura igual.

    Se todos os clientes têm o mesmo score (score_min == score_max),
    todos vão para o bin 0 (edge case com poucos clientes).

    Parâmetros
    ----------
    score_interno : (n,) scores do subset de clientes elegíveis
    n_bins : número de bins (padrão 10)

    Retorno
    -------
    (n,) array de inteiros em [0, n_bins-1] — índice do bin de cada cliente
    """
    minimo, maximo = float(score_interno.min()), float(score_interno.max())
    if minimo == maximo:
        return np.zeros(len(score_interno), dtype=np.int32)

    bordas = np.linspace(minimo, maximo, n_bins + 1)
    # +1 na última borda para incluir o cliente com score máximo no último bin
    bordas[-1] += 1.0
    return (np.digitize(score_interno.astype(float), bordas) - 1).astype(np.int32)


def _bins_renda(renda_estimada: np.ndarray, n_bins: int = 5) -> np.ndarray:
    """Divide a renda estimada em n_bins bins por quantis.

    Por que quantis e não largura fixa?
    ------------------------------------
    Renda tem distribuição assimétrica (muitos clientes de baixa renda, poucos de
    renda muito alta). Bins de largura fixa concentrariam quase todos em 1-2 bins.
    Bins por quantis garantem que cada bin tenha aproximadamente o mesmo número
    de clientes, tornando os clusters mais homogêneos em tamanho.

    NaN é substituído por 0 antes do binning (clientes sem informação de renda
    vão para o bin de menor renda, posição conservadora).

    Parâmetros
    ----------
    renda_estimada : (n,) rendas do subset de clientes elegíveis
    n_bins : número de bins (padrão 5)

    Retorno
    -------
    (n,) array de inteiros em [0, n_bins-1]
    """
    if len(renda_estimada) == 0:
        return np.array([], dtype=np.int32)

    r = renda_estimada.astype(float)
    r = np.where(np.isnan(r), 0.0, r)

    # np.unique remove duplicatas dos quantis (caso de distribuição degenerada)
    quantis = np.unique(np.nanquantile(r, np.linspace(0.0, 1.0, n_bins + 1)))
    if len(quantis) < 2:
        # Todos têm a mesma renda → colocar todos no bin 0
        return np.zeros(len(renda_estimada), dtype=np.int32)

    quantis[-1] += 1.0  # Garante que o máximo caia no último bin
    return (np.digitize(r, quantis) - 1).astype(np.int32)


def construir_ids_cluster(
    score_interno: np.ndarray,
    renda_estimada: np.ndarray,
    fx_idade: np.ndarray,
    bins_score: int = 10,
    bins_renda: int = 5,
) -> np.ndarray:
    """Atribui um ID de cluster a cada cliente elegível.

    O ID é a combinação das três dimensões de segmentação: score, renda e faixa etária.
    Clientes no mesmo cluster têm perfil socioeconômico similar e tendem a receber
    limites parecidos — útil para o relatório de segmentos do time de políticas.

    Esta função é chamada DEPOIS do DW (não interfere na otimização).
    Os IDs de cluster NÃO entram no LP — são apenas para relatório.

    Parâmetros
    ----------
    score_interno : (n,) score de crédito interno dos clientes elegíveis
    renda_estimada : (n,) renda estimada em R$ dos clientes elegíveis
    fx_idade : (n,) faixa etária como string (ex: "21-30", "31-40")
    bins_score : número de bins de score (padrão 10)
    bins_renda : número de bins de renda por quantis (padrão 5)

    Retorno
    -------
    (n,) array de strings com o ID de cluster de cada cliente.
    Exemplo de valores: "S3|R2|21-30", "S7|R4|41-50", etc.

    Nota: todos os arrays de entrada devem ter o mesmo comprimento e
    estar alinhados (mesmo índice = mesmo cliente).
    """
    bs = _bins_score(score_interno, bins_score)
    br = _bins_renda(renda_estimada, bins_renda)
    return np.array(
        [f"S{s}|R{r}|{f}" for s, r, f in zip(bs, br, fx_idade)],
        dtype=object,
    )
