import type { NormalizedSolver, SimulationParametersInput } from './types'

/** Valores como o formulário os mantém (strings BR: "45.5", "15.000,00", "50,00"). */
export interface ParametersForm {
  solver?: NormalizedSolver
  lgd: string
  taxaUso: string
  multiplos: string
  volumeMax: string
  piso: string
  tetoMin: string
  tetoMax: string
}

export class ParamsError extends Error {
  fields: string[]
  constructor(fields: string[]) {
    super(`Parametros invalidos: ${fields.join(', ')}.`)
    this.name = 'ParamsError'
    this.fields = fields
  }
}

/** "45.5" (percentual) -> 0.455. Aceita vírgula ou ponto. Retorna null se inválido/vazio. */
export function percentToFraction(value: string): number | null {
  if (!value.trim()) return null
  const n = Number(value.replace(',', '.'))
  if (Number.isNaN(n)) return null
  return n / 100
}

/** "15.000,00" (moeda BR) -> 15000. Retorna null se inválido/vazio. */
export function moneyBrToFloat(value: string): number | null {
  if (!value.trim()) return null
  const n = Number(value.replace(/\./g, '').replace(',', '.'))
  if (Number.isNaN(n)) return null
  return n
}

export function buildScenarioInput(
  datasetId: number,
  form: ParametersForm,
): SimulationParametersInput {
  const lgd = percentToFraction(form.lgd)
  const taxa_uso = percentToFraction(form.taxaUso)
  const multiplos = moneyBrToFloat(form.multiplos)
  const limite_minimo = moneyBrToFloat(form.tetoMin)
  const limite_maximo = moneyBrToFloat(form.tetoMax)
  const piso = form.piso.trim() ? moneyBrToFloat(form.piso) : null
  const volume = form.volumeMax.trim() ? moneyBrToFloat(form.volumeMax) : null

  const invalid: string[] = []
  if (lgd === null) invalid.push('LGD')
  if (taxa_uso === null) invalid.push('Taxa de uso')
  if (multiplos === null) invalid.push('Multiplo de limite')
  if (limite_minimo === null) invalid.push('Teto minimo')
  if (limite_maximo === null) invalid.push('Teto maximo')
  if (form.piso.trim() && piso === null) invalid.push('Piso')
  if (form.volumeMax.trim() && volume === null) invalid.push('Volume maximo')

  if (invalid.length > 0) throw new ParamsError(invalid)

  return {
    dataset_id: datasetId,
    lgd: lgd as number,
    taxa_uso: taxa_uso as number,
    multiplo_limite: Math.round(multiplos as number),
    limite_minimo: limite_minimo as number,
    limite_maximo: limite_maximo as number,
    volume_max: volume,
    piso_operacionalizacao: piso,
  }
}
