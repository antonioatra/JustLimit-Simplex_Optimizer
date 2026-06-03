const EXTENSOES_ACEITAS = ['.csv', '.parquet']

export type ValidationResult =
  | { ok: true }
  | { ok: false; error: string }

export function validateDatasetFile(file: File): ValidationResult {
  const lower = file.name.toLowerCase()
  if (!EXTENSOES_ACEITAS.some((ext) => lower.endsWith(ext))) {
    return { ok: false, error: 'Extensao invalida. Selecione um arquivo .csv ou .parquet.' }
  }
  return { ok: true }
}
