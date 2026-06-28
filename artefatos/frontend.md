# Front-End

## 1. Introdução

Este documento descreve o desenvolvimento do front-end da aplicação de otimização de limites de crédito para o the financial partner. O sistema permite que gestores de políticas de crédito configurem parâmetros de risco, importem bases de clientes via CSV e executem uma otimização linear que ajusta limites individuais de forma automática, respeitando as regras de negócio definidas.

A aplicação foi construída em **React** com **Vite** como bundler e **TailwindCSS** para estilização. A camada de comunicação com o back-end RESTful está centralizada em `api.ts`. A identidade visual segue a paleta institucional do the financial partner (Azul Ciano `#00AEEF` e Azul PAN `#005BAC`).

O documento cobre, nesta ordem: o fluxo completo da aplicação implementada, as mudanças em relação ao protótipo, a qualidade da visualização de dados, a tabela de rotas e as instruções de execução.

---

## 2. Fluxo Completo Implementado

A interface cobre três fluxos encadeados, cada um atendendo às User Stories levantadas para o produto. O gestor parte sempre do Simulador, avança para a Comparação e, por fim, audita os registros em Resultados Individuais.

### 2.1 Fluxo 1 — Configuração e Execução do Simulador (US03, US04, US05)

A tela de **Simulador** concentra a parametrização do modelo. Na primeira abertura de um ciclo de safra, o gestor é recebido por um banner com passo a passo (1. Defina os parâmetros → 2. Importe o CSV → 3. Execute), que desaparece assim que a otimização roda com sucesso.

A configuração de parâmetros (US03 e US04) consiste no preenchimento de LGD, Taxa de Uso, Piso, Teto Mínimo, Teto Máximo, Múltiplos e Volume Máximo Total. Os campos de moeda em formato BR (`15.000,00`) e percentuais (`45.5`) passam por parse e validação no cliente; parâmetros inválidos exibem mensagem inline sem acionar a API.

O upload da base (US03) é feito pelo modal "Importar arquivo CSV", que aceita drag-and-drop e valida extensão (`.csv`) e tamanho (até 50 MB) antes de qualquer POST. Após o upload, o formulário exibe a tag `CSV Carregado` e desbloqueia o botão de execução.

Após o retorno de sucesso do back-end, a tela exibe os KPIs processados (US05): Público Elegível, Limite Total, Limite Médio, Receita Projetada, Inadimplência Física e Financeira, cada um acompanhado de uma pílula de delta em relação ao baseline. Durante o processamento, um spinner com `animate-spin` e texto com `animate-pulse` indicam progresso. O polling usa `setTimeout` recursivo — não `setInterval` — para evitar acúmulo de chamadas em redes lentas, com timeout configurável de 3 minutos.

> **Tela do Simulador:** Com as instruções de Onboarding e o ícone de importação de arquivo.
![Simulador Frontend](../assets/frontend/upload-arquivo.png)

> **Depois da Execução:** Tela de Simulador com KPIs, cards comparativos e tabelas populadas.
![Depois Algoritmo](../assets/frontend/tela-simulador.jpeg)

---

### 2.2 Fluxo 2 — Análise de Impacto e Comparação (US06)

A aba de **Comparação** fica bloqueada enquanto nenhuma simulação tiver sido executada na sessão atual. Uma vez desbloqueada, ela atende à US06 exibindo dois cards lado a lado — Política Vigente e Cenário Simulado —, a curva de Risco × Retorno por decil e a tabela de Impacto por Cluster de Risco.

Os dados chegam por três chamadas distintas: `api.getComparison`, `api.getRiskReturnCurve` e `api.getClusterImpact`. Cada card exibe Inadimplência Física, Limite Médio e Receita Projetada; no Cenário Simulado, cada métrica traz uma seta que indica a direção factual do valor frente à Política Vigente (sobe ou desce), sem assumir que o resultado simulado é sempre superior — a justificativa dessa nomenclatura está na seção 3.7. As pílulas de delta no rodapé do card usam verde para variação favorável e vermelho para desfavorável. O `useEffect` do React controla a busca e a formatação das variações, tornando explícitas as restrições de capacidade de pagamento calculadas pelo algoritmo.

> **Resultados Individuais e Comparação:** Dinamismo de dados reais integrados (painel interativo).
![Impacto e Resultados](../assets/frontend/analise_resultados.jpeg)

---

### 2.3 Fluxo 3 — Resultados Individuais e Detalhamento (US05, US06, US07)

A aba de **Resultados Individuais** também permanece bloqueada até que uma simulação seja concluída. Ela atende à necessidade de auditoria pontual da safra.

A tabela carrega a listagem paginada de clientes da API com as colunas Token, Perfil de Risco, Decil de Risco, Limite Atual, Novo Limite, Delta Cap. Pag. e Variação. Valores negativos de Delta Cap. Pag. ficam em vermelho, identificando clientes travados pela restrição de capacidade de pagamento — o critério central da US05. O badge de Variação usa verde para aumentos e vermelho para reduções (setas `↑`/`↓`).

A busca por token opera em tempo real; cada digitação cancela a requisição anterior via `AbortController`, evitando que respostas fora de ordem sobrescrevam o resultado correto. Dois filtros server-side completam a interface — Decil de Risco (faixas `1-2`, `3-4`, `5-6`, `7-8`, `9-10`) e Sinal da Variação —, propagados via query string para que a paginação respeite o recorte ativo.

  ![Tela Resultados Individuais](../assets/frontend/resultados-individuais.jpeg)

Ao clicar em "Detalhes" em qualquer registro (US07), o gestor acessa a `CustomerDetailPage`, que consolida Score Interno, PD do Produto, Renda Estimada, Limite Atual, Novo Limite e Delta Cap. Pagamento. A seção **Auditoria e Justificativa do Modelo** lista a decisão tomada e a trilha de regras acionadas pelo algoritmo (por exemplo, "Travado na Capacidade de Pagamento" ou "Redução de limite vs. política atual"). Os dados brutos ficam em bloco colapsável para auditoria avançada.

> **Detalhe do Cliente:** Indicadores individuais e trilha de auditoria estruturada.
![Detalhe do Cliente](../assets/frontend/customer-detail.jpeg)

---

## 3. Mudanças em Relação ao Protótipo

O front-end mantém fidelidade à identidade visual do protótipo de alta fidelidade (Figma) — paleta de cores e tipografia foram preservadas. Durante a implementação, porém, seis divergências pontuais foram introduzidas. Esta seção as consolida com suas respectivas justificativas.

### 3.1 Lógica de Navegação e Empty States

No protótipo original, o comportamento das telas de Comparação e Resultados Individuais quando acessadas sem simulação prévia não estava definido. Na implementação, foi adicionado um bloqueio visual: o sistema consulta o `localStorage` em busca do ID de cenário; se não encontrar, oculta os gráficos e exibe a mensagem *"Você precisa executar o simulador com uma base de dados primeiro..."* junto a um botão de ação. O bloqueio elimina erros de exibição causados por dados nulos.

> **Estados Vazios (Empty States):** Lógica funcional de bloqueio quando a simulação ainda não foi rodada.
![Empty State Frontend](../assets/frontend/estado-bloqueado.jpeg)

### 3.2 Renomeação: Histórico → Resultados Individuais

O item de navegação e o título da aba constavam como "Histórico" no protótipo e foram renomeados para "Resultados Individuais". A tela implementada é uma listagem comparativa analítica da safra simulada — cliente a cliente —, não uma trilha de logs ou versões anteriores, que seria a leitura mais imediata de "Histórico".

### 3.3 Banner de Onboarding

O protótipo não previa orientação inicial ao gestor. Foi inserido um banner de passo a passo (1. Defina os parâmetros, 2. Importe o CSV, 3. Execute) no topo do Simulador, que é removido automaticamente após a primeira execução bem-sucedida.

> **Antes da Execução:** Tela de Simulador sem resultados (estado inicial).
![Antes Algoritmo](../assets/frontend/antes-execucao.jpeg)

### 3.4 Ícone de Upload e Remoção de Lorem Ipsum

O botão "Importar arquivo CSV" usava, no protótipo, um ícone de download (seta para baixo). Foi substituído pelo ícone de upload (seta para cima) via SVG nativo. Os textos Lorem Ipsum dos wireframes e os valores estáticos também foram eliminados; a tela só renderiza dados quando a API retorna os pacotes JSON correspondentes.

### 3.5 Filtros de Decil e Variação

A tabela de Resultados Individuais recebeu dois filtros não previstos no protótipo: Decil de Risco (faixas `1-2`, `3-4`, `5-6`, `7-8`, `9-10`) e Variação (apenas reduções / apenas aumentos). Em safras com milhares de propostas, o gestor precisa isolar rapidamente os casos de redução de limite. As faixas seguem o agrupamento do otimizador (1-2 = Baixo Risco, 3-4 a 5-6 = Médio Risco, 7-8 a 9-10 = Alto Risco). Os filtros são server-side (`/resultados/{run_id}/clientes?decil_risco=...&variacao=...`), portanto a paginação respeita o recorte ativo.

### 3.6 Acessibilidade e Validação no Cliente

O modal de upload recebeu `role="dialog"`, fecha com Esc e devolve o foco ao ser montado. Todos os campos do formulário têm `<label htmlFor>` associado ao `<input id>` correspondente. A validação de extensão (`.csv`) e tamanho (até 50 MB) ocorre no cliente antes de qualquer chamada à API, reduzindo erros 422 triviais e cobrindo leitura por teclado e leitores de tela.

### 3.7 Nomenclatura Neutra na Comparação

No protótipo, os cards comparativos eram rotulados "Estratégia Atual (Baseline)" e "Estratégia Otimizada". Esses nomes pressupõem que o resultado do algoritmo sempre supera a política vigente, o que não é garantido — em certos cenários de parâmetros o resultado simulado pode ficar próximo ou abaixo do baseline. Os cards foram renomeados para **Política Vigente** e **Cenário Simulado**, termos que descrevem a origem de cada conjunto de números sem antecipar um vencedor. Pela mesma razão, as setas de cada métrica do Cenário Simulado passaram a refletir a direção real do valor frente à Política Vigente (sobe/desce), em tom neutro, em vez de indicar sempre ganho. O comparativo deixa o juízo de "melhor ou pior" para o gestor, apoiado nos deltas do rodapé.

### 3.8 Contraste e Layout

Dois ajustes de acabamento: o menu lateral ocupa a altura total da viewport (posicionamento fixo de topo a base) e os números em azul sobre fundo claro usam um tom com contraste adequado.

---

## 4. Qualidade da Visualização de Dados

Todas as visualizações gráficas da aplicação são desenhadas em **p5.js** sobre `<canvas>` — a biblioteca Recharts foi removida do projeto. Cada gráfico tem animação de entrada e interação por cursor programadas manualmente, atendendo ao requisito da disciplina de **canvas com animações e interações programadas**. Os componentes reutilizáveis ficam em `src/components/charts/` e `src/components/comparison/`.

### 4.1 Curva Risco × Retorno — Canvas Interativo em p5.js

O componente da Curva Risco × Retorno (`RiskReturnCanvas`) substituiu o `ScatterChart` do Recharts. As animações são: entrada dos pontos com easing (o gráfico se monta progressivamente), desenho progressivo da curva conectora entre os decis e destaque pulsante no ponto sob o cursor. As interações são: hover exibe tooltip com risco (PD), retorno e número de clientes do decil; clique fixa e destaca o ponto selecionado; o canvas redimensiona de forma responsiva ao contêiner. Os dados vêm de `api.getRiskReturnCurve(runId)`.

Para que o gráfico seja compreendido sem conhecimento prévio, os eixos são rotulados em linguagem direta ("Risco (PD média)" e "Retorno"), há um subtítulo explicando que cada ponto é um grupo de clientes (decil) e uma legenda de cor abaixo do gráfico associa o gradiente do ciano ao vermelho à escala de "Menor risco → Maior risco". Os rótulos numéricos dos eixos usam formato compacto (ex.: `7,5k`, `1,2M`) para evitar sobreposição de texto.

### 4.1.1 Loader de Otimização em p5.js

Enquanto a otimização roda, o estado de carregamento também é desenhado em p5.js (`SimulationLoaderCanvas`): um arco suave gira sobre um trilho circular leve, com a cauda esmaecendo, na paleta PAN, acompanhado do texto "Rodando otimização…". Substitui o spinner anterior em CSS.

### 4.2 Distribuição de Clientes — Barras em p5.js

Dois gráficos de barras no Simulador (`BarChartCanvas`) exibem a distribuição da safra otimizada por Faixa de Renda e por Faixa de Risco. As barras crescem com easing escalonado na entrada; cada barra exibe o valor no topo e a barra sob o cursor recebe contorno de destaque e um tooltip com a contagem de clientes, o limite médio e a receita da faixa. Rótulos do eixo Y em formato compacto e ajuste automático do tamanho dos rótulos do eixo X evitam sobreposição. Os buckets são ordenados (Baixo → Médio → Alto; 2k → 5k → 10k) antes do render, independentemente da ordem retornada pela API.

### 4.3 Tabela de Impacto por Clusters de Risco

Renderizada com `.map()` a partir de `api.getClusterImpact(runId)`, lista decil a decil o Limite Atual, Novo Limite, Variação % e Inadimplência Média. Variações positivas recebem destaque em verde; variações negativas, em vermelho.

### 4.4 Tabela de Resultados Individuais

Paginação dinâmica integrada à API, busca em tempo real por Token/Cliente com cancelamento via `AbortController` e dois filtros server-side (Decil de Risco e Sinal da Variação). Badge de Variação em verde para aumentos e vermelho para reduções; coluna Delta Cap. Pag. realçada em vermelho quando negativa.

### 4.5 Estados de Loading e Empty State

Durante a otimização, o loader em p5.js descrito na seção 4.1.1 indica o processamento. Nas telas de Comparação e Resultados Individuais, quando ainda não há simulação na sessão, os gráficos são substituídos por um empty state com botão de ação.

---

## 5. Rotas da Aplicação

| Rota | Componente | Descrição | APIs principais |
|------|------------|-----------|-----------------|
| `/simulador` | `SimulatorPage.tsx` | Configuração de parâmetros, upload CSV, disparo da otimização e KPIs pós-execução. | `api.uploadCsv`, `api.createScenario`, `api.startOptimization`, `api.getOptimizationStatus`, `api.getSummary`, `api.getDistributions` |
| `/comparacao` | `ImpactAnalysisPage.tsx` | Comparação Política Vigente vs. Cenário Simulado, curva Risco × Retorno (canvas p5.js) e impacto por cluster. | `api.getComparison`, `api.getRiskReturnCurve`, `api.getClusterImpact` |
| `/historico` | `ResultsHistoryPage.tsx` | Listagem paginada de resultados individuais, busca por token e filtros por decil/variação. | `api.getClientes` (com `decil_risco` e `variacao` opcionais) |
| `/historico/:customerToken` | `CustomerDetailPage.tsx` | Detalhe e auditoria do cliente, com Score Interno, Delta Cap. Pag. e trilha de regras acionadas. | `api.getClienteDetalhe` |
| `/` (raiz) | Redireciona para `/simulador` | Entrada padrão da aplicação. | — |

---

## 6. Como Rodar a Aplicação

Certifique-se de que o back-end já está rodando antes de iniciar o front-end.

### 6.1 Pré-requisitos

- Node.js versão 18 ou superior.
- npm (incluso com o Node).
- Back-end do projeto rodando localmente (default `http://localhost:8000`).

### 6.2 Passos de Instalação e Execução

1. **Acessar o diretório do front-end**
   ```bash
   cd apps/frontend
   ```

2. **Instalar as dependências** (prefira `npm ci` quando há `package-lock.json`)
   ```bash
   npm ci
   ```

3. **Configurar as variáveis de ambiente**
   Copie o arquivo de exemplo. Se o back-end rodar em outro endereço, edite o `.env`:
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

### 6.3 Testando o Fluxo Completo

Para navegar sem esbarrar nos empty states:

1. **Abra o Simulador:** configure os parâmetros (LGD, Taxa de Uso, Piso, Tetos, etc.).
2. **Faça o Upload:** clique em "Importar arquivo CSV" e selecione um `.csv` (até 50 MB).
3. **Execute a Otimização:** quando o back-end confirmar, os KPIs aparecem e as abas Comparação e Resultados Individuais ficam desbloqueadas.
4. **Analise:** navegue entre as abas para inspecionar gráficos e tabelas. Clique em "Detalhes" em qualquer linha para abrir a `CustomerDetailPage`.
