# Backend FastAPI - JustLimit

Backend da aplicacao integrada de otimizacao de limites pre-aprovados. O servico expoe uma API REST em FastAPI, persiste dados em PostgreSQL, executa jobs assincronos com Celery/Redis e integra dois otimizadores:

- `dantzig_wolfe`: solver principal implementado no projeto, com Decomposicao de Dantzig-Wolfe e Simplex.
- `highs`: solver de referencia com biblioteca pronta, usando `scipy.optimize.linprog(method="highs")`.

## Componentes

| Pasta | Responsabilidade |
| --- | --- |
| `app/core` | Configuracao, banco, Celery, seguranca, erros e observabilidade. |
| `app/modules/simulacao` | Upload/validacao de CSV, cenarios e metricas da simulacao. |
| `app/modules/otimizador` | Runs, selecao de solver, comparacao de solvers, benchmarks e regras de otimizacao. |
| `app/modules/resultados` | Resultados individuais, historico, auditoria e exportacoes. |
| `app/workers` | Tasks Celery de otimizacao, materializacao de resultados e exportacao. |
| `app/shared` | Parser CSV, paginacao, enums e helpers compartilhados. |
| `scripts` | Rotinas de benchmark, comparacao e experimentos. |
| `tests` | Testes unitarios, de integracao e fluxos essenciais. |

## Requisitos

- Python `>=3.9`.
- `uv`.
- Docker e Docker Compose para execucao integrada com PostgreSQL, Redis e worker.

## Execucao com Docker

Na raiz do backend:

```bash
cd apps/backend
docker compose up -d --build
```

Servicos esperados:

- `banco-pan-backend`: API em `http://localhost:8000`.
- `banco-pan-celery-worker`: worker das filas `optimization`, `results`, `exports` e `default`.
- `banco-pan-postgres`: PostgreSQL.
- `banco-pan-redis`: broker/result backend do Celery.

Verificacao:

```bash
curl -sS http://localhost:8000/health
```

Resposta esperada:

```json
{"status":"ok"}
```

A documentacao OpenAPI fica em:

```text
http://localhost:8000/docs
```

## Execucao local sem Docker

Instale as dependencias:

```bash
cd apps/backend
uv sync
```

Suba PostgreSQL e Redis localmente ou mantenha esses servicos pelo Compose. Depois inicie a API:

```bash
uv run uvicorn app.main:app --reload --port 8000
```

Para executar o worker:

```bash
uv run celery -A app.core.celery_app:celery_app worker --loglevel=INFO -Q optimization,results,exports,default
```

## Endpoints principais

| Metodo | Endpoint | Uso |
| --- | --- | --- |
| `GET` | `/health` | Saude da API. |
| `POST` | `/simulacoes/datasets/upload` | Upload e validacao de CSV. |
| `POST` | `/simulacoes/cenarios` | Criacao de cenario. |
| `POST` | `/otimizacoes` | Criacao de run assincrono com `solver=dantzig_wolfe` ou `solver=highs`. |
| `GET` | `/otimizacoes/{run_id}/status` | Polling do run. |
| `GET` | `/otimizacoes/{run_id}` | Metadados completos da execucao. |
| `POST` | `/otimizacoes/comparar` | Comparacao sincronica entre Dantzig-Wolfe e HiGHS. |
| `GET` | `/otimizacoes/comparar/{scenario_id}` | Recuperacao de comparacao persistida. |
| `POST` | `/otimizacoes/benchmark/validar` | Validacao dos cenarios essenciais contra benchmark. |
| `GET` | `/resultados/{run_id}/clientes` | Resultados individuais paginados. |
| `POST` | `/resultados/{run_id}/exports` | Geracao de exportacao. |

## Solvers

Valores aceitos no campo `solver` de `POST /otimizacoes`:

| Valor normalizado | Aliases |
| --- | --- |
| `dantzig_wolfe` | `dw`, `dantzig-wolfe`, `simplex` |
| `highs` | `scipy_highs`, `scipy-highs`, `referencia`, `reference` |

O endpoint `POST /otimizacoes/comparar` executa os dois solvers no mesmo cenario e salva o snapshot em `storage/solver_comparisons`.

## Validacao e testes

Suite completa:

```bash
cd apps/backend
uv run --with pytest pytest -q
```

Fluxo integrado M1:

```bash
uv run python tests/integration/base_ref_m1_v2_flow.py
```

Benchmarks essenciais:

```bash
uv run python scripts/validate_partner_benchmarks.py
```

Benchmark via API:

```bash
curl -sS -X POST http://localhost:8000/otimizacoes/benchmark/validar -H 'Content-Type: application/json' -d '{}'
```

## Persistencia

O PostgreSQL armazena datasets, cenarios, runs, resultados, metricas, historico, auditoria e exportacoes. O storage do backend armazena arquivos importados/exportados, comparacoes de solvers e relatorios de benchmark.

No Docker Compose:

```text
DATABASE_URL=postgresql+psycopg://justlimit:justlimit@postgres:5432/justlimit
STORAGE_DIR=/app/storage
```

## Documentacao complementar

- `docs/estrutura_backend.md`
- `docs/modulo_simulacao.md`
- `docs/modulo_otimizador.md`
- `docs/modulo_resultados.md`
- `docs/integracao_simulacao_resultados.md`
- `docs/validacao_benchmark_cenarios_essenciais.md`
- `../frontend/docs/integracao-otimizador-solvers.md`
