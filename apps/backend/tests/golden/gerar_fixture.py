"""Gera uma fixture CSV pequena e deterministica para os golden-snapshots.

Sem aleatoriedade real: todos os valores derivam do indice da linha. A fixture
cobre clientes elegiveis e inelegiveis, as 4 faixas de renda, as faixas de risco
Baixo/Medio/Alto e varias safras, com tokens unicos. Roda com:

    uv run python tests/golden/gerar_fixture.py
"""

import csv
from pathlib import Path

GOLDEN_DIR = Path(__file__).resolve().parent
FIXTURE_CSV = GOLDEN_DIR / "fixture.csv"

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

N_LINHAS = 200

SAFRAS = ["M1", "M2", "M3"]
RENDAS = [1500.0, 3500.0, 7500.0, 15000.0]
FX_IDADES = ["18-20", "21-30", "31-45", "46-60"]


def _linha(i: int) -> dict:
    safra = SAFRAS[i % len(SAFRAS)]

    # pd_produto em [0, 0.95] cobrindo Baixo (<0.05), Medio (<0.15) e Alto.
    pd_produto = (i % 20) / 20.0

    # Renda variando pelas 4 faixas (<2k / 2k-5k / 5k-10k / >10k).
    renda = RENDAS[i % 4]

    # Elegibilidade depende de flag_filtros == 0 E delta_capacidade_pagamento > 0.
    # Inelegiveis: 1 em cada 5 via flag_filtros; alguns via delta <= 0.
    flag_filtros = 1 if i % 5 == 0 else 0
    delta = -50.0 if i % 7 == 0 else 100.0 + (i % 13) * 25.0

    capacidade = 800.0 + (i % 17) * 50.0
    score_propensao = 100 + (i % 50) * 10
    limite_ofertado = 200.0 + (i % 10) * 150.0

    # Historico de contratos/ativacoes para os baselines de inadimplencia.
    flag_contrato = 1 if i % 3 == 0 else 0
    flag_ativacao = 1 if i % 4 == 0 else 0
    over30 = 1 if (flag_contrato == 1 and i % 9 == 0) else 0

    return {
        "safra_ref_uso": safra,
        "score_interno": 500 + (i % 30) * 10,
        "pd_produto": round(pd_produto, 4),
        "score_generico_1": 550 + (i % 25) * 8,
        "score_generico_2": 600 + (i % 20) * 7,
        "capacidade_pagamento": round(capacidade, 2),
        "delta_capacidade_pagamento": round(delta, 2),
        "flag_filtros": flag_filtros,
        "score_propensao_contrato": score_propensao,
        "score_credito_cross": 700 + (i % 15) * 12,
        "renda_estimada": round(renda, 2),
        "fx_idade": FX_IDADES[i % len(FX_IDADES)],
        "limite_ofertado": round(limite_ofertado, 2),
        "flag_contrato": flag_contrato,
        "flag_ativacao": flag_ativacao,
        "over30mob3": over30,
        "token": f"t{i:04d}",
    }


def gerar() -> Path:
    linhas = [_linha(i) for i in range(N_LINHAS)]
    with FIXTURE_CSV.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUNAS)
        writer.writeheader()
        writer.writerows(linhas)
    return FIXTURE_CSV


if __name__ == "__main__":
    caminho = gerar()
    print(f"Fixture gerada: {caminho} ({N_LINHAS} linhas)")
