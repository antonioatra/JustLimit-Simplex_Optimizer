import { Outlet } from 'react-router-dom'

import { Sidebar } from '../components/navigation/Sidebar'

export function AppLayout() {
  return (
    <div className="min-h-screen bg-[#f8f9fa]">
      <Sidebar />
      <div className="flex min-h-screen min-w-0 flex-col pl-[clamp(220px,22vw,248px)] max-[860px]:pl-0">
        <main className="min-w-0 flex-1 px-7 py-7 max-[1180px]:px-5 max-[860px]:px-[18px] max-[640px]:px-4 max-[640px]:py-5">
          <div className="mx-auto w-full max-w-[1120px]">
            <Outlet />
          </div>
        </main>
        <footer className="flex items-center justify-center gap-4 bg-[#242425] px-7 py-3 text-sm text-white max-[860px]:px-[18px] max-[640px]:flex-col max-[640px]:text-center">
          <img src="/logo-pan-footer.png" alt="Banco PAN" className="h-6 object-contain" />
          <span className="font-medium opacity-90">Banco PAN S.A. (“PAN”), instituição financeira, inscrita sob o CNPJ nº 59.285.411/0001-13, com sede na Avenida Paulista, nº 1.374, 16º andar, Bela Vista, São Paulo – SP.</span>
        </footer>
      </div>
    </div>
  )
}
