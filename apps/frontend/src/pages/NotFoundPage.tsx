import { Link } from 'react-router-dom'

export function NotFoundPage() {
  return (
    <section className="grid gap-4 p-9">
      <h1 className="m-0 text-[32px] leading-[1.2] font-bold text-pan-text">
        Pagina nao encontrada
      </h1>
      <Link className="justify-self-start font-extrabold text-pan-blue" to="/simulador">
        Ir para Simulador
      </Link>
    </section>
  )
}
