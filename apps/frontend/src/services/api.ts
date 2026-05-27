const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8080/api'

export const api = {
  // --- Datasets ---
  uploadCsv: async (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    const res = await fetch(`${API_BASE_URL}/simulacoes/datasets/upload`, {
      method: 'POST',
      body: formData,
    })
    if (!res.ok) throw new Error('Falha no upload do CSV')
    return res.json()
  },
  
  getDatasetPreview: async (datasetId: string) => {
    const res = await fetch(`${API_BASE_URL}/simulacoes/datasets/${datasetId}/preview`)
    return res.json()
  },

  getDatasetValidation: async (datasetId: string) => {
    const res = await fetch(`${API_BASE_URL}/simulacoes/datasets/${datasetId}/validation`)
    return res.json()
  },

  // --- Cenários e Otimizações ---
  createScenario: async (payload: any) => {
    const res = await fetch(`${API_BASE_URL}/simulacoes/cenarios`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    })
    return res.json()
  },

  startOptimization: async (scenarioId: string) => {
    const res = await fetch(`${API_BASE_URL}/otimizacoes`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ scenario_id: scenarioId })
    })
    return res.json()
  },

  getOptimizationStatus: async (runId: string) => {
    const res = await fetch(`${API_BASE_URL}/otimizacoes/${runId}/status`)
    return res.json()
  },

  // --- Resultados Pós Otimização ---
  getSummary: async (runId: string) => {
    const res = await fetch(`${API_BASE_URL}/simulacoes/${runId}/summary`)
    return res.json()
  },

  getDistributions: async (runId: string) => {
    const res = await fetch(`${API_BASE_URL}/simulacoes/${runId}/distributions`)
    return res.json()
  },

  // --- Otimizações (Adicionais) ---
  getOptimizationMetadata: async (runId: string) => {
    const res = await fetch(`${API_BASE_URL}/otimizacoes/${runId}`)
    return res.json()
  },

  cancelOptimization: async (runId: string) => {
    const res = await fetch(`${API_BASE_URL}/otimizacoes/${runId}/cancel`, { method: 'POST' })
    return res.json()
  },

  retryOptimization: async (runId: string) => {
    const res = await fetch(`${API_BASE_URL}/otimizacoes/${runId}/retry`, { method: 'POST' })
    return res.json()
  },

  // --- Resultados e Clientes Individuais ---
  getClientes: async (runId: string, params?: Record<string, string>) => {
    const query = new URLSearchParams(params).toString()
    const url = `${API_BASE_URL}/resultados/${runId}/clientes${query ? '?' + query : ''}`
    const res = await fetch(url)
    return res.json()
  },

  getClienteDetalhe: async (runId: string, token: string) => {
    const res = await fetch(`${API_BASE_URL}/resultados/${runId}/clientes/${token}`)
    return res.json()
  },

  // --- Histórico ---
  getHistorico: async () => {
    const res = await fetch(`${API_BASE_URL}/resultados/historico`)
    return res.json()
  },

  getHistoricoDetalhe: async (runId: string) => {
    const res = await fetch(`${API_BASE_URL}/resultados/historico/${runId}`)
    return res.json()
  },

  duplicarHistorico: async (runId: string) => {
    const res = await fetch(`${API_BASE_URL}/resultados/historico/${runId}/duplicar`, { method: 'POST' })
    return res.json()
  },

  // --- Exportação e Auditoria ---
  exportCsv: async (runId: string) => {
    const res = await fetch(`${API_BASE_URL}/resultados/${runId}/export.csv`)
    if (!res.ok) throw new Error('Erro ao exportar CSV')
    return res.blob()
  },

  exportXlsx: async (runId: string) => {
    const res = await fetch(`${API_BASE_URL}/resultados/${runId}/export.xlsx`)
    if (!res.ok) throw new Error('Erro ao exportar XLSX')
    return res.blob()
  },

  getAuditoria: async () => {
    const res = await fetch(`${API_BASE_URL}/resultados/auditoria`)
    return res.json()
  }
}
