# Entendimento do Negócio

&emsp; Este projeto propõe o desenvolvimento de uma solução orientada por dados para apoiar a definição de limites de crédito para clientes pessoa física do the financial partner. A concessão de crédito é uma das decisões mais relevantes dentro da operação bancária, pois afeta diretamente a rentabilidade, o risco de inadimplência e a sustentabilidade da carteira. Nesse contexto, o uso de modelos quantitativos e técnicas de otimização torna-se essencial para tornar o processo mais consistente, escalável e alinhado à estratégia do parceiro.

&emsp; O projeto está inserido na indústria financeira, mais especificamente no segmento de crédito para pessoa física, um dos principais pilares de receita dos bancos brasileiros. Em um ambiente competitivo e regulado, decisões de crédito deixaram de depender apenas de avaliações manuais e passaram a exigir modelos analíticos, regras automatizadas e infraestrutura digital. O the financial partner, parceiro do projeto e instituição controlada pelo BTG Pactual, possui forte atuação em crédito massificado e vem ampliando sua presença digital, consolidando-se como um agente estratégico no varejo bancário.

&emsp; Nesse cenário, a definição de limites de crédito precisa equilibrar retorno financeiro, controle de risco e adequação à capacidade de pagamento do cliente, respeitando restrições operacionais, regulatórias e estratégicas. Além disso, o setor financeiro brasileiro vem avançando rapidamente na digitalização dos processos de concessão e monitoramento de crédito, impulsionado pelo uso intensivo de dados e pela evolução dos modelos preditivos. Assim, soluções robustas, explicáveis e aderentes ao negócio tornam-se diferenciais competitivos relevantes para instituições como o the financial partner.

## 1. Matriz de avaliação de valor - Oceano Azul

&emsp; Segundo W. Chan Kim e Renée Mauborgne, a matriz de avaliação de valor é utilizada para comparar uma solução com outras alternativas existentes no mercado. Ela permite visualizar quais atributos são mais valorizados pelos usuários e como cada proposta entrega valor em relação a esses aspectos. Em vez de competir apenas aprimorando os mesmos pontos já disputados por todos, a matriz possibilita identificar oportunidades para reduzir, eliminar, elevar ou criar fatores de valor, buscando um posicionamento mais claro e diferenciado.

###### Comparação

&emsp; Para a construção da matriz, foram consideradas três alternativas: *prática tradicional*, *regras fixas* e *solução proposta*. As duas primeiras representam baselines analíticos simplificados, utilizados para fins de comparação conceitual. No contexto real do the financial partner, a definição de limites já é suportada por modelos avançados, incluindo abordagens não lineares, com alta capacidade preditiva. Nesse cenário, a solução proposta não busca substituir esses modelos, mas atuar como uma camada complementar de decisão, permitindo validação cruzada, simulação de cenários e análise explícita do trade-off entre risco e retorno.

&emsp; A prática tradicional corresponde a uma abordagem empírica, baseada em julgamento analítico e heurísticas, sem formalização de função objetivo. Já as regras fixas consistem no mapeamento de faixas de score para limites pré-definidos, oferecendo maior padronização, porém limitada capacidade de capturar múltiplas variáveis simultaneamente.

&emsp; A solução proposta utiliza um modelo de programação linear que maximiza o retorno esperado da carteira, respeitando restrições explícitas de inadimplência física e financeira, capacidade de pagamento (delta líquido em 30 dias), políticas de limite (mínimo de R$ 200,00 e múltiplos de R$ 50,00) e controle de risco. Seu diferencial está na capacidade de explicitar restrições, simular cenários e permitir comparação direta com políticas existentes, contribuindo para maior transparência, robustez e governança.

###### Atributos

&emsp; Os atributos escolhidos para a matriz foram: assertividade do limite, controle de risco, personalização, transparência, escalabilidade, retorno ajustado ao risco, capacidade de pagamento e consistência da decisão. A assertividade do limite foi selecionada porque o objetivo é oferecer o limite mais adequado para cada cliente. Um limite muito baixo pode frustrar o cliente e reduzir a conversão, enquanto um limite muito alto pode elevar a inadimplência e comprometer a carteira. O controle de risco foi incluído por sua importância na manutenção da inadimplência física e financeira dentro das metas estabelecidas. A personalização foi considerada relevante para permitir que cada cliente seja atendido de forma individualizada ou a partir de grupos bem definidos.

&emsp; A transparência foi escolhida porque os times internos do the financial partner precisam compreender, utilizar e, quando necessário, ajustar a lógica da solução. A escalabilidade foi incluída por estar relacionada à capacidade de integração e aplicação da solução no ambiente interno do banco. O retorno ajustado ao risco foi considerado porque a função objetivo permite maximizar o retorno esperado levando em conta a probabilidade de inadimplência como custo. A capacidade de pagamento foi escolhida porque não se deve oferecer um limite superior ao que o cliente consegue pagar. Assim, clientes com menor risco tendem a apresentar maior potencial de alavancagem, desde que respeitada sua capacidade financeira. Por fim, a consistência da decisão foi incluída por refletir o grau de padronização e estabilidade das decisões ao longo do tempo, evitando variações indevidas entre clientes com perfis semelhantes.

<div align="center">

| Atributo | Prática tradicional | Regras fixas | Solução proposta |
|:---:|:---:|:---:|:---:|
| Assertividade do limite | 2 | 3 | 4 |
| Controle de risco | 2 | 3 | 5 |
| Personalização | 1 | 3 | 5 |
| Transparência | 2 | 4 | 4 |
| Escalabilidade | 2 | 4 | 5 |
| Retorno ajustado ao risco | 1 | 2 | 5 |
| Capacidade de pagamento | 2 | 4 | 5 |
| Consistência da decisão | 2 | 4 | 5 |

</div>

###### Justificativa da avaliação

&emsp; A avaliação foi realizada atributo a atributo, considerando a capacidade de cada abordagem em resolver o problema de definição de limites de crédito.

**Assertividade do limite**  
- Prática tradicional (2): definição baseada em julgamento não sistemático, sem garantia de adequação consistente ao perfil do cliente.  
- Regras fixas (3): melhora por padronização, mas limitada por faixas rígidas de score.  
- Solução proposta (4): otimização permite ajuste mais preciso, condicionado à qualidade dos inputs.

**Controle de risco**  
- Prática tradicional (2): ausência de controle explícito da inadimplência.  
- Regras fixas (3): controle indireto via thresholds de score.  
- Solução proposta (5): restrições explícitas de inadimplência física e financeira no modelo.

**Personalização**  
- Prática tradicional (1): baixa escalabilidade e ausência de critério estruturado por cliente.  
- Regras fixas (3): segmentação por faixas, com baixa granularidade.  
- Solução proposta (5): definição por cliente ou cluster (mínimo de 100 clusters), considerando múltiplas variáveis.

**Transparência**  
- Prática tradicional (2): lógica implícita e não documentada.  
- Regras fixas (4): regras claras e auditáveis.  
- Solução proposta (4): modelo explicável, porém exige interpretação técnica.

**Escalabilidade**  
- Prática tradicional (2): limitada por dependência humana.  
- Regras fixas (4): altamente escalável via automação simples.  
- Solução proposta (5): escalável com automação e consistência sob múltiplas restrições.

**Retorno ajustado ao risco**  
- Prática tradicional (1): ausência de função objetivo estruturada.  
- Regras fixas (2): controle indireto, sem otimização explícita.  
- Solução proposta (5): maximização do retorno esperado incorporando inadimplência como custo.

**Capacidade de pagamento**  
- Prática tradicional (2): considerada de forma inconsistente.  
- Regras fixas (4): incorporada via regras, sem integração completa.  
- Solução proposta (5): restrição explícita via delta_capacidade_pagamento.

**Consistência da decisão**  
- Prática tradicional (2): alta variabilidade entre analistas.  
- Regras fixas (4): decisões padronizadas.  
- Solução proposta (5): decisões padronizadas e otimizadas globalmente.

###### Reduzir

&emsp; A solução reduz limitações observadas nos atributos avaliados:

- Redução da variabilidade entre decisões (Consistência da decisão);  
- Redução de limites desalinhados ao perfil do cliente (Assertividade do limite e Capacidade de pagamento);  
- Redução da subutilização do crédito (Retorno ajustado ao risco);  
- Redução da dificuldade de integração de múltiplas variáveis (Personalização e Controle de risco).  

###### Eliminar

&emsp; A solução elimina práticas estruturais presentes nas abordagens menos desenvolvidas:

- Eliminação de decisões sem função objetivo explícita (relacionado a Retorno ajustado ao risco);  
- Eliminação de concessão de crédito sem restrição formal de capacidade de pagamento (Capacidade de pagamento);  
- Eliminação de decisões não documentadas ou não comparáveis (Transparência e Consistência);  
- Eliminação da ausência de base quantitativa para validação entre áreas (Consistência e Transparência).  

###### Aumentar

&emsp; A solução eleva o desempenho em atributos críticos:

- Aumento do controle explícito de risco (Controle de risco);  
- Aumento da consistência e padronização das decisões (Consistência da decisão);  
- Aumento da transparência comparativa entre estratégias (Transparência);  
- Aumento da adequação entre limite e perfil do cliente (Assertividade do limite e Capacidade de pagamento);  
- Aumento da eficiência da carteira (Retorno ajustado ao risco).  

###### Criar

&emsp; A solução introduz novos elementos de valor não presentes nas alternativas:

- Criação de uma função objetivo explícita risco–retorno (Retorno ajustado ao risco);  
- Criação de uma camada estruturada de validação entre áreas (Transparência e Consistência);  
- Criação de simulação de cenários como ferramenta decisória (Escalabilidade e Transparência);  
- Criação de integração formal de múltiplas variáveis em um único modelo (Personalização e Controle de risco);  
- Criação de comparação direta com baseline operacional (Transparência).  

###### Diferenciação da solução

&emsp; A solução proposta não se limita a melhorar incrementalmente os atributos existentes, mas altera estruturalmente a curva de valor em dimensões críticas.

&emsp; O principal deslocamento ocorre em:

- **Retorno ajustado ao risco (1 → 2 → 5)**: introdução de função objetivo explícita, inexistente nas alternativas;  
- **Personalização (1 → 3 → 5)**: evolução de decisão genérica para otimização por cliente ou cluster;  
- **Consistência da decisão (2 → 4 → 5)**: eliminação de variabilidade não controlada e introdução de coerência global via modelo;  

&emsp; Além disso, a solução cria um novo eixo de valor:

- **Comparabilidade e validação estruturada de políticas**, inexistente nas abordagens tradicionais.

&emsp; Dessa forma, a proposta não apenas compete nos mesmos atributos, mas redefine o espaço de decisão ao tornar explícitos os trade-offs entre risco, retorno e volume, criando um posicionamento diferenciado em relação às alternativas analisadas.

## 2. Matriz de risco

&emsp; A matriz de risco foi construída para identificar, classificar e interpretar os principais fatores que podem comprometer a efetividade da solução proposta. No contexto deste projeto, essa análise é especialmente relevante porque a definição de limites de crédito é uma atividade sensível, com impacto direto sobre a rentabilidade da carteira, o risco de inadimplência e a aderência às políticas internas do banco. Além de mapear ameaças, a matriz também permite evidenciar oportunidades associadas ao uso de uma abordagem quantitativa e otimizada no processo de concessão, apoiando a priorização de esforços, orientando ajustes de modelagem e ampliando a robustez da solução para aplicação em ambiente real.

&emsp; A classificação dos riscos foi realizada a partir da combinação entre probabilidade de ocorrência e impacto esperado no projeto ou no negócio, com base em uma escala qualitativa convertida em valores numéricos de 1 a 5. Na probabilidade, o valor 1 representa eventos muito improváveis e o valor 5 representa eventos muito prováveis; no impacto, o valor 1 indica efeito mínimo sobre a solução e o valor 5 indica efeito severo, com potencial para comprometer a aplicabilidade do modelo ou gerar consequências relevantes para o negócio. A classificação final foi definida pelo produto entre probabilidade e impacto, organizado nas seguintes faixas: baixo para resultados entre 1 e 6, médio para resultados entre 7 e 12, alto para resultados entre 13 e 20, e crítico para resultados entre 21 e 25.

### 2.1. Representação visual da matriz

<div align="center">
  <sub>Figura X - Representação Visual da Matriz de Risco</sub>
  <img src="../assets/entendimento_negocio/matriz.png" alt="Matriz de Risco">
  <sub>Fonte - Elaborado pelos autores (2026)</sub>
</div>

### 2.2. Identificação dos riscos

<div align="center">
<sub>Tabela X - Identificação dos Riscos</sub>
</div>

| **#** | **Risco** | **Causa** | **Impacto** | **P** | **I** | **Classificação** | **Justificativa** |
| :---: | :-------- | :-------- | :---------- | :---: | :---: | :---------------: | :---------------- |
| 1 | Formulação incorreta da rentabilidade | Simplificação da receita, como o uso isolado da receita transacional | Decisões financeiras distorcidas | 4 | 4 | Crítico | Nem todas as fontes de receita são consideradas no modelo |
| 2 | Representação inadequada da perda esperada | Uso direto da probabilidade padrão | Subestimação do risco | 3 | 5 | Alto | A PD isolada não captura completamente o comportamento de perda |
| 3 | Incompatibilidade com políticas do banco | Restrições incompletas ou mal formalizadas | Solução inviável | 5 | 5 | Crítico | Regras reais de concessão podem não estar totalmente modeladas |
| 4 | Má modelagem da relação entre limite e risco | Aproximação linear de uma relação complexa | Decisões incorretas | 5 | 3 | Alto | A relação real entre limite concedido e risco é não linear |
| 5 | Uso incorreto da capacidade de pagamento | Indicador imperfeito do comportamento financeiro | Alavancagem incorreta | 4 | 5 | Alto | A variável utilizada pode não refletir a realidade do cliente |
| 6 | Modelo não considera dinâmica temporal | Formulação estática do problema | Decisões desatualizadas | 5 | 2 | Médio | O crédito é dinâmico e o comportamento da carteira muda no tempo |
| 7 | Viés na distribuição de limites | Otimização favorece determinados perfis | Distorção da carteira | 3 | 3 | Médio | Pode gerar concentração excessiva em grupos específicos |
| 8 | Problema de escalabilidade | Complexidade computacional elevada | Não aplicável em produção | 2 | 3 | Baixo | A solução pode ter dificuldade para operar em larga escala |
| 9 | Dificuldade de integração técnica | Dependência de sistemas legados, APIs internas e requisitos de arquitetura | Atraso ou inviabilização da implantação | 5 | 4 | Alto | A solução pode exigir adaptações técnicas complexas para se conectar ao ambiente operacional do banco |
| 10 | Desalinhamento com métricas do banco | Uso de métricas diferentes das praticadas internamente | Avaliação incorreta | 2 | 5 | Médio | O banco pode operar com múltiplos indicadores e critérios próprios |
| 11 | Baixa explicabilidade da solução | Critérios matemáticos pouco transparentes para áreas de negócio | Resistência à adoção | 4 | 2 | Médio | Uma solução pouco explicável tende a gerar baixa confiança e dificuldade de validação interna |
| 12 | Problemas de governança e qualidade de dados | Bases incompletas, inconsistentes ou mal documentadas | Decisões enviesadas ou instáveis | 4 | 3 | Médio | A solução depende diretamente da qualidade dos dados para produzir recomendações confiáveis |

### 2.3. Análise dos principais riscos

&emsp; Os riscos mais críticos identificados estão relacionados à aderência ao negócio, à viabilidade de implantação e à confiabilidade dos dados utilizados pela solução. Mesmo uma formulação matematicamente consistente pode se tornar inviável caso não incorpore adequadamente as políticas internas do banco, as regras operacionais da concessão e os critérios efetivamente usados no processo decisório. Nesse sentido, destacam-se a incompatibilidade com políticas do banco, que compromete a aderência da solução às regras reais de crédito, a dificuldade de integração técnica com sistemas internos, que pode atrasar ou impedir a implantação, e os problemas de governança e qualidade de dados, que afetam diretamente a confiabilidade do modelo. Além disso, a baixa explicabilidade da solução pode dificultar sua aceitação pelas áreas de negócio, risco e compliance, reduzindo a probabilidade de implementação mesmo diante de resultados tecnicamente promissores.

### 2.4. Oportunidades

&emsp; Apesar dos riscos identificados, a solução também apresenta oportunidades relevantes para o parceiro, tanto do ponto de vista operacional quanto estratégico. A adoção de um modelo de otimização voltado à definição de limites de crédito pode contribuir para decisões mais consistentes, maior padronização e melhor equilíbrio entre risco e retorno.

<div align="center">
<sub>Tabela X - Oportunidades da Solução</sub>
</div>

| **#** | **Oportunidade** | **Benefício esperado** | **P** | **I** | **Classificação** | **Justificativa** |
| :---: | :--------------- | :--------------------- | :---: | :---: | :---------------: | :---------------- |
| 1 | Melhoria na precisão da concessão de crédito | Definições de limite mais aderentes ao perfil do cliente | 4 | 4 | Crítico | O uso de critérios quantitativos tende a tornar a decisão mais consistente e gerar benefício relevante para a qualidade da concessão |
| 2 | Aumento da rentabilidade ajustada ao risco | Melhor equilíbrio entre retorno financeiro e exposição à inadimplência | 5 | 5 | Crítico | A otimização permite incorporar simultaneamente objetivos de retorno e controle de risco, com alto potencial de impacto econômico |
| 3 | Padronização da tomada de decisão | Redução de variações excessivas entre análises semelhantes | 4 | 5 | Alto | A aplicação de um modelo estruturado reduz dispersões de critério e fortalece a consistência operacional |
| 4 | Maior transparência e auditabilidade das decisões de crédito | Facilidade para justificar, revisar e acompanhar os critérios utilizados | 3 | 4 | Médio | Regras explícitas e critérios formais tornam o processo mais rastreável, auditável e alinhado à governança |
| 5 | Maior escalabilidade do processo de aprovação | Capacidade de operar em maior volume com eficiência | 5 | 3 | Alto | Soluções automatizadas e analíticas favorecem decisões rápidas e replicáveis em larga escala |

## 3. Canvas da Proposta de Valor

&emsp; O Value Proposition Canvas é uma ferramenta estratégica que permite estruturar o alinhamento entre as necessidades do cliente e a proposta de valor da solução (OSTERWALDER; PIGNEUR; SMITH, 2014). No contexto deste projeto, o cliente analisado não é o the financial partner de forma genérica, mas os usuários internos diretamente responsáveis pela definição e validação da política de crédito — especificamente os times de Políticas de Crédito, Data Science e Estratégia. Embora o correntista seja o cliente final impactado, a análise foca no usuário direto da solução, que opera, valida e ajusta as decisões de concessão.

&emsp; A análise busca compreender como a solução proposta complementa os processos já existentes, introduzindo uma camada adicional de decisão estruturada, interpretável e baseada em otimização, capaz de apoiar validação, comparação e análise de trade-offs entre risco e retorno. Nesse contexto, a proposta não substitui os modelos atuais, mas atua como mecanismo de apoio à decisão — permitindo simulação de cenários, validação cruzada e análise explícita entre risco e retorno.

<div align="center">
  <sub>Figura X - Value Proposition Canvas</sub>
  <img src="../assets/entendimento_negocio/canvas.png" alt="Canvas">
  <sub>Fonte - Elaborado pelos autores (2026)</sub>
</div>

### Perfil do Cliente

#### Tarefas do Cliente

**Tarefas Operacionais:**

- Definir limites pré-aprovados de crédito por cliente;  
- Avaliar risco de inadimplência a partir de score_interno e scores de bureau;  
- Analisar capacidade de pagamento líquida (delta_capacidade_pagamento), deduzindo saldos a vencer em 30 dias;  
- Aplicar regras de elegibilidade (flag_filtros);  
- Validar decisões de concessão (double check entre Políticas de Crédito e Data Science);  
- Monitorar indicadores de inadimplência física e financeira;  
- Acompanhar métricas de utilização do crédito (target de 70–80%).  

**Tarefas Táticas:**

- Balancear risco e retorno da carteira;  
- Definir regras de alavancagem por perfil de cliente;  
- Ajustar parâmetros de concessão (ex: teto de limite até R$ 25.000);  
- Controlar volume de crédito ofertado;  
- Maximizar conversão (score_propensao_contrato);  
- Garantir aderência às políticas internas.  

**Tarefas Estratégicas:**

- Maximizar rentabilidade da carteira (interchange ~1,75%);  
- Controlar inadimplência em níveis aceitáveis;  
- Expandir crédito com responsabilidade;  
- Garantir consistência e escalabilidade da política de crédito;  
- Sustentar governança e rastreabilidade das decisões.  


#### Dores

- Dificuldade em equilibrar simultaneamente risco, retorno e volume de crédito;  
- Limites desalinhados com a capacidade de pagamento;  
- Oferta para clientes com baixa propensão de contratação;  
- Subutilização do crédito concedido;  
- Dificuldade em integrar simultaneamente múltiplas variáveis (PD, capacidade, propensão, regras);  
- Variabilidade entre decisões e analistas;  
- Ausência de base quantitativa estruturada para suportar validações entre áreas;  
- Baixa transparência comparativa entre estratégias de concessão;  
- Perda de receita por subalocação de limites;  
- Aumento da inadimplência por decisões não otimizadas.  


#### Ganhos

- Redução do tempo de análise;  
- Maior consistência entre decisões;  
- Melhor alinhamento limite–capacidade;  
- Melhor balanceamento risco-retorno;  
- Aumento da eficiência na alocação de crédito;  
- Transparência na comparação de estratégias;  
- Capacidade de simulação de cenários;  
- Base estruturada para melhoria contínua.  

**Ganhos Mensuráveis:**

- Redução da inadimplência:  
  - Física: over30mob3 / concedidos;  
  - Financeira: média ponderada por limite;  

- Receita esperada:  
  Receita ≈ 0,75 × 0,0175 × Limite  

- Aumento da utilização (70–80%);  
- Aumento da conversão;  
- Redução da variabilidade decisória;  
- Comparação direta com baseline;  

**Critérios de sucesso:**

- Testes de sanidade conceitual;  
- Respeito às restrições de risco e capacidade;  
- Comparação objetiva com baseline.  


### Proposta de Valor

#### Produtos e Serviços

- Modelo de otimização linear para definição de limites;  

- Motor de decisão que:  
  - seleciona clientes elegíveis (com possibilidade de não concessão);  
  - define limites ótimos por cliente ou cluster;  
  - opera com segmentação mínima de 100 clusters;  
  - respeita múltiplas restrições simultaneamente;  

- Interface (dashboard) com:  
  - simulação de cenários;  
  - ajuste de parâmetros;  
  - visualização risco vs retorno;  

- Integração com dados de:  
  - score_interno;  
  - scores de bureau;  
  - delta_capacidade_pagamento;  
  - score_propensao_contrato;  

- Limites máximos dinâmicos por perfil;  

- Output explicável, permitindo interpretação econômica da decisão por meio de:  
  - decomposição da função objetivo (risco vs retorno);  
  - análise de sensibilidade;  
  - preços sombra (shadow prices) das restrições;  
  - comparação direta com baseline operacional.  


#### Aliviadores de Dores

- Integração estruturada de múltiplas variáveis em uma única decisão;  
- Balanceamento explícito entre risco, retorno e volume;  
- Limites alinhados à capacidade líquida real;  
- Incorporação da propensão de contratação na decisão;  
- Redução da subutilização do crédito;  
- Padronização da tomada de decisão;  
- Base quantitativa para validação entre áreas;  
- Comparação objetiva entre estratégias;  
- Possibilidade de não concessão como decisão ótima;  
- Redução sistemática de decisões subótimas recorrentes.  


#### Criadores de Ganho

- Otimização explícita da fronteira risco-retorno da carteira;  
- Ajuste dinâmico de alavancagem por perfil de risco (maior exposição para baixo risco e restrição para alto risco);  
- Melhoria da eficiência marginal da carteira por cluster de risco;  
- Redução do capital alocado ineficientemente;  
- Aprendizado estruturado de política via simulação de cenários;  
- Calibração mais precisa de parâmetros de concessão;  
- Maior previsibilidade da performance da carteira;  
- Suporte quantitativo à revisão periódica de políticas;  
- Aumento da robustez na tomada de decisão sob múltiplas restrições.  


### Mapeamento: Dor → Aliviador → Ganho

- **Dificuldade em equilibrar risco, retorno e volume**  
  → Otimização com função objetivo multi-critério  
  → Melhor balanceamento quantitativo da carteira  

- **Variabilidade entre decisões**  
  → Padronização via modelo  
  → Maior consistência operacional e auditabilidade  

- **Dificuldade em integrar múltiplas variáveis**  
  → Motor unificado de decisão  
  → Melhor qualidade e robustez das decisões  

- **Subutilização do crédito**  
  → Otimização da alocação  
  → Aumento da eficiência e receita da carteira  

- **Limites desalinhados à capacidade**  
  → Uso de delta_capacidade_pagamento  
  → Redução de inadimplência e melhor adequação ao cliente  

- **Falta de transparência comparativa**  
  → Output explicável + baseline  
  → Melhor governança e validação entre áreas  

- **Decisões sem base quantitativa estruturada**  
  → Modelo formal de otimização  
  → Tomada de decisão orientada por evidência  


### Contribuição Direta da Solução

- Redução de inadimplência e exposição ao risco;  
- Recomendações objetivas e comparáveis;  
- Estruturação do processo de definição de limites;  
- Aumento da rastreabilidade e governança;  
- Suporte quantitativo à decisão estratégica.  


### Impactos Organizacionais

**Dimensões Internas**

- Eficiência operacional;  
- Padronização;  
- Redução de variabilidade;  
- Governança e rastreabilidade;  
- Capacidade analítica.  

**Dimensões Externas**

- Crédito mais responsável;  
- Redução de superendividamento;  
- Melhor experiência do cliente;  
- Fortalecimento da estratégia digital.  


### Síntese do Encaixe

&emsp; O encaixe ocorre na medida em que a solução estrutura a definição de limites de crédito em um ambiente com múltiplas variáveis e restrições.

&emsp; Ao integrar score_interno, delta_capacidade_pagamento e score_propensao_contrato em um modelo de otimização com função objetivo multi-critério, a solução permite ajustar dinamicamente a alavancagem por perfil de risco, tornando explícito o trade-off entre retorno, risco e volume.

&emsp; Com isso, o processo passa a ser comparável, simulável e validável, reduzindo ineficiências, melhorando a alocação de crédito e aumentando a consistência e transparência — complementando, e não substituindo, os modelos existentes.

## 4. Análise Financeira do Projeto

&emsp; Esta seção apresenta a análise financeira preliminar da solução proposta, com o objetivo de demonstrar sua viabilidade econômica em um horizonte de 1 (um) ano. A análise cobre o investimento inicial necessário para implementar a solução, os custos operacionais recorrentes, os benefícios econômicos estimados — expressos como ganhos incrementais de receita e redução de perdas por inadimplência — e o cálculo do ROI (Return on Investment), que sintetiza a relação entre retorno gerado e capital investido.

&emsp; Como o TAPI não apresenta orçamento fechado para esta iniciativa, todos os valores monetários utilizados são premissas justificadas, explicitamente declaradas ao longo do texto. Os números adotados foram construídos a partir da lógica do negócio definida pelo parceiro, de referências de mercado para projetos similares e de dados públicos do setor bancário brasileiro, garantindo coerência e rastreabilidade às estimativas apresentadas.

### 4.1 Premissas da Análise

&emsp; A modelagem considera exclusivamente os **efeitos incrementais** da solução, isto é, o impacto adicional gerado pela otimização da concessão de limites de crédito sobre a carteira existente — e não a receita total do banco.

&emsp; A função objetivo do projeto, informada pelo the financial partner no kick-off<sup>4</sup>, consiste na maximização da receita associada ao uso do cartão, dada pelos seguintes parâmetros:

- **Taxa média de utilização do limite:** 75% (faixa entre 70% e 80%)<sup>1</sup>
- **Taxa de interchange:** 1,75%<sup>2</sup>

&emsp; Assim, a receita esperada por cliente é proporcional a: `Limite concedido × 75% × 1,75%`<sup>1,2</sup>

&emsp; Além disso, a solução incorpora explicitamente o risco de crédito, modelado a partir da probabilidade de inadimplência (PD) derivada do `score_interno`, bem como métricas observáveis como `over30mob3`<sup>4</sup>, que permitem estimar a inadimplência física (proporção de clientes inadimplentes) e a inadimplência financeira (perda ponderada pelo valor concedido).

&emsp; Outras restrições operacionais relevantes, igualmente informadas pelo the financial partner no kick-off<sup>4</sup>:

- Limite máximo de crédito: R$ 25.000<sup>3</sup>
- Limite dinâmico em função da variável `delta_capacidade_pagamento`
- Concessão condicionada à propensão de contratação (`score_propensao_contrato`)
- Clientes com `flag_filtro` ativo são excluídos da análise

&emsp; Desse modo, a solução impacta economicamente o parceiro por meio de: (i) maior eficiência na alocação de limites; (ii) aumento da conversão e ativação de crédito; e (iii) redução de perdas por inadimplência.

---

### 4.2 Investimento Inicial

&emsp; O investimento inicial corresponde aos custos de desenvolvimento e implementação da solução no ambiente do banco. Os valores abaixo são **premissas estimadas**<sup>5</sup> com base em referências de mercado para projetos de ciência de dados em instituições financeiras de médio porte.

<div align="center">
<sub>Tabela X – Investimento Inicial da Solução</sub>
</div>

| **Componente**                   | **Valor (R$)** | **Fonte**                            |
| :------------------------------- | -------------: | :----------------------------------- |
| Desenvolvimento do modelo        |      150.000   | Robert Half (2025)                   |
| Integração com sistemas          |       60.000   | FEBRABAN Tec. Bancária (2024)        |
| Testes e validação               |       30.000   | Robert Half (2025)                   |
| Governança e segurança de dados  |       20.000   | FEBRABAN LGPD / SARB 025 (2021)      |
| Implantação assistida            |       20.000   | FEBRABAN Tec. Bancária (2024)        |
| **Total investimento inicial**   |  **280.000**   | —                                    |

<div align="center">
<sub>Fonte: Elaborado pelos autores (2026)</sub>
</div>

---

### 4.3 Custos Operacionais Anuais

&emsp; Os custos operacionais correspondem às despesas recorrentes para manter a solução em funcionamento ao longo do primeiro ano. Os valores são **premissas estimadas**<sup>5</sup> com base em referências de mercado para manutenção de modelos analíticos em ambiente bancário.

<div align="center">
<sub>Tabela X – Custos Operacionais Anuais</sub>
</div>

| **Componente**                   | **Valor (R$)** | **Fonte**                            |
| :------------------------------- | -------------: | :----------------------------------- |
| Monitoramento do modelo          |       60.000   | Robert Half (2025)                   |
| Infraestrutura computacional     |       40.000   | Azure Calculadora de Preços (2025)   |
| Ajustes periódicos               |       30.000   | Robert Half (2025)                   |
| Suporte analítico                |       20.000   | Robert Half (2025)                   |
| **Total custos anuais**          |  **150.000**   | —                                    |

<div align="center">
<sub>Fonte: Elaborado pelos autores (2026)</sub>
</div>

---

### 4.4 Benefícios Econômicos Estimados

&emsp; A geração de valor da solução ocorre por duas dimensões: **(i) receita incremental de interchange**, pela melhora na alocação de limites para clientes com capacidade de pagamento subutilizada; e **(ii) redução de perdas por inadimplência**, pelo ajuste de limites de clientes sobre-limitados no segmento de maior risco. Ambos os benefícios são calculados a partir de premissas concretas sobre o número de clientes impactados e o valor médio de ajuste de limite<sup>9</sup>, aplicadas diretamente à fórmula de receita informada pelo the financial partner no kick-off<sup>1,2,4</sup>.

**Benefício 1 — Receita incremental de interchange**

&emsp; **Premissa:** o modelo identifica **10% da carteira** (100.000 clientes<sup>6,9</sup>) com limites abaixo do valor ótimo calculado a partir da `delta_capacidade_pagamento`<sup>4</sup>, e eleva o limite desses clientes em **R$ 250 em média**<sup>9</sup>.

> 100.000 × R$ 250 × 75%<sup>1</sup> × 1,75%<sup>2</sup> = **R$ 328.125 ≈ R$ 328.000/ano**

**Benefício 2 — Redução de perdas por inadimplência**

&emsp; **Premissa:** o modelo identifica **3% do decil de maior risco** (3.000 clientes de um total estimado de 100.000<sup>6,9</sup>) com exposição acima da capacidade real de pagamento, e reduz o limite desses clientes em **R$ 900 em média**<sup>9</sup> (de R$ 1.800<sup>7</sup> para R$ 900). A taxa de inadimplência aplicada é de 5,6%<sup>8</sup>.

> 3.000 × R$ 900 × 5,6%<sup>8</sup> = **R$ 151.200 ≈ R$ 151.000/ano** em perdas evitadas

---

### 4.5 Cálculo do ROI

**Benefício total bruto:**
> R$ 328.000 + R$ 151.000 = **R$ 479.000**

**Benefício líquido (descontados os custos operacionais anuais):**
> R$ 479.000 − R$ 150.000<sup>5</sup> = **R$ 329.000**

**Cálculo do ROI:**
> ROI = (Benefício líquido / Investimento inicial) × 100
> ROI = (R$ 329.000 / R$ 280.000<sup>5</sup>) × 100 = **≈ 118%**

---

### 4.6 Interpretação dos Resultados

&emsp; O ROI de aproximadamente 118% indica que o projeto é **economicamente viável**: o benefício líquido gerado no primeiro ano (R$ 329.000) supera o valor do investimento inicial (R$ 280.000), o que significa que a solução paga seu custo de implementação ainda no primeiro ano de operação, com geração adicional de valor de R$ 49.000.

&emsp; Esse resultado é conservador por construção: o benefício de receita considera apenas **10% dos clientes** como sub-limitados — parcela plausível para uma carteira nunca submetida a otimização algorítmica de limites —, e a redução de perdas incide sobre apenas **3% do decil de maior risco**<sup>9</sup>. Ambas as premissas representam o impacto mínimo esperado de um modelo que utiliza diretamente a PD e a `delta_capacidade_pagamento`<sup>4</sup> como critérios de ajuste.

&emsp; Adicionalmente, os benefícios são recorrentes: nos anos seguintes, o retorno de R$ 329.000 se mantém sem o custo do investimento inicial, elevando significativamente o ROI acumulado. A análise também não considera benefícios secundários como redução de provisões contábeis e melhora em indicadores regulatórios, que agregariam valor adicional.

&emsp; **Nota metodológica:** esta análise trata o investimento inicial como integralmente amortizado no primeiro ano, simplificação aceitável para fins de avaliação prévia de viabilidade. Em uma análise financeira completa, recomenda-se complementar com VPL (Valor Presente Líquido) e TIR (Taxa Interna de Retorno) ao longo de um horizonte multi-anual.

---

### 4.7 Conclusão

&emsp; A análise financeira demonstra que a solução proposta apresenta retorno positivo já no primeiro ano de operação, com ROI de aproximadamente 118%. O benefício líquido de R$ 329.000 supera o investimento inicial de R$ 280.000, confirmando que o projeto cobre seu custo de implementação dentro do próprio primeiro ano. A viabilidade do resultado decorre de premissas conservadoras e rastreáveis — impacto restrito a 10% da carteira na dimensão de receita e a 3% do decil de maior risco na dimensão de perdas —, o que torna a estimativa robusta mesmo sob desempenho moderado do modelo. O alinhamento direto com a função objetivo definida pelo parceiro no kick-off<sup>4</sup> — maximização da receita de interchange ajustada ao risco — confirma que o projeto é **economicamente viável e operacionalmente consistente**, com potencial de geração de valor crescente nos anos subsequentes.

---

### 4.8 Notas

**[1]** Taxa média de utilização do limite de crédito (faixa de 70% a 80%, valor central de 75% adotado na modelagem). Informado pelo the financial partner no kick-off do projeto.

**[2]** Taxa de interchange de 1,75% sobre o volume transacionado no cartão de crédito. Informada pelo the financial partner no kick-off do projeto. Compatível com as taxas de intercâmbio para cartões de crédito em operações de crédito massificado divulgadas pela ABECS (2023).

**[3]** Limite máximo de crédito de R$ 25.000 por cliente. Definido e informado pelo the financial partner no kick-off do projeto.

**[4]** Variáveis operacionais (`score_interno`, `over30mob3`, `delta_capacidade_pagamento`, `score_propensao_contrato` e `flag_filtro`) e função objetivo de maximização da receita de interchange. Informados pelo the financial partner no kick-off do projeto.

**[5]** Custos de mão de obra (desenvolvimento, testes, monitoramento, ajustes e suporte analítico) derivados das faixas salariais para profissionais de dados publicadas por Robert Half (2025). Custos de integração de sistemas e implantação assistida referenciados na FEBRABAN Pesquisa de Tecnologia Bancária (2024). Governança e segurança de dados balizados pela FEBRABAN LGPD / Norma SARB 025/21. Infraestrutura computacional estimada com base na Calculadora de Preços Microsoft Azure (2025).

**[6]** Carteira hipotética de 1.000.000 de clientes e decil de maior risco de 100.000 clientes. Estimativa dos autores, compatível com a escala de operações do the financial partner no segmento de crédito massificado para pessoa física.

**[7]** Limite médio de R$ 1.800 por cliente. Estimativa dos autores, compatível com os dados de concessão de cartão de crédito para pessoa física no segmento de bancos de crédito massificado divulgados pelo Banco Central do Brasil (BCB, Nota de Crédito — Pessoas Físicas, 2023).

**[8]** Taxa de inadimplência financeira de 5,6%, estimativa pontual dentro da faixa de 5% a 8% reportada para cartão de crédito em segmentos massificados de pessoa física (acima de 30 dias de atraso). Banco Central do Brasil, Relatório de Economia Bancária, 2023.

**[9]** Premissas dos autores para dimensionamento do impacto do modelo, declaradas como hipóteses de viabilidade na ausência de dados sobre a política vigente de concessão do banco: **(a) 10% da carteira** como proporção de clientes sub-limitados — parcela plausível para uma carteira nunca submetida a otimização algorítmica de limites; **(b) +R$ 250** como ajuste médio de limite para esses clientes — equivalente a aproximadamente 14% do limite médio de R$ 1.800<sup>7</sup>, incremento modesto e compatível com revisão baseada em capacidade de pagamento; **(c) 3% do decil de maior risco** como proporção de clientes sobre-limitados — parcela mínima do segmento mais crítico; **(d) −R$ 900** como redução média de limite — equivalente a 50% do limite médio<sup>7</sup>, aplicável a clientes com PD elevada identificados pelo `score_interno`<sup>4</sup>.

---

## 5. Referências

&emsp; ROBERT HALF. **Guia Salarial 2025**. São Paulo: Robert Half, 2025. Faixas salariais para profissionais de tecnologia e dados no Brasil, incluindo cientistas de dados e engenheiros de machine learning. Disponível em: https://www.roberthalf.com/br/pt/insights/guia-salarial. Acesso em: abr. 2026.

&emsp; FEBRABAN — FEDERAÇÃO BRASILEIRA DE BANCOS. **Pesquisa FEBRABAN de Tecnologia Bancária 2024**. São Paulo: FEBRABAN, 2024. Inclui dados de investimento em TI, projetos de integração e implantação de soluções analíticas no setor bancário brasileiro. Disponível em: https://cmsarquivos.febraban.org.br/Arquivos/documentos/PDF/Pesquisa%20Febraban%20de%20Tecnologia%20Banc%C3%A1ria%202024.pdf. Acesso em: abr. 2026.

&emsp; FEBRABAN — FEDERAÇÃO BRASILEIRA DE BANCOS. **Guia Prático LGPD para o Setor Bancário / Norma SARB 025/21**. São Paulo: FEBRABAN, 2021. Orienta requisitos de governança de dados e segurança da informação para instituições financeiras no contexto da Lei Geral de Proteção de Dados. Disponível em: https://portal.febraban.org.br/noticia/3384/pt-br. Acesso em: abr. 2026.

&emsp; MICROSOFT AZURE. **Calculadora de Preços Azure**. 2025. Ferramenta de estimativa de custos de infraestrutura em nuvem para cargas de trabalho de machine learning e analytics. Disponível em: https://azure.microsoft.com/pt-br/pricing/calculator/. Acesso em: abr. 2026.

&emsp; BANCO CENTRAL DO BRASIL. **Nota de Crédito — Pessoas Físicas**. Brasília: BCB, 2023. Publicação mensal com dados de concessão, estoque e taxas de crédito para pessoas físicas. Disponível em: https://www.bcb.gov.br/estatisticas/notacredito. Acesso em: abr. 2026.

&emsp; BANCO CENTRAL DO BRASIL. **Relatório de Economia Bancária**. Brasília: BCB, 2023. Inclui dados de inadimplência por modalidade de crédito, segmento e prazo de atraso. Disponível em: https://www.bcb.gov.br/publicacoes/relatorioeconomiabancaria. Acesso em: abr. 2026.

&emsp; BANCO CENTRAL DO BRASIL. **Relatório de Estabilidade Financeira**. Brasília: BCB, 2023. Disponível em: https://www.bcb.gov.br/publicacoes/ref. Acesso em: abr. 2026.

&emsp; ASSOCIAÇÃO BRASILEIRA DAS EMPRESAS DE CARTÕES DE CRÉDITO E SERVIÇOS (ABECS). **Indicadores de mercado de cartões**. São Paulo: ABECS, 2023. Inclui dados sobre volume transacionado, taxas de intercâmbio e comportamento do mercado de cartões de crédito no Brasil. Disponível em: https://www.abecs.org.br. Acesso em: abr. 2026.

&emsp; OSTERWALDER, Alexander; PIGNEUR, Yves; SMITH, Alan. Value Proposition Design: How to Create Products and Services Customers Want. Hoboken: Wiley, 2014.

&emsp; KIM, W. Chan; MAUBORGNE, Renée. A estratégia do oceano azul: como criar novos mercados e tornar a concorrência irrelevante. Rio de Janeiro: Elsevier, 2005.

