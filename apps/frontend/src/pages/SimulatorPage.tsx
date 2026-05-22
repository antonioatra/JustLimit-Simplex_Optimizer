import { useState } from 'react'
import { PageShell } from '../components/layout/PageShell'
import { OptimizationParametersForm } from '../components/simulator/OptimizationParametersForm'
import { OptimizationSummaryCards } from '../components/simulator/OptimizationSummaryCards'
import { CsvUploadDialog } from '../components/upload/CsvUploadDialog'
import { api } from '../services/api'

export function SimulatorPage() {
  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false)
  const [datasetId, setDatasetId] = useState<string | undefined>()
  const [runId, setRunId] = useState<string | undefined>()
  const [isOptimizing, setIsOptimizing] = useState(false)

  const handleExecuteOptimization = async (params: any) => {
    if (!datasetId) return
    setIsOptimizing(true)
    
    try {
      // 1. Cria o cenário
      const scenarioData = await api.createScenario({
        dataset_id: datasetId,
        parametros: params
      })
      
      const scenarioId = scenarioData.id || scenarioData.scenario_id
      
      // 2. Inicia a otimização
      const optData = await api.startOptimization(scenarioId)
      const newRunId = optData.id || optData.run_id
      
      // 3. Define o runId para exibir os resultados (Pós Otimização)
      setRunId(newRunId)
    } catch (err) {
      console.error("Falha ao executar otimização", err)
    } finally {
      setIsOptimizing(false)
    }
  }

  return (
    <PageShell eyebrow="" title="Simulador de Cenários">
      <div className="text-gray-500 mb-8 max-w-3xl">
        Ajuste os parâmetros abaixo para prever o impacto na concessão e exposição ao risco.
      </div>
      
      <div className="flex flex-col gap-[18px]">
          {/* Mostra KPIs apenas após a otimização ter sido executada (ter runId) */}
          {runId && (
            <OptimizationSummaryCards runId={runId} />
          )}

          <OptimizationParametersForm 
            onImportCsv={() => setIsUploadModalOpen(true)} 
            onExecute={handleExecuteOptimization}
            isOptimizing={isOptimizing}
            datasetId={datasetId}
          />
          
          <CsvUploadDialog 
            isOpen={isUploadModalOpen} 
            onClose={() => setIsUploadModalOpen(false)}
            onUploadSuccess={(id) => {
              setDatasetId(id)
              // Se já tínhamos um run anterior, podemos ou não limpar o runId. 
              // Vamos manter para poder rodar de novo
            }}
          />
        </div>
    </PageShell>
  )
}
