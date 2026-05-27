import { Outlet } from 'react-router-dom'

import { Sidebar } from '../components/navigation/Sidebar'

export function AppLayout() {
  return (
    <div className="flex min-h-screen flex-col bg-[#f8f9fa]">
      <div className="grid flex-1 grid-cols-[248px_minmax(0,1fr)] max-[860px]:grid-cols-1">
        <Sidebar />
        <div className="flex min-w-0 flex-col">
          <main className="flex-1 p-9 max-[860px]:px-[18px] max-[860px]:py-6">
            <div style={{ zoom: 0.8 }}>
              <Outlet />
            </div>
          </main>
        </div>
      </div>
      <footer className="bg-[#242425] px-9 py-3 text-sm text-white max-[860px]:px-[18px] flex items-center justify-center gap-6">
        <img src="/logo-pan-footer.png" alt="Banco PAN" className="h-6 object-contain" />
        <span className="opacity-90 font-medium">Banco PAN S.A. (“PAN”), instituição financeira, inscrita sob o CNPJ nº 59.285.411/0001-13, com sede na Avenida Paulista, nº 1.374, 16º andar, Bela Vista, São Paulo – SP.</span>
      </footer>
    </div>
  )
}
