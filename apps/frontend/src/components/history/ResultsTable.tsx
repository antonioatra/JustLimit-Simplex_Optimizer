import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { api, ApiError } from '../../services/api'
import { getCurrentRunId } from '../../services/session'
import type { ClientResultResponse } from '../../services/types'
import { brl, pctFromFraction } from '../../services/format'

/** Lista de páginas a exibir, com 'ellipsis' nos trechos omitidos (ex.: 1 … 5 6 7 … 29). */
function getPageItems(current: number, total: number): (number | 'ellipsis')[] {
  if (total <= 7) {
    return Array.from({ length: total }, (_, i) => i + 1)
  }
  const items: (number | 'ellipsis')[] = [1]
  const start = Math.max(2, current - 1)
  const end = Math.min(total - 1, current + 1)
  if (start > 2) items.push('ellipsis')
  for (let page = start; page <= end; page += 1) items.push(page)
  if (end < total - 1) items.push('ellipsis')
  items.push(total)
  return items
}

export function ResultsTable() {
  const [search, setSearch] = useState('')
  const [currentPage, setCurrentPage] = useState(1)
  const [filtroDecil, setFiltroDecil] = useState<string>('')
  const [filtroVariacao, setFiltroVariacao] = useState<string>('')
  const itemsPerPage = 15

  const [rows, setRows] = useState<ClientResultResponse[]>([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | undefined>()
  // A run fica COMPLETED assim que o sumário/métricas ficam prontos; o detalhe por-cliente
  // pode levar alguns segundos para terminar de gravar. Enquanto results_ready === false e
  // a lista vier vazia, mostramos "processando" e re-buscamos automaticamente.
  const [processing, setProcessing] = useState(false)
  const [tick, setTick] = useState(0)

  const totalPages = Math.ceil(total / itemsPerPage) || 0

  useEffect(() => {
    const ctrl = new AbortController()
    let mounted = true

    const fetchData = async () => {
      const runId = getCurrentRunId()
      if (!runId) {
        setRows([])
        setTotal(0)
        setLoading(false)
        return
      }
      setLoading(true)
      setError(undefined)
      try {
        // filtros decil_risco e variacao sao server-side: o backend aceita ambos em /{run_id}/clientes
        const res = await api.getClientes(
          runId,
          { search, page: currentPage, page_size: itemsPerPage, decil_risco: filtroDecil || undefined, variacao: filtroVariacao || undefined },
          ctrl.signal,
        )
        if (!mounted) return
        const nextTotalPages = Math.ceil(res.pagination.total / itemsPerPage) || 0
        if (currentPage > nextTotalPages && nextTotalPages > 0) {
          setCurrentPage(1)
          return
        }
        setRows(res.items)
        setTotal(res.pagination.total)
        // Vazio pode significar "ainda gravando o detalhe por-cliente": confirma pelo status.
        if (res.pagination.total === 0) {
          try {
            const status = await api.getOptimizationStatus(runId)
            if (mounted) setProcessing(status.results_ready === false)
          } catch {
            if (mounted) setProcessing(false)
          }
        } else if (mounted) {
          setProcessing(false)
        }
      } catch (err) {
        if ((err as { name?: string })?.name === 'AbortError') return
        if (mounted) {
          setError(err instanceof ApiError ? err.message : 'Erro ao carregar resultados.')
          setRows([])
        }
      } finally {
        if (mounted) setLoading(false)
      }
    }
    fetchData()
    return () => { mounted = false; ctrl.abort() }
  }, [search, currentPage, filtroDecil, filtroVariacao, tick])

  // Enquanto o detalhe por-cliente está sendo gravado, re-busca a cada 4s.
  useEffect(() => {
    if (!processing) return
    const id = setTimeout(() => setTick((t) => t + 1), 4000)
    return () => clearTimeout(id)
  }, [processing, tick])

  const handlePrevPage = () => {
    if (currentPage > 1) setCurrentPage(p => p - 1)
  }

  const handleNextPage = () => {
    if (currentPage < totalPages) setCurrentPage(p => p + 1)
  }

  return (
    <div className="flex flex-col overflow-hidden rounded-xl border border-gray-100 bg-white shadow-sm">
      <div className="flex items-center gap-3 overflow-x-auto border-b border-gray-100 bg-gray-50/30 p-4 max-[640px]:items-stretch">
        <div className="relative min-w-[200px] max-w-sm flex-1 max-[640px]:max-w-none">
          <svg className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
          <input
            type="text"
            placeholder="Buscar por Token/Cliente..."
            className="w-full pl-9 pr-4 py-2 bg-gray-100/50 border border-gray-200 rounded text-[13px] outline-none focus:border-blue-500 transition-colors"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value)
              setCurrentPage(1)
            }}
          />
        </div>
        <select
          value={filtroDecil}
          onChange={(e) => { setFiltroDecil(e.target.value); setCurrentPage(1) }}
          aria-label="Filtrar por decil de risco"
          className="py-2 px-3 bg-gray-100/50 border border-gray-200 rounded text-[13px] outline-none focus:border-blue-500 transition-colors text-gray-600 whitespace-nowrap"
        >
          <option value="">Todos os decis</option>
          {['1-2', '3-4', '5-6', '7-8', '9-10'].map(d => <option key={d} value={d}>{d}</option>)}
        </select>
        <select
          value={filtroVariacao}
          onChange={(e) => { setFiltroVariacao(e.target.value); setCurrentPage(1) }}
          aria-label="Filtrar por sinal da variacao"
          className="py-2 px-3 bg-gray-100/50 border border-gray-200 rounded text-[13px] outline-none focus:border-blue-500 transition-colors text-gray-600 whitespace-nowrap"
        >
          <option value="">Todas as variacoes</option>
          <option value="reducao">Apenas reducoes</option>
          <option value="aumento">Apenas aumentos</option>
        </select>
      </div>

      {error && (
        <div className="px-4 py-3 text-sm text-red-600 bg-red-50 border-b border-red-100">
          {error}
        </div>
      )}

      <div className="overflow-x-auto">
        <table className="w-full min-w-[880px] text-left text-[13px]">
          <thead className="bg-[#3b4754] text-white">
            <tr>
              <th className="py-3 px-4 font-semibold text-xs whitespace-nowrap">Token/Cliente</th>
              <th className="py-3 px-4 font-semibold text-xs whitespace-nowrap">Perfil de Risco</th>
              <th className="py-3 px-4 font-semibold text-xs whitespace-nowrap">Decil de Risco</th>
              <th className="py-3 px-4 font-semibold text-xs whitespace-nowrap">Limite Atual</th>
              <th className="py-3 px-4 font-semibold text-xs text-[#00a8ff] whitespace-nowrap">Novo Limite</th>
              <th className="py-3 px-4 font-semibold text-xs whitespace-nowrap">Delta Cap. Pag.</th>
              <th className="py-3 px-4 font-semibold text-xs whitespace-nowrap">Variação (%)</th>
              <th className="py-3 px-4 font-semibold text-xs whitespace-nowrap">Decisão</th>
              <th className="py-3 px-4 font-semibold text-xs whitespace-nowrap">Ação</th>
            </tr>
          </thead>
          <tbody>
            {loading && (
              <tr>
                <td colSpan={9} className="py-8 text-center text-gray-400">
                  Carregando...
                </td>
              </tr>
            )}
            {!loading && rows.map((row) => {
              const varPct = row.variacao_percentual
              const isNewLimit = row.limite_atual === 0 && row.novo_limite > 0
              const isPositive = !isNewLimit && varPct > 0
              const isNegative = varPct < 0
              let badgeStyle = "text-gray-500 bg-gray-100"
              let arrow = "-"

              if (isNewLimit || isPositive) {
                badgeStyle = "text-[#00b894] bg-[#00b894]/10"
                arrow = "↑"
              } else if (isNegative) {
                badgeStyle = "text-[#ff4757] bg-[#ff4757]/10"
                arrow = "↓"
              }

              return (
                <tr key={row.token} className="border-b border-gray-100 hover:bg-gray-50 transition-colors text-gray-600 font-medium">
                  <td className="py-3 px-4 text-gray-800 font-bold">{row.token}</td>
                  <td className="py-3 px-4">{row.perfil_risco ?? '-'}</td>
                  <td className="py-3 px-4">{row.decil_risco ?? '-'}</td>
                  <td className="py-3 px-4">{brl(row.limite_atual)}</td>
                  <td className="py-3 px-4 font-bold text-[#00a8ff]">{brl(row.novo_limite)}</td>
                  <td className={`py-3 px-4 ${row.delta_capacidade_pagamento != null && row.delta_capacidade_pagamento < 0 ? 'text-red-600 font-medium' : ''}`}>
                    {row.delta_capacidade_pagamento != null ? brl(row.delta_capacidade_pagamento) : '-'}
                  </td>
                  <td className="py-3 px-4">
                    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-bold ${badgeStyle}`}>
                      <span>{arrow}</span>
                      {isNewLimit ? 'Novo' : pctFromFraction(Math.abs(varPct))}
                    </span>
                  </td>
                  <td className="py-3 px-4">{row.decisao}</td>
                  <td className="py-3 px-4">
                    <Link to={`/historico/${row.token}`} className="text-[#00a8ff] hover:underline font-bold text-xs">
                      Detalhes
                    </Link>
                  </td>
                </tr>
              )
            })}
            {!loading && rows.length === 0 && !error && (
              <tr>
                <td colSpan={9} className="py-8 text-center text-gray-400">
                  {processing
                    ? 'Resultados individuais sendo processados… atualizando automaticamente.'
                    : getCurrentRunId() ? 'Nenhum cliente encontrado com estes filtros.' : 'Nenhum run ativo. Execute uma simulação primeiro.'}
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-4 border-t border-gray-100 bg-white p-4 text-[13px] text-gray-500">
        <div>
          Mostrando {total > 0 ? (currentPage - 1) * itemsPerPage + 1 : 0} a {Math.min(currentPage * itemsPerPage, total)} de <span className="font-bold text-gray-700">{total}</span> propostas
        </div>

        <div className="flex max-w-full items-center gap-1.5 overflow-x-auto pb-1">
          <button
            disabled={currentPage === 1}
            onClick={handlePrevPage}
            aria-label="Página anterior"
            className="w-8 h-8 flex items-center justify-center rounded hover:bg-gray-100 text-gray-600 disabled:opacity-40 disabled:hover:bg-transparent disabled:cursor-not-allowed transition-colors"
          >
            <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polyline points="15 18 9 12 15 6"></polyline></svg>
          </button>

          {getPageItems(currentPage, totalPages).map((item, idx) =>
            item === 'ellipsis' ? (
              <span key={`ellipsis-${idx}`} className="w-8 h-8 flex items-center justify-center text-gray-400 select-none">…</span>
            ) : (
              <button
                key={item}
                onClick={() => setCurrentPage(item)}
                aria-current={item === currentPage ? 'page' : undefined}
                className={`w-8 h-8 flex items-center justify-center rounded font-medium transition-colors ${item === currentPage ? 'bg-[#00a8ff] text-white' : 'hover:bg-gray-100'}`}
              >
                {item}
              </button>
            )
          )}

          <button
            disabled={currentPage === totalPages || totalPages === 0}
            onClick={handleNextPage}
            aria-label="Próxima página"
            className="w-8 h-8 flex items-center justify-center rounded hover:bg-gray-100 text-gray-600 disabled:opacity-40 disabled:hover:bg-transparent disabled:cursor-not-allowed transition-colors"
          >
            <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polyline points="9 18 15 12 9 6"></polyline></svg>
          </button>
        </div>
      </div>
    </div>
  )
}
