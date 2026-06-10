import { Link } from 'react-router-dom'

type EmptyStateProps = {
  title: string
  description: string
  actionLabel?: string
  actionTo?: string
}

/** Estado vazio padrão de página: card branco centralizado com ícone, título, texto e CTA. */
export function EmptyState({ title, description, actionLabel, actionTo }: EmptyStateProps) {
  return (
    <div className="mt-10 flex flex-col items-center justify-center rounded-xl border border-gray-100 bg-white p-12 text-center">
      <svg
        xmlns="http://www.w3.org/2000/svg"
        width="48"
        height="48"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        className="mb-4 text-gray-300"
      >
        <circle cx="12" cy="12" r="10"></circle>
        <line x1="12" y1="8" x2="12" y2="12"></line>
        <line x1="12" y1="16" x2="12.01" y2="16"></line>
      </svg>
      <h2 className="mb-2 text-lg font-bold text-gray-800">{title}</h2>
      <p className="mb-6 max-w-md text-gray-500">{description}</p>
      {actionLabel && actionTo && (
        <Link
          to={actionTo}
          className="inline-flex items-center justify-center rounded-lg bg-brand px-5 py-2.5 font-semibold text-white transition-colors hover:bg-brand-hover"
        >
          {actionLabel}
        </Link>
      )}
    </div>
  )
}
