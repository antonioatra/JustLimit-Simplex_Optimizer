import { useEffect, useState } from 'react'
import { api, ApiError } from '../../services/api'
import { getCurrentRunId } from '../../services/session'
import type { DecilImpact } from '../../services/types'
import { brl, pctFromFraction, int } from '../../services/format'

export function ClusterImpactTable() {
  const [clusters, setClusters] = useState<DecilImpact[]>([])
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
        const res = await api.getClusterImpact(runId)
        setClusters(res.clusters)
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
              <th className="pb-4 font-medium uppercase text-xs">Clientes</th>
              <th className="pb-4 font-medium uppercase text-xs">Limite Atual</th>
              <th className="pb-4 font-medium uppercase text-xs">Novo Limite</th>
              <th className="pb-4 font-medium uppercase text-xs">Variação (%)</th>
              <th className="pb-4 font-medium uppercase text-xs">Inadimpl. Média</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr>
                <td colSpan={6} className="py-8 text-center text-gray-500">Carregando dados...</td>
              </tr>
            ) : erro ? (
              <tr>
                <td colSpan={6} className="py-8 text-center text-red-600 text-sm">Erro ao carregar os dados. Atualize a página.</td>
              </tr>
            ) : aguardando ? (
              <tr>
                <td colSpan={6} className="py-8 text-center text-gray-400 text-sm">Aguardando resultados</td>
              </tr>
            ) : clusters.length > 0 ? (
              clusters.map((item) => (
                <tr key={item.decil} className="border-b border-gray-50 hover:bg-gray-50/50 transition-colors">
                  <td className="py-4 font-bold text-gray-700">{item.decil}</td>
                  <td className="py-4 text-gray-500">{int(item.client_count)}</td>
                  <td className="py-4 text-gray-500">{brl(item.limite_medio_atual)}</td>
                  <td className="py-4 text-gray-500">{brl(item.limite_medio_novo)}</td>
                  <td className={`py-4 font-medium ${item.variacao_percentual >= 0 ? 'text-[#00a8ff]' : 'text-[#ff4757]'}`}>
                    {pctFromFraction(item.variacao_percentual)}
                  </td>
                  <td className="py-4 text-gray-500">{pctFromFraction(item.inadimplencia_media)}</td>
                </tr>
              ))
            ) : (
              <tr>
                <td colSpan={6} className="py-8 text-center text-gray-500">Nenhum dado encontrado para os clusters.</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
