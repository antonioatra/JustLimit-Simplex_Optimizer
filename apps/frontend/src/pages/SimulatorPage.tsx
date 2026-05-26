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
      localStorage.setItem('current_run_id', newRunId)
    } catch (err) {
      console.error("Falha ao executar otimização", err)
    } finally {
      setIsOptimizing(false)
    }
  }

  return (
    <PageShell eyebrow="" title="Simulador de Cenários">
      <div className="text-gray-500 mb-6 max-w-3xl">
        Ajuste os parâmetros abaixo para prever o impacto na concessão e exposição ao risco.
      </div>
      
      {!runId && (
        <div className="bg-[#00a8ff]/10 border border-[#00a8ff]/20 rounded-xl p-6 mb-8">
          <h3 className="font-bold text-[#0070f3] text-[15px] mb-2">Bem-vindo ao Simulador de Cenários!</h3>
          <p className="text-[13px] text-gray-700 leading-relaxed mb-4">
            Para visualizar a análise de impacto e o histórico de clientes, você precisa primeiro executar uma simulação. Siga os passos:
          </p>
          <ol className="list-decimal list-inside text-[13px] text-gray-700 flex flex-col gap-2 font-medium">
            <li>Defina os parâmetros do modelo de negócio abaixo.</li>
            <li>Importe uma base de clientes via arquivo CSV.</li>
            <li>Clique em <strong>Executar Otimização Linear</strong>.</li>
          </ol>
        </div>
      )}
      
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
