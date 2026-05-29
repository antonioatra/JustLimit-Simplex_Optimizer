/** Formatação pt-BR para exibição de valores monetários, percentuais e contagens. */

function isNullish(value: unknown): value is null | undefined {
  return value === null || value === undefined
}

function isInvalidNumber(value: unknown): boolean {
  return isNullish(value) || (typeof value === 'number' && Number.isNaN(value))
}

export function brl(value: number | null | undefined): string {
  if (isInvalidNumber(value)) return '-'
  return (value as number).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}

/** Recebe um valor já em escala percentual (ex.: 12.5 => "12,50%"). */
export function pct(value: number | null | undefined): string {
  if (isInvalidNumber(value)) return '-'
  return `${(value as number).toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}%`
}

/** Recebe uma fração 0-1 (ex.: 0.125 => "12,50%"). */
export function pctFromFraction(value: number | null | undefined): string {
  if (isInvalidNumber(value)) return '-'
  return pct((value as number) * 100)
}

export function int(value: number | null | undefined): string {
  if (isInvalidNumber(value)) return '-'
  return (value as number).toLocaleString('pt-BR')
}

export function decimal(value: number | null | undefined, digits = 2): string {
  if (isInvalidNumber(value)) return '-'
  return (value as number).toLocaleString('pt-BR', { minimumFractionDigits: digits, maximumFractionDigits: digits })
}
