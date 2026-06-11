import { useEffect, useMemo, useState } from 'react'
import { api, ApiError } from '../../services/api'
import { decimal, int } from '../../services/format'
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
    let ignore = false

    const loadLatest = async () => {
      try {
        const latest = await api.getBenchmarkValidation('latest')
        if (!ignore) setValidation(latest)
      } catch (err) {
        if (ignore) return
        if (err instanceof ApiError && err.status === 404) {
          setValidation(null)
        } else {
          setError(err instanceof ApiError ? err.message : 'Falha ao carregar a validação de benchmark.')
        }
      } finally {
        if (!ignore) setLoading(false)
      }
    }

    void loadLatest()

    return () => {
      ignore = true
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
          <span className="text-[11px] font-bold uppercase text-[#0070f3]">Benchmarks essenciais</span>
          <h2 className="mt-1 text-[18px] font-bold text-gray-800">Validação de correção</h2>
          <p className="mt-2 max-w-3xl text-[13px] leading-relaxed text-gray-500">
            Verifica se os solvers respeitam as restrições do problema e alcançam os valores esperados para os cenários de referência.
          </p>
        </div>
        <button
          type="button"
          onClick={runValidation}
          disabled={running || loading}
          className="rounded-md border border-gray-200 px-4 py-2 text-[13px] font-bold text-gray-600 transition-colors hover:border-[#0070f3] hover:text-[#0070f3] disabled:cursor-not-allowed disabled:opacity-60"
        >
          {running ? 'Validando...' : 'Validar benchmarks'}
        </button>
      </div>

      {loading ? (
        <div className="py-8 text-center text-sm text-gray-500">Carregando validação...</div>
      ) : error ? (
        <div className="rounded-lg border border-red-100 bg-red-50 p-4 text-[13px] text-red-700">{error}</div>
      ) : validation ? (
        <div className="flex flex-col gap-4">
          <div className={`rounded-lg border p-4 text-[13px] ${validation.status === 'PASSED' ? 'border-emerald-100 bg-emerald-50 text-emerald-800' : 'border-red-100 bg-red-50 text-red-700'}`}>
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
              <thead>
                <tr className="border-b border-gray-100 text-[11px] uppercase text-gray-400">
                  <th className="pb-3 font-medium">Cenário</th>
                  <th className="pb-3 font-medium">Status</th>
                  <th className="pb-3 font-medium">Linhas</th>
                  <th className="pb-3 font-medium">Tolerância FO</th>
                </tr>
              </thead>
              <tbody>
                {validation.scenarios.map((scenario) => (
                  <tr key={scenario.scenario_id} className="border-b border-gray-50">
                    <td className="py-3 font-bold text-gray-700">{scenario.scenario_id}</td>
                    <td className={scenario.status === 'PASSED' ? 'py-3 font-medium text-emerald-700' : 'py-3 font-medium text-red-600'}>
                      {scenario.status === 'PASSED' ? 'Aprovado' : 'Reprovado'}
                    </td>
                    <td className="py-3 text-gray-500">{int(scenario.row_count)}</td>
                    <td className="py-3 text-gray-500">{decimal(scenario.objective_tolerance, 4)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {failedChecks.length > 0 && (
            <div className="rounded-lg border border-red-100 bg-red-50 p-4 text-[13px] text-red-700">
              <strong className="mb-2 block">Falhas encontradas</strong>
              <ul className="list-inside list-disc">
                {failedChecks.map((check) => <li key={check}>{check}</li>)}
              </ul>
            </div>
          )}
        </div>
      ) : (
        <div className="rounded-lg border border-gray-100 bg-gray-50 p-4 text-[13px] text-gray-600">
          Nenhuma validação salva ainda. Use o botão para validar os benchmarks essenciais.
        </div>
      )}
    </section>
  )
}
