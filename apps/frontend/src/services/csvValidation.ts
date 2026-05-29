export const MAX_CSV_BYTES = 50 * 1024 * 1024

export type ValidationResult =
  | { ok: true }
  | { ok: false; error: string }

export function validateCsvFile(file: File): ValidationResult {
  const lower = file.name.toLowerCase()
  if (!lower.endsWith('.csv')) {
    return { ok: false, error: 'Extensao invalida. Selecione um arquivo .csv.' }
  }
  if (file.size > MAX_CSV_BYTES) {
    const mb = (MAX_CSV_BYTES / (1024 * 1024)).toFixed(0)
    return { ok: false, error: `Tamanho do arquivo excede ${mb} MB.` }
  }
  return { ok: true }
}
