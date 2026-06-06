import { useEffect, useState } from 'react'
import { api, ApiError } from '../../services/api'
import { getCurrentRunId } from '../../services/session'
import type { ComparisonResponse } from '../../services/types'
import { brl, pctFromFraction, int } from '../../services/format'

export function StrategyComparisonCards() {
  const [comp, setComp] = useState<ComparisonResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [aguardando, setAguardando] = useState(false)
  const [erro, setErro] = useState(false)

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
          setErro(true)
          console.error(err)
        }
      } finally {
        setLoading(false)
      }
    }
    fetchData()
  }, [])

  if (loading) return <div className="text-gray-500 py-10 text-center">Carregando dados...</div>
  if (erro) return <div className="text-red-600 py-10 text-center text-sm">Erro ao carregar os dados. Atualize a página.</div>
  if (aguardando || !comp) return <div className="text-gray-400 py-10 text-center text-sm">Aguardando resultados</div>

  return (
    <div className="grid grid-cols-2 gap-4 max-[860px]:grid-cols-1">
      <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 flex flex-col">
        <h3 className="text-[15px] font-bold text-gray-800 mb-6 border-b border-gray-100 pb-4">
          Estratégia Atual (Baseline)
        </h3>

        <div className="flex flex-col gap-4 text-[13px]">
          <div className="flex justify-between items-center">
            <span className="text-gray-400 font-medium">Inadimplência Física</span>
            <span className="font-bold text-gray-700">{pctFromFraction(comp.baseline.inadimplencia_fisica)}</span>
          </div>
          <div className="flex justify-between items-center">
            <span className="text-gray-400 font-medium">Limite Médio</span>
            <span className="font-bold text-gray-700">{brl(comp.baseline.limite_medio)}</span>
          </div>
          <div className="flex justify-between items-center">
            <span className="text-gray-400 font-medium">Receita Projetada</span>
            <span className="font-bold text-gray-700">{brl(comp.baseline.receita_projetada)}</span>
          </div>
          <div className="flex justify-between items-center">
            <span className="text-gray-400 font-medium">Limite Total</span>
            <span className="font-bold text-gray-700">{brl(comp.baseline.limite_total)}</span>
          </div>
        </div>
      </div>

      <div className="bg-white rounded-xl p-6 shadow-sm border-2 border-[#0070f3] flex flex-col relative overflow-hidden">
        <div className="absolute top-0 right-0 bg-[#0070f3] text-white text-[10px] font-bold px-4 py-1.5 rounded-bl-lg">
          Cenário Novo
        </div>

        <h3 className="text-[15px] font-bold text-gray-800 mb-6 border-b border-gray-100 pb-4 pr-24">
          Estratégia Otimizada
        </h3>

        <div className="flex flex-col gap-4 text-[13px]">
          <div className="flex justify-between items-center">
            <span className="text-gray-400 font-medium">Inadimplência Física</span>
            <span className="font-bold text-[#00a8ff] bg-[#00a8ff]/10 px-2 py-0.5 rounded-md flex items-center gap-1">
              {pctFromFraction(comp.optimized.inadimplencia_fisica)}
              <svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polyline points="22 7 13.5 15.5 8.5 10.5 2 17"></polyline><polyline points="16 7 22 7 22 13"></polyline></svg>
            </span>
          </div>
          <div className="flex justify-between items-center">
            <span className="text-gray-400 font-medium">Limite Médio</span>
            <span className="font-bold text-[#00a8ff] bg-[#00a8ff]/10 px-2 py-0.5 rounded-md flex items-center gap-1">
              {brl(comp.optimized.limite_medio)}
              <svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polyline points="22 7 13.5 15.5 8.5 10.5 2 17"></polyline><polyline points="16 7 22 7 22 13"></polyline></svg>
            </span>
          </div>
          <div className="flex justify-between items-center">
            <span className="text-gray-400 font-medium">Receita Projetada</span>
            <span className="font-bold text-[#00a8ff] bg-[#00a8ff]/10 px-2 py-0.5 rounded-md flex items-center gap-1">
              {brl(comp.optimized.receita_projetada)}
              <svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polyline points="22 7 13.5 15.5 8.5 10.5 2 17"></polyline><polyline points="16 7 22 7 22 13"></polyline></svg>
            </span>
          </div>
          <div className="flex justify-between items-center">
            <span className="text-gray-400 font-medium">Público Elegível</span>
            <span className="font-bold text-[#00a8ff] bg-[#00a8ff]/10 px-2 py-0.5 rounded-md flex items-center gap-1">
              {int(comp.optimized.publico_elegivel)}
              <svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polyline points="22 7 13.5 15.5 8.5 10.5 2 17"></polyline><polyline points="16 7 22 7 22 13"></polyline></svg>
            </span>
          </div>
        </div>

        <div className="mt-6 pt-4 border-t border-gray-100 flex flex-col gap-2 text-[12px] text-gray-500">
          <div className="flex justify-between">
            <span>Δ Limite Total</span>
            <span className={comp.delta_limite_total >= 0 ? 'text-[#00a8ff] font-medium' : 'text-[#ff4757] font-medium'}>
              {brl(comp.delta_limite_total)}
            </span>
          </div>
          <div className="flex justify-between">
            <span>Δ Receita</span>
            <span className={comp.delta_receita >= 0 ? 'text-[#00a8ff] font-medium' : 'text-[#ff4757] font-medium'}>
              {brl(comp.delta_receita)}
            </span>
          </div>
          <div className="flex justify-between">
            <span>Δ Inadimplência Física</span>
            <span className={comp.delta_inadimplencia_fisica <= 0 ? 'text-[#00a8ff] font-medium' : 'text-[#ff4757] font-medium'}>
              {pctFromFraction(comp.delta_inadimplencia_fisica)}
            </span>
          </div>
        </div>
      </div>
    </div>
  )
}
