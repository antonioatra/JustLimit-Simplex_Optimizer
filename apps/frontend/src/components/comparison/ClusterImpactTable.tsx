import { useEffect, useState } from 'react'
import { api } from '../../services/api'

export function ClusterImpactTable() {
  const [data, setData] = useState<any[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const fetchData = async () => {
      try {
        const runId = localStorage.getItem('current_run_id') || 'default_run_id'
        const res = await api.getDistributions(runId)
        setData(res || [])
      } catch (err) {
        console.error(err)
      } finally {
        setLoading(false)
      }
    }
    fetchData()
  }, [])

  return (
    <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 flex flex-col min-h-[300px]">
      <div className="flex justify-between items-center mb-6">
        <h3 className="font-bold text-gray-800 text-[15px]">Impacto de Limite por Clusters de Risco</h3>
        <button className="text-gray-400 hover:text-gray-600">
          <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="12" r="1"></circle><circle cx="12" cy="5" r="1"></circle><circle cx="12" cy="19" r="1"></circle></svg>
        </button>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-[13px] text-center">
          <thead>
            <tr className="text-gray-400 font-medium border-b border-gray-100">
              <th className="pb-4 font-medium uppercase text-xs">Decil</th>
              <th className="pb-4 font-medium uppercase text-xs text-left pl-8">Perfil de Risco</th>
              <th className="pb-4 font-medium uppercase text-xs">Limite Atual</th>
              <th className="pb-4 font-medium uppercase text-xs">Novo Limite</th>
              <th className="pb-4 font-medium uppercase text-xs">Variação (R$)</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr>
                <td colSpan={5} className="py-8 text-center text-gray-500">Carregando dados...</td>
              </tr>
            ) : data.length > 0 ? (
              data.map((item, idx) => (
                <tr key={idx} className="border-b border-gray-50 hover:bg-gray-50/50 transition-colors">
                  <td className="py-4 font-bold text-gray-700">{item.decil || '-'}</td>
                  <td className="py-4 text-left pl-8 flex items-center gap-2 text-gray-500">
                    <div className={`w-2.5 h-2.5 rounded-full ${item.risco === 'Alto Risco' ? 'bg-[#ff4757]' : 'bg-[#00a8ff]'}`}></div>
                    {item.risco || '-'}
                  </td>
                  <td className="py-4 text-gray-500">{item.limiteAtual || '-'}</td>
                  <td className="py-4 text-gray-500">{item.novoLimite || '-'}</td>
                  <td className={`py-4 font-medium ${item.risco === 'Alto Risco' ? 'text-[#ff4757]' : 'text-[#00a8ff]'}`}>
                    {item.variacao || '-'}
                  </td>
                </tr>
              ))
            ) : (
              <tr>
                <td colSpan={5} className="py-8 text-center text-gray-500">Nenhum dado encontrado para os clusters.</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
