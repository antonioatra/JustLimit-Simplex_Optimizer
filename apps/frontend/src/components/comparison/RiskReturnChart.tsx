import { useEffect, useState } from 'react'
import { api, ApiError } from '../../services/api'
import { getCurrentRunId } from '../../services/session'
import type { RiskReturnPoint } from '../../services/types'
import { RiskReturnCanvas } from './RiskReturnCanvas'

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
      <div className="mb-5">
        <h3 className="font-bold text-gray-800 text-[15px]">Curva Risco vs. Retorno</h3>
        <p className="mt-1 text-[12px] text-gray-500">
          Cada ponto é um grupo de clientes (decil). Da esquerda para a direita, o risco aumenta;
          a altura mostra o retorno esperado.
        </p>
      </div>

      <div className="flex-1">
        {loading ? (
          <div className="text-center text-gray-500 py-10">Carregando dados do gráfico...</div>
        ) : erro ? (
          <div className="text-center text-red-600 py-10 text-sm">Erro ao carregar os dados. Atualize a página.</div>
        ) : aguardando ? (
          <div className="text-center text-gray-400 py-10 text-sm">Aguardando resultados</div>
        ) : points.length > 0 ? (
          <>
            <RiskReturnCanvas points={points} height={320} />
            <div className="mt-3 flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
              <div className="flex items-center gap-2 text-[12px] font-medium text-gray-600">
                <span>Menor risco</span>
                <span
                  className="h-2.5 w-24 rounded-full"
                  style={{ background: 'linear-gradient(90deg, #00aeef, #ff4757)' }}
                  aria-hidden="true"
                />
                <span>Maior risco</span>
              </div>
              <p className="text-[11px] text-gray-400">
                Passe o cursor sobre um ponto para ver os detalhes; clique para fixá-lo.
              </p>
            </div>
          </>
        ) : (
          <div className="text-center text-gray-500 py-10">Sem dados para exibir.</div>
        )}
      </div>
    </div>
  )
}
