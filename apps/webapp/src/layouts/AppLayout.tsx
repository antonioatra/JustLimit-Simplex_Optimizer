import { Outlet } from 'react-router-dom'

import { Sidebar } from '../components/navigation/Sidebar'

export function AppLayout() {
  return (
    <div className="min-h-screen bg-canvas">
      <Sidebar />
      <div className="flex min-h-screen min-w-0 flex-col pl-[clamp(220px,22vw,248px)] max-[860px]:pl-0">
        <main className="min-w-0 flex-1 px-7 py-7 max-[1180px]:px-5 max-[860px]:px-[18px] max-[640px]:px-4 max-[640px]:py-5">
          <div className="mx-auto w-full max-w-[1120px]">
            <Outlet />
          </div>
        </main>
        <footer className="flex items-center justify-center gap-4 bg-footer px-7 py-3 text-sm text-white max-[860px]:px-[18px] max-[640px]:flex-col max-[640px]:text-center">
          <span className=”font-medium opacity-90”>JustLimit — Group 02 · Inteli · 2026.1B</span>
        </footer>
      </div>
    </div>
  )
}
