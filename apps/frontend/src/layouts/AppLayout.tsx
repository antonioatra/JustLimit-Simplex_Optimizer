import { Outlet } from 'react-router-dom'

import { Sidebar } from '../components/navigation/Sidebar'

export function AppLayout() {
  return (
    <div className="grid min-h-screen grid-cols-[248px_minmax(0,1fr)] max-[860px]:grid-cols-1">
      <Sidebar />
      <div className="flex min-w-0 flex-col">
        <main className="flex-1 p-9 max-[860px]:px-[18px] max-[860px]:py-6">
          <Outlet />
        </main>
        <footer className="bg-pan-navy px-9 py-4 text-[13px] text-white max-[860px]:px-[18px]">
          Banco PAN S.A. - Prototipo interno de otimizacao de limite de credito
        </footer>
      </div>
    </div>
  )
}
