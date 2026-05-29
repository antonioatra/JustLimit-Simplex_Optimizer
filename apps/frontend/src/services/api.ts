import type {
  AuditLogResponse, ClientDetailResponse, ClientResultsPage, ClusterImpactResponse,
  ComparisonResponse, DatasetUploadResponse, DatasetValidationResponse, DistributionResponse,
  ExportResponse, HistoryItem, OptimizationRunResponse, OptimizationStatusResponse,
  RetryResponse, RiskReturnCurveResponse, ScenarioResponse, SimulationParametersInput, SimulationSummaryResponse,
} from './types'

const ENV_BASE_URL = import.meta.env.VITE_API_BASE_URL

const API_BASE_URL: string = ENV_BASE_URL
  ? ENV_BASE_URL
  : import.meta.env.DEV
    ? 'http://localhost:8000'
    : ''

if (!API_BASE_URL) {
  throw new Error(
    'VITE_API_BASE_URL nao definido. Copie .env.example para .env antes de buildar para producao.'
  )
}

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE_URL}${path}`, init)
  if (!res.ok) {
    let detail = `Erro ${res.status}`
    try {
      const body = await res.json()
      if (body?.detail) detail = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail)
    } catch {
      detail = `Erro ${res.status}`
    }
    throw new ApiError(res.status, detail)
  }
  return res.json() as Promise<T>
}

export const api = {
  uploadCsv: async (file: File): Promise<DatasetUploadResponse> => {
    const formData = new FormData()
    formData.append('file', file)
    return request<DatasetUploadResponse>('/simulacoes/datasets/upload', { method: 'POST', body: formData })
  },

  getDatasetValidation: (datasetId: number | string) =>
    request<DatasetValidationResponse>(`/simulacoes/datasets/${datasetId}/validation`),

  createScenario: (payload: SimulationParametersInput) =>
    request<ScenarioResponse>('/simulacoes/cenarios', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  startOptimization: (scenarioId: number) =>
    request<OptimizationRunResponse>('/otimizacoes', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ scenario_id: scenarioId }),
    }),

  getOptimizationStatus: (runId: string) =>
    request<OptimizationStatusResponse>(`/otimizacoes/${runId}/status`),

  getOptimizationMetadata: (runId: string) =>
    request<OptimizationRunResponse>(`/otimizacoes/${runId}`),

  cancelOptimization: (runId: string) =>
    request<OptimizationStatusResponse>(`/otimizacoes/${runId}/cancel`, { method: 'POST' }),

  retryOptimization: (runId: string) =>
    request<RetryResponse>(`/otimizacoes/${runId}/retry`, { method: 'POST' }),

  getSummary: (runId: string) =>
    request<SimulationSummaryResponse>(`/simulacoes/${runId}/summary`),

  getComparison: (runId: string) =>
    request<ComparisonResponse>(`/simulacoes/${runId}/comparison`),

  getDistributions: (runId: string, by: 'renda' | 'risco' | 'safra' | 'decisao' = 'renda') =>
    request<DistributionResponse>(`/simulacoes/${runId}/distributions?by=${by}`),

  getRiskReturnCurve: (runId: string) =>
    request<RiskReturnCurveResponse>(`/simulacoes/${runId}/risk-return-curve`),

  getClusterImpact: (runId: string) =>
    request<ClusterImpactResponse>(`/simulacoes/${runId}/cluster-impact`),

  getClientes: (
    runId: string,
    params: { search?: string; page: number; page_size: number; decil_risco?: string; variacao?: string },
    signal?: AbortSignal,
  ) => {
    const q = new URLSearchParams()
    if (params.search) q.set('search', params.search)
    if (params.decil_risco) q.set('decil_risco', params.decil_risco)
    if (params.variacao) q.set('variacao', params.variacao)
    q.set('page', String(params.page))
    q.set('page_size', String(params.page_size))
    return request<ClientResultsPage>(`/resultados/${runId}/clientes?${q.toString()}`, { signal })
  },

  getClienteDetalhe: (runId: string, token: string) =>
    request<ClientDetailResponse>(`/resultados/${runId}/clientes/${token}`),

  getHistorico: () => request<HistoryItem[]>('/resultados/historico'),
  getHistoricoDetalhe: (runId: string) => request<HistoryItem>(`/resultados/historico/${runId}`),

  requestExport: (runId: string, exportType: 'csv' | 'excel') =>
    request<ExportResponse>(`/resultados/${runId}/exports`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ export_type: exportType }),
    }),

  getExport: (runId: string, exportId: string) =>
    request<ExportResponse>(`/resultados/${runId}/exports/${exportId}`),

  downloadExport: async (runId: string, exportId: string): Promise<Blob> => {
    const res = await fetch(`${API_BASE_URL}/resultados/${runId}/exports/${exportId}/download`)
    if (!res.ok) throw new ApiError(res.status, 'Falha ao baixar o arquivo de exportação.')
    return res.blob()
  },

  getAuditoria: () => request<AuditLogResponse[]>('/resultados/auditoria'),
}
