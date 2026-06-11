import { ResultsTable } from '../components/history/ResultsTable'
import { ExportControls } from '../components/export/ExportControls'
import { PageShell } from '../components/layout/PageShell'
import { EmptyState } from '../components/layout/EmptyState'
import { getCurrentRunId } from '../services/session'

export function ResultsHistoryPage() {
  const hasRun = !!getCurrentRunId()

  if (!hasRun) {
    return (
      <PageShell eyebrow="" title="Resultados Individuais">
        <EmptyState
          title="Nenhuma simulação encontrada"
          description="Você precisa executar o simulador com uma base de dados primeiro para visualizar a lista de resultados individuais de clientes."
          actionLabel="Ir para o Simulador"
          actionTo="/simulador"
        />
      </PageShell>
    )
  }

  return (
    <PageShell eyebrow="" title="Resultados Individuais">
      <div className="flex items-center justify-between gap-4 mb-6 flex-wrap">
        <div>
          <p className="text-gray-500 text-sm max-w-3xl">
            Validação de amostras e limites calculados para a safra atual
          </p>
          <p className="text-xs text-gray-500 mt-1">Delta Cap. Pag. negativo indica cliente travado na capacidade de pagamento.</p>
        </div>
        <ExportControls />
      </div>
      <ResultsTable />
    </PageShell>
  )
}
