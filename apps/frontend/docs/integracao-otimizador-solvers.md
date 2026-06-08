# Integração Web: seleção de algoritmo e comparação de solvers

Este guia documenta os contratos do backend para o frontend integrar:

- seleção do solver na execução assíncrona;
- comparação síncrona entre `dantzig_wolfe` e `highs`;
- recuperação de comparações persistidas;
- validação de benchmarks essenciais.

Base URL local:

```txt
http://localhost:8000
```

No frontend, a base vem de `VITE_API_BASE_URL`.

Header opcional:

```txt
X-User-Id: usuario-web
```

Se omitido, o backend usa `anonymous`.

## Solvers disponíveis

| Valor recomendado | Aliases aceitos | Uso |
| --- | --- | --- |
| `dantzig_wolfe` | `dw`, `dantzig-wolfe`, `simplex` | Solver principal do projeto |
| `highs` | `scipy_highs`, `scipy-highs`, `referencia`, `reference` | Solver de referência SciPy HiGHS |

Labels sugeridos na UI:

```ts
const solverOptions = [
  { value: 'dantzig_wolfe', label: 'Dantzig-Wolfe' },
  { value: 'highs', label: 'HiGHS referência' },
] as const
```

## 1. Execução assíncrona com seleção de solver

Fluxo recomendado:

1. Upload do CSV.
2. Criar cenário.
3. Criar otimização com `solver`.
4. Fazer polling de status.
5. Buscar metadados completos do run.
6. Usar endpoints de resultados já existentes.

### 1.1 Upload CSV

```http
POST /simulacoes/datasets/upload
Content-Type: multipart/form-data
```

Resposta:

```json
{
  "dataset_id": 10,
  "filename": "base.csv",
  "row_count": 1000,
  "status": "VALID",
  "error_count": 0,
  "warning_count": 0,
  "created_at": "2026-06-08T20:44:00"
}
```

### 1.2 Criar cenário

```http
POST /simulacoes/cenarios
Content-Type: application/json
```

Payload:

```json
{
  "dataset_id": 10,
  "lgd": 0.8,
  "taxa_uso": 0.75,
  "multiplo_limite": 50,
  "limite_minimo": 200,
  "limite_maximo": 25000,
  "volume_max": null,
  "piso_operacionalizacao": null,
  "tolerancia_risco_fisico": 5,
  "tolerancia_risco_financeiro": 5
}
```

Resposta:

```json
{
  "id": 12,
  "dataset_id": 10,
  "lgd": 0.8,
  "taxa_uso": 0.75,
  "multiplo_limite": 50,
  "limite_minimo": 200,
  "limite_maximo": 25000,
  "volume_max": null,
  "piso_operacionalizacao": null,
  "tolerancia_risco_fisico": 5,
  "tolerancia_risco_financeiro": 5,
  "created_at": "2026-06-08T20:44:00"
}
```

### 1.3 Rodar otimização escolhendo solver

```http
POST /otimizacoes
Content-Type: application/json
```

Payload:

```json
{
  "scenario_id": 12,
  "solver": "dantzig_wolfe",
  "user_id": "frontend-user"
}
```

`solver` é opcional. O padrão é `dantzig_wolfe`.

Resposta inicial:

```json
{
  "run_id": "20387318-5c34-4778-af7b-20b2a9278974",
  "job_id": "79561b7d-a911-45d2-88c8-9d68589ef2fa",
  "scenario_id": 12,
  "dataset_id": 10,
  "status": "QUEUED",
  "solver_name": null,
  "objective_value": null,
  "requested_solver": "dantzig_wolfe",
  "execution_time_ms": null,
  "feasible": null,
  "error_message": null,
  "metadata": {
    "requested_solver": "dantzig_wolfe",
    "celery_task_id": "..."
  }
}
```

### 1.4 Polling

```http
GET /otimizacoes/{run_id}/status
```

Estados possíveis:

```txt
PENDING
QUEUED
VALIDATING_DATASET
RUNNING_OPTIMIZATION
SAVING_RESULTS
COMPLETED
FAILED
CANCELED
```

Resposta:

```json
{
  "run_id": "20387318-5c34-4778-af7b-20b2a9278974",
  "job_id": "79561b7d-a911-45d2-88c8-9d68589ef2fa",
  "status": "COMPLETED",
  "error_message": null
}
```

Quando `status === "COMPLETED"`, buscar o run completo:

```http
GET /otimizacoes/{run_id}
```

Resposta completa:

```json
{
  "run_id": "20387318-5c34-4778-af7b-20b2a9278974",
  "job_id": "79561b7d-a911-45d2-88c8-9d68589ef2fa",
  "scenario_id": 12,
  "dataset_id": 10,
  "status": "COMPLETED",
  "solver_name": "dantzig_wolfe_simplex",
  "objective_value": 97039.52,
  "requested_solver": "dantzig_wolfe",
  "execution_time_ms": 6.806,
  "feasible": true,
  "error_message": null,
  "metadata": {
    "requested_solver": "dantzig_wolfe",
    "solver_name": "dantzig_wolfe_simplex",
    "objective_value": 97039.52,
    "objective_function_value": 14606.42,
    "execution_time_ms": 6.806,
    "feasible": true,
    "source_rows": 1000,
    "n_elegiveis": 340,
    "n_aprovados": 151,
    "viability": {
      "feasible": true,
      "volume_ok": true,
      "financial_risk_ok": true,
      "physical_risk_ok": true,
      "bounds_ok": true,
      "eligibility_ok": true,
      "post_processing_ok": true,
      "volume_total": 846600,
      "volume_max": 1033900,
      "financial_risk_lhs": -991017.3875,
      "inadimplencia_fisica": 0.058466887417,
      "base_inad_fisica": 1
    }
  }
}
```

### Observação sobre valores de objetivo

Use estes nomes com cuidado:

| Campo | Significado | Uso na UI |
| --- | --- | --- |
| `objective_function_value` | FO do PL contínuo, antes do pós-processamento | Comparar qualidade dos solvers |
| `objective_value` | Rentabilidade final após arredondamento/piso por cliente | Mostrar resultado final de negócio |

Para comparação técnica entre algoritmos, use `objective_function_value`.

## 2. Comparação entre os dois solvers

Este endpoint executa o mesmo cenário nos dois solvers em uma única chamada e salva o snapshot no storage do backend.

```http
POST /otimizacoes/comparar
Content-Type: application/json
```

Payload recomendado para tela web:

```json
{
  "scenario_id": 12,
  "include_client_results": false
}
```

Payload para prévia por cliente:

```json
{
  "scenario_id": 12,
  "include_client_results": true,
  "max_client_results": 100
}
```

Resposta:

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

Campos principais para a tela de comparação:

| Campo | Uso recomendado |
| --- | --- |
| `solvers.dantzig_wolfe.objective_function_value` | FO técnica do DW |
| `solvers.highs.objective_function_value` | FO técnica do HiGHS |
| `comparison.objective_function_value_delta` | Delta técnico DW - HiGHS |
| `solvers.*.execution_time_ms` | Comparar tempo |
| `solvers.*.feasible` | Badge de viabilidade |
| `comparison.both_feasible` | Gate geral de sucesso |
| `comparison.clients_with_different_limits` | Indicar diferenças por cliente |
| `comparison.max_abs_limit_delta` | Maior diferença de limite |

## 3. Recuperar comparação salva

Última comparação do cenário:

```http
GET /otimizacoes/comparar/{scenario_id}?include_client_results=false
```

Comparação específica:

```http
GET /otimizacoes/comparar/{scenario_id}?comparison_id={comparison_id}&include_client_results=false
```

Com limite de clientes retornados:

```http
GET /otimizacoes/comparar/{scenario_id}?include_client_results=true&max_client_results=100
```

Resposta: mesmo contrato de `POST /otimizacoes/comparar`.

## 4. Validação de benchmarks essenciais

Endpoint de apoio para QA/backoffice. Não precisa ficar no fluxo principal do usuário final.

```http
POST /otimizacoes/benchmark/validar
Content-Type: application/json
```

Payload:

```json
{
  "scenario_ids": ["modelagem_csv_teste", "base_ref_M1_v2_amostra"],
  "objective_tolerance": 0.01
}
```

Para rodar todos os cenários versionados:

```json
{}
```

Resposta:

```json
{
  "validation_id": "7d6239c7-b13b-4a0c-9bbb-cc82b43b44d5",
  "created_at": "2026-06-08T20:44:56Z",
  "storage_path": "/app/storage/benchmark_validations/7d6239c7-b13b-4a0c-9bbb-cc82b43b44d5.json",
  "status": "PASSED",
  "total_scenarios": 2,
  "passed_scenarios": 2,
  "failed_scenarios": 0,
  "scenarios": [
    {
      "scenario_id": "base_ref_M1_v2_amostra",
      "description": "M1 essential sample with 1,000 rows used by the backend integration flow.",
      "row_count": 1000,
      "status": "PASSED",
      "failed_checks": [],
      "modeling_adjustments": ["Nenhum ajuste de modelagem necessario."],
      "objective_tolerance": 0.01,
      "benchmark": {
        "objective_function_value": 14606.42,
        "objective_value": 97039.52,
        "source": "scipy_highs_reference baseline for base_ref_M1_v2_amostra"
      },
      "solvers": {},
      "comparison": {
        "candidate_minus_partner_benchmark_fo": 0,
        "candidate_minus_reference_fo": 0,
        "all_constraints_satisfied": true
      }
    }
  ]
}
```

Recuperar última validação:

```http
GET /otimizacoes/benchmark/validacoes/latest
```

Recuperar validação por ID:

```http
GET /otimizacoes/benchmark/validacoes/{validation_id}
```

## 5. Funções já expostas no frontend

As funções abaixo foram adicionadas em `src/services/api.ts`.

```ts
api.startOptimization(scenarioId, 'dantzig_wolfe')
api.startOptimization(scenarioId, 'highs')

api.compareSolvers({
  scenario_id: scenarioId,
  include_client_results: false,
})

api.getSolverComparison(scenarioId, {
  include_client_results: false,
})

api.getSolverComparison(scenarioId, {
  comparison_id: comparisonId,
  include_client_results: true,
  max_client_results: 100,
})

api.validateBenchmarks({})
api.getBenchmarkValidation('latest')
```

## 6. Tipos TypeScript principais

Os tipos completos estão em `src/services/types.ts`.

```ts
type SolverChoice =
  | 'dantzig_wolfe'
  | 'dw'
  | 'dantzig-wolfe'
  | 'simplex'
  | 'highs'
  | 'scipy_highs'
  | 'scipy-highs'
  | 'referencia'
  | 'reference'

type NormalizedSolver = 'dantzig_wolfe' | 'highs'

interface OptimizationCompareRequest {
  scenario_id: number
  include_client_results?: boolean
  max_client_results?: number | null
}

interface OptimizationCompareResponse {
  comparison_id: string
  created_at: string
  scenario_id: number
  dataset_id: number
  storage_path?: string | null
  solvers: Record<NormalizedSolver, SolverComparisonResult>
  comparison: SolverComparisonSummary
  client_comparisons?: ClientLimitComparison[] | null
}
```

## 7. Recomendações de UI

- No formulário de execução, usar um select/segmented control com `Dantzig-Wolfe` e `HiGHS referência`.
- Na tela de comparação técnica, chamar `POST /otimizacoes/comparar` com `include_client_results=false` por padrão.
- Para uma tabela de deltas por cliente, carregar sob demanda com `include_client_results=true` e `max_client_results`.
- Exibir `feasible=false` como alerta; se `both_feasible=false`, não tratar a comparação como válida.
- Para ranking técnico dos solvers, usar `objective_function_value`.
- Para cards de impacto de negócio, usar `objective_value`, `volume_total`, `approved_clients` e os endpoints de `/simulacoes/{run_id}`.

## 8. Erros esperados

Formato padrão:

```json
{
  "detail": "Scenario not found."
}
```

Casos comuns:

| Status | Quando ocorre |
| --- | --- |
| `400` | dataset inválido associado ao cenário ou cenário essencial desconhecido |
| `404` | cenário, run ou relatório não encontrado |
| `409` | tentativa de cancelar/reprocessar run em estado final |
| `422` | payload inválido ou solver não suportado |

Tratamento recomendado:

```ts
try {
  const response = await api.compareSolvers({ scenario_id: scenarioId })
  // render
} catch (err) {
  if (err instanceof ApiError) {
    // err.status e err.message vêm do backend
  }
}
```
