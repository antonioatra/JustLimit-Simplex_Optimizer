import { Link, useParams } from 'react-router-dom'
import { useEffect, useState } from 'react'
import { PageShell } from '../components/layout/PageShell'
import { api } from '../services/api'

export function CustomerDetailPage() {
  const { customerToken = 'cliente' } = useParams()
  const [data, setData] = useState<any>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const fetchDetalhe = async () => {
      try {
        const res = await api.getClienteDetalhe('run_id_atual', customerToken)
        setData(res)
      } catch (err) {
        console.error(err)
      } finally {
        setLoading(false)
      }
    }
    fetchDetalhe()
  }, [customerToken])

  if (loading) return <PageShell eyebrow="Histórico > Detalhe do Cliente" title={`Token: ${customerToken}`}><div className="text-gray-500 py-10 text-center">Carregando dados...</div></PageShell>
  if (!data) return <PageShell eyebrow="Histórico > Detalhe do Cliente" title={`Token: ${customerToken}`}><div className="text-gray-500 py-10 text-center">Dados não encontrados.</div></PageShell>

  return (
    <PageShell eyebrow="Histórico > Detalhe do Cliente" title={`Token: ${customerToken}`}>
      <div className="flex flex-col gap-[18px]">
        
        {/* Painel Resumo */}
        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 flex justify-between items-center">
          <div>
            <h3 className="text-gray-500 text-sm font-medium mb-1">Perfil de Risco Atual</h3>
            <div className="flex items-center gap-2">
              <div className="w-3 h-3 rounded-full bg-[#00a8ff]"></div>
              <span className="font-bold text-gray-800 text-lg">{data?.perfilRisco || '-'}</span>
            </div>
          </div>
          <div className="text-right">
            <h3 className="text-gray-500 text-sm font-medium mb-1">Decil Alocado</h3>
            <span className="font-bold text-gray-800 text-lg">{data?.decil || '-'}</span>
          </div>
        </div>

        {/* Grid de Indicadores */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="bg-white rounded-xl p-5 shadow-sm border border-gray-100 flex flex-col justify-center">
            <div className="text-gray-500 text-[13px] font-medium mb-1">Score Interno</div>
            <div className="font-bold text-2xl text-gray-800">{data?.score || '-'}</div>
          </div>
          <div className="bg-white rounded-xl p-5 shadow-sm border border-gray-100 flex flex-col justify-center">
            <div className="text-gray-500 text-[13px] font-medium mb-1">PD Produto</div>
            <div className="font-bold text-2xl text-gray-800">{data?.pd || '-'}</div>
          </div>
          <div className="bg-white rounded-xl p-5 shadow-sm border border-gray-100 flex flex-col justify-center">
            <div className="text-gray-500 text-[13px] font-medium mb-1">Limite Atual</div>
            <div className="font-bold text-2xl text-gray-800">{data?.limiteAtual || '-'}</div>
          </div>
          <div className="bg-[#00a8ff]/5 rounded-xl p-5 shadow-sm border border-[#00a8ff]/20 flex flex-col justify-center">
            <div className="text-[#00a8ff] font-bold text-[13px] mb-1">Novo Limite Sugerido</div>
            <div className="font-bold text-2xl text-[#00a8ff]">{data?.novoLimite || '-'}</div>
          </div>
        </div>

        {/* Auditoria */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
          <div className="p-6 border-b border-gray-100">
            <h3 className="font-bold text-gray-800 text-[15px]">Auditoria e Justificativa do Modelo</h3>
          </div>
          <div className="p-6 bg-gray-50/50 text-[13px] text-gray-600 leading-relaxed">
            <p className="mb-4">
              <strong className="text-gray-800">Motivo da Alteração:</strong> {data?.motivoAlteracao || 'N/A'}
            </p>
            <div>
              <strong className="text-gray-800">Regras acionadas:</strong>
              <ul className="list-disc pl-5 mt-2 flex flex-col gap-1 text-gray-500">
                {(data?.regras || []).map((regra: any, idx: number) => (
                  <li key={idx}><span className="font-bold">{regra.status}</span> {regra.descricao}</li>
                ))}
                {(!data?.regras || data.regras.length === 0) && (
                  <li>Nenhuma regra registrada.</li>
                )}
              </ul>
            </div>
          </div>
        </div>

        <div className="mt-2">
          <Link to="/historico" className="text-[#00a8ff] font-bold hover:underline text-sm flex items-center gap-2 inline-flex">
            <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><line x1="19" y1="12" x2="5" y2="12"></line><polyline points="12 19 5 12 12 5"></polyline></svg>
            Voltar para a Tabela de Histórico
          </Link>
        </div>

      </div>
    </PageShell>
  )
}
