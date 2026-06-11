import type { ParametersForm } from '../../services/params'
import { usePersistedState } from '../../hooks/usePersistedState'
import type { NormalizedSolver } from '../../services/types'

type OptimizationParametersFormProps = {
  onImportCsv: () => void
  onExecute: (params: ParametersForm) => void
  isOptimizing?: boolean
  datasetId?: number | undefined
}

export function OptimizationParametersForm({ onImportCsv, onExecute, isOptimizing, datasetId }: OptimizationParametersFormProps) {
  const [solver, setSolver] = usePersistedState<NormalizedSolver>('sim_solver', 'dantzig_wolfe')
  const [lgd, setLgd] = usePersistedState('sim_lgd', '45.5')
  const [taxaUso, setTaxaUso] = usePersistedState('sim_taxaUso', '75.0')
  const [multiplos, setMultiplos] = usePersistedState('sim_multiplos', '50,00')
  // Vazio = orçamento não-vinculante (sem teto global). Default 10M era pequeno
  // demais para a base completa (baseline já soma ~138M), gerando ganho negativo.
  // Chave nova força o reset do valor persistido antigo.
  const [volumeMax, setVolumeMax] = usePersistedState('sim_volumeMax_v2', '')
  const [piso, setPiso] = usePersistedState('sim_piso', '15.000,00')
  const [tetoMin, setTetoMin] = usePersistedState('sim_tetoMin', '15.000,00')
  const [tetoMax, setTetoMax] = usePersistedState('sim_tetoMax', '25.000,00')

  const handleExecute = () => {
    onExecute({ solver, lgd, taxaUso, multiplos, volumeMax, piso, tetoMin, tetoMax })
  }

  return (
    <div className="rounded-xl bg-white p-6 shadow-sm border border-gray-100 max-[640px]:p-5">
      <div className="mb-6 flex items-center gap-2 border-b border-gray-100 pb-4 max-[640px]:mb-5">
        <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="text-gray-700">
          <path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"></path>
          <circle cx="12" cy="12" r="3"></circle>
        </svg>
        <h2 className="text-[15px] font-bold text-gray-800">Parâmetros do Modelo</h2>
      </div>

      <div className="mb-6 rounded-lg border border-gray-100 bg-gray-50 p-4">
        <label className="mb-3 block text-[13px] font-medium text-gray-600">Solver da otimização</label>
        <div className="inline-flex rounded-lg border border-gray-200 bg-white p-1 shadow-sm max-[640px]:flex max-[640px]:w-full">
          <button
            type="button"
            disabled={isOptimizing}
            onClick={() => setSolver('dantzig_wolfe')}
            className={`rounded-lg px-5 py-2.5 text-[13px] font-semibold transition-colors max-[640px]:flex-1 ${
              solver === 'dantzig_wolfe'
                ? 'bg-brand text-white'
                : 'border border-gray-200 bg-white text-gray-700 hover:bg-gray-50'
            } disabled:cursor-not-allowed disabled:opacity-60`}
          >
            Dantzig-Wolfe
          </button>
          <button
            type="button"
            disabled={isOptimizing}
            onClick={() => setSolver('highs')}
            className={`rounded-lg px-5 py-2.5 text-[13px] font-semibold transition-colors max-[640px]:flex-1 ${
              solver === 'highs'
                ? 'bg-brand text-white'
                : 'border border-gray-200 bg-white text-gray-700 hover:bg-gray-50'
            } disabled:cursor-not-allowed disabled:opacity-60`}
          >
            HiGHS referência
          </button>
        </div>
      </div>

      <div className="mb-6 grid grid-cols-2 gap-5 max-[760px]:grid-cols-1 max-[640px]:gap-4">
        <div className="flex flex-col gap-1.5">
          <label htmlFor="form-lgd" className="text-[13px] text-gray-500">LGD (Loss Given Default)</label>
          <div className="relative">
            <input id="form-lgd" type="text" value={lgd} onChange={e => setLgd(e.target.value)} className="w-full h-11 px-4 border border-gray-300 rounded-lg focus:border-brand focus:ring-1 focus:ring-brand outline-none text-gray-700" />
            <span className="absolute right-4 top-1/2 -translate-y-1/2 text-gray-500">%</span>
          </div>
        </div>
        <div className="flex flex-col gap-1.5">
          <label htmlFor="form-taxa-uso" className="text-[13px] text-gray-500">Taxa de Uso</label>
          <div className="relative">
            <input id="form-taxa-uso" type="text" value={taxaUso} onChange={e => setTaxaUso(e.target.value)} className="w-full h-11 px-4 border border-gray-300 rounded-lg focus:border-brand focus:ring-1 focus:ring-brand outline-none text-gray-700" />
            <span className="absolute right-4 top-1/2 -translate-y-1/2 text-gray-500">%</span>
          </div>
        </div>
        <div className="flex flex-col gap-1.5">
          <label htmlFor="form-multiplos" className="text-[13px] text-gray-500">Ajustar limites para múltiplos de:</label>
          <div className="relative">
            <span className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-500">R$</span>
            <input id="form-multiplos" type="text" value={multiplos} onChange={e => setMultiplos(e.target.value)} className="w-full h-11 pl-10 pr-4 border border-gray-300 rounded-lg focus:border-brand focus:ring-1 focus:ring-brand outline-none text-gray-700" />
          </div>
        </div>
        <div className="flex flex-col gap-1.5">
          <label htmlFor="form-piso" className="text-[13px] text-gray-500">Piso de Operacionalização</label>
          <div className="relative">
            <span className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-500">R$</span>
            <input id="form-piso" type="text" value={piso} onChange={e => setPiso(e.target.value)} className="w-full h-11 pl-10 pr-4 border border-gray-300 rounded-lg focus:border-brand focus:ring-1 focus:ring-brand outline-none text-gray-700" />
          </div>
        </div>
        <div className="flex flex-col gap-1.5">
          <label htmlFor="form-volume-max" className="text-[13px] text-gray-500">Volume Máximo Total</label>
          <div className="relative">
            <span className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-500">R$</span>
            <input id="form-volume-max" type="text" value={volumeMax} onChange={e => setVolumeMax(e.target.value)} className="w-full h-11 pl-10 pr-4 border border-gray-300 rounded-lg focus:border-brand focus:ring-1 focus:ring-brand outline-none text-gray-700" />
          </div>
        </div>
        <div className="flex flex-col gap-1.5">
          <label htmlFor="form-teto-min" className="text-[13px] text-gray-500">Teto Mínimo Concedido</label>
          <div className="relative">
            <span className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-500">R$</span>
            <input id="form-teto-min" type="text" value={tetoMin} onChange={e => setTetoMin(e.target.value)} className="w-full h-11 pl-10 pr-4 border border-gray-300 rounded-lg focus:border-brand focus:ring-1 focus:ring-brand outline-none text-gray-700" />
          </div>
        </div>
        <div className="flex flex-col gap-1.5">
          <label htmlFor="form-teto-max" className="text-[13px] text-gray-500">Teto Máximo Concedido</label>
          <div className="relative">
            <span className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-500">R$</span>
            <input id="form-teto-max" type="text" value={tetoMax} onChange={e => setTetoMax(e.target.value)} className="w-full h-11 pl-10 pr-4 border border-gray-300 rounded-lg focus:border-brand focus:ring-1 focus:ring-brand outline-none text-gray-700" />
          </div>
        </div>
      </div>


      <button
        type="button"
        onClick={onImportCsv}
        className="mb-6 flex min-h-11 max-w-full flex-wrap items-center justify-center gap-2 rounded-lg border border-brand px-5 py-2.5 font-semibold text-brand transition-colors hover:bg-brand hover:text-white max-[640px]:w-full"
      >
        <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
          <polyline points="17 8 12 3 7 8"></polyline>
          <line x1="12" y1="3" x2="12" y2="15"></line>
        </svg>
        <span className="text-sm font-semibold">Importar arquivo CSV</span>
        {datasetId && <span className="rounded-full bg-success/10 px-2 py-1 text-xs font-semibold text-success">CSV Carregado</span>}
      </button>

      <button
        onClick={handleExecute}
        disabled={isOptimizing || !datasetId}
        className="flex min-h-12 w-full items-center justify-center gap-2 rounded-lg bg-brand px-5 py-2.5 text-center font-semibold text-white transition-colors hover:bg-brand-hover disabled:cursor-not-allowed disabled:opacity-50"
      >
        {isOptimizing ? (
          <span>Otimizando...</span>
        ) : (
          <>
            <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <polygon points="5 3 19 12 5 21 5 3"></polygon>
            </svg>
            <span>Executar Otimização Linear</span>
          </>
        )}
      </button>
    </div>
  )
}
