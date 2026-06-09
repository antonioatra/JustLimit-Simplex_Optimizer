import { RiskReturnChart } from '../components/comparison/RiskReturnChart'
import { StrategyComparisonCards } from '../components/comparison/StrategyComparisonCards'
import { PageShell } from '../components/layout/PageShell'
import { EmptyState } from '../components/layout/EmptyState'
import { ClusterImpactTable } from '../components/comparison/ClusterImpactTable'
import { getCurrentRunId } from '../services/session'

export function ImpactAnalysisPage() {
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

      <div className="flex flex-col gap-5">
        <StrategyComparisonCards />
        <RiskReturnChart />
        <ClusterImpactTable />
      </div>
    </PageShell>
  )
}
