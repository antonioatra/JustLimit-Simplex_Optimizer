import { useState } from 'react'
import { BenchmarkValidationPanel } from '../components/comparison/BenchmarkValidationPanel'
import { RiskReturnChart } from '../components/comparison/RiskReturnChart'
import { SolverComparisonPanel } from '../components/comparison/SolverComparisonPanel'
import { StrategyComparisonCards } from '../components/comparison/StrategyComparisonCards'
import { PageShell } from '../components/layout/PageShell'
import { EmptyState } from '../components/layout/EmptyState'
import { ClusterImpactTable } from '../components/comparison/ClusterImpactTable'
import { getCurrentRunId } from '../services/session'

type ComparisonTab = 'impacto' | 'solvers'

export function ImpactAnalysisPage() {
  const [activeTab, setActiveTab] = useState<ComparisonTab>('impacto')
  const hasRun = !!getCurrentRunId()

  if (!hasRun) {
    return (
      <PageShell eyebrow="" title="Análise de Impacto">
        <EmptyState
          title="Nenhuma simulação encontrada"
          description="Você precisa executar o simulador com uma base de dados primeiro para visualizar a análise comparativa de impacto."
          actionLabel="Ir para o Simulador"
          actionTo="/simulador"
        />
      </PageShell>
    )
  }

  return (
    <PageShell eyebrow="" title="Análise de Impacto">
      <div className="text-gray-500 mb-8 max-w-3xl">
        Comparativo de performance projetada baseada na nova matriz de decisão e limites.
      </div>

      <div className="mb-6 inline-flex rounded-lg border border-gray-200 bg-white p-1 shadow-sm">
        <button
          type="button"
          onClick={() => setActiveTab('impacto')}
          className={`rounded-md px-4 py-2 text-[13px] font-bold transition-colors ${
            activeTab === 'impacto'
              ? 'bg-[#0070f3] text-white'
              : 'text-gray-500 hover:bg-gray-50 hover:text-gray-800'
          }`}
        >
          Resultados
        </button>
        <button
          type="button"
          onClick={() => setActiveTab('solvers')}
          className={`rounded-md px-4 py-2 text-[13px] font-bold transition-colors ${
            activeTab === 'solvers'
              ? 'bg-[#0070f3] text-white'
              : 'text-gray-500 hover:bg-gray-50 hover:text-gray-800'
          }`}
        >
          Solvers
        </button>
      </div>

      <div className="flex flex-col gap-[18px]">
        {activeTab === 'impacto' ? (
          <>
            <StrategyComparisonCards />
            <RiskReturnChart />
            <ClusterImpactTable />
          </>
        ) : (
          <>
            <SolverComparisonPanel />
            <BenchmarkValidationPanel />
          </>
        )}
      </div>
    </PageShell>
  )
}
