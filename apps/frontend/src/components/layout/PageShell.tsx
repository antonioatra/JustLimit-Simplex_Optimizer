import type { ReactNode } from 'react'

type PageShellProps = {
  eyebrow: string
  title: string
  children: ReactNode
}

export function PageShell({ eyebrow, title, children }: PageShellProps) {
  return (
    <section className="grid gap-7">
      <header className="grid gap-1.5">
        <span className="text-[13px] font-extrabold text-pan-blue uppercase">
          {eyebrow}
        </span>
        <h1 className="m-0 text-[32px] leading-[1.2] font-bold text-pan-text">
          {title}
        </h1>
      </header>
      <div className="min-w-0">{children}</div>
    </section>
  )
}
