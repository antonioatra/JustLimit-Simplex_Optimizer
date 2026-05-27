import { useRef, useState } from 'react'
import { api } from '../../services/api'

type CsvUploadDialogProps = {
  isOpen: boolean
  onClose: () => void
  onUploadSuccess: (datasetId: string) => void
}

export function CsvUploadDialog({ isOpen, onClose, onUploadSuccess }: CsvUploadDialogProps) {
  const [file, setFile] = useState<File | null>(null)
  const [isUploading, setIsUploading] = useState(false)
  const fileInputRef = useRef<HTMLInputElement>(null)

  if (!isOpen) return null

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      setFile(e.dataTransfer.files[0])
    }
  }

  const handleUpload = async () => {
    if (!file) return
    setIsUploading(true)
    try {
      const res = await api.uploadCsv(file)
      // assumindo que a API retorne algo como { dataset_id: 'uuid' } ou similar
      onUploadSuccess(res.dataset_id || res.id)
      onClose()
    } catch (err) {
      console.error(err)
    } finally {
      setIsUploading(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
      <div className="bg-white rounded-xl w-full max-w-2xl p-10 flex flex-col items-center">
        <svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="#00a8ff" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="mb-4">
          <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
          <polyline points="17 8 12 3 7 8"></polyline>
          <line x1="12" y1="3" x2="12" y2="15"></line>
        </svg>
        <h2 className="text-3xl font-bold text-[#00a8ff] mb-8">Upload CSV</h2>
        
        <div 
          className="w-full border-2 border-dashed border-gray-400 rounded-lg py-16 flex flex-col items-center justify-center mb-8"
          onDragOver={e => e.preventDefault()}
          onDrop={handleDrop}
        >
          <p className="text-xl text-gray-700 mb-2">Arraste e solte o arquivo aqui</p>
          <p className="text-gray-500 mb-6">ou se preferir...</p>
          <button 
            className="bg-[#00a8ff] hover:bg-[#0097e6] text-white px-6 py-3 rounded-md font-medium transition-colors"
            onClick={() => fileInputRef.current?.click()}
          >
            {file ? file.name : "Escolha um arquivo para fazer upload"}
          </button>
          <input 
            type="file" 
            accept=".csv" 
            className="hidden" 
            ref={fileInputRef} 
            onChange={e => setFile(e.target.files?.[0] || null)}
          />
        </div>

        <div className="flex gap-4">
          <button 
            className="bg-[#3b4754] hover:bg-[#2c3540] text-white px-8 py-3 rounded-md font-medium transition-colors"
            onClick={onClose}
          >
            Cancelar
          </button>
          <button 
            className="bg-[#00a8ff] hover:bg-[#0097e6] text-white px-8 py-3 rounded-md font-medium transition-colors disabled:opacity-50"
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
