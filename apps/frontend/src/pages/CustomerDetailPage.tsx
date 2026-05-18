import { Link, useParams } from 'react-router-dom'

import { PageShell } from '../components/layout/PageShell'
import { PlaceholderPanel } from '../components/layout/PlaceholderPanel'

export function CustomerDetailPage() {
  const { customerToken = 'cliente' } = useParams()

  return (
    <PageShell eyebrow="Detalhe" title={`Cliente ${customerToken}`}>
      <PlaceholderPanel title="Historico e justificativa">
        <p>Arquivo reservado para auditoria do limite calculado e regras aplicadas.</p>
        <Link className="justify-self-start font-extrabold text-pan-blue" to="/historico">
          Voltar para historico
        </Link>
      </PlaceholderPanel>
    </PageShell>
  )
}
