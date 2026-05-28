import type { SimulationParametersInput } from './types'

/** Valores como o formulário os mantém (strings BR: "45.5", "15.000,00", "50,00"). */
export interface ParametersForm {
  lgd: string
  taxaUso: string
  multiplos: string
  volumeMax: string
  piso: string
  tetoMin: string
  tetoMax: string
}

/** "45.5" (percentual) -> 0.455. Aceita vírgula ou ponto decimal. */
function percentToFraction(value: string): number {
  const n = Number(value.replace(',', '.'))
  return n / 100
}

/** "15.000,00" (moeda BR) -> 15000.0. Remove separador de milhar e troca vírgula decimal. */
function moneyBrToFloat(value: string): number {
  return Number(value.replace(/\./g, '').replace(',', '.'))
}

export function buildScenarioInput(
  datasetId: number,
  form: ParametersForm,
): SimulationParametersInput {
  return {
    dataset_id: datasetId,
    lgd: percentToFraction(form.lgd),
    taxa_uso: percentToFraction(form.taxaUso),
    multiplo_limite: Math.round(moneyBrToFloat(form.multiplos)),
    limite_minimo: moneyBrToFloat(form.tetoMin),
    limite_maximo: moneyBrToFloat(form.tetoMax),
    volume_max: form.volumeMax.trim() ? moneyBrToFloat(form.volumeMax) : null,
    piso_operacionalizacao: form.piso ? moneyBrToFloat(form.piso) : null,
  }
}
