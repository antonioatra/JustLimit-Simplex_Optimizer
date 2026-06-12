import { useEffect, useState } from 'react'
import { api, ApiError } from '../../services/api'
import { getCurrentRunId } from '../../services/session'
import type { DecilImpact } from '../../services/types'
import { brl, pctFromFraction, int } from '../../services/format'

export function ClusterImpactTable() {
  const [clusters, setClusters] = useState<DecilImpact[]>([])
  const [loading, setLoading] = useState(true)
  const [aguardando, setAguardando] = useState(false)
  const [fetchError, setFetchError] = useState(false)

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
          console.error(err)
          setFetchError(true)
        }
      } finally {
        setLoading(false)
      }
    }
    fetchData()
  }, [])

  return (
    <div className="flex flex-col overflow-hidden rounded-xl border border-gray-100 bg-white shadow-sm min-h-[300px]">
      <div className="px-6 pt-5 pb-4">
        <h3 className="font-bold text-gray-800 text-[15px]">Impacto de Limite por Clusters de Risco</h3>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-[13px] text-left">
          <thead className="bg-ink text-white">
            <tr>
              <th className="py-3 px-4 font-semibold text-xs whitespace-nowrap">Decil</th>
              <th className="py-3 px-4 font-semibold text-xs whitespace-nowrap">Clientes</th>
              <th className="py-3 px-4 font-semibold text-xs whitespace-nowrap">Limite Atual</th>
              <th className="py-3 px-4 font-semibold text-xs whitespace-nowrap">Novo Limite</th>
              <th className="py-3 px-4 font-semibold text-xs whitespace-nowrap">Variação (%)</th>
              <th className="py-3 px-4 font-semibold text-xs whitespace-nowrap">Inadimpl. Média</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr>
                <td colSpan={6} className="py-8 text-center text-gray-500">Carregando…</td>
              </tr>
            ) : fetchError ? (
              <tr>
                <td colSpan={6} className="py-10 text-center text-sm text-danger">Não foi possível carregar os dados.</td>
              </tr>
            ) : aguardando ? (
              <tr>
                <td colSpan={6} className="py-8 text-center text-gray-400 text-sm">Aguardando resultados</td>
              </tr>
            ) : clusters.length > 0 ? (
              clusters.map((item) => (
                <tr key={item.decil} className="border-b border-gray-100 hover:bg-gray-50 transition-colors">
                  <td className="py-3 px-4 font-bold text-gray-700">{item.decil}</td>
                  <td className="py-3 px-4 text-gray-500">{int(item.client_count)}</td>
                  <td className="py-3 px-4 text-gray-500">{brl(item.limite_medio_atual)}</td>
                  <td className="py-3 px-4 text-gray-500">{brl(item.limite_medio_novo)}</td>
                  <td className={`py-3 px-4 font-medium ${item.variacao_percentual >= 0 ? 'text-success' : 'text-danger'}`}>
                    {pctFromFraction(item.variacao_percentual)}
                  </td>
                  <td className="py-3 px-4 text-gray-500">{pctFromFraction(item.inadimplencia_media)}</td>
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
