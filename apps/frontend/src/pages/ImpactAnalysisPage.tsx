import { RiskReturnChart } from '../components/comparison/RiskReturnChart'
import { StrategyComparisonCards } from '../components/comparison/StrategyComparisonCards'
import { PageShell } from '../components/layout/PageShell'
import { PlaceholderPanel } from '../components/layout/PlaceholderPanel'

export function ImpactAnalysisPage() {
  return (
    <PageShell eyebrow="Fluxo 2" title="Analise de Impacto">
      <div className="grid gap-[18px]">
        <StrategyComparisonCards />
        <RiskReturnChart />
        <PlaceholderPanel title="Impacto por cluster">
          <p>Arquivo reservado para tabela de limite atual, novo limite e variacao.</p>
        </PlaceholderPanel>
      </div>
    </PageShell>
  )
}
