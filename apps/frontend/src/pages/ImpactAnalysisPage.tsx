import { Link } from 'react-router-dom'
import { RiskReturnChart } from '../components/comparison/RiskReturnChart'
import { StrategyComparisonCards } from '../components/comparison/StrategyComparisonCards'
import { PageShell } from '../components/layout/PageShell'
import { ClusterImpactTable } from '../components/comparison/ClusterImpactTable'
import { getCurrentRunId } from '../services/session'

export function ImpactAnalysisPage() {
  const hasRun = !!getCurrentRunId()

  if (!hasRun) {
    return (
      <PageShell eyebrow="" title="Análise de Impacto">
        <div className="bg-white border border-gray-200 rounded-xl p-12 flex flex-col items-center justify-center text-center mt-10">
          <svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="#ccc" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="mb-4">
            <circle cx="12" cy="12" r="10"></circle>
            <line x1="12" y1="8" x2="12" y2="12"></line>
            <line x1="12" y1="16" x2="12.01" y2="16"></line>
          </svg>
          <h2 className="text-lg font-bold text-gray-800 mb-2">Nenhuma simulação encontrada</h2>
          <p className="text-gray-500 mb-6 max-w-md">
            Você precisa executar o simulador com uma base de dados primeiro para visualizar a análise comparativa de impacto.
          </p>
          <Link to="/simulador" className="bg-[#00a8ff] hover:bg-[#0097e6] text-white px-6 py-2 rounded-md font-medium transition-colors">
            Ir para o Simulador
          </Link>
        </div>
      </PageShell>
    )
  }

  return (
    <PageShell eyebrow="" title="Análise de Impacto">
      <div className="text-gray-500 mb-8 max-w-3xl">
        Comparativo de performance projetada baseada na nova matriz de decisão e limites.
      </div>

      <div className="flex flex-col gap-[18px]">
        <StrategyComparisonCards />
        <RiskReturnChart />
        <ClusterImpactTable />
      </div>
    </PageShell>
  )
}
