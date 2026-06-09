import type { ReactNode } from 'react'

type PlaceholderPanelProps = {
  title: string
  children?: ReactNode
}

export function PlaceholderPanel({ title, children }: PlaceholderPanelProps) {
  return (
    <section className="grid min-h-40 gap-3 rounded-lg border border-line bg-white p-[22px] shadow-card">
      <h2 className="m-0 text-lg leading-[1.3] font-bold text-heading">{title}</h2>
      {children ? (
        <div className="grid gap-3.5 text-muted">{children}</div>
      ) : null}
    </section>
  )
}
