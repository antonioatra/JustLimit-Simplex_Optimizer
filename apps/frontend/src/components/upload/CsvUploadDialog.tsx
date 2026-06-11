import { useEffect, useRef, useState } from 'react'
import { api, ApiError } from '../../services/api'
import type { ValidationIssue } from '../../services/types'
import { validateDatasetFile } from '../../services/csvValidation'

type CsvUploadDialogProps = {
  isOpen: boolean
  onClose: () => void
  onUploadSuccess: (datasetId: number, valid: boolean) => void
}

export function CsvUploadDialog({ isOpen, onClose, onUploadSuccess }: CsvUploadDialogProps) {
  const [file, setFile] = useState<File | null>(null)
  const [isUploading, setIsUploading] = useState(false)
  const [errorCount, setErrorCount] = useState<number | undefined>()
  const [warningCount, setWarningCount] = useState<number | undefined>()
  const [issues, setIssues] = useState<ValidationIssue[]>([])
  const [uploadValid, setUploadValid] = useState<boolean | undefined>()
  const [error, setError] = useState<string | undefined>()
  const [validationError, setValidationError] = useState<string | undefined>()
  const fileInputRef = useRef<HTMLInputElement>(null)
  const dialogRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!isOpen) return
    dialogRef.current?.focus()

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose()
    }
    document.addEventListener('keydown', handleKeyDown)
    return () => document.removeEventListener('keydown', handleKeyDown)
  }, [isOpen, onClose])

  if (!isOpen) return null

  const handleFileSelect = (selected: File | null) => {
    if (!selected) return
    resetValidationState()
    const result = validateDatasetFile(selected)
    if (!result.ok) {
      setValidationError(result.error)
      setFile(null)
      return
    }
    setValidationError(undefined)
    setFile(selected)
  }

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFileSelect(e.dataTransfer.files[0])
    }
  }

  const resetValidationState = () => {
    setErrorCount(undefined)
    setWarningCount(undefined)
    setIssues([])
    setUploadValid(undefined)
    setError(undefined)
  }

  const handleUpload = async () => {
    if (!file) return
    setIsUploading(true)
    resetValidationState()
    try {
      const uploaded = await api.uploadCsv(file)
      const valid = uploaded.status === 'VALID'
      setErrorCount(uploaded.error_count)
      setWarningCount(uploaded.warning_count)
      setUploadValid(valid)
      if (!valid) {
        const validation = await api.getDatasetValidation(uploaded.dataset_id)
        setIssues(validation.errors)
      }
      onUploadSuccess(uploaded.dataset_id, valid)
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Falha no upload.')
    } finally {
      setIsUploading(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40" aria-hidden="true" onClick={onClose}>
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="csv-upload-title"
        tabIndex={-1}
        className="bg-white rounded-xl w-full max-w-2xl p-10 flex flex-col items-center outline-none"
        onClick={(e) => e.stopPropagation()}
      >
        <svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="#00a8ff" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="mb-4">
          <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
          <polyline points="17 8 12 3 7 8"></polyline>
          <line x1="12" y1="3" x2="12" y2="15"></line>
        </svg>
        <h2 id="csv-upload-title" className="text-3xl font-bold text-brand mb-8">Upload de base (CSV ou Parquet)</h2>

        <div
          className="w-full border-2 border-dashed border-gray-400 rounded-lg py-16 flex flex-col items-center justify-center mb-8"
          onDragOver={e => e.preventDefault()}
          onDrop={handleDrop}
        >
          <p className="text-xl text-gray-700 mb-2">Arraste e solte o arquivo aqui</p>
          <p className="text-gray-500 mb-6">ou se preferir...</p>
          <button
            className="bg-brand hover:bg-brand-hover text-white px-5 py-2.5 rounded-lg font-semibold transition-colors"
            onClick={() => fileInputRef.current?.click()}
          >
            {file ? file.name : "Escolha um arquivo para fazer upload"}
          </button>
          <input
            type="file"
            accept=".csv,.parquet"
            className="hidden"
            ref={fileInputRef}
            onChange={e => handleFileSelect(e.target.files?.[0] || null)}
          />
          {validationError && (
            <p role="alert" className="mt-2 text-sm text-danger">{validationError}</p>
          )}
        </div>

        {uploadValid === true && (
          <div className="w-full mb-4 px-4 py-3 rounded-lg bg-success/10 border border-success/30 text-success text-sm font-medium">
            Arquivo válido — {warningCount ?? 0} aviso(s)
          </div>
        )}
        {uploadValid === false && (
          <div className="w-full mb-4">
            <div className="px-4 py-3 rounded-lg bg-danger/10 border border-danger/30 text-danger text-sm font-medium mb-2">
              Arquivo inválido — {errorCount ?? 0} erro(s), {warningCount ?? 0} aviso(s)
            </div>
            {issues.length > 0 && (
              <ul className="text-sm text-danger pl-4 list-disc flex flex-col gap-1 max-h-40 overflow-y-auto">
                {issues.map((issue, idx) => (
                  <li key={idx}><strong>{issue.field}</strong>: {issue.message}</li>
                ))}
              </ul>
            )}
          </div>
        )}
        {error && (
          <div className="w-full mb-4 px-4 py-3 rounded-lg bg-danger/10 border border-danger/30 text-danger text-sm">
            {error}
          </div>
        )}

        <div className="flex gap-3">
          <button
            className="rounded-lg border border-gray-200 bg-white px-5 py-2.5 font-semibold text-gray-700 transition-colors hover:bg-gray-50"
            onClick={onClose}
          >
            Cancelar
          </button>
          <button
            className="rounded-lg bg-brand px-5 py-2.5 font-semibold text-white transition-colors hover:bg-brand-hover disabled:cursor-not-allowed disabled:opacity-50"
            onClick={handleUpload}
            disabled={!file || isUploading}
          >
            {isUploading ? 'Fazendo upload...' : 'Fazer upload'}
          </button>
        </div>
      </div>
    </div>
  )
}
