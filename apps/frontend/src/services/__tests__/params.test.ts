import { describe, it, expect } from 'vitest'
import { buildScenarioInput, percentToFraction, moneyBrToFloat, ParamsError } from '../params'

describe('percentToFraction', () => {
  it('converte "45,5" em 0.455', () => {
    expect(percentToFraction('45,5')).toBeCloseTo(0.455, 5)
  })
  it('converte "45.5" em 0.455', () => {
    expect(percentToFraction('45.5')).toBeCloseTo(0.455, 5)
  })
  it('aceita zero', () => {
    expect(percentToFraction('0')).toBe(0)
  })
  it('retorna null para string vazia', () => {
    expect(percentToFraction('')).toBeNull()
    expect(percentToFraction('   ')).toBeNull()
  })
  it('retorna null para texto invalido', () => {
    expect(percentToFraction('abc')).toBeNull()
  })
})

describe('moneyBrToFloat', () => {
  it('converte "15.000,00" em 15000', () => {
    expect(moneyBrToFloat('15.000,00')).toBe(15000)
  })
  it('converte "50" em 50', () => {
    expect(moneyBrToFloat('50')).toBe(50)
  })
  it('aceita decimal sem milhar', () => {
    expect(moneyBrToFloat('1234,56')).toBeCloseTo(1234.56, 2)
  })
  it('retorna null para string vazia', () => {
    expect(moneyBrToFloat('')).toBeNull()
  })
  it('retorna null para texto invalido', () => {
    expect(moneyBrToFloat('abc')).toBeNull()
  })
})

describe('buildScenarioInput', () => {
  const valido = {
    lgd: '45,5',
    taxaUso: '75',
    multiplos: '50',
    volumeMax: '1.000.000,00',
    piso: '200',
    tetoMin: '1000',
    tetoMax: '50000',
  }

  it('monta payload valido com snake_case', () => {
    const out = buildScenarioInput(7, valido)
    expect(out.dataset_id).toBe(7)
    expect(out.lgd).toBeCloseTo(0.455, 5)
    expect(out.taxa_uso).toBe(0.75)
    expect(out.multiplo_limite).toBe(50)
    expect(out.limite_minimo).toBe(1000)
    expect(out.limite_maximo).toBe(50000)
    expect(out.piso_operacionalizacao).toBe(200)
    expect(out.volume_max).toBe(1000000)
  })

  it('aceita piso e volumeMax vazios (campos opcionais)', () => {
    const out = buildScenarioInput(1, { ...valido, piso: '', volumeMax: '' })
    expect(out.piso_operacionalizacao).toBeNull()
    expect(out.volume_max).toBeNull()
  })

  it('lanca ParamsError listando todos os campos invalidos', () => {
    try {
      buildScenarioInput(1, { ...valido, lgd: 'abc', tetoMin: '' })
      throw new Error('deveria ter lancado')
    } catch (e) {
      expect(e).toBeInstanceOf(ParamsError)
      const err = e as ParamsError
      expect(err.fields).toContain('LGD')
      expect(err.fields).toContain('Teto minimo')
    }
  })
})
