import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../../services/api'

// Base estática para testes de simulação no frontend


export function ResultsTable() {
  const [search, setSearch] = useState('')
  const [currentPage, setCurrentPage] = useState(1)
  const itemsPerPage = 5

  const [realData, setRealData] = useState<any[]>([])
  const [totalPages, setTotalPages] = useState(0)
  const [totalItems, setTotalItems] = useState(0)

  useEffect(() => {
    const fetchRealData = async () => {
      try {
        const res = await api.getClientes('run_id_atual', { search, page: String(currentPage), limit: String(itemsPerPage) })
        setRealData(res.items || res || [])
        setTotalPages(res.totalPages || Math.ceil((res.items || res || []).length / itemsPerPage) || 1)
        setTotalItems(res.total || (res.items || res || []).length || 0)
      } catch (err) {
        console.error(err)
        setRealData([])
      }
    }
    fetchRealData()
  }, [search, currentPage])

  const paginatedData = realData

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

        <button className="flex items-center gap-2 px-4 py-2 bg-gray-100/50 border border-gray-200 rounded text-[13px] font-medium text-gray-700 hover:bg-gray-100 transition-colors ml-auto">
          <svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><line x1="21" y1="4" x2="14" y2="4"></line><line x1="10" y1="4" x2="3" y2="4"></line><line x1="21" y1="12" x2="12" y2="12"></line><line x1="8" y1="12" x2="3" y2="12"></line><line x1="21" y1="20" x2="16" y2="20"></line><line x1="12" y1="20" x2="3" y2="20"></line><line x1="14" y1="1" x2="14" y2="7"></line><line x1="8" y1="9" x2="8" y2="15"></line><line x1="16" y1="17" x2="16" y2="23"></line></svg>
          Mais Filtros
        </button>
      </div>

      {/* Table */}
      <div className="overflow-x-auto">
        <table className="w-full text-[13px] text-left">
          <thead className="bg-[#3b4754] text-white">
            <tr>
              <th className="py-3 px-4 font-semibold text-xs whitespace-nowrap">Token/Cliente</th>
              <th className="py-3 px-4 font-semibold text-xs whitespace-nowrap">Score Interno</th>
              <th className="py-3 px-4 font-semibold text-xs whitespace-nowrap">PD Produto (%)</th>
              <th className="py-3 px-4 font-semibold text-xs whitespace-nowrap">Delta Cap. Pag.</th>
              <th className="py-3 px-4 font-semibold text-xs whitespace-nowrap">Limite Atual</th>
              <th className="py-3 px-4 font-semibold text-xs text-[#00a8ff] whitespace-nowrap">Novo Limite</th>
              <th className="py-3 px-4 font-semibold text-xs whitespace-nowrap">Variação</th>
              <th className="py-3 px-4 font-semibold text-xs whitespace-nowrap">Ação</th>
            </tr>
          </thead>
          <tbody>
            {paginatedData.map((row, i) => {
              const cleanId = row.id.split('-').slice(0, 3).join('-')
              
              const isPositive = row.var.startsWith('+')
              const isNegative = row.var.startsWith('-')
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
                <tr key={i} className="border-b border-gray-100 hover:bg-gray-50 transition-colors text-gray-600 font-medium">
                  <td className="py-3 px-4 text-gray-800 font-bold">{cleanId}</td>
                  <td className="py-3 px-4">{row.score}</td>
                  <td className="py-3 px-4">{row.pd}</td>
                  <td className="py-3 px-4">{row.delta}</td>
                  <td className="py-3 px-4">{row.atual}</td>
                  <td className="py-3 px-4 font-bold text-[#00a8ff]">{row.novo}</td>
                  <td className="py-3 px-4">
                    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-bold ${badgeStyle}`}>
                      <span>{arrow}</span>
                      {row.var}
                    </span>
                  </td>
                  <td className="py-3 px-4">
                    <Link to={`/historico/${cleanId}`} className="text-[#00a8ff] hover:underline font-bold text-xs">
                      Detalhes
                    </Link>
                  </td>
                </tr>
              )
            })}
            {paginatedData.length === 0 && (
              <tr>
                <td colSpan={8} className="py-8 text-center text-gray-400">
                  Nenhum cliente encontrado com estes filtros.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {/* Pagination Footer */}
      <div className="p-4 border-t border-gray-100 flex items-center justify-between text-[13px] text-gray-500 bg-white flex-wrap gap-4">
        <div>
          Mostrando {(currentPage - 1) * itemsPerPage + 1} a {Math.min(currentPage * itemsPerPage, totalItems)} de <span className="font-bold text-gray-700">{totalItems}</span> propostas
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
