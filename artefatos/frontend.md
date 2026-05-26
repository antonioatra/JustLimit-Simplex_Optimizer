# Front-End

## Documentação do Front-End

Esta documentação descreve, de forma abrangente e detalhada, o desenvolvimento do front‑end da aplicação de **otimização de limites de crédito** para o Banco PAN. O objetivo do sistema é permitir que gestores configurem parâmetros de risco, importem bases de clientes via CSV e executem uma otimização linear que ajusta limites individuais de forma automática e baseada em regras de negócio definidas. Todo o fluxo está implementado em **React** (com Vite) utilizando **TailwindCSS** para estilização, garantindo alta responsividade, identidade visual alinhada à marca PAN e interatividade fluida. Abaixo detalhamos como as **User Stories** foram atendidas, quais decisões de design divergiram do protótipo inicial, a integração completa com o back‑end RESTful, e a qualidade da visualização de dados por meio de componentes gráficos reativos e animações funcionais.

## 2. Implementação das Ações Identificadas nas User Stories

A interface desenvolvida cobre três fluxos principais, diretamente ligados às User Stories (US) levantadas para o produto:

### Fluxo 1 — Configuração e Execução do Simulador (US03, US04, US05)
A tela de **Simulador** foi implementada para centralizar a parametrização do modelo de negócio. 
- **Configuração (US03 e US04):** O gestor pode inserir as premissas de LGD, Taxa de Uso e parâmetros de restrição da concessão (Piso, Teto Mínimo, Teto Máximo e formatação de Múltiplos). 
- A integração com o backend ocorre através do serviço modular `api.ts`. O frontend aciona o endpoint de upload de CSV para importar a base de clientes (utilizando a API `FormData`) e, na sequência, dispara a otimização linear repassando os parâmetros configurados através da criação de cenário e requisição de otimização.
- **Visualização de Execução (US05):** Após o retorno de sucesso do backend, a tela interage exibindo dinamicamente os KPIs (Indicadores) processados, como o Volume de Elegíveis, Limite Total Aprovado e Delta do Risco, provando que o modelo rodou sobre as métricas vigentes.

### Fluxo 2 — Análise de Impacto e Comparação (US06)
A aba de **Comparação** (Análise de Impacto) materializa a US06, que exige a percepção de ganho entre cenários.
- A tela consome os endpoints analíticos do backend (como o `api.getSummary` e `api.getDistributions`) para renderizar os *cards* comparativos lado a lado: Estratégia Atual (Baseline) e Estratégia Otimizada.
- A aplicação utiliza o `useEffect` do React para buscar e formatar visualmente as variações financeiras e a média de inadimplência, demonstrando explicitamente as restrições de capacidade de pagamento e regras de risco calculadas pelo algoritmo.

### Fluxo 3 — Resultados Individuais (US05, US06)
A aba de **Resultados Individuais** atende à necessidade de auditoria pontual da safra.
- Em vez de apenas apresentar números macros, a tabela implementada carrega a listagem detalhada de clientes da API, listando o "Delta de Capacidade de Pagamento", "Limite Atual" e o "Novo Limite", destacando na interface quais clientes sofreram variação (redução/aumento), mitigando os riscos de superendividamento.

---

## 3. Correspondência com o Protótipo e Melhorias Justificadas

O front-end desenvolvido mantém fidelidade com os wireframes e o protótipo de alta fidelidade desenhado no Figma, respeitando estritamente a paleta de cores institucional (Azul Ciano e Azul PAN) e a tipografia requerida. 

> **Depois da Execução:** Tela de Simulador com KPIs, cards comparativos e tabelas populadas.
![Depois Algoritmo](../assets/frontend/after_algorithm.png)

No entanto, durante a tradução do protótipo para o código interativo e diante de feedbacks de usabilidade, **melhorias funcionais significativas foram projetadas e incorporadas**, diferindo pontualmente do planejamento em prol de uma melhor experiência para o gestor:



### 3.1 Lógica de Navegação e *Empty States* (Estados Vazios)
- **O que mudou:** No protótipo original, não havia clareza de como o sistema se comportaria se a tela de "Comparação" fosse aberta sem uma simulação prévia em memória. No desenvolvimento real, implementamos um bloqueio visual amigável (*Empty State*).
- **Justificativa:** Garantir uma navegação condicional rígida. O sistema agora verifica de forma independente (via `localStorage` retendo o ID da simulação) se o cenário já foi gerado. Caso não tenha, ele oculta os gráficos e renderiza uma mensagem clara: *"Você precisa executar o simulador com uma base de dados primeiro..."*, junto com um botão de ação para direcionar o usuário à etapa correta.

> **Estados Vazios (Empty States):** Lógica funcional de bloqueio quando a simulação ainda não foi rodada.
![Empty State Frontend](../assets/frontend/empty_state.png)

### 3.2 Mudança de Nomenclatura (Histórico → Resultados Individuais)
- **O que mudou:** O botão de navegação da *sidebar* e o título da aba que constavam como "Histórico" no protótipo foram substituídos no código para "Resultados Individuais".
- **Justificativa:** A tela avaliada demonstrou ser uma listagem comparativa analítica da safra simulada (cliente a cliente), e não uma trilha de logs ou versões antigas do sistema (como a palavra "Histórico" sugere). Essa mudança alinha melhor a semântica da tela à sua real função.

> **Resultados Individuais e Comparação:** Dinamismo de dados reais integrados (painel interativo).
![Impacto e Resultados](../assets/frontend/analise_resultados.png)

### 3.3 Instruções Iniciais no Fluxo (*Onboarding*)
- **O que mudou:** Inserção de um banner fixo de boas‑vindas com um *passo a passo* (1. Defina os parâmetros, 2. Importe o CSV, 3. Execute) no topo da tela do Simulador.
- **Justificativa:** Faltavam instruções iniciais para orientar a jornada do gestor que chega ao sistema pela primeira vez. Com essa melhoria, assim que a otimização é rodada com sucesso, esse banner some automaticamente, dando o protagonismo aos resultados numéricos e despoluindo a tela de forma inteligente.

> **Antes da Execução:** Tela de Simulador sem resultados (estado inicial).
![Antes Algoritmo](../assets/frontend/before_algorithm.png)

### 3.4 Refinamento Visual Semântico e Ícones
- **O que mudou:** O ícone do botão *"Importar arquivo CSV"* que estava incoerente (usava uma seta de "download") foi consertado nativamente via SVG para o ícone semântico de Upload (seta para cima). Textos *Lorem Ipsum* presentes nos wireframes originais e valores estáticos estranhos foram removidos; hoje o sistema só renderiza dados se a API retornar os pacotes JSON.

> **Tela do Simulador:** Com instruções de *Onboarding* e ícone de upload corrigido.
![Simulador Frontend](../assets/frontend/simulador_instrucoes.png)
---

## 4. Qualidade da Visualização de Dados e Interações

O painel foi construído utilizando um *stack* moderno (*React* + *Vite* + *TailwindCSS*) que garante transições suaves, carregamento progressivo e suporte a temas escuros. Cada componente foi pensado para maximizar a compreensão de dados críticos e facilitar a tomada de decisão.

### Elementos Gráficos Reativos
- **Canvas e Tabelas Mapeadas** – *Curva Risco vs Retorno* e a **Tabela de Impacto por Clusters de Risco** são renderizadas dinamicamente a partir das respostas da API (`api.getDistributions`). O uso de `.map()` permite que novos clusters sejam adicionados sem alterações de código, enquanto estados de carregamento exibem placeholders esqueléticos.
  ![Curva Risco vs Retorno](../assets/frontend/curva_risco_retorno.png)
- **Cards de Estratégia** – Os cartões *Estratégia Atual* e *Estratégia Otimizada* exibem KPIs (Inadimplência, Limite Médio, Receita Projetada). Para a estratégia otimizada, aplicamos um destaque ciano (`#00a8ff`) com badge “Cenário Novo” e *pills* de delta acompanhados de setas SVG que indicam aumento ou redução.
  ![Cards Estratégia](../assets/frontend/cards_estrategia.png)
- **Resultados Individuais** – A tabela de resultados apresenta filtros por decil e variação de limite, visualizando mudanças em tempo real. Linhas com variação negativa são destacadas em vermelho, enquanto aumentos recebem fundo azul claro. Hover sobre cada linha exibe tooltip com detalhes do cliente.
  ![Tabela Resultados Individuais](../assets/frontend/tabela_resultados.png)
- **Animações e Interatividade** – Tooltip customizados, transições de fade‑in ao mudar de abas, e micro‑animações nos ícones de delta (setas pulsantes) criam feedback imediato ao usuário.


----


## 6. Rotas da Aplicação

| Rota | Componentes | Descrição | API(s) Utilizadas |
|------|--------------|-----------|-------------------|
| `/simulador` | `SimulatorPage.tsx` | Tela principal para configuração, upload CSV e disparo da otimização. | `api.uploadCsv`, `api.createScenario`, `api.startOptimization` |
| `/comparacao` | `ImpactAnalysisPage.tsx` (ou `ComparisonPage.tsx`) | Exibe comparação entre a Estratégia Atual e a Estratégia Otimizada, gráficos de risco/retorno e tabelas de impacto por clusters. | `api.getSummary`, `api.getDistributions` |
| `/historico` | `ResultsHistoryPage.tsx` | Listagem de resultados individuais por cliente, filtros por decil e variação de limite. | `api.getClientes`, `api.getHistorico` |
| `/` (raiz) | Redireciona para `/simulador` | Entrada padrão da aplicação. | — |

