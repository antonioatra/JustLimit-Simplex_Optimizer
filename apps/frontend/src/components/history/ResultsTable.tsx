import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { api, ApiError } from '../../services/api'
import { getCurrentRunId } from '../../services/session'
import type { ClientResultResponse } from '../../services/types'
import { brl, pctFromFraction } from '../../services/format'


export function ResultsTable() {
  const [search, setSearch] = useState('')
  const [currentPage, setCurrentPage] = useState(1)
  const itemsPerPage = 5

  const [rows, setRows] = useState<ClientResultResponse[]>([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | undefined>()

  const totalPages = Math.ceil(total / itemsPerPage) || 0

  useEffect(() => {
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
        const res = await api.getClientes(runId, { search, page: currentPage, page_size: itemsPerPage })
        setRows(res.items)
        setTotal(res.pagination.total)
      } catch (err) {
        setError(err instanceof ApiError ? err.message : 'Erro ao carregar resultados.')
        setRows([])
      } finally {
        setLoading(false)
      }
    }
    fetchData()
  }, [search, currentPage])

  const handlePrevPage = () => {
    if (currentPage > 1) setCurrentPage(p => p - 1)
  }

  const handleNextPage = () => {
    if (currentPage < totalPages) setCurrentPage(p => p + 1)
  }

  // Prevenir que o usuário fique em uma página vazia ao pesquisar
  useEffect(() => {
    if (currentPage > totalPages && totalPages > 0) {
      setCurrentPage(1)
    }
  }, [totalPages, currentPage])

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-100 flex flex-col overflow-hidden">
      {/* Filters Bar */}
      <div className="p-4 flex gap-3 items-center border-b border-gray-100 bg-gray-50/30 overflow-x-auto">
        <div className="relative flex-1 min-w-[200px] max-w-sm">
          <svg className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
          <input
            type="text"
            placeholder="Buscar por Token/Cliente..."
            className="w-full pl-9 pr-4 py-2 bg-gray-100/50 border border-gray-200 rounded text-[13px] outline-none focus:border-blue-500 transition-colors"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
      </div>

      {error && (
        <div className="px-4 py-3 text-sm text-red-600 bg-red-50 border-b border-red-100">
          {error}
        </div>
      )}

      {/* Table */}
      <div className="overflow-x-auto">
        <table className="w-full text-[13px] text-left">
          <thead className="bg-[#3b4754] text-white">
            <tr>
              <th className="py-3 px-4 font-semibold text-xs whitespace-nowrap">Token/Cliente</th>
              <th className="py-3 px-4 font-semibold text-xs whitespace-nowrap">Perfil de Risco</th>
              <th className="py-3 px-4 font-semibold text-xs whitespace-nowrap">Decil de Risco</th>
              <th className="py-3 px-4 font-semibold text-xs whitespace-nowrap">Limite Atual</th>
              <th className="py-3 px-4 font-semibold text-xs text-[#00a8ff] whitespace-nowrap">Novo Limite</th>
              <th className="py-3 px-4 font-semibold text-xs whitespace-nowrap">Variação (%)</th>
              <th className="py-3 px-4 font-semibold text-xs whitespace-nowrap">Decisão</th>
              <th className="py-3 px-4 font-semibold text-xs whitespace-nowrap">Ação</th>
            </tr>
          </thead>
          <tbody>
            {loading && (
              <tr>
                <td colSpan={8} className="py-8 text-center text-gray-400">
                  Carregando...
                </td>
              </tr>
            )}
            {!loading && rows.map((row) => {
              const varPct = row.variacao_percentual
              const isPositive = varPct > 0
              const isNegative = varPct < 0
              let badgeStyle = "text-gray-500 bg-gray-100"
              let arrow = "-"

              if (isPositive) {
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
                  <td className="py-3 px-4">
                    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-bold ${badgeStyle}`}>
                      <span>{arrow}</span>
                      {pctFromFraction(varPct)}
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
                <td colSpan={8} className="py-8 text-center text-gray-400">
                  {getCurrentRunId() ? 'Nenhum cliente encontrado com estes filtros.' : 'Nenhum run ativo. Execute uma simulação primeiro.'}
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {/* Pagination Footer */}
      <div className="p-4 border-t border-gray-100 flex items-center justify-between text-[13px] text-gray-500 bg-white flex-wrap gap-4">
        <div>
          Mostrando {total > 0 ? (currentPage - 1) * itemsPerPage + 1 : 0} a {Math.min(currentPage * itemsPerPage, total)} de <span className="font-bold text-gray-700">{total}</span> propostas
        </div>

        <div className="flex items-center gap-2">
          <button
            disabled={currentPage === 1}
            onClick={handlePrevPage}
            className="w-8 h-8 flex items-center justify-center rounded hover:bg-gray-100 text-gray-400 disabled:opacity-50 disabled:hover:bg-transparent transition-colors"
          >
            <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polyline points="15 18 9 12 15 6"></polyline></svg>
          </button>

          {Array.from({ length: totalPages }).map((_, i) => {
            const page = i + 1
            const isCurrent = page === currentPage
            return (
              <button
                key={page}
                onClick={() => setCurrentPage(page)}
                className={`w-8 h-8 flex items-center justify-center rounded font-medium transition-colors ${isCurrent ? 'bg-[#00a8ff] text-white' : 'hover:bg-gray-100'}`}
              >
                {page}
              </button>
            )
          })}

          <button
            disabled={currentPage === totalPages || totalPages === 0}
            onClick={handleNextPage}
            className="w-8 h-8 flex items-center justify-center rounded hover:bg-gray-100 text-gray-600 disabled:opacity-50 disabled:hover:bg-transparent transition-colors"
          >
            <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polyline points="9 18 15 12 9 6"></polyline></svg>
          </button>
        </div>
      </div>
    </div>
  )
}
