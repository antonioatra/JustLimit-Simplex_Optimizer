"""Particiona clientes elegíveis em blocos para os subproblemas de Dantzig-Wolfe.

Chave do bloco: 'S{bin_score}|R{bin_renda}|{faixa_etaria}'
onde bin_score e bin_renda são índices inteiros em bins de largura fixa / quantis.

Meta: pelo menos 100 clusters populados (combinações de bins com >= 1 cliente).
Grade padrão: 10 bins de score × 5 bins de renda × até 9 categorias de faixa etária = 450 células.
"""

import numpy as np


def _bins_score(score_interno: np.ndarray, n_bins: int = 10) -> np.ndarray:
    minimo, maximo = float(score_interno.min()), float(score_interno.max())
    if minimo == maximo:
        return np.zeros(len(score_interno), dtype=np.int32)
    bordas = np.linspace(minimo, maximo, n_bins + 1)
    bordas[-1] += 1.0  # inclui o valor máximo no último bin
    return (np.digitize(score_interno.astype(float), bordas) - 1).astype(np.int32)


def _bins_renda(renda_estimada: np.ndarray, n_bins: int = 5) -> np.ndarray:
    if len(renda_estimada) == 0:
        return np.array([], dtype=np.int32)
    r = renda_estimada.astype(float)
    r = np.where(np.isnan(r), 0.0, r)
    quantis = np.unique(np.nanquantile(r, np.linspace(0.0, 1.0, n_bins + 1)))
    if len(quantis) < 2:
        return np.zeros(len(renda_estimada), dtype=np.int32)
    quantis[-1] += 1.0
    return (np.digitize(r, quantis) - 1).astype(np.int32)


def construir_ids_cluster(
    score_interno: np.ndarray,
    renda_estimada: np.ndarray,
    fx_idade: np.ndarray,
    bins_score: int = 10,
    bins_renda: int = 5,
) -> np.ndarray:
    """Retorna um cluster_id em string para cada cliente elegível.

    Todas as entradas devem estar alinhadas (mesmo comprimento, já filtradas para clientes elegíveis).
    """
    bs = _bins_score(score_interno, bins_score)
    br = _bins_renda(renda_estimada, bins_renda)
    return np.array(
        [f"S{s}|R{r}|{f}" for s, r, f in zip(bs, br, fx_idade)],
        dtype=object,
    )
