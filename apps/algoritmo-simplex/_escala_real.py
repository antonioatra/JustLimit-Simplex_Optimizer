"""Mede empiricamente o Simplex com perfis REAIS das 3 safras (M1, M2, M3).

Para cada base base_ref_M{1,2,3}_v2.parquet:
  - calcula baselines reais de inadimplencia (funcao do modulo);
  - roda o caso entregue (n=10) e reporta pivos / valor otimo / aprovados;
  - varia QTD_CLIENTES para escalar n com clientes reais (pivos + tempo).
"""
import os, time, statistics, random
import pandas as pd
import algoritmo_simplex as S

RAIZ = os.path.normpath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir))
BASES = ["base_ref_M1_v2.parquet", "base_ref_M2_v2.parquet", "base_ref_M3_v2.parquet"]


def _na(v):
    try:
        if pd.isna(v):
            return None
    except (ValueError, TypeError):
        pass
    return v


def linha_para_cliente(linha):
    c = {col: _na(linha[col]) for col in S.COLUNAS}
    for k in ["score_interno", "score_generico_1", "score_generico_2", "flag_filtros",
              "score_credito_cross", "flag_contrato", "flag_ativacao", "over30mob3"]:
        c[k] = S.para_int(c[k])
    for k in ["pd_produto", "capacidade_pagamento", "delta_capacidade_pagamento",
              "score_propensao_contrato", "renda_estimada", "limite_ofertado"]:
        c[k] = S.para_float(c[k])
    c["token"] = str(c["token"])
    return c


def preparar(nome):
    df = pd.read_parquet(os.path.join(RAIZ, nome))
    contratos = [linha_para_cliente(r) for _, r in df[df["flag_contrato"] == 1].iterrows()]
    baselines = S.calcular_baselines_inadimplencia(contratos)
    eleg = df[(df["flag_filtros"] != 1) & (df["delta_capacidade_pagamento"] > 0)]
    smin = float(eleg["score_propensao_contrato"].min())
    smax = float(eleg["score_propensao_contrato"].max())
    pool = [linha_para_cliente(r) for _, r in eleg.sample(60_000, random_state=7).iterrows()]
    return baselines, smin, smax, pool


def medir(nome):
    baselines, smin, smax, pool = preparar(nome)
    safra = nome.split("_")[2]
    print(f"\n=== {safra} ({nome}) ===")
    print(f"baselines reais: fisico={baselines['inad_fis_base']:.6f} "
          f"financeiro={baselines['inad_fin_base']:.6f} (contratos={baselines['qtd_contratos']})")

    # caso entregue n=10
    S.QTD_CLIENTES = 10
    random.seed(3)
    clientes = S.escolher_clientes(random.sample(pool, 50_000))
    A, b, c = S.montar_modelo(clientes, smin, smax, baselines=baselines)
    sol, opt, it = S.simplex(A, b, c)
    aprov = sum(1 for x in sol if x >= S.LIMITE_MINIMO)
    print(f"n=10 | pivos={it} | valor_otimo={opt:.6f} | aprovados={aprov}/10")

    # escalabilidade
    print(f"{'n':>5} {'m':>5} {'pivos_med':>10} {'pivos_max':>10} {'tempo_ms_med':>13}")
    for n in [10, 50, 100, 200, 400, 800]:
        S.QTD_CLIENTES = n
        reps = 15 if n <= 100 else (8 if n <= 400 else 4)
        pivos, tempos = [], []
        for r in range(reps):
            random.seed(1000 + r)
            amostra = random.sample(pool, min(len(pool), max(n * 50, 2000)))
            clientes = S.escolher_clientes(amostra)
            A, b, c = S.montar_modelo(clientes, smin, smax, baselines=baselines)
            t0 = time.perf_counter()
            try:
                _, _, it = S.simplex(A, b, c)
            except Exception as e:
                print("  erro:", type(e).__name__, e)
                continue
            tempos.append((time.perf_counter() - t0) * 1000)
            pivos.append(it)
        if pivos:
            print(f"{n:>5} {n+2:>5} {statistics.mean(pivos):>10.1f} "
                  f"{max(pivos):>10} {statistics.mean(tempos):>13.3f}")


if __name__ == "__main__":
    for base in BASES:
        medir(base)
