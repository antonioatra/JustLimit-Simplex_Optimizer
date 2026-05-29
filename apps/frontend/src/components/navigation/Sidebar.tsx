import { NavLink } from 'react-router-dom'

import { mainNavigation } from '../../app/navigation'

export function Sidebar() {
  return (
    <aside
      className="fixed top-0 bottom-0 left-0 z-30 flex w-[clamp(220px,22vw,248px)] flex-col gap-8 overflow-y-auto bg-linear-to-b from-[#06B2FC] to-[#0284C7] px-5 py-7 text-white max-[860px]:sticky max-[860px]:bottom-auto max-[860px]:left-auto max-[860px]:h-auto max-[860px]:w-full max-[860px]:overflow-x-auto max-[860px]:overflow-y-hidden max-[860px]:bg-linear-to-r max-[860px]:flex-row max-[860px]:items-center max-[860px]:gap-[18px] max-[860px]:p-4"
      aria-label="Navegação principal"
    >
      <div
        className="inline-flex h-14 w-14 flex-none items-center justify-center text-white max-[860px]:h-12 max-[860px]:w-12"
        aria-label="Banco PAN"
      >
        <img src="/logo-pan.png" alt="Banco PAN" className="h-full w-full object-contain" />
      </div>
      <nav className="grid gap-2 max-[860px]:flex max-[860px]:min-w-0 max-[860px]:flex-1 max-[860px]:gap-2 max-[860px]:overflow-x-auto max-[860px]:pb-1">
        {mainNavigation.map((item) => (
          <NavLink
            className={({ isActive }) =>
              [
                'rounded-lg px-3.5 py-2.5 font-bold whitespace-nowrap text-white no-underline hover:bg-white/20 max-[860px]:px-3 max-[860px]:text-sm',
                isActive ? 'bg-white/20' : '',
              ].join(' ')
            }
            key={item.path}
            title={item.summary}
            to={item.path}
          >
            {item.label}
          </NavLink>
        ))}
      </nav>
    </aside>
  )
}
