import { useEffect, useState } from 'react'
import { api, ApiError } from '../../services/api'
import { getCurrentRunId } from '../../services/session'
import type { ComparisonResponse } from '../../services/types'
import { brl, pctFromFraction, int } from '../../services/format'

function ArrowUp() {
  return (
    <svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"><line x1="12" y1="19" x2="12" y2="5"></line><polyline points="5 12 12 5 19 12"></polyline></svg>
  )
}

function ArrowDown() {
  return (
    <svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"><line x1="12" y1="5" x2="12" y2="19"></line><polyline points="19 12 12 19 5 12"></polyline></svg>
  )
}

/** Chip da métrica do cenário simulado: seta mostra a direção factual frente à política
 *  vigente; a cor mostra se a variação é favorável (verde) ou desfavorável (vermelho). */
function SimulatedMetric({ value, optimized, baseline, lowerIsBetter = false }: { value: string; optimized: number; baseline?: number; lowerIsBetter?: boolean }) {
  const direction = baseline == null ? 0 : optimized > baseline ? 1 : optimized < baseline ? -1 : 0
  const favorable = baseline == null || direction === 0 ? null : lowerIsBetter ? optimized < baseline : optimized > baseline
  const tone =
    favorable == null
      ? 'bg-gray-100 text-gray-800'
      : favorable
        ? 'bg-success/10 text-success'
        : 'bg-danger/10 text-danger'
  return (
    <span className={`flex items-center gap-1 rounded-md px-2 py-0.5 font-bold ${tone}`}>
      {value}
      {direction > 0 && <ArrowUp />}
      {direction < 0 && <ArrowDown />}
    </span>
  )
}

export function StrategyComparisonCards() {
  const [comp, setComp] = useState<ComparisonResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [aguardando, setAguardando] = useState(false)
  const [fetchError, setFetchError] = useState(false)

  useEffect(() => {
    const fetchData = async () => {
      const runId = getCurrentRunId()
      if (!runId) {
        setLoading(false)
        setAguardando(true)
        return
      }
      try {
        const res = await api.getComparison(runId)
        setComp(res)
      } catch (err) {
        if (err instanceof ApiError && err.status === 404) {
          setAguardando(true)
        } else {
          console.error(err)
          setFetchError(true)
        }
      } finally {
        setLoading(false)
      }
    }
    fetchData()
  }, [])

  if (loading) return <div className="text-gray-500 py-10 text-center">Carregando…</div>
  if (fetchError) return <div className="py-10 text-center text-sm text-danger">Não foi possível carregar os dados.</div>
  if (aguardando || !comp) return <div className="text-gray-400 py-10 text-center text-sm">Aguardando resultados</div>

  const positive = 'text-success font-medium'
  const negative = 'text-danger font-medium'

  return (
    <div className="grid grid-cols-2 gap-4 max-[860px]:grid-cols-1">
      <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 flex flex-col">
        <h3 className="text-[15px] font-bold text-gray-800 mb-6 border-b border-gray-100 pb-4">
          Política Vigente
        </h3>

        <div className="flex flex-col gap-4 text-[13px]">
          <div className="flex justify-between items-center">
            <span className="text-gray-500 font-medium">Inadimplência Física</span>
            <span className="font-bold text-gray-700">{pctFromFraction(comp.baseline.inadimplencia_fisica)}</span>
          </div>
          <div className="flex justify-between items-center">
            <span className="text-gray-500 font-medium">Limite Médio</span>
            <span className="font-bold text-gray-700">{brl(comp.baseline.limite_medio)}</span>
          </div>
          <div className="flex justify-between items-center">
            <span className="text-gray-500 font-medium">Receita Projetada</span>
            <span className="font-bold text-gray-700">{brl(comp.baseline.receita_projetada)}</span>
          </div>
          <div className="flex justify-between items-center">
            <span className="text-gray-500 font-medium">Limite Total</span>
            <span className="font-bold text-gray-700">{brl(comp.baseline.limite_total)}</span>
          </div>
        </div>
      </div>

      <div className="bg-white rounded-xl p-6 shadow-sm border-2 border-brand flex flex-col relative overflow-hidden">
        <div className="absolute top-0 right-0 bg-brand text-white text-[10px] font-bold px-4 py-1.5 rounded-bl-lg">
          Simulação
        </div>

        <h3 className="text-[15px] font-bold text-gray-800 mb-6 border-b border-gray-100 pb-4 pr-24">
          Cenário Simulado
        </h3>

        <div className="flex flex-col gap-4 text-[13px]">
          <div className="flex justify-between items-center">
            <span className="text-gray-500 font-medium">Inadimplência Física</span>
            <SimulatedMetric value={pctFromFraction(comp.optimized.inadimplencia_fisica)} optimized={comp.optimized.inadimplencia_fisica} baseline={comp.baseline.inadimplencia_fisica} lowerIsBetter />
          </div>
          <div className="flex justify-between items-center">
            <span className="text-gray-500 font-medium">Limite Médio</span>
            <SimulatedMetric value={brl(comp.optimized.limite_medio)} optimized={comp.optimized.limite_medio} baseline={comp.baseline.limite_medio} />
          </div>
          <div className="flex justify-between items-center">
            <span className="text-gray-500 font-medium">Receita Projetada</span>
            <SimulatedMetric value={brl(comp.optimized.receita_projetada)} optimized={comp.optimized.receita_projetada} baseline={comp.baseline.receita_projetada} />
          </div>
          <div className="flex justify-between items-center">
            <span className="text-gray-500 font-medium">Público Elegível</span>
            <SimulatedMetric value={int(comp.optimized.publico_elegivel)} optimized={comp.optimized.publico_elegivel} />
          </div>
        </div>

        <div className="mt-6 pt-4 border-t border-gray-100 flex flex-col gap-2 text-[12px] text-gray-500">
          <div className="flex justify-between">
            <span>Δ Limite Total</span>
            <span className={comp.delta_limite_total >= 0 ? positive : negative}>
              {brl(comp.delta_limite_total)}
            </span>
          </div>
          <div className="flex justify-between">
            <span>Δ Receita</span>
            <span className={comp.delta_receita >= 0 ? positive : negative}>
              {brl(comp.delta_receita)}
            </span>
          </div>
          <div className="flex justify-between">
            <span>Δ Inadimplência Física</span>
            <span className={comp.delta_inadimplencia_fisica <= 0 ? positive : negative}>
              {pctFromFraction(comp.delta_inadimplencia_fisica)}
            </span>
          </div>
        </div>
      </div>
    </div>
  )
}
