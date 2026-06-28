# Documentação da Aplicação Integrada - the financial partner

## 1. Escopo da entrega

A solução entregue integra:

- interface web em React/Vite;
- API back-end em FastAPI;
- banco PostgreSQL e Redis via Docker Compose;
- worker Celery para execuções assíncronas;
- duas soluções para o otimizador:
  - solver principal implementado no projeto, baseado em Decomposição de Dantzig-Wolfe com Simplex;
  - solver de referência usando biblioteca pronta, via SciPy HiGHS;
- comparação entre os dois solvers no mesmo cenário;
- persistência de datasets, cenários, execuções, resultados individuais, métricas, exportações, comparações de solvers e validações de benchmark.

A aplicação entregue permite executar o fluxo completo de negócio: importar dados, criar cenários, escolher o algoritmo de otimização, executar a otimização, acompanhar o status da execução, visualizar a solução, recuperar resultados persistidos e comparar as duas soluções de otimização no mesmo cenário.

## 2. Visão geral da aplicação

A aplicação apoia a definição de limites pré-aprovados de cartão de crédito. O usuário importa uma base CSV de clientes, configura parâmetros econômicos e operacionais, cria um cenário e executa o otimizador. O sistema calcula limites recomendados buscando maximizar a rentabilidade esperada da carteira, respeitando restrições de risco, capacidade de pagamento, elegibilidade, teto individual, orçamento total e pós-processamento operacional.

A API back-end expõe recursos para:

- upload e validação de datasets;
- criação de cenários;
- execução assíncrona de otimização;
- seleção do solver desejado;
- comparação síncrona entre os dois solvers;
- consulta de resultados e métricas;
- exportação de resultados;
- validação de benchmarks essenciais.

A interface web consome essa API e oferece telas para:

- configuração do simulador;
- upload de CSV;
- execução da otimização;
- visualização de KPIs;
- comparação entre estratégia atual e otimizada;
- análise de risco-retorno;
- impacto por cluster;
- resultados individuais por cliente;
- detalhe e auditoria por cliente.

## 3. Pastas envolvidas

A implementação executável fica sob `apps`.

```text
apps/
├── algoritmo_simplex/
│   ├── algoritmo_simplex.py
│   ├── funcao_objetivo.py
│   ├── solver_referencia.py
│   ├── test_funcao_objetivo.py
│   ├── test_simplex.py
│   ├── test_solver_referencia.py
│   ├── analise_modelo/
│   │   ├── analise_sensibilidade.py
│   │   ├── analise_sensibilidade_numeros.md
│   │   └── csv_teste.csv
│   └── notebooks/
│       └── ler_parquet.ipynb
│
├── backend/
│   ├── Dockerfile
│   ├── docker-compose.yml
│   ├── pyproject.toml
│   ├── uv.lock
│   ├── app/
│   │   ├── main.py
│   │   ├── core/
│   │   ├── modules/
│   │   │   ├── simulacao/
│   │   │   ├── otimizador/
│   │   │   │   ├── dantzig_wolfe.py
│   │   │   │   ├── dw_pipeline.py
│   │   │   │   ├── reference_solver.py
│   │   │   │   ├── solver_runner.py
│   │   │   │   ├── solver_utils.py
│   │   │   │   ├── benchmark_validation.py
│   │   │   │   ├── benchmarks/
│   │   │   │   ├── router.py
│   │   │   │   ├── schemas.py
│   │   │   │   ├── service.py
│   │   │   │   └── repository.py
│   │   │   └── resultados/
│   │   ├── shared/
│   │   └── workers/
│   ├── docs/
│   │   ├── estrutura_backend.md
│   │   ├── modulo_simulacao.md
│   │   ├── modulo_otimizador.md
│   │   ├── modulo_resultados.md
│   │   ├── integracao_simulacao_resultados.md
│   │   └── validacao_benchmark_cenarios_essenciais.md
│   ├── scripts/
│   │   ├── compare_optimizer_solver.py
│   │   └── validate_partner_benchmarks.py
│   └── tests/
│       ├── integration/
│       ├── simulacao/
│       ├── test_solver_selection.py
│       ├── test_solver_comparison.py
│       ├── test_benchmark_validation.py
│       ├── test_dw_pipeline.py
│       ├── test_dw_vs_highs.py
│       └── test_otimizador.py
│
└── frontend/
    ├── src/
    │   ├── app/
    │   ├── components/
    │   ├── layouts/
    │   ├── pages/
    │   └── services/
    │       ├── api.ts
    │       └── types.ts
    ├── docs/
    │   └── integracao-otimizador-solvers.md
    ├── package.json
    ├── package-lock.json
    └── vite.config.ts
```

> A árvore acima destaca os **principais** arquivos. O módulo `otimizador` contém ainda `clustering.py`, `constraints.py`, `consumers.py`, `jobs.py`, `models.py`, `objective.py`, `solver.py` e `solver_runner.py`; o backend tem também as pastas `Context/` e `storage/` (volume de storage versionado com `.gitkeep`).

Além de `apps`, a pasta `artefatos` contém a documentação formal entregue ao the financial partner, incluindo este arquivo:

```text
artefatos/
└── aplicacao.md
```

## 4. Componentes implementados

### 4.1 Interface web

A interface web foi implementada em `apps/frontend` com React, Vite e TypeScript. Ela fornece a experiência de uso para operar o fluxo de otimização e análise.

Principais arquivos:

| Arquivo ou pasta | Responsabilidade |
| --- | --- |
| `src/pages/SimulatorPage.tsx` | Upload de CSV, criação de cenário, execução da otimização e acompanhamento de status. |
| `src/pages/ImpactAnalysisPage.tsx` | Visualização de comparação de impacto, risco-retorno e clusters. |
| `src/pages/ResultsHistoryPage.tsx` | Listagem de resultados individuais por cliente. |
| `src/pages/CustomerDetailPage.tsx` | Detalhe e auditoria individual do cliente. |
| `src/services/api.ts` | Cliente HTTP tipado para consumir a API. |
| `src/services/types.ts` | Tipos TypeScript espelhando os contratos Pydantic da API back-end. |
| `docs/integracao-otimizador-solvers.md` | Documento de integração da API de seleção, comparação e benchmarks para a interface web. |

A interface já possui métodos para:

- `uploadCsv`;
- `createScenario`;
- `startOptimization`, com parâmetro de solver;
- `getOptimizationStatus`;
- `getOptimizationMetadata`;
- `compareSolvers`;
- `getSolverComparison`;
- `validateBenchmarks`;
- `getBenchmarkValidation`;
- consulta de resumo, comparação de impacto, distribuições, curva risco-retorno, clusters, clientes, histórico, exportações e auditoria.

### 4.2 API back-end

A API back-end foi implementada em `apps/backend` com FastAPI, SQLAlchemy, Celery, PostgreSQL e Redis.

Principais módulos:

| Módulo | Responsabilidade |
| --- | --- |
| `simulacao` | Upload, validação e preview de datasets; criação de cenários; métricas agregadas da simulação. |
| `otimizador` | Criação de runs, seleção de solver, execução assíncrona, comparação dos solvers, validação de benchmarks e persistência dos snapshots. |
| `resultados` | Resultados individuais, histórico, auditoria, exportação, detalhe por cliente e métricas materializadas. |
| `workers` | Tasks Celery de otimização, resultados e exportação. |
| `shared` | Parser CSV, paginação, formatação monetária e enums compartilhados. |

Endpoints principais:

| Método | Endpoint | Função |
| --- | --- | --- |
| `GET` | `/health` | Saúde da API. |
| `POST` | `/simulacoes/datasets/upload` | Upload e validação de CSV. |
| `GET` | `/simulacoes/datasets/{dataset_id}/validation` | Resultado da validação do dataset. |
| `POST` | `/simulacoes/cenarios` | Criação de cenário de simulação. |
| `POST` | `/otimizacoes` | Criação de run assíncrono com seleção de solver. |
| `GET` | `/otimizacoes/{run_id}/status` | Polling de status. |
| `GET` | `/otimizacoes/{run_id}` | Detalhe completo da execução. |
| `POST` | `/otimizacoes/comparar` | Execução dos dois solvers no mesmo cenário e retorno lado a lado. |
| `GET` | `/otimizacoes/comparar/{scenario_id}` | Recuperação de comparação persistida. |
| `POST` | `/otimizacoes/benchmark/validar` | Validação dos cenários essenciais contra benchmark. |
| `GET` | `/otimizacoes/benchmark/validacoes/{validation_id}` | Recuperação de validação de benchmark persistida. |
| `GET` | `/simulacoes/{run_id}/summary` | Cards agregados da simulação. |
| `GET` | `/simulacoes/{run_id}/comparison` | Comparação estratégia atual vs. otimizada. |
| `GET` | `/resultados/{run_id}/clientes` | Resultados individuais paginados. |
| `GET` | `/resultados/{run_id}/clientes/{token}` | Detalhe individual. |
| `POST` | `/resultados/{run_id}/exports` | Solicitação de exportação. |

### 4.3 Otimizadores

A aplicação integra duas soluções para o otimizador.

#### Solver principal: Dantzig-Wolfe + Simplex

Local principal:

```text
apps/backend/app/modules/otimizador/dw_pipeline.py
apps/backend/app/modules/otimizador/dantzig_wolfe.py
```

Esse solver é a solução implementada no projeto. Ele monta o problema linear da carteira e resolve o mestre por uma decomposição de Dantzig-Wolfe com Simplex. A solução passa por pós-processamento operacional para respeitar piso de limite e múltiplos.

Características:

- implementado no projeto;
- não depende de solver pronto para resolver o PL principal;
- retorna limites por cliente;
- calcula `objective_value`;
- expõe `objective_function_value`;
- avalia viabilidade final;
- registra tempo de execução e metadados.

#### Solver de referência: SciPy HiGHS

Local principal:

```text
apps/backend/app/modules/otimizador/reference_solver.py
```

Esse solver resolve diretamente o mesmo PL usando `scipy.optimize.linprog(method="highs")`. Ele funciona como referência consolidada para comparar o solver implementado no projeto.

Características:

- usa biblioteca pronta;
- resolve o mesmo modelo linear;
- compartilha a mesma função objetivo, restrições e pós-processamento operacional;
- retorna o mesmo contrato padronizado do solver principal;
- permite validar a qualidade da solução implementada.

#### Seleção de solver

A seleção ocorre por parâmetro no endpoint:

```http
POST /otimizacoes
```

Payload:

```json
{
  "scenario_id": 12,
  "solver": "dantzig_wolfe"
}
```

Valores aceitos:

| Valor normalizado | Aliases aceitos |
| --- | --- |
| `dantzig_wolfe` | `dw`, `dantzig-wolfe`, `simplex` |
| `highs` | `scipy_highs`, `scipy-highs`, `referencia`, `reference` |

### 4.4 Comparação entre solvers

A comparação é feita em:

```http
POST /otimizacoes/comparar
```

Payload:

```json
{
  "scenario_id": 12,
  "include_client_results": false
}
```

O backend executa `dantzig_wolfe` e `highs` sobre o mesmo cenário, retorna os resultados lado a lado e persiste o snapshot em:

```text
storage/solver_comparisons/scenario-{scenario_id}/{comparison_id}.json
storage/solver_comparisons/scenario-{scenario_id}/latest.json
```

Principais métricas retornadas:

| Campo | Uso |
| --- | --- |
| `objective_function_value` | Valor da função objetivo do PL contínuo. Usado para comparação técnica entre solvers. |
| `objective_value` | Rentabilidade final após pós-processamento. Usado como métrica de negócio. |
| `execution_time_ms` | Tempo de execução do solver. |
| `feasible` | Indica se a solução final respeita as restrições. |
| `volume_total` | Volume total de limite aprovado. |
| `approved_clients` | Quantidade de clientes aprovados. |
| `comparison.objective_function_value_delta` | Diferença DW - HiGHS na FO técnica. |
| `comparison.both_feasible` | Indica se ambas as soluções são viáveis. |
| `comparison.clients_with_different_limits` | Quantidade de clientes com limites diferentes entre os solvers. |

### 4.5 Persistência de dados

A aplicação persiste:

- metadados dos datasets importados (as linhas normalizadas **não** ficam no banco: permanecem no arquivo CSV/Parquet referenciado e são lidas sob demanda — padrão "arquivo como fonte da verdade");
- erros e avisos de validação;
- cenários;
- runs de otimização;
- logs e status de execução;
- resultados individuais por cliente;
- métricas agregadas;
- distribuições;
- clusters;
- histórico (visão derivada sobre os runs, sem tabela própria);
- auditoria;
- exportações;
- comparações entre solvers em JSON;
- validações de benchmark em JSON.

No Docker Compose, o banco fica em volume PostgreSQL e os arquivos gerados ficam no volume de storage do backend.

## 5. Procedimento para execução

### 5.1 Subir API back-end, banco, Redis e worker

Na pasta `apps/backend`:

```bash
docker compose up -d --build
```

Serviços esperados:

```text
banco-pan-backend
banco-pan-celery-worker
banco-pan-postgres
banco-pan-redis
```

Verificar status:

```bash
docker compose ps
```

Verificar saúde da API:

```bash
curl -sS http://localhost:8000/health
```

Resposta esperada:

```json
{"status":"ok"}
```

Documentação OpenAPI:

```text
http://localhost:8000/docs
```

### 5.2 Rodar a interface web

Na pasta `apps/frontend`:

```bash
npm install
npm run dev
```

Por padrão, a interface web usa:

```text
VITE_API_BASE_URL=http://localhost:8000
```

Se necessário, configurar em `apps/frontend/.env`:

```env
VITE_API_BASE_URL=http://localhost:8000
```

### 5.3 Fluxo funcional completo

1. Abrir a interface web no navegador.
2. Acessar a tela de simulador.
3. Importar um arquivo CSV com as colunas esperadas.
4. Configurar parâmetros como LGD, taxa de uso, piso, teto e volume máximo.
5. Selecionar o solver desejado:
   - `Dantzig-Wolfe`;
   - `HiGHS referência`.
6. Executar a otimização.
7. Acompanhar o status até `COMPLETED`.
8. Visualizar cards de resumo e distribuições.
9. Acessar a tela de comparação de impacto.
10. Acessar resultados individuais e detalhe por cliente.
11. Opcionalmente, executar a comparação técnica entre os dois solvers.

## 6. Contratos principais de integração

### 6.1 Criar otimização com solver selecionado

```http
POST /otimizacoes
Content-Type: application/json
```

```json
{
  "scenario_id": 12,
  "solver": "highs",
  "user_id": "frontend-user"
}
```

Resposta:

```json
{
  "run_id": "20387318-5c34-4778-af7b-20b2a9278974",
  "job_id": "79561b7d-a911-45d2-88c8-9d68589ef2fa",
  "scenario_id": 12,
  "dataset_id": 10,
  "status": "QUEUED",
  "results_ready": false,
  "solver_name": null,
  "objective_value": null,
  "requested_solver": "highs",
  "execution_time_ms": null,
  "feasible": null,
  "error_message": null,
  "metadata": {
    "requested_solver": "highs",
    "celery_task_id": "..."
  }
}
```

### 6.2 Comparar os dois solvers

```http
POST /otimizacoes/comparar
Content-Type: application/json
```

```json
{
  "scenario_id": 12,
  "include_client_results": false
}
```

Resposta resumida:

```json
{
  "comparison_id": "f40e0a11-ca5d-4e54-bb98-78e123f13a92",
  "created_at": "2026-06-08T20:44:56Z",
  "scenario_id": 12,
  "dataset_id": 10,
  "storage_path": "/app/storage/solver_comparisons/scenario-12/f40e0a11-ca5d-4e54-bb98-78e123f13a92.json",
  "solvers": {
    "dantzig_wolfe": {
      "solver": "dantzig_wolfe",
      "solver_name": "dantzig_wolfe_simplex",
      "objective_value": 97039.52,
      "objective_function_value": 14606.42,
      "execution_time_ms": 6.464,
      "feasible": true,
      "volume_total": 846600,
      "approved_clients": 151,
      "client_count": 1000,
      "metadata": {},
      "client_results": null
    },
    "highs": {
      "solver": "highs",
      "solver_name": "scipy_highs_reference",
      "objective_value": 97039.52,
      "objective_function_value": 14606.42,
      "execution_time_ms": 6.629,
      "feasible": true,
      "volume_total": 846600,
      "approved_clients": 151,
      "client_count": 1000,
      "metadata": {},
      "client_results": null
    }
  },
  "comparison": {
    "objective_value_delta": 0,
    "objective_function_value_delta": 0,
    "execution_time_ms_delta": -0.165,
    "volume_total_delta": 0,
    "approved_clients_delta": 0,
    "common_clients": 1000,
    "clients_with_different_limits": 0,
    "max_abs_limit_delta": 0,
    "avg_abs_limit_delta": 0,
    "both_feasible": true
  },
  "client_comparisons": null
}
```

### 6.3 Recuperar comparação salva

Última comparação:

```http
GET /otimizacoes/comparar/{scenario_id}?include_client_results=false
```

Comparação específica:

```http
GET /otimizacoes/comparar/{scenario_id}?comparison_id={comparison_id}&include_client_results=false
```

### 6.4 Validar benchmarks essenciais

```http
POST /otimizacoes/benchmark/validar
Content-Type: application/json
```

```json
{}
```

Resposta resumida:

```json
{
  "validation_id": "7d6239c7-b13b-4a0c-9bbb-cc82b43b44d5",
  "status": "PASSED",
  "total_scenarios": 2,
  "passed_scenarios": 2,
  "failed_scenarios": 0,
  "scenarios": [
    {
      "scenario_id": "modelagem_csv_teste",
      "status": "PASSED",
      "failed_checks": [],
      "modeling_adjustments": ["Nenhum ajuste de modelagem necessario."]
    },
    {
      "scenario_id": "base_ref_M1_v2_amostra",
      "status": "PASSED",
      "failed_checks": [],
      "modeling_adjustments": ["Nenhum ajuste de modelagem necessario."]
    }
  ]
}
```

## 7. Correção das soluções e benchmarks

A validade das soluções é verificada pelo backend em todas as execuções dos solvers por meio de `evaluate_solution_viability`. A verificação cobre:

- limite de volume total;
- restrição de inadimplência financeira;
- restrição de inadimplência física;
- limites inferiores e superiores;
- elegibilidade;
- piso operacional;
- múltiplos de limite.

A comparação técnica entre solvers usa `objective_function_value`, que representa a FO do PL contínuo. A métrica de negócio final é `objective_value`, calculada após pós-processamento dos limites por cliente.

### Cenários essenciais versionados

| Cenário | Dataset | Benchmark | Resultado observado | Status |
| --- | --- | --- | --- | --- |
| `modelagem_csv_teste` | `apps/backend/app/modules/otimizador/benchmarks/csv_teste.csv` | `Z* = 2521.4531` (benchmark do parceiro) | ótimo real `2521.453125` (= `Z*`) atingido por DW e HiGHS; FO reportada arred. a 2 casas (`2521.45`) | `PASSED` |
| `base_ref_M1_v2_amostra` | `apps/backend/app/modules/otimizador/benchmarks/base_ref_M1_v2_amostra.csv` | **sem benchmark do parceiro** — validado por equivalência DW↔HiGHS (`is_partner_benchmark=false`) | DW `14606.42`, HiGHS `14606.42`, rentabilidade final `97039.52`, FO idêntica | `PASSED` |

As bases Parquet completas M1, M2 e M3 estão disponíveis em `apps` e possuem cerca de 14 milhões de linhas cada. Como o repositório recebido não continha um manifesto com benchmark numérico explícito para as bases completas, a entrega versiona os cenários essenciais disponíveis com benchmark conhecido e permite incluir novos cenários por manifesto externo no script:

```bash
cd apps/backend
uv run python scripts/validate_partner_benchmarks.py --manifest benchmarks.json
```

## 8. Ajustes de modelagem e algoritmo

Durante a implementação da aplicação integrada, a equipe realizou ajustes técnicos para atender aos requisitos de seleção de algoritmo, comparação entre solvers, persistência e validação:

| Ajuste | Motivo | Impacto |
| --- | --- | --- |
| Integração do solver SciPy HiGHS | Ter uma segunda solução com biblioteca pronta para referência. | Permitiu comparar o solver implementado com um solver consolidado. |
| Padronização de metadados dos solvers | Os dois solvers precisavam retornar FO, tempo e viabilidade no mesmo contrato. | Front-end e testes consomem a mesma estrutura para ambos os algoritmos. |
| Avaliação comum de viabilidade | Garantir que a solução final respeita todas as restrições após pós-processamento. | Cada execução retorna `feasible` e detalhes por restrição. |
| Endpoint de comparação | Executar o mesmo cenário nos dois solvers em uma única chamada. | Permitiu visualização lado a lado e comparação técnica. |
| Persistência de comparações | Recuperar comparações depois da execução. | Snapshots JSON são salvos no storage do backend. |
| Validação de benchmarks essenciais | Verificar FO e restrições contra cenários essenciais. | Relatórios são persistidos em `storage/benchmark_validations`. |
| Benchmark versionado da amostra M1 | A amostra M1 já era usada no fluxo de integração e possui resultado reproduzível. | Tornou o cenário repetível em CI/testes locais. |

Nos cenários essenciais executados, não foi necessário registrar ajuste de modelagem específico por falha de cenário. O relatório de validação emitido pela aplicação retornou:

```text
Nenhum ajuste de modelagem necessario.
```

## 9. Evidências de execução

As execuções abaixo foram realizadas pela equipe em 11/06/2026 para comprovar o funcionamento da aplicação entregue ao the financial partner.

> **Banco nos testes.** Cada arquivo de teste de endpoint aponta `DATABASE_URL` para um SQLite em processo **antes** de importar o app, então as suítes rodam standalone com `uv run pytest` — sem Docker nem configuração extra. A stack Docker (§5.1) é necessária apenas para a API/worker em runtime (§9.7).

### 9.1 Testes automatizados da API back-end

Comando:

```bash
cd apps/backend
uv run --with pytest python -m pytest -q
```

Resultado:

```text
303 passed
```

Os warnings restantes são apenas de depreciação (FastAPI `on_event` e `datetime.utcnow` do SQLAlchemy sob SQLite), sem falha funcional.

Cobertura relevante:

- seleção de solver;
- normalização de aliases;
- execução de `dantzig_wolfe`;
- execução de `highs`;
- comparação de FO entre DW e HiGHS;
- validade das soluções;
- restrições de volume, risco, bounds, elegibilidade e pós-processamento;
- endpoint `/otimizacoes/comparar`;
- persistência e recuperação da comparação;
- validação de benchmarks essenciais;
- fluxo de integração M1 com CSV real;
- módulos de simulação, resultados e exportação.

### 9.2 Testes direcionados dos solvers HiGHS e Simplex

Além da suíte completa, foi executada uma bateria focada nos dois solvers integrados na aplicação: o solver principal do projeto (`dantzig_wolfe_simplex`, implementado com Decomposição de Dantzig-Wolfe + Simplex) e o solver de referência (`scipy_highs_reference`, via SciPy HiGHS).

Comando:

```bash
cd apps/backend
uv run --with pytest python -m pytest -q \
  tests/test_dw_vs_highs.py \
  tests/test_solver_selection.py \
  tests/test_solver_comparison.py \
  tests/test_benchmark_validation.py
```

Resultado:

```text
28 passed
```

Essa bateria valida:

- equivalência do ótimo contínuo do Dantzig-Wolfe + Simplex contra o HiGHS em instâncias sintéticas;
- seleção explícita de `dantzig_wolfe` e `highs`;
- metadados padronizados (`objective_function_value`, `execution_time_ms`, `feasible`);
- endpoint `/otimizacoes/comparar`;
- persistência e recuperação de comparação;
- benchmarks essenciais com ambos os solvers viáveis.

Também foi executada uma comparação direta sobre o dataset unitário de 7 clientes usado nos testes de comparação:

| Solver | Nome técnico | FO técnica | Rentabilidade final | Tempo local | Viável | Aprovados | Volume total |
| --- | --- | ---: | ---: | ---: | --- | ---: | ---: |
| `dantzig_wolfe` | `dantzig_wolfe_simplex` | `3234.09` | `4050.00` | `9.329 ms` | `true` | `4` | `24000.00` |
| `highs` | `scipy_highs_reference` | `3234.09` | `4050.00` | `431.664 ms` | `true` | `4` | `24000.00` |

Diferenças observadas:

| Métrica | Delta DW - HiGHS |
| --- | ---: |
| FO técnica | `0.000000` |
| Rentabilidade final | `0.000000` |
| Clientes aprovados | `0` |
| Volume total | `0.00` |

Os tempos são medições locais e podem variar por máquina e carga do sistema; a evidência relevante para correção é que os dois solvers retornaram a mesma FO técnica, a mesma rentabilidade final, o mesmo volume aprovado e soluções viáveis.

### 9.3 Testes do Simplex standalone

O motor standalone em `apps/algoritmo_simplex` também foi validado separadamente. Essa suíte cobre montagem de tableau, pivoteamento, escolha de pivôs, extração da solução, função objetivo, modelagem de inadimplência e comparação com solver de referência.

Comando:

```bash
python3 -m unittest discover apps/algoritmo_simplex -v
```

Resultado:

```text
Ran 47 tests in 1.777s
OK
```

### 9.4 Teste de integração M1

Comando:

```bash
cd apps/backend
uv run python tests/integration/base_ref_m1_v2_flow.py
```

Resultado:

```text
base_ref_m1_v2 integration ok: dataset, scenario, optimization, simulation views, results views, guards and csv export
```

Validações realizadas nesse fluxo:

- upload de `base_ref_M1_v2_amostra.csv`;
- criação de cenário;
- comparação entre solvers;
- execução de otimização;
- consulta de status;
- resumo de simulação;
- comparação baseline vs. otimizado;
- distribuições;
- curva risco-retorno;
- impacto por cluster;
- resultados individuais;
- detalhe de cliente;
- histórico;
- auditoria;
- exportação CSV.

Métricas esperadas confirmadas:

| Métrica | Valor |
| --- | --- |
| Linhas processadas | `1000` |
| Elegíveis | `340` |
| Aprovados | `151` |
| Rentabilidade final | `97039.52` |
| Limite total | `846600.0` |
| Viabilidade | `true` |

### 9.5 Validação completa de benchmark via CLI

Comando:

```bash
cd apps/backend
uv run python scripts/validate_partner_benchmarks.py --output-dir /tmp/benchmark-validations-all-check
```

Resultado:

```text
status: PASSED
total_scenarios: 2
passed_scenarios: 2
failed_scenarios: 0
```

Resultado observado:

| Cenário | Linhas | FO Dantzig-Wolfe | FO HiGHS | Benchmark | Viável |
| --- | ---: | ---: | ---: | --- | --- |
| `modelagem_csv_teste` | `10` | `2521.45` | `2521.45` | `2521.4531` | `true` nos dois solvers |
| `base_ref_M1_v2_amostra` | `1000` | `14606.42` | `14606.42` | FO `14606.42`, rentabilidade `97039.52` | `true` nos dois solvers |

No cenário `modelagem_csv_teste`, o ótimo contínuo real é `2521.453125` (= `Z*` da análise de sensibilidade), atingido tanto pelo Dantzig-Wolfe quanto pelo HiGHS. A FO é reportada arredondada a 2 casas (`2521.45`), o que gera uma diferença **aparente** de `-0.0031` para o benchmark de 4 casas (`2521.4531`) — artefato de arredondamento da FO reportada, dentro da tolerância `0.01`. Sem o arredondamento, o candidato **iguala** o benchmark (critério "igual ou melhor" satisfeito). No cenário `base_ref_M1_v2_amostra`, a diferença entre Dantzig-Wolfe, HiGHS e benchmark foi `0.0` para a FO técnica.

### 9.6 Validação de escala com Parquet completo

Também foi executado o pipeline vetorizado sobre o Parquet completo M1, com 14.569.142 linhas, para validar leitura, solver, métricas e escrita de resultados por-cliente em formato Parquet.

```bash
cd apps/backend
uv run python scripts/bench_pipeline.py ../base_ref_M1_v2.parquet
```

```text
stage=read s=3.533
stage=solver s=2.536
stage=metrics s=6.832
stage=TOTAL s=12.901 rows=14569142 objetivo=319978529.09 n_aprovados=349508
stage=write_background(nao_conta) s=10.901
```

Essa execução confirma que o fluxo atual processa a base Parquet completa de 14,5 milhões de linhas. O tempo `TOTAL` mede leitura, solver e métricas até a aplicação considerar o resultado pronto; a escrita de resultados individuais ocorre em etapa separada/background, conforme o fluxo da aplicação.

### 9.7 Validação via Docker/API

Comando para subir/recriar containers:

```bash
cd apps/backend
docker compose up -d --build backend celery-worker
```

Serviços observados:

```text
banco-pan-backend         Up
banco-pan-celery-worker   Up
banco-pan-postgres        Up (healthy)
banco-pan-redis           Up (healthy)
```

Health check:

```bash
curl -sS http://localhost:8000/health
```

Resposta:

```json
{"status":"ok"}
```

Validação de benchmarks:

```bash
curl -sS -X POST http://localhost:8000/otimizacoes/benchmark/validar \
  -H 'Content-Type: application/json' \
  -d '{}'
```

Resultado:

```text
status: PASSED
total_scenarios: 2
passed_scenarios: 2
failed_scenarios: 0
```

Arquivos persistidos no container:

```text
/app/storage/benchmark_validations/{validation_id}.json
/app/storage/benchmark_validations/latest.json
```

### 9.8 Testes da interface web

Comandos:

```bash
cd apps/frontend
npm run lint
npm run test:run
npm run build
npm audit --audit-level=critical
```

Resultados:

```text
npm run lint: passou
npm run test:run: 30 passed
npm run build: passou
npm audit --audit-level=critical: found 0 vulnerabilities
```

O build executou `tsc -b` e `vite build`, validando também os tipos TypeScript atualizados para seleção de solver, comparação e benchmarks. Durante a validação, o `npm audit` identificou vulnerabilidade crítica em `vitest < 3.2.6`; a equipe aplicou `npm audit fix`, atualizando o lockfile para `vitest 3.2.6` e removendo vulnerabilidades críticas.

## 10. Atendimento aos requisitos da entrega

| Critério | Evidência |
| --- | --- |
| Otimização implementada | Solver Dantzig-Wolfe + Simplex em `apps/backend/app/modules/otimizador`. |
| Segunda solução com biblioteca pronta | Solver SciPy HiGHS em `reference_solver.py`. |
| Seleção de algoritmo | Campo `solver` em `POST /otimizacoes`. |
| Comparação entre soluções | `POST /otimizacoes/comparar` e `GET /otimizacoes/comparar/{scenario_id}`. |
| Persistência de dados | Banco para datasets/cenários/runs/resultados; storage para comparações, benchmarks e exportações. |
| Visualização da solução | Interface web com simulador, comparação, clusters, risco-retorno, resultados individuais e detalhe por cliente. |
| Validação de restrições | `evaluate_solution_viability` aplicado aos dois solvers. |
| Benchmarks essenciais | `POST /otimizacoes/benchmark/validar` e script `validate_partner_benchmarks.py`. |
| Testes automatizados | `303 passed` na API back-end, `28 passed` na bateria focada em solvers, `47 passed` no Simplex standalone e `30 passed` na interface web. |
| Segurança de dependências da interface | `npm audit --audit-level=critical` retornou `found 0 vulnerabilities`. |
| Documentação de integração | `apps/frontend/docs/integracao-otimizador-solvers.md`. |

## 11. Procedimento de reprodução operacional

### Back-end com Docker

```bash
cd apps/backend
docker compose up -d --build
curl -sS http://localhost:8000/health
```

### Interface web

```bash
cd apps/frontend
npm install
npm run dev
```

### Testes da API back-end

```bash
cd apps/backend
uv run --with pytest pytest -q
```

### Testes da interface web

```bash
cd apps/frontend
npm run lint
npm run test:run
npm run build
npm audit --audit-level=critical
```

### Validação dos benchmarks essenciais

```bash
cd apps/backend
uv run python scripts/validate_partner_benchmarks.py
```

Ou via API:

```bash
curl -sS -X POST http://localhost:8000/otimizacoes/benchmark/validar \
  -H 'Content-Type: application/json' \
  -d '{}'
```
