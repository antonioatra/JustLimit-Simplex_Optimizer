import { RiskReturnChart } from '../components/comparison/RiskReturnChart'
import { StrategyComparisonCards } from '../components/comparison/StrategyComparisonCards'
import { PageShell } from '../components/layout/PageShell'
import { ClusterImpactTable } from '../components/comparison/ClusterImpactTable'

export function ImpactAnalysisPage() {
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
