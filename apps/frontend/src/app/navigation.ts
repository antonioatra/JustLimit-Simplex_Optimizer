export type NavigationItem = {
  label: string
  path: string
  summary: string
}

export const mainNavigation: NavigationItem[] = [
  {
    label: 'Simulador',
    path: '/simulador',
    summary: 'Configuracao, importacao CSV e execucao da otimizacao.',
  },
  {
    label: 'Comparacao',
    path: '/comparacao',
    summary: 'Analise de impacto entre estrategia atual e otimizada.',
  },
  {
    label: 'Resultados Individuais',
    path: '/historico',
    summary: 'Resultados individuais e auditoria por cliente.',
  },
]
