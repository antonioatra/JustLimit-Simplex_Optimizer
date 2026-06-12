import { useEffect, useState } from 'react'
import { BarChartCanvas } from '../charts/BarChartCanvas'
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

/** Ordem fixa das faixas de limite: 0–200, 200–500, 500–1k, 1k–2k, 2k–5k, >5k. */
function limiteRank(label: string): number {
  const ordem = ['0–200', '200–500', '500–1k', '1k–2k', '2k–5k', '>5k']
  const i = ordem.indexOf(label.trim())
  return i === -1 ? 99 : i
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
  const [limiteAtualDist, setLimiteAtualDist] = useState<DistributionResponse | null>(null)
  const [limiteNovoDist, setLimiteNovoDist] = useState<DistributionResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [aguardando, setAguardando] = useState(false)
  const [fetchError, setFetchError] = useState(false)

  useEffect(() => {
    const fetchData = async () => {
      setLoading(true)
      setAguardando(false)
      setFetchError(false)
      try {
        const [sumData, rendaData, riscoData, limiteAtualData, limiteNovoData] = await Promise.all([
          api.getSummary(runId),
          api.getDistributions(runId, 'renda'),
          api.getDistributions(runId, 'risco'),
          api.getDistributions(runId, 'limite_atual'),
          api.getDistributions(runId, 'limite_novo'),
        ])
        setSummary(sumData)
        setRendaDist(rendaData)
        setRiscoDist(riscoData)
        setLimiteAtualDist(limiteAtualData)
        setLimiteNovoDist(limiteNovoData)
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

    if (runId) {
      fetchData()
    }
  }, [runId])

  if (loading) {
    return <div className="py-10 text-center text-sm text-gray-500">Carregando…</div>
  }

  if (fetchError) {
    return <div className="py-10 text-center text-sm text-danger">Não foi possível carregar os dados.</div>
  }

  if (aguardando || !summary) {
    return <div className="py-10 text-center text-sm text-gray-400">Aguardando resultados</div>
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

  /** Verde quando a variação é favorável, vermelho quando é desfavorável.
   *  Em inadimplência e perda esperada, "menor é melhor"; nas demais, "maior é melhor". */
  function deltaTone(c: SummaryCard): string {
    if (c.delta == null || c.delta === 0) return ''
    const lowerIsBetter = /inadimpl|perda/i.test(c.label)
    const favorable = lowerIsBetter ? c.delta < 0 : c.delta > 0
    return favorable ? 'text-success-soft' : 'text-danger-soft'
  }

  return (
    <div className="mb-5 grid grid-cols-2 gap-4 max-[860px]:grid-cols-1">
      {summary.cards.map((c) => (
        <div key={c.label} className="flex min-h-[112px] flex-col justify-center rounded-xl bg-ink p-5 text-white shadow-sm max-[640px]:p-4">
          <span className="text-[13px] font-medium mb-1 opacity-90">{c.label}</span>
          <div className="mb-1 break-words text-2xl font-bold max-[640px]:text-xl">{formatCard(c)}</div>
          {c.delta != null && c.delta !== 0 && (
            <div className={`text-xs flex items-center gap-1 font-medium ${deltaTone(c)}`}>
              {c.delta > 0 ? (
                <svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"><line x1="12" y1="19" x2="12" y2="5"></line><polyline points="5 12 12 5 19 12"></polyline></svg>
              ) : (
                <svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"><line x1="12" y1="5" x2="12" y2="19"></line><polyline points="19 12 12 19 5 12"></polyline></svg>
              )}
              {formatDelta(c)}
            </div>
          )}
        </div>
      ))}

      <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 flex flex-col justify-between">
        <div className="mb-5">
          <h3 className="font-bold text-gray-800 text-[15px]">Distribuição de Clientes por Renda</h3>
          <p className="mt-1 text-[12px] text-gray-500 leading-snug">Número de clientes em cada faixa de renda mensal (R$).</p>
        </div>
        {rendaDist && rendaDist.buckets.length > 0 ? (
          <BarChartCanvas buckets={sortByRank(rendaDist.buckets, rendaRank)} height={300} />
        ) : (
          <div className="h-[300px] flex items-center justify-center text-xs text-gray-400">Sem dados de distribuição para exibir.</div>
        )}
      </div>

      <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 flex flex-col justify-between">
        <div className="mb-5">
          <h3 className="font-bold text-gray-800 text-[15px]">Distribuição de Clientes por Faixa de Risco</h3>
          <p className="mt-1 text-[12px] text-gray-500 leading-snug">Número de clientes em cada nível de risco de inadimplência (Baixo, Médio, Alto).</p>
        </div>
        {riscoDist && riscoDist.buckets.length > 0 ? (
          <BarChartCanvas buckets={sortByRank(riscoDist.buckets, riscoRank)} height={300} />
        ) : (
          <div className="h-[300px] flex items-center justify-center text-xs text-gray-400">Sem dados de distribuição para exibir.</div>
        )}
      </div>

      <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 flex flex-col justify-between">
        <div className="mb-5">
          <h3 className="font-bold text-gray-800 text-[15px]">Distribuição de Limite — Atual ofertado</h3>
          <p className="mt-1 text-[12px] text-gray-500 leading-snug">Número de clientes em cada faixa de limite ofertado hoje (R$).</p>
        </div>
        {limiteAtualDist && limiteAtualDist.buckets.length > 0 ? (
          <BarChartCanvas buckets={sortByRank(limiteAtualDist.buckets, limiteRank)} height={300} />
        ) : (
          <div className="h-[300px] flex items-center justify-center text-xs text-gray-400">Sem dados de distribuição para exibir.</div>
        )}
      </div>

      <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 flex flex-col justify-between">
        <div className="mb-5">
          <h3 className="font-bold text-gray-800 text-[15px]">Distribuição de Limite — Novo otimizado</h3>
          <p className="mt-1 text-[12px] text-gray-500 leading-snug">Número de clientes em cada faixa de limite após a otimização (R$). Passe o mouse para ver quantos foram aprovados.</p>
        </div>
        {limiteNovoDist && limiteNovoDist.buckets.length > 0 ? (
          <BarChartCanvas buckets={sortByRank(limiteNovoDist.buckets, limiteRank)} height={300} />
        ) : (
          <div className="h-[300px] flex items-center justify-center text-xs text-gray-400">Sem dados de distribuição para exibir.</div>
        )}
      </div>
    </div>
  )
}
