import type { ReactNode } from 'react'

type PageShellProps = {
  eyebrow: string
  title: string
  children: ReactNode
}

export function PageShell({ eyebrow, title, children }: PageShellProps) {
  return (
    <section className="grid min-w-0 gap-5 max-[640px]:gap-4">
      <header className="grid gap-1.5">
        {eyebrow && (
          <span className="text-[13px] font-extrabold text-pan-blue uppercase">
            {eyebrow}
          </span>
        )}
        <h1 className="m-0 max-w-full break-words text-[30px] leading-[1.2] font-bold text-pan-text max-[640px]:text-2xl">
          {title}
        </h1>
      </header>
      <div className="min-w-0">{children}</div>
    </section>
  )
}
