import { PageShell } from '../components/layout/PageShell'
import { OptimizationParametersForm } from '../components/simulator/OptimizationParametersForm'
import { OptimizationSummary } from '../components/simulator/OptimizationSummary'
import { CsvUploadDialog } from '../components/upload/CsvUploadDialog'

export function SimulatorPage() {
  return (
    <PageShell eyebrow="Fluxo 1" title="Simulador de Cenarios">
      <div className="grid grid-cols-2 gap-[18px] max-[860px]:grid-cols-1 [&>*:last-child]:col-span-full max-[860px]:[&>*:last-child]:col-span-1">
        <OptimizationParametersForm />
        <CsvUploadDialog />
        <OptimizationSummary />
      </div>
    </PageShell>
  )
}
