import { ResultsTable } from '../components/history/ResultsTable'
import { PageShell } from '../components/layout/PageShell'

export function ResultsHistoryPage() {
  return (
    <PageShell eyebrow="Fluxo 3" title="Resultados Individuais">
      <ResultsTable />
    </PageShell>
  )
}
