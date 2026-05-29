# Integracao do Frontend com Simulacao e Resultados

Este documento descreve como o frontend React deve integrar os modulos
implementados do backend:

- `simulacao`
- `resultados`

O frontend atual ja possui as telas e componentes principais, mas ainda nao
possui camada de API nem chamadas HTTP implementadas. Portanto, este documento
serve como contrato de implementacao para transformar os placeholders atuais em
fluxos funcionais.

## Estado atual do frontend

Stack:

- React 19
- TypeScript
- Vite
- Tailwind CSS
- React Router

Rotas atuais:

| Rota | Pagina | Objetivo |
| --- | --- | --- |
| `/simulador` | `SimulatorPage` | Upload CSV, parametros e resumo pos-execucao |
| `/comparacao` | `ImpactAnalysisPage` | Analise comparativa, curva risco-retorno e impacto por cluster |
| `/historico` | `ResultsHistoryPage` | Tabela de resultados individuais |
| `/historico/:customerToken` | `CustomerDetailPage` | Detalhe de cliente |

Componentes atuais:

| Componente | Estado atual | Backend relacionado |
| --- | --- | --- |
| `CsvUploadDialog` | Placeholder | `POST /simulacoes/datasets/upload` |
| `OptimizationParametersForm` | Placeholder | `POST /simulacoes/cenarios` |
| `OptimizationSummary` | Placeholder | `GET /simulacoes/{run_id}/summary` |
| `StrategyComparisonCards` | Placeholder | `GET /simulacoes/{run_id}/comparison` |
| `RiskReturnChart` | Placeholder | `GET /simulacoes/{run_id}/risk-return-curve` |
| `ResultsTable` | Placeholder | `GET /resultados/{run_id}/clientes` |
| `CustomerDetailPage` | Placeholder | `GET /resultados/{run_id}/clientes/{token}` |

## Premissas de integracao

### URL base da API

O frontend deve ler a URL base do backend via variavel de ambiente Vite:

```env
VITE_API_BASE_URL=http://localhost:8000
```

Uso esperado:

```ts
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'
```

### Chaves de estado globais

O fluxo precisa manter estes valores compartilhados entre telas:

```ts
type SimulationSession = {
  datasetId?: number
  scenarioId?: number
  runId?: string
}
```

No estado atual do backend, `datasetId` e `scenarioId` sao inteiros, enquanto
`runId` e string.

Recomendacao:

- persistir `datasetId`, `scenarioId` e `runId` em estado React no primeiro
  momento;
- usar query params ou `localStorage` se for necessario sobreviver a reload;
- migrar para context/store apenas quando houver mais telas consumindo o mesmo
  estado.

### Importante sobre o otimizador

Os modulos `simulacao` e `resultados` estao implementados, mas o modulo
`otimizador` ainda esta como scaffold.

Consequencia para o frontend:

- o frontend ja consegue integrar upload, validacao, preview e criacao de
  cenario;
- o frontend so consegue exibir metricas e resultados reais depois que existir
  um `run_id` com dados salvos nas tabelas de metricas e resultados;
- enquanto o otimizador nao estiver pronto, o frontend pode trabalhar com
  `run_id` vindo de seed, fixture, script ou preenchimento manual.

## Fluxo funcional esperado

```mermaid
flowchart TD
    A["Usuario abre /simulador"] --> B["Upload CSV"]
    B --> C["POST /simulacoes/datasets/upload"]
    C --> D{"Dataset valido?"}
    D -->|"Nao"| E["Mostrar erros e preview"]
    D -->|"Sim"| F["Salvar datasetId"]
    F --> G["Usuario preenche parametros"]
    G --> H["POST /simulacoes/cenarios"]
    H --> I["Salvar scenarioId"]
    I --> J["Aguardar/receber runId"]
    J --> K["Carregar metricas de simulacao"]
    K --> L["/simulador e /comparacao"]
    J --> M["Carregar resultados individuais"]
    M --> N["/historico e detalhe do cliente"]
```

## Camada de API recomendada

Criar a pasta:

```text
src/services/api/
  client.ts
  simulacao.ts
  resultados.ts
```

### `client.ts`

Responsabilidade:

- montar URL absoluta;
- enviar headers comuns;
- parsear JSON;
- transformar erro HTTP em erro de aplicacao.

Modelo recomendado:

```ts
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'

export class ApiError extends Error {
  status: number
  detail: unknown

  constructor(status: number, detail: unknown) {
    super(`API request failed with status ${status}`)
    this.status = status
    this.detail = detail
  }
}

export async function apiRequest<T>(
  path: string,
  init?: RequestInit,
): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, init)
  const contentType = response.headers.get('content-type') ?? ''
  const body = contentType.includes('application/json')
    ? await response.json()
    : await response.text()

  if (!response.ok) {
    throw new ApiError(response.status, body)
  }

  return body as T
}
```

## Contratos TypeScript

### Simulacao

```ts
export type DatasetUploadResponse = {
  dataset_id: number
  filename: string
  row_count: number
  status: 'VALID' | 'INVALID'
  error_count: number
  warning_count: number
  created_at: string
}

export type DatasetRowPreview = {
  row_number: number
  token: string | null
  safra_ref_uso: string | null
  score_interno: number | null
  pd_produto: number | null
  capacidade_pagamento: number | null
  delta_capacidade_pagamento: number | null
  renda_estimada: number | null
  limite_ofertado: number | null
  flag_filtros: number | null
}

export type DatasetPreviewResponse = {
  dataset_id: number
  total_rows: number
  preview_rows: DatasetRowPreview[]
}

export type ValidationIssue = {
  row: number
  field: string
  message: string
  issue_type: 'error' | 'warning'
}

export type DatasetValidationResponse = {
  dataset_id: number
  status: 'VALID' | 'INVALID'
  error_count: number
  warning_count: number
  errors: ValidationIssue[]
  warnings: ValidationIssue[]
}

export type SimulationParametersInput = {
  dataset_id: number
  lgd: number
  taxa_uso: number
  multiplo_limite?: number
  limite_minimo?: number
  limite_maximo?: number
  piso_operacionalizacao?: number | null
  tolerancia_risco_fisico?: number
  tolerancia_risco_financeiro?: number
}

export type ScenarioResponse = {
  id: number
  dataset_id: number
  lgd: number
  taxa_uso: number
  multiplo_limite: number
  limite_minimo: number
  limite_maximo: number
  piso_operacionalizacao: number | null
  tolerancia_risco_fisico: number
  tolerancia_risco_financeiro: number
  created_at: string
}

export type SummaryCard = {
  label: string
  value: unknown
  unit: string | null
  delta: number | null
}

export type SimulationSummaryResponse = {
  run_id: string
  scenario_id: number
  cards: SummaryCard[]
}

export type SimulationComparisonResponse = {
  run_id: string
  baseline: {
    limite_total: number
    limite_medio: number
    receita_projetada: number
    perda_esperada: number
    inadimplencia_fisica: number
    inadimplencia_financeira: number
  }
  optimized: {
    publico_elegivel: number
    limite_total: number
    limite_medio: number
    receita_projetada: number
    perda_esperada: number
    rentabilidade_esperada: number
    inadimplencia_fisica: number
    inadimplencia_financeira: number
  }
  delta_limite_total: number
  delta_receita: number
  delta_inadimplencia_fisica: number
}

export type SimulationDistributionResponse = {
  run_id: string
  dimension: 'renda' | 'risco' | 'safra' | 'decisao'
  buckets: Array<{
    label: string
    count: number
    limite_medio: number
    receita: number
  }>
}

export type RiskReturnCurveResponse = {
  run_id: string
  points: Array<{
    pd_medio: number
    rentabilidade: number
    decil: string
    client_count: number
  }>
}

export type ClusterImpactResponse = {
  run_id: string
  clusters: Array<{
    decil: string
    client_count: number
    limite_medio_atual: number
    limite_medio_novo: number
    variacao_percentual: number
    inadimplencia_media: number
  }>
}
```

### Resultados

```ts
export type ClientResultResponse = {
  token: string
  safra_ref_uso: string | null
  score_interno: number | null
  pd_produto: number | null
  renda_estimada: number | null
  delta_capacidade_pagamento: number | null
  limite_atual: number
  novo_limite: number
  variacao_absoluta: number
  variacao_percentual: number
  decil_risco: string | null
  perfil_risco: string | null
  decisao: string
  receita_esperada: number
  perda_esperada: number
  rentabilidade_esperada: number
}

export type ClientDetailResponse = ClientResultResponse & {
  raw_data: Record<string, unknown>
}

export type ClientResultsPage = {
  items: ClientResultResponse[]
  pagination: {
    page: number
    page_size: number
    total: number
  }
}

export type ResultsComparisonResponse = {
  run_id: string
  baseline: Record<string, number>
  otimizado: Record<string, number>
  delta: Record<string, number>
}

export type ResultsDistributionResponse = {
  run_id: string
  dimension: 'decil_risco' | 'perfil_risco' | 'safra' | 'decisao'
  items: Array<{
    dimension: string
    bucket: string
    count: number
    limite_atual_total: number
    novo_limite_total: number
    variacao_total: number
    rentabilidade_esperada_total: number
    pd_medio: number | null
  }>
}

export type HistoryItem = {
  run_id: string
  job_id: string
  scenario_id: string
  dataset_id: string
  status: string
  objective_value: number | null
  created_at: string
  completed_at: string | null
}

export type ExportResponse = {
  export_id: string
  run_id: string
  job_id: string
  export_type: 'csv' | 'excel'
  status: string
  storage_path: string | null
  download_url: string | null
  error_message: string | null
}

export type AuditLogResponse = {
  id: number
  run_id: string | null
  event_type: string
  actor_id: string
  details: Record<string, unknown>
  created_at: string
}
```

## Servicos de API

### `simulacao.ts`

```ts
import { apiRequest } from './client'

export async function uploadDataset(file: File) {
  const formData = new FormData()
  formData.append('file', file)

  return apiRequest<DatasetUploadResponse>('/simulacoes/datasets/upload', {
    method: 'POST',
    body: formData,
  })
}

export function getDatasetPreview(datasetId: number, limit = 20, offset = 0) {
  return apiRequest<DatasetPreviewResponse>(
    `/simulacoes/datasets/${datasetId}/preview?limit=${limit}&offset=${offset}`,
  )
}

export function getDatasetValidation(datasetId: number) {
  return apiRequest<DatasetValidationResponse>(
    `/simulacoes/datasets/${datasetId}/validation`,
  )
}

export function createScenario(payload: SimulationParametersInput) {
  return apiRequest<ScenarioResponse>('/simulacoes/cenarios', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export function getSimulationSummary(runId: string) {
  return apiRequest<SimulationSummaryResponse>(`/simulacoes/${runId}/summary`)
}

export function getSimulationComparison(runId: string) {
  return apiRequest<SimulationComparisonResponse>(`/simulacoes/${runId}/comparison`)
}

export function getSimulationDistributions(
  runId: string,
  by: 'renda' | 'risco' | 'safra' | 'decisao',
) {
  return apiRequest<SimulationDistributionResponse>(
    `/simulacoes/${runId}/distributions?by=${by}`,
  )
}

export function getRiskReturnCurve(runId: string) {
  return apiRequest<RiskReturnCurveResponse>(
    `/simulacoes/${runId}/risk-return-curve`,
  )
}

export function getClusterImpact(runId: string) {
  return apiRequest<ClusterImpactResponse>(`/simulacoes/${runId}/cluster-impact`)
}
```

### `resultados.ts`

```ts
import { apiRequest } from './client'

export type ClientFilters = {
  search?: string
  decil_risco?: string
  perfil_risco?: string
  variacao?: 'aumento' | 'reducao' | 'manutencao'
  safra?: string
  score_min?: number
  score_max?: number
  pd_min?: number
  pd_max?: number
  renda_min?: number
  renda_max?: number
  page?: number
  page_size?: number
}

function toQuery(params: Record<string, string | number | undefined>) {
  const search = new URLSearchParams()
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== '') search.set(key, String(value))
  })
  return search.toString()
}

export function getHistory(limit = 50) {
  return apiRequest<HistoryItem[]>(`/resultados/historico?limit=${limit}`)
}

export function getClientResults(runId: string, filters: ClientFilters = {}) {
  const query = toQuery({ page: 1, page_size: 20, ...filters })
  return apiRequest<ClientResultsPage>(`/resultados/${runId}/clientes?${query}`)
}

export function getClientDetail(runId: string, token: string, actorId?: string) {
  return apiRequest<ClientDetailResponse>(
    `/resultados/${runId}/clientes/${encodeURIComponent(token)}`,
    {
      headers: actorId ? { 'X-User-Id': actorId } : undefined,
    },
  )
}

export function getResultsComparison(runId: string) {
  return apiRequest<ResultsComparisonResponse>(`/resultados/${runId}/comparison`)
}

export function getResultsDistributions(
  runId: string,
  dimension: 'decil_risco' | 'perfil_risco' | 'safra' | 'decisao',
) {
  return apiRequest<ResultsDistributionResponse>(
    `/resultados/${runId}/distributions?dimension=${dimension}`,
  )
}

export function requestExport(runId: string, exportType: 'csv' | 'excel') {
  return apiRequest<ExportResponse>(`/resultados/${runId}/exports`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ export_type: exportType }),
  })
}

export function getExport(runId: string, exportId: string) {
  return apiRequest<ExportResponse>(`/resultados/${runId}/exports/${exportId}`)
}

export function getAuditLogs(runId?: string) {
  const query = runId ? `?run_id=${encodeURIComponent(runId)}` : ''
  return apiRequest<AuditLogResponse[]>(`/resultados/auditoria${query}`)
}
```

## Integracao por tela

### `/simulador`

Arquivo:

```text
src/pages/SimulatorPage.tsx
```

Componentes:

- `CsvUploadDialog`
- `OptimizationParametersForm`
- `OptimizationSummary`

#### `CsvUploadDialog`

Responsabilidades:

- selecionar arquivo `.csv`;
- chamar `uploadDataset(file)`;
- guardar `dataset_id`;
- buscar `getDatasetValidation(dataset_id)`;
- buscar `getDatasetPreview(dataset_id)`;
- exibir erros/warnings se dataset vier `INVALID`;
- habilitar formulario de parametros apenas quando `status === 'VALID'`.

Estados de UI:

| Estado | Comportamento |
| --- | --- |
| `idle` | usuario ainda nao selecionou CSV |
| `uploading` | desabilitar controles e mostrar progresso simples |
| `valid` | mostrar resumo do dataset e preview |
| `invalid` | mostrar erros e preview |
| `error` | mostrar erro HTTP/rede |

#### `OptimizationParametersForm`

Responsabilidades:

- receber `datasetId`;
- controlar campos `lgd`, `taxa_uso`, `multiplo_limite`, `limite_minimo`,
  `limite_maximo`, `piso_operacionalizacao`, `tolerancia_risco_fisico`,
  `tolerancia_risco_financeiro`;
- validar no frontend antes de enviar;
- chamar `createScenario(payload)`;
- guardar `scenario_id`.

Validacoes minimas no frontend:

- `lgd` entre `0` e `1`;
- `taxa_uso` entre `0` e `1`;
- `limite_minimo >= 0`;
- `limite_maximo >= limite_minimo`;
- `multiplo_limite >= 1`;
- tolerancias entre `0` e `10`;
- `datasetId` obrigatorio.

#### `OptimizationSummary`

Responsabilidades:

- receber `runId`;
- chamar `getSimulationSummary(runId)`;
- renderizar `cards`;
- se o backend retornar `404`, mostrar estado "Aguardando resultados".

Observacao:

Enquanto o otimizador nao estiver implementado, esta area deve aceitar um
`runId` de teste/manual ou permanecer em estado vazio apos criar o cenario.

### `/comparacao`

Arquivo:

```text
src/pages/ImpactAnalysisPage.tsx
```

Componentes:

- `StrategyComparisonCards`
- `RiskReturnChart`
- painel de impacto por cluster

#### `StrategyComparisonCards`

Responsabilidade:

- chamar `getSimulationComparison(runId)`;
- mostrar baseline, otimizado e deltas.

Campos principais:

- `baseline.limite_total`
- `optimized.limite_total`
- `delta_limite_total`
- `baseline.receita_projetada`
- `optimized.receita_projetada`
- `delta_receita`
- `baseline.inadimplencia_fisica`
- `optimized.inadimplencia_fisica`
- `delta_inadimplencia_fisica`

#### `RiskReturnChart`

Responsabilidade:

- chamar `getRiskReturnCurve(runId)`;
- renderizar pontos por decil.

Campos:

- eixo X: `pd_medio`;
- eixo Y: `rentabilidade`;
- label: `decil`;
- tooltip: `client_count`.

Como o projeto ainda nao possui biblioteca de graficos, opcoes:

- renderizar tabela/mini-chart com CSS inicialmente;
- adicionar biblioteca de chart depois, se permitido.

#### Impacto por cluster

Responsabilidade:

- chamar `getClusterImpact(runId)`;
- renderizar tabela com:
  - `decil`;
  - `client_count`;
  - `limite_medio_atual`;
  - `limite_medio_novo`;
  - `variacao_percentual`;
  - `inadimplencia_media`.

### `/historico`

Arquivo:

```text
src/pages/ResultsHistoryPage.tsx
```

Componente:

- `ResultsTable`

#### `ResultsTable`

Responsabilidades:

- carregar historico com `getHistory()`;
- permitir selecionar um `runId`;
- carregar resultados com `getClientResults(runId, filters)`;
- renderizar filtros, paginacao e tabela;
- chamar `requestExport(runId, 'csv' | 'excel')`.

Colunas recomendadas:

| Coluna | Campo |
| --- | --- |
| Token | `token` |
| Safra | `safra_ref_uso` |
| Score | `score_interno` |
| PD | `pd_produto` |
| Renda | `renda_estimada` |
| Limite atual | `limite_atual` |
| Novo limite | `novo_limite` |
| Variacao | `variacao_absoluta` / `variacao_percentual` |
| Decil | `decil_risco` |
| Perfil | `perfil_risco` |
| Decisao | `decisao` |

Filtros de UI:

- busca por token;
- decil;
- perfil de risco;
- variacao;
- safra;
- score minimo/maximo;
- PD minimo/maximo;
- renda minima/maxima.

Rota de detalhe recomendada:

```text
/historico/:runId/clientes/:customerToken
```

A rota atual e:

```text
/historico/:customerToken
```

Para integrar corretamente com o backend, a rota deve incluir `runId`, porque o
endpoint de detalhe precisa de `run_id` e `token`.

### `/historico/:customerToken`

Arquivo:

```text
src/pages/CustomerDetailPage.tsx
```

Recomendacao de ajuste de rota:

```tsx
{
  path: 'historico/:runId/clientes/:customerToken',
  element: <CustomerDetailPage />,
}
```

Responsabilidades:

- ler `runId` e `customerToken` de `useParams`;
- chamar `getClientDetail(runId, customerToken)`;
- exibir dados calculados, dados brutos e justificativa/auditoria;
- chamar `getAuditLogs(runId)` se a tela precisar listar eventos do run.

## Mapeamento de componentes para endpoints

| Componente | Endpoint principal | Quando chamar |
| --- | --- | --- |
| `CsvUploadDialog` | `POST /simulacoes/datasets/upload` | Ao confirmar upload |
| `CsvUploadDialog` | `GET /simulacoes/datasets/{id}/validation` | Apos upload |
| `CsvUploadDialog` | `GET /simulacoes/datasets/{id}/preview` | Apos upload ou paginacao do preview |
| `OptimizationParametersForm` | `POST /simulacoes/cenarios` | Ao salvar parametros |
| `OptimizationSummary` | `GET /simulacoes/{runId}/summary` | Quando houver `runId` |
| `StrategyComparisonCards` | `GET /simulacoes/{runId}/comparison` | Ao abrir comparacao |
| `RiskReturnChart` | `GET /simulacoes/{runId}/risk-return-curve` | Ao abrir comparacao |
| Painel cluster | `GET /simulacoes/{runId}/cluster-impact` | Ao abrir comparacao |
| `ResultsTable` | `GET /resultados/historico` | Ao abrir historico |
| `ResultsTable` | `GET /resultados/{runId}/clientes` | Ao selecionar/carregar run |
| `ResultsTable` | `POST /resultados/{runId}/exports` | Ao clicar exportar |
| `CustomerDetailPage` | `GET /resultados/{runId}/clientes/{token}` | Ao abrir detalhe |
| `CustomerDetailPage` | `GET /resultados/auditoria?run_id={runId}` | Opcional, para trilha de auditoria |

## Tratamento de erros

### `400`

Erro de parametro invalido.

Exemplos:

- dimensao invalida em distribuicoes;
- tipo de exportacao invalido.

UI recomendada:

- mostrar mensagem inline;
- manter dados anteriores se existirem.

### `404`

Recurso nao encontrado.

Casos esperados:

- dataset inexistente;
- cenario inexistente;
- metricas ainda nao geradas para `runId`;
- resultados ainda nao gerados para `runId`;
- cliente inexistente naquele run.

UI recomendada:

- para metricas/resultados: mostrar estado vazio "Resultados ainda nao
  disponiveis";
- para detalhe: redirecionar ou mostrar erro de cliente nao encontrado.

### `422`

Payload invalido.

Casos esperados:

- tentar criar cenario com dataset invalido;
- parametros fora das faixas permitidas.

UI recomendada:

- destacar campos invalidos;
- exibir erros do backend quando disponiveis.

### Erro de rede

UI recomendada:

- mostrar acao "Tentar novamente";
- nao limpar formulario nem filtros.

## Formatacao de valores

Criar helpers em:

```text
src/utils/formatters.ts
```

Sugestao:

```ts
export const formatCurrency = (value: number) =>
  new Intl.NumberFormat('pt-BR', {
    style: 'currency',
    currency: 'BRL',
  }).format(value)

export const formatPercent = (value: number, digits = 2) =>
  new Intl.NumberFormat('pt-BR', {
    style: 'percent',
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(value)

export const formatNumber = (value: number) =>
  new Intl.NumberFormat('pt-BR').format(value)
```

Atencao:

- `pd_produto`, inadimplencia e variacoes sao enviados como decimais;
- `0.05` deve ser exibido como `5,00%`;
- valores monetarios devem ser exibidos em reais.

## Sequencia de implementacao recomendada

1. Criar `src/services/api/client.ts`.
2. Criar tipos e servicos `simulacao.ts` e `resultados.ts`.
3. Criar estado local em `SimulatorPage` para `datasetId`, `scenarioId` e
   `runId`.
4. Implementar `CsvUploadDialog` com upload, validation e preview.
5. Implementar `OptimizationParametersForm` com validacao e criacao de cenario.
6. Ajustar rota de detalhe para incluir `runId`.
7. Implementar `ResultsTable` com historico, filtros e paginacao.
8. Implementar `CustomerDetailPage` com `runId` + `token`.
9. Implementar componentes de comparacao usando endpoints de simulacao.
10. Implementar exportacao CSV/Excel.

## Cenarios de teste manual

### Upload valido

Arquivo:

```text
algoritmo_simplex/analise_modelo/csv_teste.csv
```

Resultado esperado:

- upload retorna `201`;
- status do dataset e `VALID`;
- `error_count = 0`;
- `warning_count = 0`;
- preview carrega linhas.

### Upload invalido

Usar CSV com `token` vazio.

Resultado esperado:

- upload retorna `201`;
- status do dataset e `INVALID`;
- validation lista erro no campo `token`;
- preview ainda funciona e mostra `token: null`.

### Cenario valido

Depois de upload valido:

- preencher parametros validos;
- enviar `POST /simulacoes/cenarios`;
- resposta retorna `id` do cenario.

### Resultados ainda indisponiveis

Com `runId` sem metricas:

- `GET /simulacoes/{runId}/summary` retorna `404`;
- UI deve mostrar estado vazio, nao erro fatal.

### Resultados disponiveis

Com `runId` populado por seed/script:

- `/comparacao` carrega summary/comparison/risk-return/cluster-impact;
- `/historico` carrega clientes;
- detalhe do cliente abre com `runId` e `token`;
- exportacao gera `ExportResponse`.

## Checklist de aceite

- Upload de CSV valido funciona.
- Upload de CSV invalido mostra erros sem quebrar preview.
- Formulario de parametros impede payload invalido.
- Cenario so e criado para dataset valido.
- `runId` e tratado como string em todo o frontend.
- Telas de metricas lidam com `404` como "resultado ainda indisponivel".
- Tabela de resultados suporta filtros e paginacao.
- Detalhe de cliente usa `runId` e `token`.
- Exportacao CSV e Excel exibem status e link/caminho retornado.
- Valores monetarios e percentuais sao formatados em `pt-BR`.
