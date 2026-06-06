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

export type OptimizationStatus =
  | 'PENDING' | 'QUEUED' | 'VALIDATING_DATASET' | 'RUNNING_OPTIMIZATION'
  | 'SAVING_RESULTS' | 'CALCULATING_METRICS' | 'MATERIALIZING_RESULTS'
  | 'COMPLETED' | 'FAILED' | 'CANCELED'

export interface OptimizationRunResponse {
  run_id: string
  job_id: string
  scenario_id: number
  dataset_id: number
  status: OptimizationStatus
  solver_name?: string | null
  objective_value?: number | null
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
