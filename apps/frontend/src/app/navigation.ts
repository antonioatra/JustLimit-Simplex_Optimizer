export type NavigationItem = {
  label: string
  path: string
  summary: string
}

export const mainNavigation: NavigationItem[] = [
  {
    label: 'Simulador',
    path: '/simulador',
    summary: 'Configuração, importação CSV e execução da otimização.',
  },
  {
    label: 'Comparação',
    path: '/comparacao',
    summary: 'Análise de impacto entre estratégia atual e otimizada.',
  },
  {
    label: 'Resultados Individuais',
    path: '/historico',
    summary: 'Resultados individuais e auditoria por cliente.',
  },
]
