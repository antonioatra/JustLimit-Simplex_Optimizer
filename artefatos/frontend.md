# Front-End

## Documentação do Front-End

Esta documentação descreve, de forma abrangente e detalhada, o desenvolvimento do front‑end da aplicação de **otimização de limites de crédito** para o Banco PAN. O objetivo do sistema é permitir que gestores configurem parâmetros de risco, importem bases de clientes via CSV e executem uma otimização linear que ajusta limites individuais de forma automática e baseada em regras de negócio definidas. Todo o fluxo está implementado em **React** (com Vite) utilizando **TailwindCSS** para estilização, garantindo alta responsividade, identidade visual alinhada à marca PAN e interatividade fluida. Abaixo detalhamos como as **User Stories** foram atendidas, quais decisões de design divergiram do protótipo inicial, a integração completa com o back‑end RESTful, e a qualidade da visualização de dados por meio de componentes gráficos reativos e animações funcionais.

## 2. Implementação das Ações Identificadas nas User Stories Priorizadas

A interface desenvolvida cobre três fluxos principais, diretamente ligados às User Stories (US) levantadas para o produto:

### Fluxo 1 — Configuração e Execução do Simulador (US03, US04, US05)
A tela de **Simulador** foi implementada para centralizar a parametrização do modelo de negócio.
- **Configuração (US03 e US04):** O gestor pode inserir as premissas de LGD, Taxa de Uso e os parâmetros de restrição da concessão (Piso, Teto Mínimo, Teto Máximo, Múltiplos e Volume Máximo Total). Os campos de moeda em formato BR (`15.000,00`) e percentuais (`45.5`) passam por parse e validação no cliente antes do envio; parâmetros inválidos exibem mensagem inline sem disparar a chamada à API.
- A integração com o backend ocorre através do serviço modular `api.ts`. O frontend aciona o endpoint de upload de CSV (com validação client-side de extensão e tamanho até 50 MB) para importar a base de clientes e, na sequência, dispara a otimização linear repassando os parâmetros configurados através da criação de cenário e requisição de otimização.
- **Visualização de Execução (US05):** Após o retorno de sucesso do backend, a tela exibe dinamicamente os KPIs processados (Público Elegível, Limite Total, Limite Médio, Receita Projetada, Inadimplência Física e Financeira), com pílulas de delta calculadas em relação ao baseline, provando que o modelo rodou sobre as métricas vigentes.

### Fluxo 2 — Análise de Impacto e Comparação (US06)
A aba de **Comparação** (Análise de Impacto) materializa a US06, que exige a percepção de ganho entre cenários.
- A tela consome os endpoints analíticos do backend (`api.getComparison`, `api.getRiskReturnCurve` e `api.getClusterImpact`) para renderizar os *cards* comparativos lado a lado (Estratégia Atual vs. Estratégia Otimizada), a curva de Risco × Retorno por decil e a tabela de Impacto por Cluster de Risco.
- A aplicação utiliza o `useEffect` do React para buscar e formatar as variações financeiras e a média de inadimplência, demonstrando explicitamente as restrições de capacidade de pagamento e regras de risco calculadas pelo algoritmo.

### Fluxo 3 — Resultados Individuais e Detalhamento (US05, US06, US07)
A aba de **Resultados Individuais** atende à necessidade de auditoria pontual da safra.
- A tabela implementada carrega a listagem paginada de clientes da API e expõe as colunas Token, Perfil de Risco, Decil de Risco, Limite Atual, Novo Limite, **Delta Cap. Pag.** e Variação. Valores negativos de Delta Cap. Pag. ficam em vermelho, sinalizando clientes travados pela capacidade de pagamento (o critério-chave da US05). A busca por token funciona em tempo real e há dois filtros (Decil A–F e Sinal da Variação) propagados via query string para a API.
- **Tela de Detalhamento do Cliente:** Ao clicar em "Detalhes" em qualquer registro da tabela, o gestor é levado a uma visão dedicada (`CustomerDetailPage`) que mostra o cruzamento do Perfil de Risco e o Decil daquele Token. A página consolida os indicadores individuais — **Score Interno**, PD do Produto, Renda Estimada, Limite Atual, Novo Limite e **Delta Cap. Pagamento** — frente ao Novo Limite Sugerido. Logo abaixo, a seção **Auditoria e Justificativa do Modelo** lista a decisão tomada e a trilha de regras acionadas pelo algoritmo (por exemplo, "Travado na Capacidade de Pagamento", "Redução de limite vs. política atual"). Os dados brutos do cliente continuam disponíveis dentro de um bloco colapsável para auditoria avançada.

> **Detalhe do Cliente:** Indicadores individuais e trilha de auditoria estruturada.
![Detalhe do Cliente](../assets/frontend/customer-detail.jpeg)

---

## 3. Correspondência com o Protótipo e Melhorias Justificadas

O front-end desenvolvido mantém fidelidade com os wireframes e o protótipo de alta fidelidade desenhado no Figma, respeitando estritamente a paleta de cores institucional (Azul Ciano e Azul PAN) e a tipografia requerida. 

> **Depois da Execução:** Tela de Simulador com KPIs, cards comparativos e tabelas populadas.
![Depois Algoritmo](../assets/frontend/tela-simulador.jpeg)

No entanto, durante a tradução do protótipo para o código interativo e diante de feedbacks de usabilidade, **melhorias funcionais significativas foram projetadas e incorporadas**, diferindo pontualmente do planejamento em prol de uma melhor experiência para o gestor:


### 3.1 Lógica de Navegação e *Empty States* (Estados Vazios)
- **O que mudou:** No protótipo original, não havia clareza de como o sistema se comportaria se a tela de "Comparação" fosse aberta sem uma simulação prévia em memória. No desenvolvimento real, implementamos um bloqueio visual amigável (*Empty State*).
- **Justificativa:** Garantir uma navegação condicional rígida. O sistema agora verifica de forma independente (via `localStorage` retendo o ID da simulação) se o cenário já foi gerado. Caso não tenha, ele oculta os gráficos e renderiza uma mensagem clara: *"Você precisa executar o simulador com uma base de dados primeiro..."*, junto com um botão de ação para direcionar o usuário à etapa correta.

> **Estados Vazios (Empty States):** Lógica funcional de bloqueio quando a simulação ainda não foi rodada.
![Empty State Frontend](../assets/frontend/estado-bloqueado.jpeg)

### 3.2 Mudança de Nomenclatura (Histórico → Resultados Individuais)
- **O que mudou:** O botão de navegação da *sidebar* e o título da aba que constavam como "Histórico" no protótipo foram substituídos no código para "Resultados Individuais".
- **Justificativa:** A tela avaliada demonstrou ser uma listagem comparativa analítica da safra simulada (cliente a cliente), e não uma trilha de logs ou versões antigas do sistema (como a palavra "Histórico" sugere). Essa mudança alinha melhor a semântica da tela à sua real função.

### 3.3 Instruções Iniciais no Fluxo (*Onboarding*)
- **O que mudou:** Inserção de um banner fixo de boas‑vindas com um *passo a passo* (1. Defina os parâmetros, 2. Importe o CSV, 3. Execute) no topo da tela do Simulador.
- **Justificativa:** Faltavam instruções iniciais para orientar a jornada do gestor que chega ao sistema pela primeira vez. Com essa melhoria, assim que a otimização é rodada com sucesso, esse banner some automaticamente, dando o protagonismo aos resultados numéricos e despoluindo a tela de forma inteligente.

> **Antes da Execução:** Tela de Simulador sem resultados (estado inicial).
![Antes Algoritmo](../assets/frontend/antes-execucao.jpeg)

### 3.4 Refinamento Visual Semântico e Ícones
- **O que mudou:** O ícone do botão *"Importar arquivo CSV"* que estava incoerente (usava uma seta de "download") foi consertado nativamente via SVG para o ícone semântico de Upload (seta para cima). Textos *Lorem Ipsum* presentes nos wireframes originais e valores estáticos estranhos foram removidos; hoje o sistema só renderiza dados se a API retornar os pacotes JSON.

> **Tela do Simulador:** Com instruções de *Onboarding* e ícone de upload corrigido.
![Simulador Frontend](../assets/frontend/upload-arquivo.png)

### 3.5 Filtros de Decil e Variação na tabela de Resultados
- **O que mudou:** A tabela de Resultados Individuais ganhou dois filtros — Decil de Risco (faixas `1-2`, `3-4`, `5-6`, `7-8`, `9-10`) e Variação (Apenas reduções / Apenas aumentos) — somando-se à busca por token já existente.
- **Justificativa:** Em uma safra com milhares de propostas, o gestor precisa isolar rapidamente os casos de redução de limite para auditoria, sem rolar a tabela inteira. As faixas de decil seguem o agrupamento adotado pelo otimizador (1-2 = Baixo Risco, 3-4 a 5-6 = Médio Risco, 7-8 a 9-10 = Alto Risco). Os filtros são server-side (`/resultados/{run_id}/clientes?decil_risco=...&variacao=...`), então a paginação continua respeitando o recorte ativo.

### 3.6 Acessibilidade e Validação Local
- **O que mudou:** O modal de upload ganhou `role="dialog"`, fecha com Esc e devolve o foco ao montar. Todos os campos do formulário associam `<label htmlFor>` ao `<input id>`. O upload valida extensão (`.csv`) e tamanho (até 50 MB) no cliente antes de chamar a API. Parâmetros inválidos no formulário (ex.: LGD em branco) listam os campos afetados em vermelho próximo ao botão de execução, sem disparar a otimização.
- **Justificativa:** Reduz o ruído de erros 422 vindos do backend quando o problema é simplesmente um campo mal preenchido, e atende o mínimo de leitura por teclado/leitor de tela esperado em ferramentas internas.
---

## 4. Qualidade da Visualização de Dados e Interações (Canvas interativo)

O painel foi construído utilizando um *stack* moderno (*React* + *Vite* + *TailwindCSS*) que garante transições suaves, carregamento progressivo e suporte a temas escuros. Cada componente foi pensado para maximizar a compreensão de dados críticos e facilitar a tomada de decisão.

### Elementos Gráficos Reativos
- **Curva Risco × Retorno (Recharts)** — Implementada com `ScatterChart` do Recharts, com pontos ordenados por PD média e linha conectora unindo os decis. Os dados vêm de `api.getRiskReturnCurve(runId)` e o tooltip nativo do Recharts revela o PD e a Rentabilidade de cada ponto ao passar o cursor.

- **Distribuição de Clientes (BarChart)** — Dois gráficos de barras no Simulador exibem a distribuição da safra otimizada por Faixa de Renda e por Faixa de Risco. Os buckets são ordenados (Baixo → Médio → Alto; 2k → 5k → 10k) antes do render para garantir leitura consistente.

- **Tabela de Impacto por Clusters de Risco** — Renderizada com `.map()` a partir de `api.getClusterImpact(runId)`, lista decil a decil o Limite Atual, Novo Limite, Variação % e Inadimplência Média.


- **Cards de Estratégia** – Os cartões *Estratégia Atual* e *Estratégia Otimizada* exibem KPIs (Inadimplência, Limite Médio, Receita Projetada). Para a estratégia otimizada, aplicando um destaque ciano (`#00a8ff`) com badge “Cenário Novo” e *pills* de delta acompanhados de setas SVG que indicam aumento ou redução.

> **Resultados Individuais e Comparação:** Dinamismo de dados reais integrados (painel interativo).
![Impacto e Resultados](../assets/frontend/analise_resultados.jpeg)

- **Resultados Individuais com Busca, Filtros e Paginação** – A tabela tem **paginação dinâmica** integrada à API, **busca em tempo real (por Token/Cliente)** e dois filtros server-side (Decil de Risco e Sinal da Variação). Cada digitação na busca cancela a requisição anterior via `AbortController`, evitando que respostas fora de ordem sobrescrevam o resultado correto. O badge de Variação fica em ciano para aumentos e vermelho para reduções (com setas `↑`/`↓`), e a coluna **Delta Cap. Pag.** ganha realce em vermelho quando negativa.
  ![Tela Resultados Individuais](../assets/frontend/resultados-individuais.jpeg)

- **Validação de Prontidão e Upload Dinâmico** – No `SimulatorPage`, o botão de *Executar Otimização Linear* inicia bloqueado (`disabled`). Ele apenas é liberado após o usuário importar um arquivo CSV válido. Uma vez importado, o sistema exibe dinamicamente uma tag verde `CSV Carregado`. O modal de upload aceita drag-and-drop, valida extensão e tamanho no cliente antes do POST, e pode ser fechado com Esc.

- **Feedback de Estado** – Durante a otimização, um spinner com `animate-spin` + texto com `animate-pulse` indica que o backend está processando. O polling de status usa `setTimeout` recursivo (não `setInterval`), evitando acúmulo de chamadas quando a rede atrasa, e tem timeout configurável de 3 minutos.

## 6. Rotas da Aplicação

| Rota | Componente | Descrição | APIs principais |
|------|------------|-----------|-----------------|
| `/simulador` | `SimulatorPage.tsx` | Configuração de parâmetros, upload CSV, disparo da otimização e KPIs pós-execução. | `api.uploadCsv`, `api.createScenario`, `api.startOptimization`, `api.getOptimizationStatus`, `api.getSummary`, `api.getDistributions` |
| `/comparacao` | `ImpactAnalysisPage.tsx` | Comparação Estratégia Atual vs. Otimizada, curva Risco × Retorno e impacto por cluster. | `api.getComparison`, `api.getRiskReturnCurve`, `api.getClusterImpact` |
| `/historico` | `ResultsHistoryPage.tsx` | Listagem paginada de resultados individuais, busca por token e filtros por decil/variação. | `api.getClientes` (com `decil_risco` e `variacao` opcionais) |
| `/historico/:customerToken` | `CustomerDetailPage.tsx` | Detalhe e auditoria do cliente, com Score Interno, Delta Cap. Pag. e trilha de regras acionadas. | `api.getClienteDetalhe` |
| `/` (raiz) | Redireciona para `/simulador` | Entrada padrão da aplicação. | — |

## 7. Como Rodar a Aplicação

Siga os passos abaixo para testar e rodar o front-end na sua máquina. Certifique-se de que o backend (API) já está configurado e rodando para que os dados sejam carregados corretamente.

### 7.1. Pré-requisitos
- **Node.js** versão 18 ou superior.
- **npm** (incluso com o Node).
- Backend do projeto rodando localmente (default `http://localhost:8000`).

### 7.2. Passos de Instalação e Execução

1. **Acessar o diretório do front-end**
   ```bash
   cd apps/frontend
   ```

2. **Instalar as dependências** (prefira `npm ci` quando há `package-lock.json`)
   ```bash
   npm ci
   ```

3. **Configurar as variáveis de ambiente**
   Copie o arquivo de exemplo. Se o backend rodar em outro endereço, edite o `.env`:
   ```bash
   cp .env.example .env
   ```
   Conteúdo padrão do `.env`:
   ```env
   VITE_API_BASE_URL=http://localhost:8000
   ```

4. **Rodar o servidor de desenvolvimento**
   ```bash
   npm run dev
   ```
   O terminal informará a porta (geralmente `http://localhost:5173`).

5. **Outros scripts disponíveis**
   - `npm run build` — compila TypeScript e gera bundle de produção
   - `npm run preview` — serve o bundle de produção localmente
   - `npm run lint` — roda ESLint
   - `npm test` — Vitest em modo watch
   - `npm run test:run` — Vitest em uma única execução

### 7.3. Testando o Fluxo Completo
Para navegar corretamente sem esbarrar nos Empty States:
1. **Abra o Simulador:** configure os parâmetros (LGD, Taxa de Uso, Piso, Tetos, etc.) como desejar.
2. **Faça o Upload:** clique em "Importar arquivo CSV" e selecione um `.csv` (até 50 MB).
3. **Execute a Otimização:** quando o backend confirmar, os KPIs aparecem e as abas **Comparação** e **Resultados Individuais** ficam desbloqueadas.
4. **Analise:** navegue entre as abas para inspecionar os gráficos e tabelas. Clique em "Detalhes" em uma linha da tabela para abrir a `CustomerDetailPage` com auditoria do cliente.
