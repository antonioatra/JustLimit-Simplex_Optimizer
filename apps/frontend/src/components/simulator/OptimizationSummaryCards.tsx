import { useEffect, useState } from 'react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'
import { api, ApiError } from '../../services/api'
import type { SimulationSummaryResponse, DistributionResponse, SummaryCard } from '../../services/types'
import { brl, pct, int, decimal } from '../../services/format'

/** Ordem fixa das faixas de renda: < 2k, 2k–5k, 5k–10k, > 10k. */
function rendaRank(label: string): number {
  if (label.includes('<')) return 0
  if (label.includes('>')) return 3
  const l = label.trim()
  if (l.startsWith('2')) return 1
  if (l.startsWith('5')) return 2
  return 99
}

/** Ordem fixa das faixas de risco: Baixo, Médio, Alto. */
function riscoRank(label: string): number {
  const l = label.trim().toLowerCase()
  if (l.startsWith('baix')) return 0
  if (l.startsWith('m')) return 1
  if (l.startsWith('alt')) return 2
  return 99
}

function sortByRank<T extends { label: string }>(buckets: T[], rank: (label: string) => number): T[] {
  return [...buckets].sort((a, b) => rank(a.label) - rank(b.label))
}

type OptimizationSummaryCardsProps = {
  runId: string
}

export function OptimizationSummaryCards({ runId }: OptimizationSummaryCardsProps) {
  const [summary, setSummary] = useState<SimulationSummaryResponse | null>(null)
  const [rendaDist, setRendaDist] = useState<DistributionResponse | null>(null)
  const [riscoDist, setRiscoDist] = useState<DistributionResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [aguardando, setAguardando] = useState(false)
  const [erro, setErro] = useState(false)

  useEffect(() => {
    const fetchData = async () => {
      setLoading(true)
      setAguardando(false)
      setErro(false)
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
          setErro(true)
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
    return <div className="animate-pulse py-3 text-center text-sm text-gray-500">Carregando resultados da otimização...</div>
  }

  if (erro) {
    return <div className="py-3 text-center text-sm text-red-600">Erro ao carregar os resultados. Atualize a página.</div>
  }

  if (aguardando || !summary) {
    return <div className="py-3 text-center text-sm text-gray-400">Aguardando resultados</div>
  }

  function formatCard(c: SummaryCard): string {
    if (typeof c.value !== 'number') return String(c.value) + (c.unit ? ` ${c.unit}` : '')
    if (c.unit === 'R$') return brl(c.value)
    if (c.unit === '%') return pct(c.value)
    return int(c.value) + (c.unit ? ` ${c.unit}` : '')
  }

  function formatDelta(c: SummaryCard): string {
    if (c.delta == null) return ''
    if (c.unit === 'R$') return brl(c.delta)
    if (c.unit === '%') return pct(c.delta)
    return decimal(c.delta)
  }

  // Em inadimplência/perda, menor é melhor: um delta negativo é uma melhora.
  function deltaIsGood(c: SummaryCard): boolean {
    if (c.delta == null) return true
    const menorMelhor = /inadimpl|perda/i.test(c.label)
    return menorMelhor ? c.delta < 0 : c.delta > 0
  }

  return (
    <div className="mb-5 grid grid-cols-2 gap-4 max-[860px]:grid-cols-1">
      {summary.cards.map((c) => (
        <div key={c.label} className="flex min-h-[112px] flex-col justify-center rounded-xl bg-[#3b4754] p-5 text-white shadow-md max-[640px]:p-4">
          <span className="text-[13px] font-medium mb-1 opacity-90">{c.label}</span>
          <div className="mb-1 break-words text-2xl font-bold max-[640px]:text-xl">{formatCard(c)}</div>
          {c.delta != null && c.delta !== 0 && (
            <div className={`text-xs flex items-center gap-1 ${deltaIsGood(c) ? 'text-[#00a8ff]' : 'text-[#ff4757]'}`}>
              <svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={c.delta < 0 ? { transform: 'scaleY(-1)' } : undefined}><polyline points="23 6 13.5 15.5 8.5 10.5 1 18"></polyline><polyline points="17 6 23 6 23 12"></polyline></svg>
              {formatDelta(c)}
            </div>
          )}
        </div>
      ))}

      <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 flex flex-col justify-between">
        <div className="flex items-center mb-6">
          <h3 className="font-bold text-gray-800 text-[15px]">Distribuição de Clientes por Renda</h3>
        </div>
        {rendaDist && rendaDist.buckets.length > 0 ? (
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={sortByRank(rendaDist.buckets, rendaRank)}>
              <XAxis dataKey="label" /><YAxis /><Tooltip />
              <Bar dataKey="count" fill="#00a8ff" />
            </BarChart>
          </ResponsiveContainer>
        ) : (
          <div className="h-[300px] flex items-center justify-center text-xs text-gray-400">Sem dados de distribuição para exibir.</div>
        )}
      </div>

      <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 flex flex-col justify-between">
        <div className="flex items-center mb-6">
          <h3 className="font-bold text-gray-800 text-[15px]">Distribuição de Clientes por Faixa de Risco</h3>
        </div>
        {riscoDist && riscoDist.buckets.length > 0 ? (
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={sortByRank(riscoDist.buckets, riscoRank)}>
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
