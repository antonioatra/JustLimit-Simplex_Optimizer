import { Link } from 'react-router-dom'
import { ResultsTable } from '../components/history/ResultsTable'
import { ExportControls } from '../components/export/ExportControls'
import { PageShell } from '../components/layout/PageShell'
import { getCurrentRunId } from '../services/session'

export function ResultsHistoryPage() {
  const hasRun = !!getCurrentRunId()

  if (!hasRun) {
    return (
      <PageShell eyebrow="" title="Resultados Individuais">
        <div className="bg-white border border-gray-200 rounded-xl p-12 flex flex-col items-center justify-center text-center mt-10">
          <svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="#ccc" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="mb-4">
            <circle cx="12" cy="12" r="10"></circle>
            <line x1="12" y1="8" x2="12" y2="12"></line>
            <line x1="12" y1="16" x2="12.01" y2="16"></line>
          </svg>
          <h2 className="text-lg font-bold text-gray-800 mb-2">Nenhuma simulação encontrada</h2>
          <p className="text-gray-500 mb-6 max-w-md">
            Você precisa executar o simulador com uma base de dados primeiro para visualizar a lista de resultados individuais de clientes.
          </p>
          <Link to="/simulador" className="bg-[#00a8ff] hover:bg-[#0097e6] text-white px-6 py-2 rounded-md font-medium transition-colors">
            Ir para o Simulador
          </Link>
        </div>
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
