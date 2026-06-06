import { useEffect, useState } from 'react'
import { ScatterChart, Scatter, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'
import { api, ApiError } from '../../services/api'
import { getCurrentRunId } from '../../services/session'
import type { RiskReturnPoint } from '../../services/types'

export function RiskReturnChart() {
  const [points, setPoints] = useState<RiskReturnPoint[]>([])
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
        const res = await api.getRiskReturnCurve(runId)
        setPoints(res.points)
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
    <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 flex flex-col min-h-[350px]">
      <div className="flex justify-between items-center mb-6">
        <h3 className="font-bold text-gray-800 text-[15px]">Curva Risco vs. Retorno</h3>
        <button className="text-gray-400 hover:text-gray-600">
          <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="12" r="1"></circle><circle cx="12" cy="5" r="1"></circle><circle cx="12" cy="19" r="1"></circle></svg>
        </button>
      </div>

      <div className="flex-1">
        {loading ? (
          <div className="text-center text-gray-500 py-10">Carregando dados do gráfico...</div>
        ) : erro ? (
          <div className="text-center text-red-600 py-10 text-sm">Erro ao carregar os dados. Atualize a página.</div>
        ) : aguardando ? (
          <div className="text-center text-gray-400 py-10 text-sm">Aguardando resultados</div>
        ) : points.length > 0 ? (
          <ResponsiveContainer width="100%" height={320}>
            <ScatterChart>
              <XAxis type="number" dataKey="pd_medio" name="PD" />
              <YAxis type="number" dataKey="rentabilidade" name="Rentabilidade" />
              <Tooltip cursor={{ strokeDasharray: '3 3' }} />
              <Scatter
                data={[...points].sort((a, b) => a.pd_medio - b.pd_medio)}
                fill="#0070f3"
                line={{ stroke: '#0070f3', strokeWidth: 2 }}
                lineType="joint"
              />
            </ScatterChart>
          </ResponsiveContainer>
        ) : (
          <div className="text-center text-gray-500 py-10">Sem dados para exibir.</div>
        )}
      </div>
    </div>
  )
}
