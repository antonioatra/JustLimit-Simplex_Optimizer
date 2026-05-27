import { useEffect, useState } from 'react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'
import { api, ApiError } from '../../services/api'
import type { SimulationSummaryResponse, DistributionResponse, SummaryCard } from '../../services/types'
import { brl, pct, int, decimal } from '../../services/format'

type OptimizationSummaryCardsProps = {
  runId: string
}

export function OptimizationSummaryCards({ runId }: OptimizationSummaryCardsProps) {
  const [summary, setSummary] = useState<SimulationSummaryResponse | null>(null)
  const [rendaDist, setRendaDist] = useState<DistributionResponse | null>(null)
  const [riscoDist, setRiscoDist] = useState<DistributionResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [aguardando, setAguardando] = useState(false)

  useEffect(() => {
    const fetchData = async () => {
      setLoading(true)
      setAguardando(false)
      try {
        const [sumData, rendaData, riscoData] = await Promise.all([
          api.getSummary(runId),
          api.getDistributions(runId, 'renda'),
          api.getDistributions(runId, 'risco'),
        ])
        setSummary(sumData)
        setRendaDist(rendaData)
        setRiscoDist(riscoData)
      } catch (err) {
        if (err instanceof ApiError && err.status === 404) {
          setAguardando(true)
        } else {
          console.error(err)
        }
      } finally {
        setLoading(false)
      }
    }

    if (runId) {
      fetchData()
    }
  }, [runId])

  if (loading) {
    return <div className="text-gray-500 animate-pulse text-center py-10">Carregando resultados da otimização...</div>
  }

  if (aguardando || !summary) {
    return <div className="text-gray-400 text-center py-10 text-sm">Aguardando resultados</div>
  }

  function formatCard(c: SummaryCard): string {
    if (typeof c.value !== 'number') return String(c.value) + (c.unit ? ` ${c.unit}` : '')
    if (c.unit === 'R$') return brl(c.value)
    if (c.unit === '%') return pct(c.value)
    return int(c.value) + (c.unit ? ` ${c.unit}` : '')
  }

  return (
    <div className="grid grid-cols-2 gap-4 mb-6 max-[860px]:grid-cols-1">
      {summary.cards.map((c) => (
        <div key={c.label} className="bg-[#3b4754] text-white rounded-xl p-8 min-h-[180px] shadow-md flex flex-col justify-center">
          <span className="text-sm font-medium mb-2 opacity-90">{c.label}</span>
          <div className="text-4xl font-bold mb-1">{formatCard(c)}</div>
          {c.delta != null && (
            <div className="text-xs text-[#00a8ff] flex items-center gap-1">
              <svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polyline points="23 6 13.5 15.5 8.5 10.5 1 18"></polyline><polyline points="17 6 23 6 23 12"></polyline></svg>
              {decimal(c.delta)}
            </div>
          )}
        </div>
      ))}

      {/* Gráfico de Distribuição por Renda */}
      <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 flex flex-col justify-between">
        <div className="flex justify-between items-center mb-6">
          <h3 className="font-bold text-gray-800 text-[15px]">Distribuição de Clientes por Renda</h3>
          <button className="text-gray-400 hover:text-gray-600">
            <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="12" r="1"></circle><circle cx="12" cy="5" r="1"></circle><circle cx="12" cy="19" r="1"></circle></svg>
          </button>
        </div>
        {rendaDist && rendaDist.buckets.length > 0 ? (
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={rendaDist.buckets}>
              <XAxis dataKey="label" /><YAxis /><Tooltip />
              <Bar dataKey="count" fill="#00a8ff" />
            </BarChart>
          </ResponsiveContainer>
        ) : (
          <div className="h-[300px] flex items-center justify-center text-xs text-gray-400">Sem dados de distribuição para exibir.</div>
        )}
      </div>

      {/* Gráfico de Distribuição por Risco */}
      <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 flex flex-col justify-between">
        <div className="flex justify-between items-center mb-6">
          <h3 className="font-bold text-gray-800 text-[15px]">Distribuição de Clientes por Faixa de Risco</h3>
          <button className="text-gray-400 hover:text-gray-600">
            <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="12" r="1"></circle><circle cx="12" cy="5" r="1"></circle><circle cx="12" cy="19" r="1"></circle></svg>
          </button>
        </div>
        {riscoDist && riscoDist.buckets.length > 0 ? (
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={riscoDist.buckets}>
              <XAxis dataKey="label" /><YAxis /><Tooltip />
              <Bar dataKey="count" fill="#00a8ff" />
            </BarChart>
          </ResponsiveContainer>
        ) : (
          <div className="h-[300px] flex items-center justify-center text-xs text-gray-400">Sem dados de distribuição para exibir.</div>
        )}
      </div>
    </div>
  )
}
