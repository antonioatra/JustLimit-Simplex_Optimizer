import type { ReactNode } from 'react'

type PlaceholderPanelProps = {
  title: string
  children?: ReactNode
}

export function PlaceholderPanel({ title, children }: PlaceholderPanelProps) {
  return (
    <section className="grid min-h-40 gap-3 rounded-lg border border-pan-border bg-white p-[22px] shadow-pan-soft">
      <h2 className="m-0 text-lg leading-[1.3] font-bold text-pan-text">{title}</h2>
      {children ? (
        <div className="grid gap-3.5 text-pan-muted">{children}</div>
      ) : null}
    </section>
  )
}
