import { Link, useParams } from 'react-router-dom'
import { useEffect, useState } from 'react'
import { PageShell } from '../components/layout/PageShell'
import { api, ApiError } from '../services/api'
import { getCurrentRunId } from '../services/session'
import type { ClientDetailResponse } from '../services/types'
import { brl, pctFromFraction, decimal } from '../services/format'

function buildAuditTrail(data: ClientDetailResponse): string[] {
  const trail: string[] = []
  if (typeof data.delta_capacidade_pagamento === 'number' && data.delta_capacidade_pagamento < 0) {
    trail.push('Travado na Capacidade de Pagamento')
  }
  if (typeof data.novo_limite === 'number' && data.novo_limite === 0) {
    trail.push('Cliente inelegivel para concessao')
  }
  if (typeof data.variacao_percentual === 'number' && data.variacao_percentual < 0) {
    trail.push('Reducao de limite vs. politica atual')
  } else if (typeof data.variacao_percentual === 'number' && data.variacao_percentual > 0) {
    trail.push('Aumento de limite aprovado')
  }
  return trail
}

export function CustomerDetailPage() {
  const { customerToken = 'cliente' } = useParams()
  const [data, setData] = useState<ClientDetailResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | undefined>()

  useEffect(() => {
    const fetchDetalhe = async () => {
      setLoading(true)
      setError(undefined)
      const runId = getCurrentRunId()
      if (!runId) {
        setError('Nenhum run ativo. Execute uma simulação primeiro.')
        setLoading(false)
        return
      }
      try {
        const res = await api.getClienteDetalhe(runId, customerToken)
        setData(res)
      } catch (err) {
        if (err instanceof ApiError && err.status === 404) {
          // 404 logo após o run pode significar que o detalhe por-cliente ainda
          // está sendo gravado em background; distingue isso de "não encontrado".
          try {
            const status = await api.getOptimizationStatus(runId)
            setError(
              status.results_ready === false
                ? 'Resultados individuais ainda sendo processados. Tente novamente em instantes.'
                : 'Cliente não encontrado para este run.',
            )
          } catch {
            setError('Cliente não encontrado para este run.')
          }
        } else {
          setError(err instanceof ApiError ? err.message : 'Erro ao carregar dados do cliente.')
        }
      } finally {
        setLoading(false)
      }
    }
    fetchDetalhe()
  }, [customerToken])

  if (loading) return (
    <PageShell eyebrow="Histórico > Detalhe do Cliente" title={`Token: ${customerToken}`}>
      <div className="text-gray-500 py-10 text-center">Carregando dados...</div>
    </PageShell>
  )

  if (error) return (
    <PageShell eyebrow="Histórico > Detalhe do Cliente" title={`Token: ${customerToken}`}>
      <div className="text-red-600 py-10 text-center text-sm">{error}</div>
      <div className="mt-4 text-center">
        <Link to="/historico" className="text-[#00a8ff] font-bold hover:underline text-sm">
          ← Voltar para a Tabela de Histórico
        </Link>
      </div>
    </PageShell>
  )

  if (!data) return (
    <PageShell eyebrow="Histórico > Detalhe do Cliente" title={`Token: ${customerToken}`}>
      <div className="text-gray-500 py-10 text-center">Dados não encontrados.</div>
    </PageShell>
  )

  return (
    <PageShell eyebrow="Histórico > Detalhe do Cliente" title={`Token: ${customerToken}`}>
      <div className="flex flex-col gap-[18px]">

        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 flex justify-between items-center">
          <div>
            <h3 className="text-gray-500 text-sm font-medium mb-1">Perfil de Risco Atual</h3>
            <div className="flex items-center gap-2">
              <div className="w-3 h-3 rounded-full bg-[#00a8ff]"></div>
              <span className="font-bold text-gray-800 text-lg">{data.perfil_risco ?? '-'}</span>
            </div>
          </div>
          <div className="text-right">
            <h3 className="text-gray-500 text-sm font-medium mb-1">Decil Alocado</h3>
            <span className="font-bold text-gray-800 text-lg">{data.decil_risco ?? '-'}</span>
          </div>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="bg-white rounded-xl p-5 shadow-sm border border-gray-100 flex flex-col justify-center">
            <div className="text-gray-500 text-[13px] font-medium mb-1">PD Produto</div>
            <div className="font-bold text-2xl text-gray-800">{data.pd_produto != null ? decimal(data.pd_produto) : '-'}</div>
          </div>
          <div className="bg-white rounded-xl p-5 shadow-sm border border-gray-100 flex flex-col justify-center">
            <div className="text-gray-500 text-[13px] font-medium mb-1">Renda Estimada</div>
            <div className="font-bold text-2xl text-gray-800">{data.renda_estimada != null ? brl(data.renda_estimada) : '-'}</div>
          </div>
          <div className="bg-white rounded-xl p-5 shadow-sm border border-gray-100 flex flex-col justify-center">
            <div className="text-gray-500 text-[13px] font-medium mb-1">Limite Atual</div>
            <div className="font-bold text-2xl text-gray-800">{brl(data.limite_atual)}</div>
          </div>
          <div className="bg-[#00a8ff]/5 rounded-xl p-5 shadow-sm border border-[#00a8ff]/20 flex flex-col justify-center">
            <div className="text-[#00a8ff] font-bold text-[13px] mb-1">Novo Limite Sugerido</div>
            <div className="font-bold text-2xl text-[#00a8ff]">{brl(data.novo_limite)}</div>
          </div>
          <div className="bg-white rounded-xl p-5 shadow-sm border border-gray-100 flex flex-col justify-center">
            <div className="text-gray-500 text-[13px] font-medium mb-1">Score Interno</div>
            <div className="font-bold text-2xl text-gray-800">
              {typeof data.score_interno === 'number' ? decimal(data.score_interno, 0) : '-'}
            </div>
          </div>
          <div className="bg-white rounded-xl p-5 shadow-sm border border-gray-100 flex flex-col justify-center">
            <div className="text-gray-500 text-[13px] font-medium mb-1">Delta Cap. Pagamento</div>
            <div className={`font-bold text-2xl ${typeof data.delta_capacidade_pagamento === 'number' && data.delta_capacidade_pagamento < 0 ? 'text-red-600' : 'text-gray-800'}`}>
              {brl(data.delta_capacidade_pagamento)}
            </div>
          </div>
        </div>

        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <h3 className="font-bold text-gray-800 text-[15px] mb-3">Variação do Limite</h3>
          <p className="text-[13px] text-gray-600">
            <strong className="text-gray-800">Variação percentual:</strong>{' '}
            {data.limite_atual === 0 && data.novo_limite > 0
              ? 'Novo limite concedido (sem limite anterior para comparação)'
              : pctFromFraction(data.variacao_percentual)}
          </p>
        </div>

        <section aria-labelledby="auditoria-title" className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <h2 id="auditoria-title" className="text-lg font-semibold mb-2 text-gray-800">Auditoria e Justificativa do Modelo</h2>
          {data.decisao && (
            <p className="text-sm text-gray-700 mb-3">Decisao: <strong>{data.decisao}</strong></p>
          )}
          <ul className="list-disc pl-5 space-y-1 text-sm text-gray-700">
            {buildAuditTrail(data).map((linha, i) => (
              <li key={`${linha}-${i}`}>{linha}</li>
            ))}
          </ul>
          {data.raw_data && Object.keys(data.raw_data).length > 0 && (
            <details className="mt-4">
              <summary className="cursor-pointer text-xs text-gray-500">Dados brutos</summary>
              <div className="mt-3 bg-gray-50/50 text-[13px] text-gray-600 leading-relaxed">
                <dl className="grid grid-cols-2 md:grid-cols-3 gap-3">
                  {Object.entries(data.raw_data).map(([k, v]) => (
                    <div key={k}>
                      <dt className="font-bold text-gray-700">{k}</dt>
                      <dd className="text-gray-500">{String(v)}</dd>
                    </div>
                  ))}
                </dl>
              </div>
            </details>
          )}
        </section>

        <div className="mt-2">
          <Link to="/historico" className="text-[#00a8ff] font-bold hover:underline text-sm flex items-center gap-2 inline-flex">
            <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><line x1="19" y1="12" x2="5" y2="12"></line><polyline points="12 19 5 12 12 5"></polyline></svg>
            Voltar para a Tabela de Histórico
          </Link>
        </div>

      </div>
    </PageShell>
  )
}
