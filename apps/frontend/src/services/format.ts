/** Formatação pt-BR para exibição de valores monetários, percentuais e contagens. */

export function brl(value: number): string {
  return value.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}

/** Recebe um valor já em escala percentual (ex.: 12.5 => "12,50%"). */
export function pct(value: number): string {
  return `${value.toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}%`
}

/** Recebe uma fração (ex.: 0.125 => "12,50%"). */
export function pctFromFraction(value: number): string {
  return pct(value * 100)
}

export function int(value: number): string {
  return value.toLocaleString('pt-BR')
}

export function decimal(value: number, digits = 2): string {
  return value.toLocaleString('pt-BR', { minimumFractionDigits: digits, maximumFractionDigits: digits })
}
