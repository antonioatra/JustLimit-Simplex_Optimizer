import { PageShell } from '../components/layout/PageShell'
import { EmptyState } from '../components/layout/EmptyState'

export function NotFoundPage() {
  return (
    <PageShell eyebrow="Erro 404" title="Página não encontrada">
      <EmptyState
        title="Esta página não existe"
        description="O endereço acessado não corresponde a nenhuma tela da aplicação."
        actionLabel="Ir para o Simulador"
        actionTo="/simulador"
      />
    </PageShell>
  )
}
