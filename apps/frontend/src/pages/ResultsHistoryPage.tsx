import { ResultsTable } from '../components/history/ResultsTable'
import { PageShell } from '../components/layout/PageShell'

export function ResultsHistoryPage() {
  return (
    <PageShell eyebrow="" title="Resultados Individuais">
      <div className="text-gray-500 mb-6 max-w-3xl text-sm">
        Validação de amostras e limites calculados para a safra atual
      </div>
      <ResultsTable />
    </PageShell>
  )
}
