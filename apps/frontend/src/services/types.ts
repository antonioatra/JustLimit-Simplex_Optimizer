/** Tipos do contrato da API. snake_case espelhando os schemas Pydantic do backend. */

export interface DatasetUploadResponse {
  dataset_id: number
  filename: string
  row_count: number
  status: 'VALID' | 'INVALID'
  error_count: number
  warning_count: number
  created_at: string
}

export interface ValidationIssue {
  row: number
  field: string
  message: string
  issue_type: 'error' | 'warning'
}

export interface DatasetValidationResponse {
  dataset_id: number
  status: string
  error_count: number
  warning_count: number
  errors: ValidationIssue[]
  warnings: ValidationIssue[]
}

export interface SimulationParametersInput {
  dataset_id: number
  lgd: number
  taxa_uso: number
  multiplo_limite?: number
  limite_minimo?: number
  limite_maximo?: number
  volume_max?: number | null
  piso_operacionalizacao?: number | null
  tolerancia_risco_fisico?: number
  tolerancia_risco_financeiro?: number
}

export interface ScenarioResponse {
  id: number
  dataset_id: number
  lgd: number
  taxa_uso: number
  multiplo_limite: number
  limite_minimo: number
  limite_maximo: number
  volume_max: number | null
  piso_operacionalizacao: number | null
  tolerancia_risco_fisico: number
  tolerancia_risco_financeiro: number
  created_at: string
}

export type SolverChoice =
  | 'dantzig_wolfe'
  | 'dw'
  | 'dantzig-wolfe'
  | 'simplex'
  | 'highs'
  | 'scipy_highs'
  | 'scipy-highs'
  | 'referencia'
  | 'reference'

export type NormalizedSolver = 'dantzig_wolfe' | 'highs'

export type OptimizationStatus =
  | 'PENDING' | 'QUEUED' | 'VALIDATING_DATASET' | 'RUNNING_OPTIMIZATION'
  | 'SAVING_RESULTS' | 'CALCULATING_METRICS' | 'MATERIALIZING_RESULTS'
  | 'COMPLETED' | 'FAILED' | 'CANCELED'

export interface OptimizationCreateRequest {
  scenario_id: number
  user_id?: string | null
  solver?: SolverChoice
}

export interface SolverViability {
  feasible: boolean
  volume_ok: boolean
  financial_risk_ok: boolean
  physical_risk_ok: boolean
  bounds_ok: boolean
  eligibility_ok: boolean
  post_processing_ok: boolean
  volume_total: number
  volume_max: number
  financial_risk_lhs: number
  inadimplencia_fisica: number
  base_inad_fisica: number
}

export interface OptimizationRunResponse {
  run_id: string
  job_id: string
  scenario_id: number
  dataset_id: number
  status: OptimizationStatus
  solver_name?: string | null
  objective_value?: number | null
  requested_solver?: NormalizedSolver | null
  execution_time_ms?: number | null
  feasible?: boolean | null
  error_message?: string | null
  // false enquanto a tabela de resultados por-cliente ainda está sendo gravada
  // (a run já pode estar COMPLETED com sumário/métricas disponíveis).
  results_ready?: boolean
  metadata: Record<string, unknown>
}

export interface OptimizationStatusResponse {
  run_id: string
  job_id: string
  status: OptimizationStatus
  error_message?: string | null
  results_ready?: boolean
}

export interface RetryResponse {
  run_id: string
  job_id: string
  status: OptimizationStatus
  celery_task_id: string
}

export interface OptimizationCompareRequest {
  scenario_id: number
  include_client_results?: boolean
  max_client_results?: number | null
}

export interface SolverComparisonResult {
  solver: NormalizedSolver
  solver_name: string
  objective_value: number
  objective_function_value: number
  execution_time_ms: number
  feasible: boolean
  volume_total: number
  approved_clients: number
  client_count: number
  metadata: Record<string, unknown>
  client_results?: ClientResultResponse[] | null
}

export interface ClientLimitComparison {
  token: string
  dantzig_wolfe_novo_limite: number
  highs_novo_limite: number
  delta_novo_limite: number
  dantzig_wolfe_decisao?: string | null
  highs_decisao?: string | null
}

export interface SolverComparisonSummary {
  objective_value_delta: number
  objective_function_value_delta: number
  execution_time_ms_delta: number
  volume_total_delta: number
  approved_clients_delta: number
  common_clients: number
  clients_with_different_limits: number
  max_abs_limit_delta: number
  avg_abs_limit_delta: number
  both_feasible: boolean
}

export interface OptimizationCompareResponse {
  comparison_id: string
  created_at: string
  scenario_id: number
  dataset_id: number
  storage_path?: string | null
  solvers: Record<NormalizedSolver, SolverComparisonResult>
  comparison: SolverComparisonSummary
  client_comparisons?: ClientLimitComparison[] | null
}

export interface BenchmarkValidationRequest {
  scenario_ids?: string[] | null
  objective_tolerance?: number | null
}

export interface BenchmarkScenarioValidationResult {
  scenario_id: string
  description: string
  dataset_path: string
  row_count: number
  status: 'PASSED' | 'FAILED'
  failed_checks: string[]
  modeling_adjustments: string[]
  parameters: Record<string, unknown>
  objective_tolerance: number
  benchmark: Record<string, unknown>
  solvers: Record<string, Record<string, unknown>>
  comparison: Record<string, unknown>
}

export interface BenchmarkValidationResponse {
  validation_id: string
  created_at: string
  storage_path?: string | null
  status: 'PASSED' | 'FAILED'
  total_scenarios: number
  passed_scenarios: number
  failed_scenarios: number
  scenarios: BenchmarkScenarioValidationResult[]
}

export interface SummaryCard {
  label: string
  value: unknown
  unit?: string | null
  delta?: number | null
}

export interface SimulationSummaryResponse {
  run_id: string
  scenario_id: number
  cards: SummaryCard[]
}

export interface BaselineMetrics {
  limite_total: number
  limite_medio: number
  receita_projetada: number
  perda_esperada: number
  inadimplencia_fisica: number
  inadimplencia_financeira: number
}

export interface OptimizedMetrics extends BaselineMetrics {
  publico_elegivel: number
  rentabilidade_esperada: number
}

export interface ComparisonResponse {
  run_id: string
  baseline: BaselineMetrics
  optimized: OptimizedMetrics
  delta_limite_total: number
  delta_receita: number
  delta_inadimplencia_fisica: number
}

export interface DistributionBucket {
  label: string
  count: number
  limite_medio: number
  receita: number
}

export interface DistributionResponse {
  run_id: string
  dimension: string
  buckets: DistributionBucket[]
}

export interface RiskReturnPoint {
  pd_medio: number
  rentabilidade: number
  decil: string
  client_count: number
}

export interface RiskReturnCurveResponse {
  run_id: string
  points: RiskReturnPoint[]
}

export interface DecilImpact {
  decil: string
  client_count: number
  limite_medio_atual: number
  limite_medio_novo: number
  variacao_percentual: number
  inadimplencia_media: number
}

export interface ClusterImpactResponse {
  run_id: string
  clusters: DecilImpact[]
}

export interface ClientResultResponse {
  token: string
  safra_ref_uso?: string | null
  score_interno?: number | null
  pd_produto?: number | null
  renda_estimada?: number | null
  delta_capacidade_pagamento?: number | null
  limite_atual: number
  novo_limite: number
  variacao_absoluta: number
  variacao_percentual: number
  decil_risco?: string | null
  perfil_risco?: string | null
  decisao: string
  receita_esperada: number
  perda_esperada: number
  rentabilidade_esperada: number
}

export interface ClientDetailResponse extends ClientResultResponse {
  raw_data: Record<string, unknown>
}

export interface PaginationResponse {
  page: number
  page_size: number
  total: number
}

export interface ClientResultsPage {
  items: ClientResultResponse[]
  pagination: PaginationResponse
}

export interface HistoryItem {
  run_id: string
  job_id: string
  scenario_id: number | string
  dataset_id: number | string
  status: string
  objective_value?: number | null
  created_at: string
  completed_at?: string | null
}

export interface ExportResponse {
  export_id: string
  run_id: string
  job_id: string
  export_type: 'csv' | 'excel'
  status: 'PENDING' | 'QUEUED' | 'COMPLETED' | 'FAILED'
  storage_path?: string | null
  download_url?: string | null
  error_message?: string | null
}

export interface AuditLogResponse {
  id: number
  run_id?: string | null
  event_type: string
  actor_id: string
  details: Record<string, unknown>
  created_at: string
}
