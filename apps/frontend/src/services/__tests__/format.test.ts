import { describe, it, expect } from 'vitest'
import { brl, pct, pctFromFraction, int, decimal } from '../format'

describe('pct', () => {
  it('formata valor em escala % com 2 casas decimais', () => {
    expect(pct(12.5)).toBe('12,50%')
  })
  it('aceita zero', () => {
    expect(pct(0)).toBe('0,00%')
  })
  it('retorna "-" para null/undefined/NaN', () => {
    expect(pct(null as unknown as number)).toBe('-')
    expect(pct(undefined as unknown as number)).toBe('-')
    expect(pct(NaN)).toBe('-')
  })
})

describe('pctFromFraction', () => {
  it('multiplica fracao 0-1 por 100 e formata', () => {
    expect(pctFromFraction(0.125)).toBe('12,50%')
  })
  it('aceita zero', () => {
    expect(pctFromFraction(0)).toBe('0,00%')
  })
  it('aceita 1 como 100%', () => {
    expect(pctFromFraction(1)).toBe('100,00%')
  })
  it('retorna "-" para null/undefined/NaN', () => {
    expect(pctFromFraction(null as unknown as number)).toBe('-')
    expect(pctFromFraction(undefined as unknown as number)).toBe('-')
    expect(pctFromFraction(NaN)).toBe('-')
  })
})

describe('brl', () => {
  it('formata em real', () => {
    expect(brl(1234.5)).toMatch(/R\$\s*1\.234,50/)
  })
  it('retorna "-" para null/undefined/NaN', () => {
    expect(brl(null as unknown as number)).toBe('-')
    expect(brl(NaN)).toBe('-')
  })
})

describe('int', () => {
  it('formata como inteiro pt-BR', () => {
    expect(int(1234567)).toBe('1.234.567')
  })
  it('retorna "-" para null/undefined/NaN', () => {
    expect(int(null as unknown as number)).toBe('-')
    expect(int(NaN)).toBe('-')
  })
})

describe('decimal', () => {
  it('formata com casas fixas', () => {
    expect(decimal(1.2)).toBe('1,20')
    expect(decimal(1.2, 1)).toBe('1,2')
  })
  it('retorna "-" para null/undefined/NaN', () => {
    expect(decimal(null as unknown as number)).toBe('-')
    expect(decimal(NaN)).toBe('-')
  })
})
