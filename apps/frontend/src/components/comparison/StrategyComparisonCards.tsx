import { useEffect, useState } from 'react'
import { api } from '../../services/api'

export function StrategyComparisonCards() {
  const [data, setData] = useState<any>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const fetchData = async () => {
      try {
        const res = await api.getSummary('run_id_atual')
        setData(res)
      } catch (err) {
        console.error(err)
      } finally {
        setLoading(false)
      }
    }
    fetchData()
  }, [])

  if (loading) return <div className="text-gray-500 py-10 text-center">Carregando dados...</div>
  if (!data) return <div className="text-gray-500 py-10 text-center">Dados não encontrados.</div>

  return (
    <div className="grid grid-cols-2 gap-4 max-[860px]:grid-cols-1">
      {/* Estratégia Atual (Baseline) */}
      <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 flex flex-col">
        <h3 className="text-[15px] font-bold text-gray-800 mb-6 border-b border-gray-100 pb-4">
          Estratégia Atual (Baseline)
        </h3>
        
        <div className="flex flex-col gap-4 text-[13px]">
          <div className="flex justify-between items-center">
            <span className="text-gray-400 font-medium">Inadimplência Financeira</span>
            <span className="font-bold text-gray-700">{data?.baselineInadimplencia || '-'}</span>
          </div>
          <div className="flex justify-between items-center">
            <span className="text-gray-400 font-medium">Limite Médio</span>
            <span className="font-bold text-gray-700">{data?.baselineLimiteMedio || '-'}</span>
          </div>
          <div className="flex justify-between items-center">
            <span className="text-gray-400 font-medium">Receita Projetada</span>
            <span className="font-bold text-gray-700">{data?.baselineReceita || '-'}</span>
          </div>
        </div>
      </div>

      {/* Estratégia Otimizada */}
      <div className="bg-white rounded-xl p-6 shadow-sm border-2 border-[#0070f3] flex flex-col relative overflow-hidden">
        {/* Badge */}
        <div className="absolute top-0 right-0 bg-[#0070f3] text-white text-[10px] font-bold px-4 py-1.5 rounded-bl-lg">
          Cenário Novo
        </div>

        <h3 className="text-[15px] font-bold text-gray-800 mb-6 border-b border-gray-100 pb-4 pr-24">
          Estratégia Otimizada
        </h3>
        
        <div className="flex flex-col gap-4 text-[13px]">
          <div className="flex justify-between items-center">
            <span className="text-gray-400 font-medium">Inadimplência Financeira</span>
            <span className="font-bold text-gray-700">{data?.otimizadaInadimplencia || '-'}</span>
          </div>
          <div className="flex justify-between items-center">
            <span className="text-gray-400 font-medium">Limite Médio</span>
            <span className="font-bold text-gray-700">{data?.otimizadaLimiteMedio || '-'}</span>
          </div>
          <div className="flex justify-between items-center">
            <span className="text-gray-400 font-medium">Receita Projetada</span>
            <span className="font-bold text-gray-700">{data?.otimizadaReceita || '-'}</span>
          </div>
        </div>
      </div>
    </div>
  )
}
