# Módulo Otimizador

Este documento descreve a arquitetura, os algoritmos e o fluxo de execução do módulo
`app/modules/otimizador`. Ele foi escrito para ser acessível tanto para engenheiros
de software quanto para pessoas sem experiência em otimização matemática.

---

## 1. O que o otimizador faz (para quem não conhece matemática)

Imagine que o banco tem milhões de clientes e precisa decidir, para cada um:
**qual limite de crédito pré-aprovado oferecer?**

Dar limite muito baixo → cliente não usa → banco não ganha.
Dar limite muito alto → cliente pode não pagar → banco perde dinheiro.

O otimizador encontra **o melhor limite para cada cliente ao mesmo tempo**, levando em conta:
- A probabilidade de cada cliente pagar (PD — probabilidade de inadimplência)
- A propensão de cada cliente de aceitar a oferta (score_propensao_contrato)
- A capacidade de pagamento de cada cliente
- O orçamento total de crédito disponível
- Metas de inadimplência da carteira como um todo

**Objetivo:** maximizar a receita esperada da carteira inteira respeitando as restrições.

---

## 2. Motivação para a Decomposição de Dantzig-Wolfe

O problema é formalmente um **Programa Linear (LP)**:

```
max   Σ_i  L_i * c_i
s.t.  Σ_i  L_i              ≤  V_max        (orçamento total)
      Σ_i  (ρ*PD_i - b) * L_i  ≤  0         (inadimplência financeira)
           0  ≤  L_i  ≤  u_i               (teto por cliente)
```

onde `L_i` é o limite a conceder ao cliente `i`, e `c_i` é o lucro esperado por R$1 de limite.

Para 1 milhão de clientes, o LP tem 1 milhão de variáveis. Resolver diretamente com
Simplex seria inviável: o tableau teria ~1M × 1M células (≈ 8 TB de memória).

A **Decomposição de Dantzig-Wolfe** resolve isso: em vez de 1M variáveis `L_i`,
trabalha com poucas "propostas de carteira" (colunas λ_p). Na prática, **2-10 colunas
bastam para convergir ao ótimo** — o LP mestre fica com apenas 3 restrições × 10 colunas.

---

## 3. Arquitetura do módulo

```
app/modules/otimizador/
│
├── solver.py          → Simplex numpy (algoritmo do PL mestre) + solver MVP legado
├── objective.py       → Coeficientes c_i da função objetivo
├── constraints.py     → Elegibilidade, tetos, baselines, pós-processamento
├── dantzig_wolfe.py   → Geração de colunas DW (loop mestre ↔ subproblema)
├── dw_pipeline.py     → Otimizador exato no fluxo REST (run_dw_solver) + laço de controle físico
├── clustering.py      → Segmentação por score × renda × idade (só para relatório)
│
├── router.py          → Endpoints REST: POST /otimizacoes, GET, cancel, retry
├── schemas.py         → Validação de entrada/saída (Pydantic)
├── service.py         → Lógica de negócio do fluxo REST
├── repository.py      → Acesso ao banco de dados (OptimizationRun, Logs, Errors)
├── models.py          → Modelos SQLAlchemy (tabelas do banco)
├── jobs.py            → Enfileiramento da task Celery
└── consumers.py       → Ponte entre worker Celery e service.py

app/workers/
└── optimization_worker.py  → Task Celery: dois caminhos (DW via Parquet / REST via DB)
```

---

## 4. Dois caminhos de execução

### Caminho 1: REST API (via banco de dados)

```
POST /otimizacoes
  → router.py
  → service.py        cria OptimizationRun, enfileira Celery
  → jobs.py           process_simulation_requested.delay(payload)
  → optimization_worker.py  (payload sem "file_path" → delega ao consumers.py)
  → consumers.py      abre sessão DB
  → service.py        process_requested_simulation()
  → dw_pipeline.py    run_dw_solver() ← otimizador exato (Dantzig-Wolfe + Simplex)
  → results_repository salva resultados por cliente no banco
```

Usado quando: frontend chama `POST /otimizacoes` com um `scenario_id`.
Vantagem: integração completa com banco, status tracking, retry, cancel, e o
algoritmo clássico exato (DW + Simplex) respeitando os parâmetros do cenário.

### Caminho 2: DW direto (via Parquet)

```
optimization_worker.process_simulation_requested({"file_path": ..., "volume_max": ..., ...})
  → optimization_worker.py  (payload com "file_path" → pipeline DW)
  → _carregar_dados()        lê .parquet (só colunas necessárias)
  → calcular_bases()         baselines históricos de inadimplência
  → calcular_mascara_elegivel()  filtra clientes inelegíveis
  → calcular_c()             coeficientes da função objetivo
  → calcular_limites_superiores()  tetos individuais
  → _executar_dw_com_controle_fisico()  → dantzig_wolfe.resolver()
  → pos_processar_limites()  discretiza para múltiplos de R$50
  → _resumo_clusters()       agrega por segmento (relatório)
  → retorna dict com métricas
```

Payload de entrada:
```json
{
    "file_path": "/path/to/dataset.parquet",
    "volume_max": 10000000.0,
    "rho_inadimplencia": 0.25
}
```

Usado quando: execução direta de grande volume (scripts batch, testes de escala).
Vantagem: usa DW (otimização real), leitura eficiente de Parquet.
Limitação: não persiste resultados por cliente no banco automaticamente.

---

## 5. Algoritmo Dantzig-Wolfe — passo a passo

### 5.1 Iteração típica

```
Início: 1 coluna (proposta vazia, λ_0 = carteira sem ninguém)
         ↓
┌─────────────────────────────────────────────────────┐
│ 1. Resolve PL mestre (3 restrições × P colunas)     │
│    → obtém λ* (pesos ótimos das propostas)           │
│    → obtém π_vol, π_risco, σ (preços duais)          │
└────────────────┬────────────────────────────────────┘
                 ↓
┌─────────────────────────────────────────────────────┐
│ 2. Subproblema de precificação (vetorizado, O(N))    │
│    para cada cliente i:                              │
│      rc_i = c_i - π_vol - π_risco * coef_risco_i    │
│      L_i = u_i se rc_i > 0, senão 0                 │
│    → calcula rc_col da nova proposta                 │
└────────────────┬────────────────────────────────────┘
                 ↓
         rc_col ≤ ε ?
         ├── SIM → ÓTIMO, para
         └── NÃO → adiciona nova coluna ao mestre, repete
```

### 5.2 Recuperação da solução

Ao final, a solução contínua é:
```
L_i = Σ_p  λ_p* × u_i × mascara_p_i
```

Em seguida aplica pós-processamento:
- Arredonda para múltiplo de R$50 (para baixo)
- Zera limites < R$200 (piso operacional)

### 5.3 Laço de controle de inadimplência física

A inadimplência física (% de clientes inadimplentes) não é linear e não cabe no LP.
Após pós-processamento, verifica-se:

```
ρ × média(PD_i | aprovados) ≤ base_inad_fisica ?
├── SIM → carteira aceita
└── NÃO → aperta base_inad_financeira em -0.01 e resolve DW de novo
```

Na prática, 0-3 iterações externas bastam.

---

## 6. Coeficientes da função objetivo

```
c_i = P_contrato_i × (receita_unitaria - PD_i × LGD)
```

onde:
- `receita_unitaria = T × u × r_ic = 22 × 0.75 × 0.0175 = 0.28875` (R$/R$ de limite)
- `PD_i × LGD` = perda esperada por R$ de limite concedido
- `P_contrato_i` = normalização min-max do `score_propensao_contrato` (0 a 1)

**Limiar de rentabilidade:** `PD* = 0.28875 / 0.80 ≈ 0.361`
- Clientes com `PD_i > 0.361` têm `c_i < 0` e tendem a receber limite zero.

---

## 7. Restrições

| # | Tipo | Formulação | Onde é aplicada |
|---|------|-----------|-----------------|
| R1 | Elegibilidade | `flag_filtros=0` AND `delta_cap > 0` | Pré-filtragem antes do DW |
| R2 | Teto individual | `L_i ≤ u_i = min(delta_cap × mult_risco, 25000)` | Bounds do subproblema DW |
| R3 | Inadimplência financeira | `Σ (ρ×PD_i - b_fin) × L_i ≤ 0` | Restrição linear do LP mestre |
| R4 | Inadimplência física | `ρ × média(PD | aprovados) ≤ base_fisica` | Laço externo pós-processamento |
| R5 | Piso e múltiplo | `L_i ∈ {0} ∪ {200, 250, ..., 25000}` | `pos_processar_limites()` |

---

## 8. Escalabilidade

| N clientes | Memória (arrays) | Tempo típico DW | Colunas geradas |
|------------|-----------------|-----------------|-----------------|
| 10.000 | ~1 MB | < 0.1 s | 2-5 |
| 100.000 | ~10 MB | < 1 s | 2-10 |
| 1.000.000 | ~100 MB | < 30 s | 2-10 |

Gargalos:
- `simplex_mestre`: O(P³) com P pequeno (≤ 10) — negligenciável.
- Subproblema DW: O(N) por iteração — gargalo principal, mas numpy vetorizado.
- `construir_ids_cluster`: O(N) com list comprehension — ~0.5 s para N=1M.

---

## 9. Endpoints REST

```
POST   /otimizacoes              → cria e enfileira otimização (202 Accepted)
GET    /otimizacoes/{run_id}     → resultado completo
GET    /otimizacoes/{run_id}/status  → status resumido (para polling)
POST   /otimizacoes/{run_id}/cancel  → cancela se não finalizado
POST   /otimizacoes/{run_id}/retry   → reprocessa runs com status FAILED
```

### Ciclo de vida do status

```
PENDING → QUEUED → VALIDATING_DATASET → RUNNING_OPTIMIZATION → SAVING_RESULTS → COMPLETED
                                                             ↘ FAILED
                ↘ CANCELED (cancelado por usuário antes de completar)
```

---

## 10. Como rodar os testes

```bash
cd apps/backend
pytest tests/test_otimizador.py -v
```

Os testes cobrem:
- Simplex mestre (solução correta, preços duais, casos degenerados)
- Coeficientes da função objetivo
- Todas as funções de restrição
- DW end-to-end com 4 clientes (solução verificável analiticamente)
- DW com 100k clientes (teste de performance, limite de 30 segundos)
- Funções vetorizadas com 1M clientes

---

## 11. Arquivos do módulo — referência rápida

### `solver.py`
- `simplex_mestre(A, b, c)` → resolve max c^T x s.t. Ax≤b, x≥0; retorna (solução, valor, preços duais)
- `run_solver(dataset_rows, parameters)` → solver MVP legado (heurística gulosa, sem DW); baseline de comparação, não é mais o fluxo REST
- `normalize_risk_buckets(clients)` → classifica clientes em decis de risco
- `SolverOutput` → dataclass com resultado do solver (usada pelo MVP e pelo `run_dw_solver`)

### `objective.py`
- `calcular_c(pd, score, score_min, score_max)` → coeficientes c_i vetorizados (DW)
- `expected_profitability(limit, pd, ...)` → receita/perda/rentabilidade de um cliente (MVP e DW)
- `objective_coefficient(pd, ...)` → coeficiente escalar (MVP)

### `constraints.py`
- `calcular_mascara_elegivel(flag, delta_cap)` → máscara bool de elegibilidade
- `calcular_limites_superiores(delta_cap, pd)` → tetos individuais u_i
- `calcular_bases(flag_contrato, over30, limite)` → baselines históricos
- `pos_processar_limites(l)` → discretiza para múltiplos de R$50
- `calcular_inadimplencia_fisica(pd, l_final, rho)` → taxa de default física

### `dantzig_wolfe.py`
- `resolver(c, u, coef_risco, volume_max)` → executa DW completo; retorna (l, valor, iterações)

### `dw_pipeline.py`
- `run_dw_solver(dataset_rows, parameters)` → otimizador exato no fluxo REST; monta o LP do cenário, roda o DW + Simplex e devolve `SolverOutput` por cliente
- `executar_dw_com_controle_fisico(...)` → laço externo de controle de inadimplência física (compartilhado com o caminho batch do worker)
- baseline financeiro ausente/zero → R3 não-vinculante (evita carteira zerada)

### `clustering.py`
- `construir_ids_cluster(score, renda, fx_idade)` → IDs "S{n}|R{n}|{faixa}" para relatório

### `optimization_worker.py`
- `process_simulation_requested(payload)` → task Celery; roteia por payload

### `repository.py`
- `OptimizationRepository` → CRUD para OptimizationRun, Logs, Errors

### `models.py`
Tabelas do banco: `optimization_runs`, `optimization_errors`, `optimization_logs`,
`event_messages`, `dead_letter_events`.
