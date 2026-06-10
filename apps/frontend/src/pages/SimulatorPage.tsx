import { useState, useRef, useEffect } from 'react'
import { PageShell } from '../components/layout/PageShell'
import { OptimizationParametersForm } from '../components/simulator/OptimizationParametersForm'
import { OptimizationSummaryCards } from '../components/simulator/OptimizationSummaryCards'
import { CsvUploadDialog } from '../components/upload/CsvUploadDialog'
import { api, ApiError } from '../services/api'
import { buildScenarioInput, ParamsError, type ParametersForm } from '../services/params'
import { getCurrentRunId, setCurrentRunId } from '../services/session'
import { usePersistedState } from '../hooks/usePersistedState'
import type { OptimizationStatus } from '../services/types'

const POLL_INTERVAL_MS = 1500
const POLL_TIMEOUT_MS = 3 * 60 * 1000

export function SimulatorPage() {
  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false)
  const [datasetId, setDatasetId] = usePersistedState<number | undefined>('sim_dataset_id', undefined)
  const [datasetValid, setDatasetValid] = usePersistedState<boolean>('sim_dataset_valid', false)
  const [runId, setRunId] = useState<string | undefined>(() => getCurrentRunId() ?? undefined)
  const [status, setStatus] = useState<OptimizationStatus | undefined>()
  const [error, setError] = useState<string | undefined>()
  const timerRef = useRef<number | undefined>(undefined)

  const stopPolling = () => {
    if (timerRef.current) window.clearTimeout(timerRef.current)
    timerRef.current = undefined
  }

  useEffect(() => stopPolling, [])

  const isOptimizing = status !== undefined &&
    !['COMPLETED', 'FAILED', 'CANCELED'].includes(status)

  const pollStatus = (newRunId: string) => {
    stopPolling()
    const startedAt = Date.now()

    const tick = async () => {
      try {
        const s = await api.getOptimizationStatus(newRunId)
        setStatus(s.status)
        if (s.status === 'COMPLETED') {
          stopPolling()
          setCurrentRunId(newRunId)
          setRunId(newRunId)
          return
        }
        if (s.status === 'FAILED' || s.status === 'CANCELED') {
          stopPolling()
          setError(s.error_message || 'A otimização falhou.')
          return
        }
        if (Date.now() - startedAt > POLL_TIMEOUT_MS) {
          stopPolling()
          setError('Tempo limite excedido aguardando a otimização.')
          return
        }
        timerRef.current = window.setTimeout(tick, POLL_INTERVAL_MS)
      } catch (err) {
        stopPolling()
        setError(err instanceof ApiError ? err.message : 'Erro ao consultar status.')
      }
    }

    timerRef.current = window.setTimeout(tick, POLL_INTERVAL_MS)
  }

  const handleExecuteOptimization = async (form: ParametersForm) => {
    if (!datasetId || !datasetValid) return
    setError(undefined)
    setRunId(undefined)

    let payload
    try {
      payload = buildScenarioInput(datasetId, form)
    } catch (err) {
      if (err instanceof ParamsError) {
        setError(err.message)
        return
      }
      setError('Falha ao validar os parametros.')
      return
    }

    setStatus('PENDING')
    try {
      const scenario = await api.createScenario(payload)
      const run = await api.startOptimization(scenario.id, form.solver ?? 'dantzig_wolfe')
      setStatus(run.status)
      pollStatus(run.run_id)
    } catch (err) {
      setStatus('FAILED')
      setError(err instanceof ApiError ? err.message : 'Falha ao iniciar a otimização.')
    }
  }

  return (
    <PageShell eyebrow="" title="Simulador de Cenários">
      <div className="mb-4 max-w-3xl text-gray-500">
        Ajuste os parâmetros abaixo para prever o impacto na concessão e exposição ao risco.
      </div>

      {!runId && (
        <div className="mb-6 rounded-xl border border-[#00a8ff]/20 bg-[#00a8ff]/10 p-5">
          <h3 className="font-bold text-[#0070f3] text-[15px] mb-2">Bem-vindo ao Simulador de Cenários!</h3>
          <p className="text-[13px] text-gray-700 leading-relaxed mb-4">
            Para visualizar a análise de impacto e o histórico de clientes, você precisa primeiro executar uma simulação. Siga os passos:
          </p>
          <ol className="list-decimal list-inside text-[13px] text-gray-700 flex flex-col gap-2 font-medium">
            <li>Defina os parâmetros do modelo de negócio abaixo.</li>
            <li>Importe uma base de clientes via arquivo CSV.</li>
            <li>Clique em <strong>Executar Otimização Linear</strong>.</li>
          </ol>
        </div>
      )}

      <div className="flex flex-col gap-4">
        {isOptimizing && (
          <div className="flex flex-col items-center justify-center gap-4 py-10">
            <div className="relative h-14 w-14">
              <div className="absolute inset-0 rounded-full border-4 border-[#00a8ff]/20"></div>
              <div className="absolute inset-0 animate-spin rounded-full border-4 border-transparent border-t-[#00a8ff]"></div>
            </div>
            <span className="animate-pulse text-sm font-medium text-gray-600">Rodando otimização…</span>
          </div>
        )}
        {error && <div className="text-sm text-red-600 mb-4">{error}</div>}

        {runId && <OptimizationSummaryCards runId={runId} />}

        <OptimizationParametersForm
          onImportCsv={() => setIsUploadModalOpen(true)}
          onExecute={handleExecuteOptimization}
          isOptimizing={isOptimizing}
          datasetId={datasetValid ? datasetId : undefined}
        />

        <CsvUploadDialog
          isOpen={isUploadModalOpen}
          onClose={() => setIsUploadModalOpen(false)}
          onUploadSuccess={(id, valid) => { setDatasetId(id); setDatasetValid(valid) }}
        />
      </div>
    </PageShell>
  )
}
