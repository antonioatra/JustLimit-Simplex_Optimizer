# Entendimento do Negócio

&emsp; Este projeto propõe o desenvolvimento de uma solução orientada por dados para apoiar a definição de limites de crédito para clientes pessoa física do Banco Pan. A concessão de crédito é uma das decisões mais relevantes dentro da operação bancária, pois afeta diretamente a rentabilidade, o risco de inadimplência e a sustentabilidade da carteira. Nesse contexto, o uso de modelos quantitativos e técnicas de otimização torna-se essencial para tornar o processo mais consistente, escalável e alinhado à estratégia do parceiro.

&emsp; O projeto está inserido na indústria financeira, mais especificamente no segmento de crédito para pessoa física, um dos principais pilares de receita dos bancos brasileiros. Em um ambiente competitivo e regulado, decisões de crédito deixaram de depender apenas de avaliações manuais e passaram a exigir modelos analíticos, regras automatizadas e infraestrutura digital. O Banco Pan, parceiro do projeto e instituição controlada pelo BTG Pactual, possui forte atuação em crédito massificado e vem ampliando sua presença digital, consolidando-se como um agente estratégico no varejo bancário.

&emsp; Nesse cenário, a definição de limites de crédito precisa equilibrar retorno financeiro, controle de risco e adequação à capacidade de pagamento do cliente, respeitando restrições operacionais, regulatórias e estratégicas. Além disso, o setor financeiro brasileiro vem avançando rapidamente na digitalização dos processos de concessão e monitoramento de crédito, impulsionado pelo uso intensivo de dados e pela evolução dos modelos preditivos. Assim, soluções robustas, explicáveis e aderentes ao negócio tornam-se diferenciais competitivos relevantes para instituições como o Banco Pan.

## 1. Matriz de avaliação de valor - Oceano Azul

&emsp;  A matriz de avaliação de valor é uma ferramenta da estratégia do Oceano Azul, desenvolvida por W. Chan Kim e Renée Mauborgne, utilizada para comparar uma solução com outras alternativas existentes no mercado. Ela permite visualizar quais atributos são mais valorizados pelos usuários e como cada proposta entrega valor em relação a esses aspectos. Em vez de competir apenas aprimorando os mesmos pontos já disputados por todos, a matriz possibilita identificar oportunidades para reduzir, eliminar, elevar ou criar fatores de valor, buscando um posicionamento mais claro e diferenciado.

###### Comparação

&emsp; Para a construção da matriz, foram comparadas três alternativas: *prática tradicional*, *regras fixas* e *solução proposta*. As duas primeiras representam abordagens já existentes no contexto interno do Banco PAN, enquanto a solução proposta busca aprimorar essas práticas por meio de uma abordagem mais estruturada e otimizada.

&emsp; A prática tradicional corresponde a uma abordagem empírica, na qual as decisões são baseadas em regras heurísticas e no julgamento analítico manual, sem uma função objetivo formalizada. Esse método apresenta alto grau de subjetividade e pode ser difícil de escalar. Já as regras fixas consistem no mapeamento de faixas de score para faixas de limite previamente definidas. Embora essa abordagem seja mais sistemática, ela não considera múltiplas variáveis simultaneamente nem otimiza o retorno da carteira. Por sua vez, a solução proposta utiliza um modelo de programação linear que maximiza o retorno esperado da carteira, respeitando restrições de inadimplência física e financeira, capacidade de pagamento, limite mínimo de R$ 200,00 e valores múltiplos de R$ 50,00.

###### Atributos

&emsp; Os atributos escolhidos para a matriz foram: assertividade do limite, controle de risco, personalização, transparência, escalabilidade, retorno ajustado ao risco, capacidade de pagamento e consistência da decisão. A assertividade do limite foi selecionada porque o objetivo é oferecer o limite mais adequado para cada cliente. Um limite muito baixo pode frustrar o cliente e reduzir a conversão, enquanto um limite muito alto pode elevar a inadimplência e comprometer a carteira. O controle de risco foi incluído por sua importância na manutenção da inadimplência física e financeira dentro das metas estabelecidas. A personalização foi considerada relevante para permitir que cada cliente seja atendido de forma individualizada ou a partir de grupos bem definidos.

&emsp; A transparência foi escolhida porque os times internos do Banco PAN precisam compreender, utilizar e, quando necessário, ajustar a lógica da solução. A escalabilidade foi incluída por estar relacionada à capacidade de integração e aplicação da solução no ambiente interno do banco. O retorno ajustado ao risco foi considerado porque a função objetivo permite maximizar o retorno esperado levando em conta a probabilidade de inadimplência como custo. A capacidade de pagamento foi escolhida porque não se deve oferecer um limite superior ao que o cliente consegue pagar. Assim, clientes com menor risco tendem a apresentar maior potencial de alavancagem, desde que respeitada sua capacidade financeira. Por fim, a consistência da decisão foi incluída por refletir o grau de padronização e estabilidade das decisões ao longo do tempo, evitando variações indevidas entre clientes com perfis semelhantes.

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

&emsp; A prática tradicional apresenta desempenho limitado em praticamente todos os atributos. A ausência de uma função objetivo formal compromete diretamente o retorno ajustado ao risco (nota 1), uma vez que não há otimização explícita do resultado da carteira. O controle de risco (nota 2) também é fragilizado, pois depende de julgamentos subjetivos, sujeitos a inconsistências. A personalização (nota 1) é praticamente inexistente de forma estruturada, e a escalabilidade (nota 2) é baixa, dada a dependência de análise manual.

&emsp; A abordagem de regras fixas representa uma evolução, especialmente em termos de transparência e escalabilidade (nota 4), devido à simplicidade e clareza dos critérios. No entanto, sua limitação estrutural impede a consideração simultânea de múltiplas variáveis, o que reduz significativamente o retorno ajustado ao risco (nota 2). A personalização (nota 3) é apenas parcial, restrita a segmentações amplas, e o controle de risco (nota 3) permanece subótimo por não incorporar uma otimização global da carteira.

&emsp; A solução proposta apresenta desempenho superior na maioria dos atributos. O retorno ajustado ao risco (nota 5) é maximizado diretamente pela função objetivo do modelo, representando o principal diferencial competitivo. O controle de risco (nota 5) é garantido por restrições explícitas de inadimplência, alinhadas às exigências do negócio. A personalização (nota 5) é elevada, permitindo decisões individualizadas ou segmentações mais refinadas.

&emsp; A transparência (nota 4), embora elevada, não atinge o nível máximo devido à complexidade inerente ao modelo matemático, que pode exigir conhecimento técnico para interpretação completa. Ainda assim, supera significativamente a prática tradicional. A escalabilidade (nota 5) é alta, uma vez que o modelo pode ser integrado aos sistemas do banco e aplicado em larga escala.

&emsp; A consistência da decisão (nota 5) é garantida pela formalização matemática do problema, eliminando variações subjetivas. Por fim, a aderência à capacidade de pagamento (nota 5) é assegurada por restrições explícitas, evitando concessões inadequadas e contribuindo para a sustentabilidade da carteira.

###### Reduzir

&emsp; A solução proposta reduz significativamente a subjetividade presente na tomada de decisão, além de diminuir o retrabalho analítico necessário para definir limites manualmente. Também reduz a exposição desnecessária ao risco, ao evitar concessões desalinhadas com a capacidade de pagamento e o perfil de inadimplência dos clientes.

###### Eliminar

&emsp; A proposta elimina a dependência de decisões puramente empíricas e a utilização de critérios inconsistentes ao longo do processo. Além disso, elimina a concessão padronizada de limites sem segmentação adequada, substituindo essas práticas por uma abordagem estruturada e orientada por dados.

###### Aumentar

&emsp; A solução aumenta a assertividade na definição dos limites, o controle da inadimplência e a eficiência da carteira de crédito. Também eleva o nível de utilização de dados na tomada de decisão, permitindo uma melhor adequação entre o limite concedido e o perfil de cada cliente, além de aumentar a governança sobre as políticas de crédito.

###### Criar

&emsp; A proposta cria uma lógica estruturada de otimização matemática para a definição de limites de crédito, permitindo o balanceamento simultâneo entre risco e retorno. Também cria uma abordagem integrada que considera restrições de negócio, metas de inadimplência e capacidade de pagamento, proporcionando uma tomada de decisão mais consistente, escalável e alinhada aos objetivos estratégicos do Banco PAN.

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
... ESCREVER AQUI...

## 4. Análise Financeiro do Projeto
... ESCREVER AQUI...

## 5. Referências

KIM, W. Chan; MAUBORGNE, Renée. A estratégia do oceano azul: como criar novos mercados e tornar a concorrência irrelevante. Rio de Janeiro: Elsevier, 2005.