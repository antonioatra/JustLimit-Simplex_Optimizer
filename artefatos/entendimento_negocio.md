# Entendimento do Negócio

&emsp; Este projeto propõe o desenvolvimento de uma solução orientada por dados para apoiar a definição de limites de crédito para clientes pessoa física do Banco Pan. A concessão de crédito é uma das decisões mais relevantes dentro da operação bancária, pois afeta diretamente a rentabilidade, o risco de inadimplência e a sustentabilidade da carteira. Nesse contexto, o uso de modelos quantitativos e técnicas de otimização torna-se essencial para tornar o processo mais consistente, escalável e alinhado à estratégia do parceiro.

&emsp; O projeto está inserido na indústria financeira, mais especificamente no segmento de crédito para pessoa física, um dos principais pilares de receita dos bancos brasileiros. Em um ambiente competitivo e regulado, decisões de crédito deixaram de depender apenas de avaliações manuais e passaram a exigir modelos analíticos, regras automatizadas e infraestrutura digital. O Banco Pan, parceiro do projeto e instituição controlada pelo BTG Pactual, possui forte atuação em crédito massificado e vem ampliando sua presença digital, consolidando-se como um agente estratégico no varejo bancário.

&emsp; Nesse cenário, a definição de limites de crédito precisa equilibrar retorno financeiro, controle de risco e adequação à capacidade de pagamento do cliente, respeitando restrições operacionais, regulatórias e estratégicas. Além disso, o setor financeiro brasileiro vem avançando rapidamente na digitalização dos processos de concessão e monitoramento de crédito, impulsionado pelo uso intensivo de dados e pela evolução dos modelos preditivos. Assim, soluções robustas, explicáveis e aderentes ao negócio tornam-se diferenciais competitivos relevantes para instituições como o Banco Pan.

## 1. Matriz de avaliação de valor - Oceano Azul
...ESCREVER AQUI...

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
&emsp; O Value Proposition Canvas é uma ferramenta estratégica que permite estruturar o alinhamento entre as necessidades do cliente e a proposta de valor da solução (OSTERWALDER; PIGNEUR; SMITH, 2014). No contexto deste projeto, o cliente não é o Banco Pan de forma genérica, mas os decisores internos responsáveis pela definição e validação da política de crédito — incluindo times de Políticas de Crédito, Data Science e Estratégia.

&emsp; A análise busca compreender como a solução proposta complementa os processos já existentes no banco, que utilizam modelos avançados (incluindo abordagens não lineares), introduzindo uma camada adicional de decisão estruturada, interpretável e baseada em otimização.

&emsp; Nesse contexto, a proposta não substitui os modelos atuais, mas atua como um mecanismo de apoio à decisão, permitindo validação cruzada, simulação de cenários e análise explícita do trade-off entre risco e retorno. Dessa forma, contribui para aumentar a robustez, a confiabilidade e a transparência das decisões de concessão de crédito.

<div align="center">
  <sub>Figura 3 - Value Proposition Canvas</sub>
  <img src="../assets/entendimento_negocio/canvas.png" alt="Value Proposition Canvas">
  <sub>Fonte - Elaborado pelos autores (2026)</sub>
</div>

### Perfil do Cliente

#### Tarefas do Cliente

&emsp; As tarefas podem ser organizadas em três dimensões:

##### Tarefas Operacionais:
- Definir limites pré-aprovados de crédito por cliente;

- Avaliar risco de inadimplência a partir de scores internos e externos;

- Analisar capacidade de pagamento (incluindo delta_capacidade_pagamento);

- Filtrar clientes inelegíveis (flag_filtro);

- Validar decisões de concessão (double check);

- Monitorar indicadores de inadimplência (física e financeira);

- Acompanhar métricas de utilização do crédito (target de 70–80%).

##### Tarefas Táticas:
- Balancear risco e retorno da carteira;

- Definir regras de alavancagem por perfil de cliente;

- Ajustar parâmetros de concessão (ex: teto de limite configurável, com referência de até R$25.000);

- Controlar volume total de crédito ofertado;

- Maximizar conversão (score_propensao_contrato);

- Garantir aderência às políticas internas.

##### Tarefas Estratégicas:
- Maximizar rentabilidade da carteira (ex: interchange ~1,75%);

- Controlar inadimplência em níveis aceitáveis;

- Expandir acesso ao crédito com responsabilidade;

- Garantir consistência e escalabilidade da política de crédito;

- Sustentar governança e rastreabilidade das decisões.


#### Dores

- Tomada de decisão parcialmente baseada em heurísticas e validações manuais;

- Dificuldade em equilibrar simultaneamente risco, retorno e volume de crédito;

- Falta de padronização entre diferentes decisões e analistas;

- Limites ofertados desalinhados com a capacidade de pagamento;

- Oferta de crédito para clientes com baixa propensão de contratação;

- Subutilização do crédito concedido (abaixo do target de 70–80%);

- Dificuldade em integrar múltiplas variáveis simultaneamente:

  - probabilidade de inadimplência (PD);

  - capacidade de pagamento;

  - propensão de contratação;

  - políticas de limite e alavancagem;

- Aumento da inadimplência física e financeira da carteira;

- Perda de receita por subalocação de limites;

- Elevada carga cognitiva no processo de decisão;

- Baixa explicabilidade e rastreabilidade das decisões;

- Necessidade recorrente de interpretação e explicação dos resultados dos modelos avançados pelo time de Data Science para o time de Políticas de Crédito, devido à complexidade e menor transparência das abordagens não lineares.

&emsp; Considerando que pequenas variações na concessão de crédito podem gerar impactos significativos na inadimplência e rentabilidade da carteira, decisões subótimas acumuladas resultam em perdas financeiras relevantes.


#### Ganhos

- Redução do tempo médio de decisão;

- Padronização e consistência da política de crédito;

- Melhor alinhamento entre limite e capacidade de pagamento;

- Melhor balanceamento entre risco e retorno;

- Aumento da eficiência na alocação de crédito;

- Maior transparência e explicabilidade das decisões;

- Capacidade de simular cenários e ajustar parâmetros dinamicamente;

- Base estruturada para melhoria contínua da política.

##### Ganhos Mensuráveis:
- Redução da inadimplência da carteira, medida por:

  - Inadimplência física: proporção de clientes com atraso (over30mob3) sobre os concedidos;

  - Inadimplência financeira: média ponderada do atraso (over30mob3) pelo valor concedido;

- Aumento da receita esperada por cliente:

  Receita ≈ 0,75 × 0,0175 × Limite;

- Aumento da taxa de utilização do crédito (aproximação de 70–80%);

- Aumento da taxa de conversão de clientes;

- Redução da variabilidade entre decisões operacionais;

- Possibilidade de comparação direta com a política atual (baseline), evidenciando ganhos incrementais em rentabilidade e redução de risco;

- Avaliação da solução baseada em:

  - testes de sanidade conceitual;

  - respeito às restrições de risco e capacidade;

  - comparação com a política atual (baseline).


### Proposta de Valor

#### Produtos e Serviços

- Modelo de otimização linear/inteira para definição de limites de crédito;

- Motor de decisão que:

  - seleciona clientes elegíveis;

  - define limites ótimos por cliente ou cluster;

- Interface (dashboard) com:

  - ajuste dinâmico de parâmetros (ex: teto de limite, restrições de risco);

  - execução do modelo;

  - visualização de impacto (risco vs retorno);

- Integração com dados de:

  - score interno e probabilidade de inadimplência;

  - múltiplas fontes de score para segmentação e análise;

  - capacidade de pagamento;

  - propensão de contratação;

  - histórico de comportamento;

- Incorporação da propensão de contratação (score_propensao_contrato) como fator de conversão esperada;

- Utilização da capacidade de pagamento líquida (delta_capacidade_pagamento), refletindo a disponibilidade real de crédito;

- Definição de limites máximos dinâmicos, podendo variar por perfil de cliente;

- Consideração de cenários onde a decisão ótima é não ofertar crédito;

- Output explicável, detalhando os critérios da decisão.

&emsp; A solução não substitui o decisor, mas qualifica e estrutura sua decisão com base em critérios quantitativos, permitindo análise de sensibilidade e exploração da fronteira eficiente risco-retorno.


#### Aliviadores de Dores

- Consolidação de todas as variáveis relevantes em um único modelo;

- Complementação de abordagens existentes com uma camada adicional de otimização matemática estruturada;

- Garantia de respeito simultâneo a múltiplas restrições:

  - risco;

  - capacidade de pagamento;

  - políticas de crédito;

- Capacidade de redefinir a elegibilidade de clientes, permitindo decisões de não oferta mesmo para perfis inicialmente elegíveis;

- Filtragem automática de clientes inelegíveis;

- Redução de inconsistência entre decisões;

- Diminuição da sobrecarga cognitiva;

- Aumento da rastreabilidade e justificativa técnica;

- Possibilidade de testar diferentes cenários de política de crédito de forma estruturada.


#### Criadores de Ganho

- Complementação de decisões baseadas em modelos avançados com uma abordagem estruturada, interpretável e orientada por otimização;

- Maximização da receita esperada com controle de risco;

- Uso eficiente de variáveis-chave:

  - probabilidade de inadimplência;

  - propensão de contratação;

  - capacidade de pagamento;

- Ajuste dinâmico de alavancagem por perfil de cliente, com maior exposição para clientes de menor risco e maior restrição para perfis mais arriscados;

- Análise da fronteira risco-retorno, permitindo identificar decisões eficientes sob diferentes níveis de tolerância a risco;

- Base para evolução futura do modelo;

- Aumento da robustez e escalabilidade da política de crédito, com possibilidade de aplicação em grandes volumes de clientes.


### Contribuição Direta da Solução

- **Redução de riscos:** controle da inadimplência e exposição da carteira;

- **Facilitação da decisão:** recomendações objetivas, explicáveis e comparáveis com a política atual;

- **Melhoria do desempenho operacional:** suporte estruturado à decisão por meio de validação cruzada e análise comparativa com políticas existentes;

- **Melhoria do desempenho gerencial:** maior controle, consistência, rastreabilidade e suporte à análise de cenários.


### Impactos Organizacionais

**Dimensões Internas**
- Eficiência operacional;

- Padronização do processo decisório;

- Redução de variabilidade entre analistas;

- Melhoria na governança da política de crédito;

- Capacidade de análise quantitativa de políticas (simulação e sensibilidade).

**Dimensões Externas**
- Inclusão financeira responsável;

- Redução do risco de superendividamento;

- Melhoria da experiência do cliente final;

- Fortalecimento da estratégia digital do banco.

### Síntese do Encaixe

&emsp; O encaixe entre o Perfil do Cliente e o Mapa de Valor ocorre na medida em que a solução ataca diretamente a principal vulnerabilidade identificada: a dificuldade de definir limites de crédito ótimos em um cenário com múltiplas variáveis, restrições e trade-offs entre risco e retorno.

&emsp; Ao estruturar a decisão por meio de um modelo de otimização que integra probabilidade de inadimplência, capacidade de pagamento e propensão de contratação, a solução complementa processos já suportados por modelos existentes, adicionando uma camada estruturada de análise, validação e comparação. Com isso, contribui para decisões mais consistentes, interpretáveis e robustas.


## 4. Análise Financeiro do Projeto
... ESCREVER AQUI...

## 5. Referências
OSTERWALDER, Alexander; PIGNEUR, Yves; SMITH, Alan. Value Proposition Design: How to Create Products and Services Customers Want. Hoboken: Wiley, 2014.