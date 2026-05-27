import { useEffect, useState } from 'react'
import { api } from '../../services/api'

export function RiskReturnChart() {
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
    <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 flex flex-col min-h-[350px]">
      <div className="flex justify-between items-center mb-6">
        <h3 className="font-bold text-gray-800 text-[15px]">Curva Risco vs. Retorno</h3>
        <button className="text-gray-400 hover:text-gray-600">
          <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="12" r="1"></circle><circle cx="12" cy="5" r="1"></circle><circle cx="12" cy="19" r="1"></circle></svg>
        </button>
      </div>
      
      {/* Empty Chart Area */}
      <div className="flex-1 relative flex flex-col justify-end pb-8">
        {loading ? (
          <div className="text-center text-gray-500 py-10">Carregando dados do gráfico...</div>
        ) : data.length > 0 ? (
          <>
            {/* Dotted horizontal line */}
            <div className="absolute top-1/2 left-0 w-full border-t border-dashed border-gray-200"></div>

            {/* X-Axis labels */}
            <div className="absolute bottom-0 left-0 w-full flex justify-around text-[10px] font-bold">
              {data.map((item, idx) => (
                <span key={idx} className="text-gray-500">{item.label}</span>
              ))}
            </div>
          </>
        ) : (
          <div className="text-center text-gray-500 py-10">Sem dados para exibir.</div>
        )}
      </div>
    </div>
  )
}
