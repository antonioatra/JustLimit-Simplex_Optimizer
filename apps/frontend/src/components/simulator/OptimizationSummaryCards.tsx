import { useEffect, useState } from 'react'
import { api } from '../../services/api'

type OptimizationSummaryCardsProps = {
  runId: string
}

export function OptimizationSummaryCards({ runId }: OptimizationSummaryCardsProps) {
  const [summary, setSummary] = useState<any>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const fetchData = async () => {
      setLoading(true)
      try {
        const [sumData] = await Promise.all([
          api.getSummary(runId).catch(() => null),
          api.getDistributions(runId).catch(() => null)
        ])
        setSummary(sumData)
      } catch (err) {
        console.error(err)
      } finally {
        setLoading(false)
      }
    }
    
    if (runId) {
      fetchData()
    }
  }, [runId])

  // Fallbacks for UI if API is not connected yet
  const publicoElegivel = summary?.publicoElegivel || '-'
  const publicoElegivelDiff = summary?.publicoElegivelDiff || '-'
  const limiteTotal = summary?.limiteTotal || '-'
  const limiteTotalDiff = summary?.limiteTotalDiff || '-'

  if (loading) {
    return <div className="text-gray-500 animate-pulse text-center py-10">Carregando resultados da otimização...</div>
  }

  return (
    <div className="grid grid-cols-2 gap-4 mb-6 max-[860px]:grid-cols-1">
      {/* Top Left Card */}
      <div className="bg-[#3b4754] text-white rounded-xl p-8 min-h-[180px] shadow-md flex flex-col justify-center">
        <span className="text-sm font-medium mb-2 opacity-90">Público Elegível Estimado</span>
        <div className="text-4xl font-bold mb-1">{publicoElegivel}</div>
        <div className="text-xs text-[#00a8ff] flex items-center gap-1">
          <svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polyline points="23 6 13.5 15.5 8.5 10.5 1 18"></polyline><polyline points="17 6 23 6 23 12"></polyline></svg>
          {publicoElegivelDiff}
        </div>
      </div>

      {/* Top Right Card */}
      <div className="bg-[#00a8ff] text-white rounded-xl p-8 min-h-[190px] shadow-md flex flex-col justify-center">
        <span className="text-sm font-medium mb-2 opacity-90">Limite total a Conceder</span>
        <div className="text-4xl font-bold mb-1">{limiteTotal}</div>
        <div className="text-xs text-white opacity-80 flex items-center gap-1">
          <svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polyline points="23 18 13.5 8.5 8.5 13.5 1 6"></polyline><polyline points="17 18 23 18 23 12"></polyline></svg>
          {limiteTotalDiff}
        </div>
      </div>

      {/* Bottom Left Card: Gráfico de Renda Mock */}
      <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 flex flex-col justify-between">
        <div className="flex justify-between items-center mb-6">
          <h3 className="font-bold text-gray-800 text-[15px]">Distribuição de Clientes por Renda</h3>
          <button className="text-gray-400 hover:text-gray-600">
            <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="12" r="1"></circle><circle cx="12" cy="5" r="1"></circle><circle cx="12" cy="19" r="1"></circle></svg>
          </button>
        </div>
        
        {/* API Data Placeholder */}
        <div className="relative h-[360px] w-full flex items-center justify-center px-4 pb-6 pt-4 text-[10px] text-gray-400 font-medium">
          Nenhum dado de distribuição recebido.
        </div>
      </div>

      {/* Bottom Right Card: Gráfico de Risco Mock */}
      <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 flex flex-col justify-between">
        <div className="flex justify-between items-center mb-6">
          <h3 className="font-bold text-gray-800 text-[15px]">Distribuição de Clientes por Faixa de Risco</h3>
          <button className="text-gray-400 hover:text-gray-600">
            <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="12" r="1"></circle><circle cx="12" cy="5" r="1"></circle><circle cx="12" cy="19" r="1"></circle></svg>
          </button>
        </div>
        
        {/* API Data Placeholder */}
        <div className="relative h-[360px] w-full flex items-center justify-center px-4 pb-6 pt-4 text-[10px] text-gray-400 font-medium">
          Nenhum dado de distribuição recebido.
        </div>
      </div>
    </div>
  )
}
