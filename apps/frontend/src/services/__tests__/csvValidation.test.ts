import { describe, it, expect } from 'vitest'
import { validateCsvFile, MAX_CSV_BYTES } from '../csvValidation'

function makeFile(name: string, size: number, type = 'text/csv'): File {
  const blob = new Blob(['x'.repeat(size)], { type })
  return new File([blob], name, { type })
}

describe('validateCsvFile', () => {
  it('aceita csv pequeno', () => {
    const r = validateCsvFile(makeFile('base.csv', 1024))
    expect(r.ok).toBe(true)
  })
  it('rejeita extensao errada', () => {
    const r = validateCsvFile(makeFile('base.xlsx', 1024))
    expect(r.ok).toBe(false)
    if (!r.ok) expect(r.error).toMatch(/extensao/i)
  })
  it('rejeita arquivo maior que limite', () => {
    const r = validateCsvFile(makeFile('base.csv', MAX_CSV_BYTES + 1))
    expect(r.ok).toBe(false)
    if (!r.ok) expect(r.error).toMatch(/tamanho/i)
  })
  it('aceita csv sem mime type', () => {
    const r = validateCsvFile(makeFile('base.csv', 1024, ''))
    expect(r.ok).toBe(true)
  })
})
