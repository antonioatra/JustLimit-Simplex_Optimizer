# Protótipo do Front-End 

## 1. Introdução

O protótipo interativo de alta fidelidade representa o front-end da solução de otimização de limites de crédito desenvolvida para o Banco PAN. O sistema permite que gestores de políticas de crédito configurem parâmetros de um modelo de otimização linear, executem simulações sobre uma base de clientes e analisem os resultados — individualmente e de forma consolidada — antes de qualquer implementação em produção.

### 1.1 Identidade Visual e Alinhamento com o Banco PAN

O design do protótipo foi deliberadamente construído para refletir a identidade visual do Banco PAN, promovendo **familiaridade e conforto imediato** aos usuários internos da instituição. Os principais elementos de alinhamento são:

| Elemento | Escolha de Design | Referência PAN |
|---|---|---|
| **Cor primária** | Azul ciano `#00AEEF` e azul profundo `#005BAC` | Paleta oficial do Banco PAN |
| **Sidebar** | Gradiente azul vertical com logotipo "p" em destaque | Padrão de apps internos PAN |
| **Tipografia** | Sem serifa, pesos variados para hierarquia clara | Comunicação institucional PAN |
| **Rodapé** | Fundo escuro com razão social completa | Padrão regulatório do banco |
| **Ícones** | Estilo outline, monocromático em branco sobre azul | Consistente com apps PAN |

Essa coesão visual reduz a curva de aprendizado, pois os colaboradores reconhecem imediatamente o ambiente como parte do ecossistema de ferramentas do banco, aumentando a adoção e a confiança na solução.



## 2. Wireframes — Rascunhos Iniciais

Os wireframes representam a estrutura de navegação e layout definidos antes da aplicação da identidade visual. Eles estabelecem a hierarquia de informação e a lógica de interação de cada tela.



### 2.1 Wireframe — Tela do Simulador

**Imagens Wireframe 1:**

> **Tela 1 — Simulador de Cenários**

![Simulador de Cenários](../assets/prototipo_frontend/wireframe_1.png)

### 2.2 Wireframe — Análise de Impacto (Comparação)

**Imagens Wireframe 2:**

> **Tela 2 — Análise de Impacto **

![Análise de Impacto ](../assets/prototipo_frontend/wireframe_2.png)

### 2.3 Wireframe — Resultados Individuais (Histórico)

**Imagens Wireframe 3:**

> **Tela 3 — Resultados Individuais**

![Resultados Individuais](../assets/prototipo_frontend/wireframe_3.png)

## 3. Protótipo Interativo — Fluxos de Usabilidade

O protótipo de alta fidelidade implementa três fluxos completos, cada um cobrindo User Stories específicas do backlog. As telas foram construídas com os padrões visuais do Banco PAN e permitem navegação encadeada entre os estados.


### 3.1 Fluxo 1 — Configuração, Importação e Execução da Otimização

**User Stories cobertas:** US03, US04, US05

**Descrição do Fluxo:**  
O gestor acessa o sistema pela primeira vez em um novo ciclo de safra. Ele precisa configurar os parâmetros do modelo, importar a base de clientes e executar a otimização linear para gerar os limites individualizados respeitando regras de padronização e capacidade de pagamento.

**Passos de Navegação:**

| Passo | Tela | Ação do Usuário | Resposta do Sistema |
|---|---|---|---|
| 1 | Simulador (pré-execução) | Acessa o menu "Simulador" na sidebar | Exibe formulário de parâmetros em branco com valores padrão |
| 2 | Simulador | Preenche LGD (45,5%), Taxa de Uso (75,0%), Piso de Operacionalização, Teto Mínimo e Máximo | Campos validados em tempo real |
| 3 | Simulador | Ajusta sliders de Tolerância de Risco Físico (8/10 — Agressivo) e Financeiro (5/10 — Moderado) | Labels atualizam dinamicamente com o perfil selecionado |
| 4 | Simulador | Clica no ícone de importação CSV | Abre pop-up de Upload CSV |
| 5 | Pop-up Upload CSV | Arrasta arquivo `.csv` para a área ou clica em "Escolha um arquivo" | Arquivo carregado, nome exibido na área de drop |
| 6 | Pop-up Upload CSV | Clica em "Fazer upload" | Pop-up fecha, confirmação inline aparece no formulário |
| 7 | Simulador | Clica em "▶ Executar Otimização Linear" | Tela transita para o estado pós-execução com KPIs e gráficos |

**Regras de negócio validadas no fluxo:**
- US03: geração de limite por cliente a partir de PD, renda e capacidade de pagamento
- US04: múltiplos de R$50 aplicados automaticamente; limites mínimos e máximos respeitados
- US05: Delta de Capacidade de Pagamento calculado por cliente; limites ajustados quando excedem capacidade

---

**Imagens do Fluxo 1:**

> **Tela 1.1 — Simulador de Cenários (antes da execução)**

![Simulador antes da otimização](../assets/prototipo_frontend/Antes_otim.png)

---

> **Tela 1.2 — Pop-up de Upload de CSV**
> *(inserir imagem: `upload.png`)*

![Pop-up Upload CSV](../assets/prototipo_frontend/upload.png)

---

> **Tela 1.3 — Simulador de Cenários (após execução da otimização)**
> *(inserir imagem: `Pós_otim_.png`)*

![Simulador após a otimização](../assets/prototipo_frontend/Pós_otim.png)

---

### 3.2 Fluxo 2 — Análise Comparativa de Estratégias

**User Stories cobertas:** US06

**Descrição do Fluxo:**  
Após a execução da otimização, o gestor precisa validar se a nova estratégia representa ganho real frente à política vigente, analisando métricas de risco, retorno e distribuição de limites por clusters, antes de aprovar a implementação.

**Passos de Navegação:**

| Passo | Tela | Ação do Usuário | Resposta do Sistema |
|---|---|---|---|
| 1 | Simulador (pós-execução) | Clica em "Comparação" ou "Dashboard" na sidebar | Navega para tela de Análise de Impacto |
| 2 | Análise de Impacto | Visualiza cards lado a lado: Estratégia Atual vs. Estratégia Otimizada | Exibe Inadimplência Financeira, Limite Médio e Receita Projetada para ambos os cenários |
| 3 | Análise de Impacto | Analisa o gráfico "Curva Risco vs. Retorno" por cluster (A a F) | Curva com destaque nos pontos de clusters de alto risco (E e F em vermelho) |
| 4 | Análise de Impacto | Examina tabela "Impacto de Limite por Clusters de Risco" | Detalhamento por decil: Perfil de Risco, Limite Atual, Novo Limite e Variação em R$ |
| 5 | Análise de Impacto | Interpreta variações positivas (azul) e negativas (vermelho) na tabela | Sistema destaca cromaticamente para facilitar leitura rápida |

**Regras de negócio validadas no fluxo:**
- US06: comparativo direto entre limites atuais e novos por cliente/cluster
- US06: diferença de risco (PD, inadimplência) e retorno (receita projetada) lado a lado
- US06: visão consolidada por decil de risco para validação da estratégia

---

**Imagens do Fluxo 2:**

> **Tela 2.1 — Análise de Impacto (Comparação de Estratégias)**
> *(inserir imagem: `Tela_3.png`)*

![Análise de Impacto](../assets/prototipo_frontend/Tela_3.png)

---

### 3.3 Fluxo 3 — Validação Individual de Resultados

**User Stories cobertas:** US05, US06

**Descrição do Fluxo:**  
O gestor precisa auditar registros específicos da safra, verificando cliente a cliente se os limites calculados respeitam as regras de capacidade de pagamento e se os casos de redução de limite (variação negativa) estão de acordo com a política de risco definida.

**Passos de Navegação:**

| Passo | Tela | Ação do Usuário | Resposta do Sistema |
|---|---|---|---|
| 1 | Qualquer tela | Clica em "Histórico" na sidebar | Navega para Resultados Individuais |
| 2 | Resultados Individuais | Visualiza tabela paginada com 1.204 propostas | Exibe colunas: Token/Cliente, Score Interno, PD Produto (%), Delta Cap. Pag., Limite Atual, Novo Limite, Variação, Ação |
| 3 | Resultados Individuais | Digita token no campo de busca (ex: "TK-89A2-F4") | Tabela filtra em tempo real, destacando o registro |
| 4 | Resultados Individuais | Seleciona filtro "Decil de Risco" para isolar faixas específicas | Tabela recarrega mostrando apenas clientes do decil selecionado |
| 5 | Resultados Individuais | Seleciona filtro "Variação de Limite" para ver apenas reduções | Exibe clientes com variação negativa (vermelho ↓), permitindo revisão pontual |
| 6 | Resultados Individuais | Clica em "Detalhes" em uma linha específica | Abre visão detalhada do cliente com histórico e justificativa do limite calculado |
| 7 | Resultados Individuais | Navega entre páginas via paginação (1 de 30) | Sistema carrega próxima página mantendo filtros ativos |

**Regras de negócio validadas no fluxo:**
- US05: coluna "Delta Cap. Pag." evidencia a capacidade de pagamento usada como restrição
- US05: casos fora da regra de alavancagem identificáveis pelo filtro de variação negativa
- US06: comparação direta Limite Atual vs. Novo Limite por cliente individual

---

**Imagens do Fluxo 3:**

> **Tela 3.1 — Resultados Individuais com tabela de validação**
> *(inserir imagem: `Tela_2.png`)*

![Resultados Individuais](../assets/prototipo_frontend/Tela_2.png)



## 4. Correlação Completa: Fluxos × User Stories × Telas

| Fluxo | User Story | Critério de Aceitação | Tela(s) |
|---|---|---|---|
| Fluxo 1 | US03 — Gerar limite base por cliente | % de clientes com limite calculado | Simulador pós-execução (KPI: 1,24M elegíveis) |
| Fluxo 1 | US04 — Aplicar múltiplos e limites mínimos | % de limites respeitando padrões | Parâmetro "Múltiplo de R$50" e "Teto Mínimo/Máximo" |
| Fluxo 1 | US05 — Validar capacidade de pagamento | % dentro da capacidade permitida | Coluna "Delta Cap. Pag." na tabela de resultados |
| Fluxo 1 | US05 | Ajuste automático de casos fora da regra | Variação automática exibida após execução |
| Fluxo 2 | US06 — Comparar estratégia atual vs. nova | Ganho incremental de retorno | Cards lado a lado + tabela por cluster |
| Fluxo 2 | US06 | Visão consolidada da comparação | Curva Risco vs. Retorno + Impacto por Decil |
| Fluxo 3 | US05 | Identificar casos de superendividamento | Filtro "Variação de Limite" + coluna Delta |
| Fluxo 3 | US06 | Limites atuais vs. novos por cliente | Colunas "Limite Atual", "Novo Limite", "Variação" |



## 5. Link do Protótipo Interativo

> 🔗 ([Figma](https://www.figma.com/design/pMM3eslVaLhQrBJxaAOoim/Prot%C3%B3tipo?node-id=0-1&t=uhONGhuZwiXSO4nB-1))
> O protótipo permite navegação entre todas as telas com cliques nos componentes de menu, botões de ação e elementos de tabela, simulando o fluxo real de uso da ferramenta.
