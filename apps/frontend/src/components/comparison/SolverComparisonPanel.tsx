import { useEffect, useMemo, useState } from 'react'
import { api, ApiError } from '../../services/api'
import { brl, decimal, int } from '../../services/format'
import { getCurrentRunId } from '../../services/session'
import type { NormalizedSolver, OptimizationCompareResponse, SolverComparisonResult } from '../../services/types'

const solverLabels: Record<NormalizedSolver, string> = {
  dantzig_wolfe: 'Dantzig-Wolfe',
  highs: 'HiGHS referência',
}

const solverDescriptions: Record<NormalizedSolver, string> = {
  dantzig_wolfe: 'Solver principal do projeto',
  highs: 'Solver de referência SciPy HiGHS',
}

function formatMs(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) return '-'
  return `${decimal(value, 3)} ms`
}

function formatTechnicalObjective(value: number | null | undefined): string {
  return decimal(value, 2)
}

function getBetterSolver(comparison: OptimizationCompareResponse): NormalizedSolver | null {
  const dantzigWolfe = comparison.solvers.dantzig_wolfe
  const highs = comparison.solvers.highs

  if (dantzigWolfe.feasible !== highs.feasible) {
    return dantzigWolfe.feasible ? 'dantzig_wolfe' : 'highs'
  }

  if (!dantzigWolfe.feasible && !highs.feasible) return null

  const objectiveDelta = comparison.comparison.objective_function_value_delta
  if (Math.abs(objectiveDelta) > 0.01) {
    return objectiveDelta > 0 ? 'dantzig_wolfe' : 'highs'
  }

  const timeDelta = comparison.comparison.execution_time_ms_delta
  if (Math.abs(timeDelta) > 0.001) {
    return timeDelta < 0 ? 'dantzig_wolfe' : 'highs'
  }

  return null
}

function getRecommendation(copy: {
  betterSolver: NormalizedSolver | null
  comparison: OptimizationCompareResponse
}): string {
  const { betterSolver, comparison } = copy
  const summary = comparison.comparison

  if (!summary.both_feasible) {
    if (betterSolver) {
      return `${solverLabels[betterSolver]} é melhor nesta rodada porque foi o único solver viável.`
    }
    return 'Nenhum solver deve ser escolhido nesta rodada: os dois retornaram inviável.'
  }

  if (!betterSolver) {
    return 'Empate técnico: os dois solvers entregaram a mesma FO técnica e tempo equivalente.'
  }

  if (Math.abs(summary.objective_function_value_delta) > 0.01) {
    return `${solverLabels[betterSolver]} é melhor nesta rodada por entregar maior FO técnica.`
  }

  return `${solverLabels[betterSolver]} é melhor nesta rodada por empatar na FO técnica e executar em menos tempo.`
}

function SolverColumn({
  solverKey,
  result,
  highlightedMetric,
}: {
  solverKey: NormalizedSolver
  result: SolverComparisonResult
  highlightedMetric: 'objective' | 'time' | null
}) {
  return (
    <div className="rounded-xl border border-gray-100 bg-white p-5">
      <div className="mb-5 flex items-start justify-between gap-3">
        <div>
          <h3 className="text-[15px] font-bold text-gray-800">{solverLabels[solverKey]}</h3>
          <p className="mt-1 text-[12px] text-gray-400">{solverDescriptions[solverKey]}</p>
        </div>
        <span className={`rounded-md px-2 py-1 text-[11px] font-bold ${result.feasible ? 'bg-success/10 text-success' : 'bg-danger/10 text-danger'}`}>
          {result.feasible ? 'Viável' : 'Inviável'}
        </span>
      </div>

      <div className="grid grid-cols-2 gap-3 text-[13px] max-[640px]:grid-cols-1">
        <div className="rounded-lg bg-gray-50 p-3">
          <span className="block text-[11px] font-medium uppercase text-gray-400">FO técnica</span>
          <strong className={`mt-1 block ${highlightedMetric === 'objective' ? 'text-brand' : 'text-gray-800'}`}>
            {formatTechnicalObjective(result.objective_function_value)}
          </strong>
        </div>
        <div className="rounded-lg bg-gray-50 p-3">
          <span className="block text-[11px] font-medium uppercase text-gray-400">Tempo</span>
          <strong className={`mt-1 block ${highlightedMetric === 'time' ? 'text-brand' : 'text-gray-800'}`}>
            {formatMs(result.execution_time_ms)}
          </strong>
        </div>
        <div className="rounded-lg bg-gray-50 p-3">
          <span className="block text-[11px] font-medium uppercase text-gray-400">Clientes aprovados</span>
          <strong className="mt-1 block text-gray-800">{int(result.approved_clients)}</strong>
        </div>
        <div className="rounded-lg bg-gray-50 p-3">
          <span className="block text-[11px] font-medium uppercase text-gray-400">Volume total</span>
          <strong className="mt-1 block text-gray-800">{brl(result.volume_total)}</strong>
        </div>
      </div>
    </div>
  )
}

export function SolverComparisonPanel() {
  const runId = getCurrentRunId()
  const [comparison, setComparison] = useState<OptimizationCompareResponse | null>(null)
  const [loading, setLoading] = useState(() => runId !== null)
  const [error, setError] = useState<string | null>(() =>
    runId !== null ? null : 'Execute uma simulação antes de comparar solvers.',
  )

  useEffect(() => {
    if (runId === null) return

    let active = true
    const fetchComparison = async () => {
      try {
        const run = await api.getOptimizationMetadata(runId)
        let res: OptimizationCompareResponse
        try {
          res = await api.getSolverComparison(run.scenario_id, {
            include_client_results: false,
          })
        } catch (err) {
          if (!(err instanceof ApiError && err.status === 404)) throw err
          res = await api.compareSolvers({
            scenario_id: run.scenario_id,
            include_client_results: false,
          })
        }
        if (active) setComparison(res)
      } catch (err) {
        if (active) setError(err instanceof ApiError ? err.message : 'Falha ao comparar os solvers.')
      } finally {
        if (active) setLoading(false)
      }
    }

    fetchComparison()

    return () => {
      active = false
    }
  }, [runId])

  const betterSolver = useMemo(() => comparison ? getBetterSolver(comparison) : null, [comparison])
  const highlightedMetric = useMemo<'objective' | 'time' | null>(() => {
    if (!comparison || !betterSolver || !comparison.comparison.both_feasible) return null
    if (Math.abs(comparison.comparison.objective_function_value_delta) > 0.01) return 'objective'
    if (Math.abs(comparison.comparison.execution_time_ms_delta) > 0.001) return 'time'
    return null
  }, [betterSolver, comparison])
  const recommendation = useMemo(
    () => comparison ? getRecommendation({ betterSolver, comparison }) : null,
    [betterSolver, comparison],
  )

  return (
    <section className="rounded-xl border border-gray-100 bg-white p-6 shadow-sm">
      <div className="mb-5">
        <div>
          <span className="text-[11px] font-bold uppercase text-brand">Comparação técnica</span>
          <h2 className="mt-1 text-[15px] font-bold text-gray-800">Dantzig-Wolfe vs HiGHS</h2>
          <p className="mt-2 max-w-3xl text-[13px] leading-relaxed text-gray-500">
            Compara os solvers pelo atendimento das restrições, valor da função objetivo e tempo de execução.
          </p>
        </div>
      </div>

      {loading ? (
        <div className="py-10 text-center text-sm text-gray-500">Carregando…</div>
      ) : error ? (
        <div className="rounded-lg border border-danger/20 bg-danger/10 p-4 text-[13px] text-danger">{error}</div>
      ) : comparison ? (
        <div className="flex flex-col gap-4">
          {comparison.comparison.sampled && (
            <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-[12px] text-amber-800">
              Comparação calculada sobre uma amostra de {int(comparison.comparison.sample_size ?? 0)} de{' '}
              {int(comparison.comparison.total_rows ?? 0)} clientes, para manter o carregamento rápido. As
              diferenças entre os solvers (FO, tempo e viabilidade) seguem representativas; volume total e
              clientes aprovados refletem a amostra.
            </div>
          )}
          {recommendation && (
            <div className={`rounded-lg border p-4 text-[13px] ${betterSolver ? 'border-brand/20 bg-brand/10 text-gray-700' : 'border-danger/20 bg-danger/10 text-danger'}`}>
              <strong className="text-gray-800">Melhor escolha: </strong>
              {recommendation}
            </div>
          )}

          <div className="grid grid-cols-2 gap-4 max-[900px]:grid-cols-1">
            <SolverColumn
              solverKey="dantzig_wolfe"
              result={comparison.solvers.dantzig_wolfe}
              highlightedMetric={betterSolver === 'dantzig_wolfe' ? highlightedMetric : null}
            />
            <SolverColumn
              solverKey="highs"
              result={comparison.solvers.highs}
              highlightedMetric={betterSolver === 'highs' ? highlightedMetric : null}
            />
          </div>

          <div className="grid grid-cols-4 gap-3 text-[12px] max-[900px]:grid-cols-2 max-[560px]:grid-cols-1">
            <div className="rounded-lg bg-gray-50 p-3">
              <span className="block font-medium uppercase text-gray-400">Delta FO DW - HiGHS</span>
              <strong className="mt-1 block text-gray-800">{formatTechnicalObjective(comparison.comparison.objective_function_value_delta)}</strong>
            </div>
            <div className="rounded-lg bg-gray-50 p-3">
              <span className="block font-medium uppercase text-gray-400">Delta tempo</span>
              <strong className="mt-1 block text-gray-800">{formatMs(comparison.comparison.execution_time_ms_delta)}</strong>
            </div>
            <div className="rounded-lg bg-gray-50 p-3">
              <span className="block font-medium uppercase text-gray-400">Clientes diferentes</span>
              <strong className="mt-1 block text-gray-800">{int(comparison.comparison.clients_with_different_limits)}</strong>
            </div>
            <div className="rounded-lg bg-gray-50 p-3">
              <span className="block font-medium uppercase text-gray-400">Maior delta limite</span>
              <strong className="mt-1 block text-gray-800">{brl(comparison.comparison.max_abs_limit_delta)}</strong>
            </div>
            <div className="rounded-lg bg-gray-50 p-3">
              <span className="block font-medium uppercase text-gray-400">Delta volume total</span>
              <strong className="mt-1 block text-gray-800">{brl(comparison.comparison.volume_total_delta)}</strong>
            </div>
            <div className="rounded-lg bg-gray-50 p-3">
              <span className="block font-medium uppercase text-gray-400">Delta clientes aprovados</span>
              <strong className="mt-1 block text-gray-800">{int(comparison.comparison.approved_clients_delta)}</strong>
            </div>
          </div>
        </div>
      ) : null}
    </section>
  )
}
