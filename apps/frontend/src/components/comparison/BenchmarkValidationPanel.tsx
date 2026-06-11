import { useEffect, useMemo, useState } from 'react'
import { api, ApiError } from '../../services/api'
import { decimal, int } from '../../services/format'
import { EmptyState } from '../layout/EmptyState'
import type { BenchmarkValidationResponse } from '../../services/types'

function formatDate(value: string | null | undefined): string {
  if (!value) return '-'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleString('pt-BR')
}

export function BenchmarkValidationPanel() {
  const [validation, setValidation] = useState<BenchmarkValidationResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [running, setRunning] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const runValidation = async () => {
    setRunning(true)
    setError(null)
    try {
      const result = await api.validateBenchmarks({})
      setValidation(result)
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Falha ao validar benchmarks essenciais.')
    } finally {
      setRunning(false)
      setLoading(false)
    }
  }

  useEffect(() => {
    let active = true
    const loadLatest = async () => {
      try {
        const latest = await api.getBenchmarkValidation('latest')
        if (active) setValidation(latest)
      } catch (err) {
        if (!active) return
        if (err instanceof ApiError && err.status === 404) {
          setValidation(null)
        } else {
          setError(err instanceof ApiError ? err.message : 'Falha ao carregar a validação de benchmark.')
        }
      } finally {
        if (active) setLoading(false)
      }
    }

    loadLatest()

    return () => {
      active = false
    }
  }, [])

  const failedChecks = useMemo(() => {
    if (!validation) return []
    return validation.scenarios.flatMap((scenario) =>
      scenario.failed_checks.map((check) => `${scenario.scenario_id}: ${check}`),
    )
  }, [validation])

  return (
    <section className="rounded-xl border border-gray-100 bg-white p-6 shadow-sm">
      <div className="mb-5 flex items-start justify-between gap-4 max-[720px]:flex-col">
        <div>
          <span className="text-[11px] font-bold uppercase text-brand">Benchmarks essenciais</span>
          <h2 className="mt-1 text-[15px] font-bold text-gray-800">Validação de correção</h2>
          <p className="mt-2 max-w-3xl text-[13px] leading-relaxed text-gray-500">
            Verifica se os solvers respeitam as restrições do problema e alcançam os valores esperados para os cenários de referência.
          </p>
        </div>
        <button
          type="button"
          onClick={runValidation}
          disabled={running || loading}
          className="rounded-lg border border-gray-200 bg-white px-5 py-2.5 text-[13px] font-semibold text-gray-700 transition-colors hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {running ? 'Validando...' : 'Validar benchmarks'}
        </button>
      </div>

      {loading ? (
        <div className="py-8 text-center text-sm text-gray-500">Carregando…</div>
      ) : error ? (
        <div className="rounded-lg border border-danger/20 bg-danger/10 p-4 text-[13px] text-danger">{error}</div>
      ) : validation ? (
        <div className="flex flex-col gap-4">
          <div className={`rounded-lg border p-4 text-[13px] ${validation.status === 'PASSED' ? 'border-success/20 bg-success/10 text-success' : 'border-danger/20 bg-danger/10 text-danger'}`}>
            <strong>Status: </strong>
            {validation.status === 'PASSED' ? 'Aprovado' : 'Reprovado'}
            <span className="ml-2 text-gray-500">Última validação em {formatDate(validation.created_at)}</span>
          </div>

          <div className="grid grid-cols-3 gap-3 text-[12px] max-[760px]:grid-cols-1">
            <div className="rounded-lg bg-gray-50 p-3">
              <span className="block font-medium uppercase text-gray-400">Cenários</span>
              <strong className="mt-1 block text-gray-800">{int(validation.total_scenarios)}</strong>
            </div>
            <div className="rounded-lg bg-gray-50 p-3">
              <span className="block font-medium uppercase text-gray-400">Aprovados</span>
              <strong className="mt-1 block text-gray-800">{int(validation.passed_scenarios)}</strong>
            </div>
            <div className="rounded-lg bg-gray-50 p-3">
              <span className="block font-medium uppercase text-gray-400">Reprovados</span>
              <strong className="mt-1 block text-gray-800">{int(validation.failed_scenarios)}</strong>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-[13px]">
              <thead className="bg-ink text-white">
                <tr>
                  <th className="py-3 px-4 font-semibold text-xs">Cenário</th>
                  <th className="py-3 px-4 font-semibold text-xs">Status</th>
                  <th className="py-3 px-4 font-semibold text-xs">Linhas</th>
                  <th className="py-3 px-4 font-semibold text-xs">Tolerância FO</th>
                  <th className="py-3 px-4 font-semibold text-xs">Benchmark (fonte)</th>
                  <th className="py-3 px-4 font-semibold text-xs">Δ FO candidato</th>
                  <th className="py-3 px-4 font-semibold text-xs">Restrições</th>
                </tr>
              </thead>
              <tbody>
                {validation.scenarios.map((scenario) => {
                  const benchmarkSource = String(scenario.benchmark?.source ?? '-')
                  const foCandidate = scenario.comparison?.candidate_minus_partner_benchmark_fo as number | undefined
                  const allSatisfied = scenario.comparison?.all_constraints_satisfied as boolean | undefined
                  return (
                    <tr key={scenario.scenario_id} className="border-b border-gray-100 hover:bg-gray-50">
                      <td className="py-3 px-4 font-bold text-gray-700">{scenario.scenario_id}</td>
                      <td className={`py-3 px-4 font-medium ${scenario.status === 'PASSED' ? 'text-success' : 'text-danger'}`}>
                        {scenario.status === 'PASSED' ? 'Aprovado' : 'Reprovado'}
                      </td>
                      <td className="py-3 px-4 text-gray-500">{int(scenario.row_count)}</td>
                      <td className="py-3 px-4 text-gray-500">{decimal(scenario.objective_tolerance, 4)}</td>
                      <td className="py-3 px-4 text-gray-500 text-[12px]">{benchmarkSource}</td>
                      <td className="py-3 px-4 text-gray-500">{foCandidate != null ? decimal(foCandidate, 6) : '-'}</td>
                      <td className="py-3 px-4">
                        {allSatisfied == null ? (
                          <span className="text-gray-400">-</span>
                        ) : allSatisfied ? (
                          <span className="text-success font-semibold">✓</span>
                        ) : (
                          <span className="text-danger font-semibold">✗</span>
                        )}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>

          {failedChecks.length > 0 && (
            <div className="rounded-lg border border-danger/20 bg-danger/10 p-4 text-[13px] text-danger">
              <strong className="mb-2 block">Falhas encontradas</strong>
              <ul className="list-inside list-disc">
                {failedChecks.map((check) => <li key={check}>{check}</li>)}
              </ul>
            </div>
          )}
        </div>
      ) : (
        <EmptyState
          title="Nenhuma validação salva ainda"
          description="Use o botão acima para validar os benchmarks essenciais."
        />
      )}
    </section>
  )
}
