#!/usr/bin/env python3
"""Utilitarios para os experimentos do artigo.

Este modulo e usado pelos scripts de recorte, execucao base e sensibilidade.
Ele mantem a logica do otimizador proxima ao fluxo REST, mas expoe precos
sombra do mestre de Dantzig-Wolfe para apoiar a justificativa academica.
"""

from __future__ import annotations

import json
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.modules.otimizador.constraints import (  # noqa: E402
    LIMITE_MINIMO,
    RHO_INADIMPLENCIA,
    calcular_bases,
    calcular_inadimplencia_fisica,
    calcular_limites_superiores,
    calcular_mascara_elegivel,
    pos_processar_limites,
)
from app.modules.otimizador.objective import calcular_c  # noqa: E402
from app.modules.otimizador.solver import simplex_mestre  # noqa: E402


G02_ROOT = Path(__file__).resolve().parents[3]

COLUNAS_OTIMIZADOR = [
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


@dataclass
class ResultadoCenario:
    nome: str
    arquivo: str
    safra: str
    lgd: float
    taxa_uso: float
    taxa_interchange: float
    tempo_medio_meses: int
    limite_maximo: float
    volume_max: float
    rho: float
    n_total: int
    n_elegiveis: int
    n_aprovados: int
    volume_final: float
    valor_lp_continuo: float
    valor_lp_final: float
    inad_fisica_final: float
    base_inad_fisica: float
    base_inad_financeira: float
    rhs_inad_financeira_final: float
    preco_sombra_volume: float
    preco_sombra_risco_financeiro: float
    preco_sombra_convexidade: float
    volume_binding: bool
    risco_financeiro_binding: bool
    risk_lhs_final: float
    n_iteracoes_dw: int
    iteracoes_controle: int
    runtime_seconds: float


def salvar_json(path: Path, dados: Iterable[ResultadoCenario]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = [asdict(item) for item in dados]
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def salvar_csv(path: Path, dados: Iterable[ResultadoCenario]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([asdict(item) for item in dados]).to_csv(path, index=False)


def imprimir_tabela(resultados: list[ResultadoCenario]) -> None:
    colunas = [
        "nome",
        "safra",
        "lgd",
        "volume_max",
        "n_elegiveis",
        "n_aprovados",
        "volume_final",
        "valor_lp_final",
        "inad_fisica_final",
        "preco_sombra_volume",
        "preco_sombra_risco_financeiro",
        "volume_binding",
        "risco_financeiro_binding",
        "n_iteracoes_dw",
        "iteracoes_controle",
    ]
    df = pd.DataFrame([asdict(item) for item in resultados])
    if df.empty:
        print("Nenhum resultado.")
        return
    print(df[colunas].to_string(index=False))


def _caminho_resultado(parquet_path: Path) -> str:
    try:
        return parquet_path.resolve().relative_to(G02_ROOT).as_posix()
    except ValueError:
        return parquet_path.name


def _baselines_com_fallback(
    flag_contrato: np.ndarray,
    over30: np.ndarray,
    limite_ofertado: np.ndarray,
    pd_arr: np.ndarray,
) -> tuple[float, float]:
    """Replica a politica robusta do fluxo REST para baselines ausentes/zero."""
    try:
        bases = calcular_bases(flag_contrato, over30, limite_ofertado)
        base_fisica = float(bases["base_inad_fisica"])
        base_financeira = float(bases["base_inad_financeira"])
    except ValueError:
        base_fisica = 0.0
        base_financeira = 0.0

    if base_financeira <= 0.0:
        pd_max = float(pd_arr.max()) if pd_arr.size else 0.0
        return 1.0, RHO_INADIMPLENCIA * pd_max + 1.0
    return base_fisica, base_financeira


def _resolver_dw_com_duais(
    c: np.ndarray,
    u: np.ndarray,
    coef_risco: np.ndarray,
    volume_max: float,
) -> tuple[np.ndarray, float, int, np.ndarray]:
    """Resolve DW e retorna tambem os precos duais finais do mestre."""
    eps = 1e-8
    max_iteracoes = 100
    n = len(c)

    colunas_mascara: list[np.ndarray] = [np.zeros(n, dtype=bool)]
    colunas_vol: list[float] = [0.0]
    colunas_risco: list[float] = [0.0]
    colunas_obj: list[float] = [0.0]
    b_mestre = np.array([volume_max, 0.0, 1.0], dtype=np.float64)

    lam = np.ones(1, dtype=np.float64)
    valor_otimo = 0.0
    precos_duais = np.zeros(3, dtype=np.float64)
    iteracao = 0

    for iteracao in range(max_iteracoes):
        p = len(colunas_mascara)
        a_mestre = np.zeros((3, p), dtype=np.float64)
        c_mestre = np.zeros(p, dtype=np.float64)
        a_mestre[0] = colunas_vol
        a_mestre[1] = colunas_risco
        a_mestre[2] = 1.0
        c_mestre[:] = colunas_obj

        lam, valor_otimo, precos_duais = simplex_mestre(a_mestre, b_mestre, c_mestre)

        pi_vol = float(precos_duais[0])
        pi_risco = float(precos_duais[1])
        sigma = float(precos_duais[2])
        rc_i = c - pi_vol - pi_risco * coef_risco
        mascara = rc_i > 0

        vol = float(u[mascara].sum())
        risco = float((coef_risco[mascara] * u[mascara]).sum())
        obj = float((c[mascara] * u[mascara]).sum())
        rc_col = obj - pi_vol * vol - pi_risco * risco - sigma

        if rc_col <= eps:
            break

        colunas_mascara.append(mascara)
        colunas_vol.append(vol)
        colunas_risco.append(risco)
        colunas_obj.append(obj)
    else:
        raise RuntimeError("DW nao convergiu em 100 iteracoes.")

    solucao = np.zeros(n, dtype=np.float64)
    for p, lam_p in enumerate(lam):
        if lam_p > eps:
            solucao[colunas_mascara[p]] += lam_p * u[colunas_mascara[p]]

    return solucao, float(valor_otimo), iteracao + 1, precos_duais


def executar_cenario(
    nome: str,
    parquet_path: Path,
    lgd: float,
    volume_max: float,
    taxa_uso: float = 0.75,
    taxa_interchange: float = 0.0175,
    tempo_medio_meses: int = 22,
    limite_maximo: float = 25_000.0,
    rho: float = 0.25,
) -> ResultadoCenario:
    inicio = time.perf_counter()
    df = pd.read_parquet(parquet_path, columns=COLUNAS_OTIMIZADOR)
    n_total = len(df)

    pd_arr = df["pd_produto"].fillna(0.0).to_numpy(dtype=np.float64)
    score_arr = df["score_propensao_contrato"].fillna(0.0).to_numpy(dtype=np.float64)
    delta_cap = df["delta_capacidade_pagamento"].fillna(0.0).to_numpy(dtype=np.float64)
    flag_filtros = df["flag_filtros"].fillna(1).to_numpy(dtype=np.int32)
    flag_contrato = df["flag_contrato"].fillna(0).to_numpy(dtype=np.int32)
    over30 = df["over30mob3"].fillna(0.0).to_numpy(dtype=np.float64)
    limite_ofertado = df["limite_ofertado"].fillna(0.0).to_numpy(dtype=np.float64)

    score_min = float(score_arr.min())
    score_max = float(score_arr.max())
    base_fisica, base_financeira = _baselines_com_fallback(
        flag_contrato,
        over30,
        limite_ofertado,
        pd_arr,
    )

    elegiveis = calcular_mascara_elegivel(flag_filtros, delta_cap)
    idx = np.where(elegiveis)[0]
    n_elegiveis = int(idx.size)
    if n_elegiveis == 0:
        return ResultadoCenario(
            nome=nome,
            arquivo=_caminho_resultado(parquet_path),
            safra=str(df["safra_ref_uso"].iloc[0]) if n_total else "",
            lgd=lgd,
            taxa_uso=taxa_uso,
            taxa_interchange=taxa_interchange,
            tempo_medio_meses=tempo_medio_meses,
            limite_maximo=limite_maximo,
            volume_max=volume_max,
            rho=rho,
            n_total=n_total,
            n_elegiveis=0,
            n_aprovados=0,
            volume_final=0.0,
            valor_lp_continuo=0.0,
            valor_lp_final=0.0,
            inad_fisica_final=0.0,
            base_inad_fisica=base_fisica,
            base_inad_financeira=base_financeira,
            rhs_inad_financeira_final=base_financeira,
            preco_sombra_volume=0.0,
            preco_sombra_risco_financeiro=0.0,
            preco_sombra_convexidade=0.0,
            volume_binding=False,
            risco_financeiro_binding=False,
            risk_lhs_final=0.0,
            n_iteracoes_dw=0,
            iteracoes_controle=0,
            runtime_seconds=time.perf_counter() - inicio,
        )

    pd_e = pd_arr[idx]
    receita_unitaria = taxa_uso * taxa_interchange * tempo_medio_meses
    c = calcular_c(
        pd_e,
        score_arr[idx],
        score_min,
        score_max,
        receita_unitaria=receita_unitaria,
        lgd=lgd,
    )
    u = calcular_limites_superiores(delta_cap[idx], pd_e, limite_maximo=limite_maximo)

    passo = min(0.01, base_financeira) if base_financeira > 0 else 0.0
    rhs_fin = base_financeira
    iteracoes_controle = 0
    l_continuo = np.zeros_like(c)
    l_final = np.zeros_like(c)
    valor_continuo = 0.0
    iters_dw = 0
    precos_duais = np.zeros(3, dtype=np.float64)

    while True:
        coef_risco = rho * pd_e - rhs_fin
        l_continuo, valor_continuo, iters_dw, precos_duais = _resolver_dw_com_duais(
            c,
            u,
            coef_risco,
            volume_max,
        )
        l_final = pos_processar_limites(l_continuo)
        inad_fisica = calcular_inadimplencia_fisica(pd_e, l_final, rho)

        if inad_fisica <= base_fisica + 1e-12 or passo == 0.0 or rhs_fin <= 0.0:
            break

        iteracoes_controle += 1
        rhs_fin = max(0.0, rhs_fin - passo)

    coef_risco_final = rho * pd_e - rhs_fin
    volume_final = float(l_final.sum())
    risk_lhs_final = float((coef_risco_final * l_final).sum())
    valor_lp_final = float((c * l_final).sum())
    safra = str(df["safra_ref_uso"].iloc[0]) if n_total else ""

    return ResultadoCenario(
        nome=nome,
        arquivo=_caminho_resultado(parquet_path),
        safra=safra,
        lgd=lgd,
        taxa_uso=taxa_uso,
        taxa_interchange=taxa_interchange,
        tempo_medio_meses=tempo_medio_meses,
        limite_maximo=limite_maximo,
        volume_max=volume_max,
        rho=rho,
        n_total=n_total,
        n_elegiveis=n_elegiveis,
        n_aprovados=int((l_final >= LIMITE_MINIMO).sum()),
        volume_final=volume_final,
        valor_lp_continuo=float(valor_continuo),
        valor_lp_final=valor_lp_final,
        inad_fisica_final=float(calcular_inadimplencia_fisica(pd_e, l_final, rho)),
        base_inad_fisica=base_fisica,
        base_inad_financeira=base_financeira,
        rhs_inad_financeira_final=float(rhs_fin),
        preco_sombra_volume=float(precos_duais[0]),
        preco_sombra_risco_financeiro=float(precos_duais[1]),
        preco_sombra_convexidade=float(precos_duais[2]),
        volume_binding=bool(abs(volume_final - volume_max) <= 50.0),
        risco_financeiro_binding=bool(abs(risk_lhs_final) <= 1e-6),
        risk_lhs_final=risk_lhs_final,
        n_iteracoes_dw=int(iters_dw),
        iteracoes_controle=int(iteracoes_controle),
        runtime_seconds=float(time.perf_counter() - inicio),
    )
