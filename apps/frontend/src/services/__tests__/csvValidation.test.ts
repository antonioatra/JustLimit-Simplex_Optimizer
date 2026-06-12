import { describe, it, expect } from 'vitest'
import { validateDatasetFile } from '../csvValidation'

function makeFile(name: string, size: number, type = 'text/csv'): File {
  const blob = new Blob(['x'.repeat(size)], { type })
  return new File([blob], name, { type })
}

describe('validateDatasetFile', () => {
  it('aceita csv pequeno', () => {
    const r = validateDatasetFile(makeFile('base.csv', 1024))
    expect(r.ok).toBe(true)
  })
  it('aceita parquet', () => {
    const r = validateDatasetFile(makeFile('base.parquet', 1024, 'application/octet-stream'))
    expect(r.ok).toBe(true)
  })
  it('rejeita extensao errada', () => {
    const r = validateDatasetFile(makeFile('base.xlsx', 1024))
    expect(r.ok).toBe(false)
    if (!r.ok) expect(r.error).toMatch(/extensao/i)
  })
  it('aceita csv sem mime type', () => {
    const r = validateDatasetFile(makeFile('base.csv', 1024, ''))
    expect(r.ok).toBe(true)
  })
})
