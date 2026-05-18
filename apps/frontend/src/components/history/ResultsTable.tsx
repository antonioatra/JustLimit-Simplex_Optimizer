import { Link } from 'react-router-dom'

import { PlaceholderPanel } from '../layout/PlaceholderPanel'

export function ResultsTable() {
  return (
    <PlaceholderPanel title="Tabela de resultados individuais">
      <p>Arquivo reservado para busca, filtros, paginacao e acoes por cliente.</p>
      <Link className="justify-self-start font-extrabold text-pan-blue" to="/historico/TK-89A2-F4">
        Abrir detalhe exemplo
      </Link>
    </PlaceholderPanel>
  )
}
