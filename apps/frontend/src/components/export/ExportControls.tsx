import { useState, useRef, useEffect } from 'react'
import { api, ApiError } from '../../services/api'
import { getCurrentRunId } from '../../services/session'

const POLL_INTERVAL_MS = 1500
const POLL_TIMEOUT_MS = 60 * 1000

export function ExportControls() {
  const [busy, setBusy] = useState(false)
  const [statusMsg, setStatusMsg] = useState<string | undefined>()
  const [error, setError] = useState<string | undefined>()
  const timerRef = useRef<number | undefined>(undefined)

  const stopPolling = () => {
    if (timerRef.current) window.clearInterval(timerRef.current)
    timerRef.current = undefined
  }

  useEffect(() => stopPolling, [])

  const handleExport = async (exportType: 'csv' | 'excel') => {
    const runId = getCurrentRunId()
    if (!runId) {
      setError('Nenhum run ativo.')
      return
    }

    setError(undefined)
    setStatusMsg('Gerando arquivo...')
    setBusy(true)

    try {
      const exportJob = await api.requestExport(runId, exportType)
      const exportId = exportJob.export_id

      stopPolling()
      const startedAt = Date.now()

      timerRef.current = window.setInterval(async () => {
        try {
          const result = await api.getExport(runId, exportId)

          if (result.status === 'COMPLETED') {
            stopPolling()
            const blob = await api.downloadExport(runId, exportId)
            const url = URL.createObjectURL(blob)
            const a = document.createElement('a')
            a.href = url
            a.download = exportType === 'csv' ? 'resultados.csv' : 'resultados.xlsx'
            a.click()
            URL.revokeObjectURL(url)
            setStatusMsg(undefined)
            setBusy(false)
          } else if (result.status === 'FAILED') {
            stopPolling()
            setError(result.error_message || 'Falha ao gerar o arquivo de exportação.')
            setStatusMsg(undefined)
            setBusy(false)
          } else if (Date.now() - startedAt > POLL_TIMEOUT_MS) {
            stopPolling()
            setError('Tempo limite excedido aguardando a exportação.')
            setStatusMsg(undefined)
            setBusy(false)
          }
        } catch (err) {
          stopPolling()
          setError(err instanceof ApiError ? err.message : 'Erro ao consultar status da exportação.')
          setStatusMsg(undefined)
          setBusy(false)
        }
      }, POLL_INTERVAL_MS)
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Falha ao solicitar exportação.')
      setStatusMsg(undefined)
      setBusy(false)
    }
  }

  return (
    <div className="flex items-center gap-3 flex-wrap">
      <button
        disabled={busy}
        onClick={() => handleExport('csv')}
        className="flex items-center gap-1.5 px-3 py-1.5 text-[13px] font-medium rounded border border-gray-200 bg-white hover:bg-gray-50 text-gray-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
      >
        <svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><polyline points="7 10 12 15 17 10"></polyline><line x1="12" y1="15" x2="12" y2="3"></line></svg>
        Exportar CSV
      </button>

      <button
        disabled={busy}
        onClick={() => handleExport('excel')}
        className="flex items-center gap-1.5 px-3 py-1.5 text-[13px] font-medium rounded border border-gray-200 bg-white hover:bg-gray-50 text-gray-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
      >
        <svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><polyline points="7 10 12 15 17 10"></polyline><line x1="12" y1="15" x2="12" y2="3"></line></svg>
        Exportar Excel
      </button>

      {statusMsg && (
        <span className="text-[13px] text-gray-500">{statusMsg}</span>
      )}

      {error && (
        <span className="text-[13px] text-red-600">{error}</span>
      )}
    </div>
  )
}
