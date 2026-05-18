import { NavLink } from 'react-router-dom'

import { mainNavigation } from '../../app/navigation'

export function Sidebar() {
  return (
    <aside
      className="flex flex-col gap-10 bg-linear-to-b from-pan-cyan to-pan-blue px-5 py-7 text-white max-[860px]:flex-row max-[860px]:items-center max-[860px]:gap-[18px] max-[860px]:p-4"
      aria-label="Navegacao principal"
    >
      <div
        className="inline-flex h-14 w-14 flex-none items-center justify-center rounded-lg bg-white text-4xl leading-none font-extrabold text-pan-blue"
        aria-label="Banco PAN"
      >
        p
      </div>
      <nav className="grid gap-2.5 max-[860px]:flex max-[860px]:flex-1 max-[860px]:gap-2 max-[860px]:overflow-x-auto">
        {mainNavigation.map((item) => (
          <NavLink
            className={({ isActive }) =>
              [
                'rounded-lg px-3.5 py-3 font-bold whitespace-nowrap text-white no-underline hover:bg-white/20',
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
