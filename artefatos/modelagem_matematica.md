## A) Modelagem Matemática e Representação do Problema

### 1) Contexto do problema de otimização

O Banco Pan é uma instituição financeira brasileira voltada ao crédito massificado para pessoas físicas, com forte presença em financiamento de veículos, crédito consignado e cartões de crédito. Parte central de sua operação consiste na concessão de cartões de crédito para clientes correntistas de diferentes perfis socioeconômicos, produto estratégico tanto para a geração de receita quanto para a inclusão financeira de públicos historicamente subatendidos pelo sistema bancário tradicional.

No processo de concessão de cartões, o banco precisa determinar, para cada cliente elegível, qual será o limite de crédito pré-aprovado. Tal decisão deve equilibrar simultaneamente os interesses do banco, que busca maximizar retorno financeiro, com a capacidade real de pagamento do cliente e com o risco de inadimplência associado a cada perfil.

O problema central reside no fato de que a relação entre limite concedido e resultado financeiro não é linear. Um limite muito baixo pode frustrar o cliente, reduzir o uso do produto e diminuir a receita gerada pelo cartão, especialmente a receita de interchange, que depende diretamente do volume transacionado. Por outro lado, um limite muito alto pode incentivar um endividamento incompatível com a capacidade financeira do cliente, elevando a probabilidade de inadimplência e, consequentemente, aumentando as perdas da instituição. Encontrar o ponto ótimo entre esses dois extremos, de forma individualizada para milhares de clientes simultaneamente, é um desafio que ultrapassa a capacidade de análise manual.

Além da calibração individual do limite, o banco precisa decidir quais clientes devem ou não receber oferta de crédito. Nem todo cliente elegível é, de fato, rentável para a instituição; clientes com probabilidade de inadimplência muito elevada podem apresentar retorno esperado negativo, independentemente do limite concedido. A decisão de ofertar ou não crédito é, portanto, tão importante quanto a decisão de quanto ofertar.

Atualmente, esse processo já é suportado por modelos internos avançados de natureza não-linear, com alta capacidade preditiva, combinados com regras de negócio estabelecidas pelo time de políticas de crédito a partir de análises históricas e julgamento especializado. A proposta deste projeto, portanto, **não busca substituir esses modelos**, e sim adicionar a eles uma **camada complementar de decisão**: uma formulação matemática explícita, expressa como um programa linear, que serve como (i) fonte adicional de confiabilidade por meio de validação cruzada com as decisões dos modelos atuais, (ii) mecanismo de simulação e comparação de cenários sob diferentes premissas de mercado, risco e capacidade, e (iii) instrumento de explicitação do trade-off entre risco e retorno na composição da carteira. O que falta hoje no processo do banco não é capacidade preditiva, e sim uma camada estruturada que torne essa decisão comparável, simulável e auditável — exatamente o vazio que a solução proposta ocupa.

O desafio, portanto, é formular esse problema de decisão como um problema de otimização matemática que, dado um conjunto de clientes elegíveis com seus respectivos perfis de risco, propensão ao produto e capacidade de pagamento, determine qual limite deve ser concedido a cada um de forma a maximizar o retorno esperado ajustado ao risco de toda a carteira, respeitando as restrições operacionais e de política de crédito da instituição. Clientes para os quais o modelo sugere um limite inferior ao piso operacional de R$200 são identificados em etapa de pós-processamento e descartados da oferta, o que equivale, na prática, à decisão de não ofertar crédito.



### 2) Dados relevantes para a modelagem

A base de dados contém informações de diferentes safras de clientes correntistas elegíveis ao cartão de crédito. Cada linha da base representa um cliente em uma safra específica, sem correlação entre clientes de safras diferentes. A seguir, são descritas as variáveis relevantes para a modelagem matemática do problema.

| safra_ref_uso | score_interno | pd_produto | score_generico_1 | score_generico_2 | capacidade_pagamento | delta_capacidade_pagamento | flag_filtros | score_propensao_contrato | score_credito_cross | renda_estimada | fx_idade | limite_ofertado | flag_contrato | flag_ativacao | over30mob3 | token |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M2 | 657 | 0.343 | 798 | 743 | 4600.0 | 3325.0 | 0 | 30.0 | 916 | 5450.0 | 21-30 | null | 0 | 0 | null | 0 |
| M2 | 645 | 0.355 | 715 | 753 | 775.0 | 775.0 | 0 | 114.0 | 897 | 1600.0 | 18-20 | null | 0 | 0 | null | 1 |
| M2 | 457 | 0.543 | 639 | 747 | 1100.0 | 975.0 | 1 | 515.0 | 887 | 2025.0 | 21-30 | null | 0 | 0 | null | 2 |
| M2 | 747 | 0.253 | 558 | 808 | 3175.0 | 500.0 | 0 | 110.0 | 881 | 2125.0 | 31-40 | null | 0 | 0 | null | 3 |
| M2 | 409 | 0.591 | 599 | 747 | 725.0 | -125.0 | 1 | 360.0 | 876 | 1625.0 | 31-40 | null | 0 | 0 | null | 4 |
| M2 | 647 | 0.353 | 849 | 692 | 2175.0 | 1250.0 | 0 | 107.0 | 943 | 3825.0 | 31-40 | null | 0 | 0 | null | 5 |

**pd_produto**
Representa a probabilidade de inadimplência do cliente no produto cartão de crédito, derivada do score_interno. Na prática bancária, o padrão é trabalhar com probabilidades de default (PD) específicas por produto, pois um mesmo cliente pode ser excelente pagador no crédito consignado, cujas parcelas são descontadas diretamente em folha, e apresentar risco elevado no cartão de crédito, produto sem garantia e de uso discricionário. Por essa razão, o pd_produto é a variável mais adequada para representar o risco no contexto deste projeto, sendo utilizado diretamente como parâmetro de perda esperada na função objetivo.

Na base disponibilizada, o `pd_produto` apresenta média de aproximadamente 0,61 no público total e de 0,32 no público aprovado. Conforme orientação do parceiro, essa probabilidade reflete o evento de inadimplência ever-default ao longo do horizonte de uso do produto (aproximadamente 22 meses, em média), e não uma probabilidade mensal. Por isso, a função objetivo compara essa $PD$ contra a receita acumulada ao longo do mesmo horizonte $T$. Existe ainda uma regra de bolso fornecida pelo parceiro: a razão observada entre `over30mob3` e `pd_produto` é de aproximadamente 25%, ou seja, $\text{over30mob3} \approx 0{,}25 \cdot PD$. Essa relação, denotada por $\rho = 0{,}25$, é utilizada nas restrições de inadimplência para tornar comparáveis os baselines históricos (calculados a partir de `over30mob3`) e a carteira otimizada (expressa em `pd_produto` bruto).

**score_interno**
É o score de crédito desenvolvido internamente pelo banco, treinado com dados históricos de clientes que utilizaram o produto cartão. Trata-se do output de um modelo de machine learning cujo objetivo é discriminar a probabilidade de inadimplência no produto, ou seja, é a fonte a partir da qual o pd_produto é calibrado. No contexto do modelo de otimização, o score_interno não é utilizado diretamente como variável, mas sua importância é fundamental: é ele que garante a qualidade e a especificidade do pd_produto para o produto cartão, diferenciando-o dos scores genéricos de mercado disponíveis na base.

**score_propensao_contrato**
Representa a propensão do cliente a aceitar e contratar o produto cartão de crédito caso receba uma oferta. Trata-se de um score interno desenvolvido pelo banco para estimar a conversão de ofertas em contratos efetivos. Sua inclusão na função objetivo é fundamental para tornar o modelo economicamente realista: sem essa variável, o modelo assumiria implicitamente que todos os clientes têm igual propensão a contratar, superestimando o retorno esperado dos clientes menos propensos. Na prática, a contribuição esperada de cada cliente deve ser ponderada pela sua propensão relativa à conversão.

Por estar expresso em escala ordinal de centenas, o score_propensao_contrato não representa diretamente uma probabilidade e precisa ser convertido para o intervalo $[0, 1]$ antes de entrar no modelo como parâmetro $P\_contrato_i$. A abordagem adotada é a normalização min-max:

$$P\_contrato_i = \frac{score\_propensao\_contrato_i - \min}{\max - \min}$$

Essa transformação preserva a ordenação original do score — clientes com score maior continuam tendo maior propensão relativa a contratar — e é calculada antes da execução do modelo a partir dos valores mínimo e máximo observados na base. Como a normalização min-max não calibra o score contra a taxa observada de contratação, $P\_contrato_i$ é formalmente um **peso relativo de propensão**, não uma probabilidade absoluta. Operacionalmente, o modelo o utiliza como proxy de probabilidade de conversão para escalar a contribuição esperada de cada cliente; o impacto dessa simplificação é discutido na seção B.

**delta_capacidade_pagamento**
É uma estimativa interna da capacidade de pagamento líquida do cliente, calculada como a capacidade de pagamento bruta deduzindo os saldos de dívidas ainda abertas em um horizonte de 30 dias. Diferentemente da capacidade de pagamento bruta, que considera apenas a renda disponível, o delta_capacidade_pagamento reflete o quanto o cliente efetivamente ainda suporta de novo endividamento no momento da oferta. Essa variável não entra na função objetivo, mas é utilizada como parâmetro nas restrições de alavancagem do modelo, garantindo que o limite sugerido seja compatível com a real capacidade financeira do cliente naquele momento.

Um ponto relevante observado na base é a presença de valores negativos para essa variável, o que indica que o cliente já está comprometido além da sua capacidade de pagamento no horizonte de 30 dias, suas dívidas abertas superam a capacidade bruta disponível. Para esses clientes, a restrição de alavancagem $L_i \leq \alpha_i \cdot CP_i$ se tornaria infactível para qualquer valor de limite, já que o lado direito seria negativo. O tratamento adotado é a exclusão desses clientes na etapa de pré-filtragem, antes da execução do modelo, pela mesma lógica aplicada ao flag_filtro: a oferta de novo crédito a um cliente em estresse financeiro de curto prazo agravaria o risco sem perspectiva de retorno, sendo economicamente incoerente independentemente do score de crédito.

**flag_filtro**
É um indicador binário que sinaliza clientes com restrição de negócio para concessão de crédito, por exemplo, clientes em situação de inadimplência em outros produtos do banco, clientes em processo de renegociação de dívidas ou clientes que não atendem a critérios regulatórios mínimos. Clientes com flag_filtro = 1 são excluídos da base antes da execução do modelo de otimização, pois a concessão de crédito para esses clientes é vedada por política interna independentemente do retorno esperado. Essa pré-filtragem não faz parte do problema de otimização em si, mas é uma etapa necessária para garantir que o modelo opere apenas sobre a população elegível.

**over30mob3**
Indica se o cliente registrou atraso superior a 30 dias nas três primeiras parcelas após a contratação do cartão, sendo uma variável binária (1 = inadimpliu, 0 = não inadimpliu). Essa variável não é utilizada diretamente na otimização, mas desempenha papel fundamental na calibração das restrições de controle de inadimplência: a partir dela, calculam-se os baselines históricos de inadimplência física e financeira da carteira atual, que servem como limites máximos que a nova carteira otimizada não pode ultrapassar. Por representar um evento passado observado, seu uso é livre de qualquer risco de vazamento de dados.

**renda_estimada e fx_idade**
São estimativas internas de renda e faixa etária dos clientes, respectivamente. No modelo de otimização, essas variáveis têm dois usos complementares. O primeiro é a definição do teto máximo de limite por perfil de renda ($L_{\max,i}$): clientes de renda mais elevada podem receber tetos maiores, enquanto clientes de renda mais baixa têm tetos mais conservadores. O segundo uso é a segmentação em clusters para ganho de eficiência computacional, junto ao score interno, renda estimada e faixa etária são as principais dimensões de agrupamento dos clientes em perfis homogêneos.

**limite_ofertado**
Representa o limite de crédito que foi efetivamente ofertado ao cliente na decisão de políticas anterior à execução do modelo. Essa variável não é utilizada como insumo do modelo de otimização, fazê-lo configuraria uma forma de vazamento de dados, pois o limite anterior pode ter sido definido com base em informações não disponíveis no momento da nova decisão. Contudo, ela é fundamental para a etapa de avaliação dos resultados: a comparação entre o limite sugerido pelo modelo e o limite_ofertado histórico é o principal critério de validação utilizado pelos líderes executivos do time de Data Science do banco para avaliar a qualidade da solução proposta.

**score_generico_1 e score_generico_2**
São scores de crédito genéricos fornecidos por bureaus de crédito externos, como a Serasa. Diferentemente do score_interno, que é treinado especificamente para o produto cartão com dados do próprio banco, os scores genéricos refletem o comportamento de crédito do cliente no mercado de forma ampla, considerando múltiplos produtos e instituições. No contexto deste projeto, esses scores têm uso secundário: podem ser utilizados em análises exploratórias e na definição de restrições segmentadas, mas não entram diretamente na função objetivo, pois o pd_produto, derivado do score_interno, já captura de forma mais precisa o risco específico do produto cartão.



### 3) Definição das variáveis de decisão

O modelo possui uma única variável de decisão por cliente $i$, que define o limite de crédito a ser ofertado. A decisão sobre quem recebe ou não oferta emerge naturalmente do resultado da otimização: clientes para os quais o modelo sugere um limite inferior a R$200 são descartados em etapa de pós-processamento, pois estão abaixo do piso operacional do banco.

**Variável $L_i$ — Limite de crédito ofertado**

$$L_i \in \mathbb{R}_{\geq 0}$$

$L_i$ representa o valor do limite de crédito pré-aprovado a ser ofertado ao cliente $i$, expresso em reais. É a única variável de decisão do modelo, o solver determina, para cada cliente elegível, o valor de $L_i$ que maximiza a contribuição líquida esperada para a carteira, respeitando todas as restrições impostas.

A escolha de $L_i$ determina diretamente tanto a receita potencial quanto a perda esperada: um limite maior gera mais receita de interchange, pois há mais crédito disponível para uso, mas também aumenta a exposição financeira ao risco de inadimplência. O modelo encontra, para cada cliente, o ponto de equilíbrio entre esses dois efeitos opostos.

Após a execução do modelo, aplica-se uma etapa de pós-processamento: clientes com $L_i < 200$ são descartados da oferta, pois o modelo sinalizou que nenhum limite viável para esse cliente gera retorno esperado positivo suficiente. Esse mecanismo substitui a necessidade de uma variável binária de decisão de oferta, simplificando o modelo para um LP puro e reduzindo significativamente o custo computacional.

O resultado final é então discretizado: $L_i$ é arredondado para o múltiplo de R$50 imediatamente inferior, garantindo conformidade com os sistemas operacionais do banco.



### 4) Formulação matemática da tomada de decisão

O problema é formulado como um **programa linear (LP)**, uma vez que tanto a função objetivo quanto todas as restrições são combinações lineares das variáveis de decisão $L_i$.

#### Função objetivo

$$\max Z = \sum_{i} L_i \cdot P\_contrato_i \cdot \left( T \cdot u \cdot r_{ic} - PD_i \cdot LGD \right)$$

A função objetivo maximiza a soma das contribuições líquidas esperadas de todos os clientes da carteira, considerando o tempo médio de permanência do cliente no produto. O termo $(T \cdot u \cdot r_{ic} - PD_i \cdot LGD)$ representa o retorno líquido esperado por real de limite concedido ao cliente $i$ ao longo de sua vida média no produto, composto por duas parcelas opostas em horizontes compatíveis.

A parcela de receita, $T \cdot u \cdot r_{ic}$, é o produto entre o tempo médio de permanência $T = 22$ meses fornecido pelo parceiro, a taxa esperada de utilização do limite $u = 0{,}75$ (fixada no ponto central do intervalo operacional de 70% a 80%) e a taxa de interchange $r_{ic} = 0{,}0175$. O fator $T$ garante que a receita acumulada ao longo da vida média do contrato seja comparável à perda esperada, que já está em escala de horizonte total. O produto $T \cdot u \cdot r_{ic} = 0{,}28875$ é a receita esperada por real de limite concedido ao longo da vida média do contrato, constante entre clientes.

A parcela de perda, $PD_i \cdot LGD$, é o produto entre a probabilidade de inadimplência do cliente $i$ no produto cartão e o $LGD$ (Loss Given Default), parâmetro fixo fornecido pelo parceiro que representa a proporção do limite que o banco efetivamente perde em caso de default. Essa perda é tratada como proporcional ao limite concedido, o que é uma simplificação necessária para preservar a linearidade do modelo.

O retorno líquido $(T \cdot u \cdot r_{ic} - PD_i \cdot LGD)$ varia entre clientes: para $PD_i$ baixo, o retorno se aproxima de $T \cdot u \cdot r_{ic}$; para $PD_i$ acima do limiar de rentabilidade, torna-se negativo, levando o solver a atribuir $L_i \approx 0$, com descarte automático no pós-processamento. O limiar é dado por:

$$PD^{*} = \frac{T \cdot u \cdot r_{ic}}{LGD} = \frac{0{,}28875}{0{,}80} \approx 0{,}361$$

Esse limiar de aproximadamente 36,1% fica logo acima da média do `pd_produto` dos clientes aprovados (PD $\approx 0{,}32$) e bem abaixo da média do público total (PD $\approx 0{,}61$), separando economicamente os perfis aprováveis dos demais.

O fator $P\_contrato_i$ escala o retorno líquido pela propensão relativa do cliente a aceitar a oferta e contratar o cartão. Sem esse fator, o modelo assumiria propensão uniforme entre clientes, superestimando a contribuição esperada dos menos propensos. Por ser calculado a partir do score_propensao_contrato via normalização min-max antes da execução do modelo, $P\_contrato_i$ é um parâmetro fixo que não afeta a linearidade da formulação; formalmente é um peso relativo de propensão (não uma probabilidade calibrada), tratado operacionalmente como proxy de probabilidade de conversão para fins de escalar a contribuição de cada cliente — discussão detalhada na seção B.

O fator $L_i$ amplifica todos os efeitos acima proporcionalmente: um limite maior aumenta tanto a receita quanto a perda esperada na mesma razão, e o solver encontra, para cada cliente, o valor de $L_i$ que maximiza a contribuição individual à carteira dentro dos limites impostos pelas restrições.



### 5) Objetivo do modelo

O modelo de otimização tem como objetivo determinar, de forma matemática e sistemática, qual limite pré-aprovado de cartão de crédito deve ser concedido a cada cliente correntista elegível, de modo a:

Maximizar a receita líquida esperada da carteira, considerando simultaneamente a probabilidade real de cada cliente contratar o produto, a receita de interchange acumulada ao longo do horizonte médio de permanência do cliente no produto ($T = 22$ meses) e a perda esperada por inadimplência ponderada pelo $LGD$ fornecido pelo parceiro. A solução não pretende substituir os modelos não-lineares já em uso no banco, mas atuar como camada complementar de validação cruzada e simulação de cenários, tornando explícito o trade-off risco–retorno que orienta a decisão. A explicitação do horizonte $T$ garante que receita e perda estejam em escalas temporais compatíveis.

Individualizar a decisão de concessão, encontrando para cada cliente o limite que otimiza sua contribuição esperada para a carteira, respeitando seu perfil de risco e capacidade financeira, ao invés de aplicar faixas genéricas de limite por segmento como ocorre em abordagens mais simplificadas. Clientes para os quais nenhum limite viável gera retorno positivo são identificados e descartados automaticamente no pós-processamento.

Controlar a qualidade da carteira resultante, garantindo que a inadimplência esperada da nova carteira, tanto em termos de quantidade de clientes inadimplentes quanto de volume financeiro exposto, não supere os níveis históricos da carteira atual, evitando que a maximização de receita ocorra à custa de um deterioramento inaceitável do risco. A conversão de escala over↔PD via fator $\rho = 0{,}25$ garante comparabilidade entre os baselines (calculados em escala `over30mob3`) e a carteira otimizada (avaliada em escala `pd_produto`).

Oferecer flexibilidade operacional ao time de políticas, permitindo que parâmetros como teto de limite por perfil de renda, multiplicador de alavancagem por faixa de risco, tempo médio de permanência $T$ e fator de conversão $\rho$ sejam configuráveis antes de cada execução, adaptando o modelo às diferentes estratégias e ciclos de crédito do banco sem necessidade de reformulação matemática.



### 6) Restrições que impactam a solução ótima

#### Restrição 1 — Controle de inadimplência física da carteira


$$\text{InadFis}_{\text{resultado}} \leq \text{InadFis}_{\text{base}}$$

A inadimplência física representa uma aproximação da taxa média esperada de inadimplência da carteira, ponderando a probabilidade de default de cada cliente em escala compatível com o baseline histórico. Por depender de uma contagem de clientes ofertados, essa métrica não possui representação linear direta num LP puro sem variável binária de decisão de oferta.

O controle da inadimplência física é realizado em etapa de pós-processamento, após a execução do modelo e o descarte dos clientes com $L_i < 200$. Se $\text{InadFis}_{\text{resultado}} \leq \text{InadFis}_{\text{base}}$, a carteira é aceita. Caso contrário, o baseline da restrição financeira $\text{InadFin}_{\text{base}}$ é reduzido em pequenos incrementos e o modelo é reexecutado até que a inadimplência física da carteira resultante respeite o limite histórico. Dessa forma, a restrição financeira atua como mecanismo de controle principal dentro do solver, enquanto a verificação física atua como critério de aceitação externo da solução, preservando a linearidade do modelo sem abrir mão do controle sobre ambas as dimensões de risco.

Como o baseline histórico é calculado a partir de `over30mob3` (evento binário observado) e a carteira otimizada é avaliada via $PD_i$ (probabilidade contínua estimada), as duas grandezas precisam ser convertidas para a mesma escala. Aplica-se a regra de bolso do parceiro, $\text{over30mob3} \approx \rho \cdot PD$ com $\rho = 0{,}25$. Dado o conjunto $S$ de clientes que compõem a carteira resultante, calcula-se a inadimplência física em escala over:

$$\text{InadFis}_{\text{resultado}} = \frac{\rho \cdot \sum_{i \in S} PD_i}{|S|}$$

O baseline é calculado a partir dos dados históricos da base antes da execução do modelo, considerando apenas clientes com `flag_contrato = 1`:

$$\text{InadFis}_{\text{base}} = \frac{\sum \text{over30mob3}}{n_{\text{concedidos}}}$$

#### Restrição 2 — Controle de inadimplência financeira da carteira

$$\sum_{i} \rho \cdot PD_i \cdot L_i \leq \text{InadFin}_{\text{base}} \cdot \sum_{i} L_i$$

A inadimplência financeira mede a proporção do volume total de crédito concedido exposta ao risco de inadimplência, ponderando a probabilidade de default de cada cliente pelo limite que ele recebeu. O baseline $\text{InadFin}_{\text{base}}$ é calculado em escala `over30mob3` (consistente com a métrica que stakeholders monitoram), considerando apenas clientes com `flag_contrato = 1`:

$$\text{InadFin}_{\text{base}} = \frac{\sum \left( \text{over30mob3} \times L_{\text{concedido}} \right)}{\sum L_{\text{concedido}}}$$

A carteira otimizada, expressa em $PD_i$ bruto, é convertida para a escala over via multiplicação pelo fator $\rho = 0{,}25$. Analogamente à Restrição 1, a expressão é linear e equivale a:

$$\sum_{i} \left( \rho \cdot PD_i - \text{InadFin}_{\text{base}} \right) \cdot L_i \leq 0$$

Esta restrição complementa a inadimplência física: enquanto a Restrição 1 controla quantos clientes inadimplentes compõem a carteira, a Restrição 2 controla quanto em reais está exposto ao risco. Sem ela, o modelo poderia concentrar limites elevados em poucos clientes de alto risco sem violar o limite quantitativo. Sem a conversão de escala $\rho$, a restrição ficaria artificialmente apertada por um fator de aproximadamente 4, comparando uma soma em escala PD contra um baseline em escala over. A combinação das duas restrições garante controle simultâneo sobre as dimensões física e financeira do risco.

#### Restrição 3 — Teto máximo por perfil de renda

$$L_i \leq L_{\max,i}$$

O teto $L_{\max,i}$ é parametrizável e varia por perfil de renda do cliente, com valor padrão de R$25.000. Clientes de renda mais elevada podem receber tetos maiores, refletindo sua maior capacidade de endividamento responsável. Esta restrição delimita o espaço de busca do modelo para cada cliente individualmente, garantindo que a solução encontrada seja operacionalmente viável e compatível com a política de crédito vigente. O piso de R$200, por sua vez, não é imposto como restrição durante a otimização, clientes que receberiam limite abaixo desse valor são identificados e descartados no pós-processamento.

#### Restrição 4 — Discretização do limite

O banco opera com limites expressos em múltiplos de R$50 por razões operacionais. A imposição direta dessa regra transformaria o modelo em um programa inteiro misto (MIP), aumentando substancialmente o custo computacional sem ganho proporcional em qualidade de solução. O tratamento adotado é a resolução contínua com arredondamento em pós-processamento: o modelo é resolvido com $L_i \in \mathbb{R}_{\geq 0}$ e, após a obtenção da solução ótima $L_i^*$, aplica-se:

$$\tilde{L}_i = 50 \cdot \left\lfloor \frac{L_i^*}{50} \right\rfloor$$

Como $\tilde{L}_i \leq L_i^*$, o arredondamento para o múltiplo imediatamente inferior garante que todas as restrições do modelo — em especial o teto de limite ($L_i \leq L_{\max,i}$) e a restrição de alavancagem ($L_i \leq \alpha_i \cdot CP_i$), permaneçam satisfeitas após a discretização. A perda em relação ao ótimo contínuo é de no máximo R$49 por cliente, marginal frente à escala da carteira e aceitável do ponto de vista operacional.

#### Restrição 5 — Alavancagem dinâmica por perfil de risco

$$L_i \leq \alpha_i \cdot CP_i$$

onde $CP_i$ é o delta_capacidade_pagamento do cliente $i$ e $\alpha_i$ é um multiplicador configurável que varia inversamente com o risco do cliente. Esta restrição garante que o limite concedido seja compatível com a capacidade real de pagamento do cliente, evitando superendividamento. O multiplicador $\alpha_i$ é dinâmico e reflete um princípio fundamental da política de crédito do banco: clientes de menor risco ($PD_i$ baixo) podem receber limites maiores em relação à sua capacidade de pagamento, pois a probabilidade de uso irresponsável é menor, enquanto clientes de maior risco ($PD_i$ alto) têm seu limite mais restrito em relação à mesma capacidade. Isso significa que dois clientes com a mesma capacidade de pagamento podem receber limites diferentes dependendo de seus respectivos perfis de risco.

Esta restrição pressupõe $CP_i > 0$. Clientes com delta_capacidade_pagamento $\leq 0$ são excluídos na etapa de pré-filtragem antes da execução do modelo: a oferta de novo crédito a um cliente em estresse financeiro de curto prazo agravaria o risco sem perspectiva de retorno, sendo economicamente incoerente independentemente do score de crédito.

#### Restrição 6 — Pré-filtragem por restrição de negócio

$$L_i = 0 \quad \forall\ i\ \text{ tal que }\ \text{flag\_filtro}_i = 1\ \text{ ou }\ CP_i \leq 0$$

Antes da execução do modelo, dois grupos de clientes são removidos da base de otimização. O primeiro são clientes com flag_filtro = 1, que apresentam restrições de negócio que impedem a concessão de crédito independentemente de qualquer análise de risco ou rentabilidade, clientes inadimplentes em outros produtos do banco, em processos de renegociação ou que não atendem a critérios regulatórios mínimos. O segundo são clientes com $CP_i \leq 0$, cujo estresse financeiro de curto prazo torna qualquer oferta de crédito economicamente incoerente e tecnicamente infactível para a restrição de alavancagem.

A exclusão prévia desses clientes não apenas garante conformidade com as políticas internas e regulatórias do banco, mas também reduz o espaço de busca do modelo, concentrando a otimização sobre a população para a qual a oferta é de fato viável e potencialmente rentável.

## B) Análise crítica do modelo proposto

O modelo proposto depende de dados que não descrevem toda a carteira: `over30mob3` mede apenas atraso nos três primeiros meses e só existe para clientes que já contrataram. Isso limita o cálculo dos baselines de inadimplência, pois clientes recusados ou sem contratação não entram no histórico observado. A mitigação adotada é restringir o cálculo dos baselines ao recorte populacional comparável ao escopo do modelo (clientes que contrataram) e usar a regra de bolso $\rho = 0{,}25$ para conectar as duas escalas (over30mob3 ↔ pd_produto). Essa razão é agregada e pode mascarar variações significativas por segmento; é o ponto mais frágil da formulação atual e candidato natural a refinamento em iterações futuras.

Também há uma hipótese importante no uso do `score_propensao_contrato`: a normalização coloca o score entre 0 e 1, mas só muda a escala dos valores, sem calibrar esse número com a contratação observada. Por isso, $P\_contrato_i$ deve ser entendido como peso relativo de propensão, não como probabilidade absoluta de contratação. Para fins de maximização linear, é simplificação aceitável. Outro ponto é o tratamento do `delta_capacidade_pagamento` negativo: esses clientes são retirados antes da otimização para evitar infactibilidade na Restrição 5, e não são avaliados pelo próprio modelo.

Outro ponto de cuidado é a hipótese de horizonte do `pd_produto`. O modelo assume, conforme orientação do parceiro, que $PD_i$ se refere ao período médio de permanência do cliente no produto ($T = 22$ meses), comparável à receita acumulada $T \cdot u \cdot r_{ic}$. Subestimar $T$ desloca o limiar $PD^{*}$ para baixo e leva a uma carteira artificialmente conservadora; superestimar produz o efeito oposto.

Com os parâmetros definidos no modelo, a receita esperada de interchange acumulada ao longo da vida média do contrato corresponde a:

$$
22 \times 0{,}75 \times 0{,}0175 = 0{,}28875
$$

ou aproximadamente $28{,}9\%$ do limite concedido. A perda esperada por real concedido, para um cliente com $PD_i = 0{,}32$ (média dos aprovados) e $LGD = 0{,}80$, é:

$$
0{,}32 \times 0{,}80 = 0{,}256
$$

ou seja, $25{,}6\%$ do limite. A contribuição líquida desse cliente é:

$$
0{,}28875 - 0{,}256 = +0{,}033
$$

ainda positiva, mas próxima da fronteira. Clientes com $PD_i > PD^{*} = 0{,}361$ passam a ter contribuição negativa e tendem a ser descartados pelo modelo. Na prática, clientes próximos do limiar (PD entre 0,30 e 0,40) são sensíveis a pequenas variações em $T$ ou em sua própria $PD_i$, podendo migrar entre as condições de elegível e descartado.

Se o `delta_capacidade_pagamento` diminuir ou ficar negativo, a restrição $L_i \leq \alpha_i \cdot CP_i$ reduz diretamente o limite possível ou leva o cliente para a pré-filtragem.

Como os parâmetros $u$, $r_{ic}$ e $LGD$ são fixos por orientação do parceiro, a sensibilidade da solução migra dos parâmetros econômicos para parâmetros gerenciais: o horizonte $T$, o fator de conversão $\rho$ e os baselines de inadimplência. Essa mudança é coerente com a estrutura do problema — parâmetros econômicos definem a escala da receita esperada, enquanto parâmetros gerenciais definem a fronteira de risco aceito pela instituição. Na tomada de decisão da empresa, essas variações mudam quem recebe oferta e qual limite deve ser aprovado, permitindo ao time de políticas avaliar diferentes níveis de apetite de risco sem reformular matematicamente o modelo.

### Simplificações deliberadas e limitações do modelo

A formulação adotada incorpora simplificações conscientes para preservar a tratabilidade do problema como LP puro e respeitar o escopo definido no TAPI. Vale explicitá-las para evitar leituras equivocadas sobre o alcance do modelo.

A primeira é a **linearidade do retorno e da perda em $L_i$**. Como tanto a receita quanto a perda esperada são proporcionais ao limite concedido, e não há utilidade marginal decrescente nem aumento de risco com a exposição, o solver tende a produzir soluções de canto: para clientes com coeficiente líquido positivo, $L_i$ é empurrado até o maior valor permitido pelas restrições operacionais ($L_{\max,i}$, $\alpha_i \cdot CP_i$) ou pelas restrições agregadas de inadimplência; para coeficiente negativo, $L_i \approx 0$. Na prática, o modelo aproxima-se de uma combinação de seleção de clientes com saturação nos tetos permitidos, mais do que de uma "calibragem contínua e fina" de limites. Os limites intermediários que aparecem na carteira final emergem do tensionamento das restrições agregadas, não de uma curvatura intrínseca da função objetivo.

A segunda é a **utilização $u = 0{,}75$ constante entre clientes**. No comportamento real, a utilização tende a cair em limites elevados e varia conforme perfil de renda, idade e histórico transacional. Adotar $u$ fixo é uma escolha para manter linearidade; sua substituição por uma função $u_i(L_i)$ destrói essa propriedade.

A terceira é a **independência entre $PD_i$ e $L_i$**. Em crédito real, exposições maiores podem alterar comportamento e elevar a probabilidade de default. Endogenizar $PD_i$ ao limite tornaria o problema não linear (ou exigiria segmentação discreta com binárias) e está fora do escopo do projeto.

A quarta é a **receita exclusivamente via interchange**. Cartões geram receita também por juros rotativos, parcelamento, anuidade, MDR e cross-sell, mas o próprio TAPI determina que apenas o interchange seja considerado, justamente para preservar a linearidade do problema. Esta não é uma escolha do grupo, e sim uma exigência metodológica do projeto.

Por fim, o fator $\rho = 0{,}25$ é uma **aproximação operacional fornecida pelo parceiro para compatibilização agregada de escalas**, não uma equivalência estatística formal entre `over30mob3` (evento binário de early delinquency) e `pd_produto` (probabilidade contínua de ever-default no horizonte do produto). Os dois indicadores medem fenômenos distintos em horizontes distintos, e a razão observada de aproximadamente 25% no agregado pode mascarar variações relevantes por segmento. A substituição de $\rho$ por um vetor $\rho_i$ calibrado por faixa de PD ou por cluster é o principal vetor de refinamento técnico em iterações futuras do modelo.

## C) Análise de sensibilidade do modelo

### 1) Aplicação prática

Antes de qualquer discussão técnica, é importante reafirmar o posicionamento do modelo proposto: o Banco Pan já dispõe de modelos não-lineares com alta capacidade preditiva para definir limites de crédito. A solução desenvolvida neste projeto **não substitui** esses modelos; ela atua como uma **camada complementar de decisão** voltada à validação cruzada, à simulação de cenários e à análise explícita do trade-off entre risco e retorno. Essa escolha de escopo é o ponto que torna a análise de sensibilidade especialmente relevante neste contexto.

Em uma camada complementar, a recomendação numérica final do limite por cliente não é o produto principal entregue ao time de políticas — quem cumpre esse papel já são os modelos atuais do banco. O que esta camada adiciona é uma leitura **estruturada e auditável de como a decisão muda quando as premissas mudam**. Ou seja, a análise de sensibilidade não é um anexo do modelo: ela é o próprio mecanismo pelo qual a camada complementar gera valor para o parceiro.

Como os parâmetros $u$, $r_{ic}$ e $LGD$ são fixados pelo parceiro, três grupos de parâmetros gerenciais concentram a maior parte da incerteza relevante para a tomada de decisão neste modelo:

- **$T$ (tempo médio de permanência no produto)**: é uma estimativa de comportamento fornecida pelo parceiro, sujeita a mudanças no perfil do cliente e a estratégias de retenção. Variações em $T$ deslocam linearmente o limiar $PD^{*}$ da carteira.
- **$\rho$ (razão `over30mob3` / `pd_produto`)**: é uma regra de bolso agregada que conecta o baseline histórico (em escala over) à carteira otimizada (em escala PD). Variações em $\rho$ apertam ou relaxam as Restrições 1 e 2.
- **Baselines de inadimplência ($\text{InadFis}_{\text{base}}$, $\text{InadFin}_{\text{base}}$)**: refletem o apetite de risco da instituição. Reduzi-los expressa apetite mais conservador e reduz o tamanho admissível da carteira.

A análise de sensibilidade sobre esses parâmetros permite que o modelo entregue, na prática, os três pilares de valor declarados no entendimento de negócio do projeto:

1. **Fonte adicional de confiabilidade (validação cruzada).** Ao executar o LP sob diferentes valores realistas de $T$, $\rho$ e baselines, é possível confrontar os limites sugeridos pela camada complementar com os limites produzidos pelos modelos não-lineares já em uso. Convergências entre as duas leituras reforçam a confiança na decisão; divergências sinalizam clientes que merecem revisão humana. Sem a análise de sensibilidade, a comparação só existiria sob uma única parametrização — o que dá uma falsa sensação de robustez.
2. **Simulação e comparação de cenários.** A camada complementar não pretende dizer ao banco "qual é a verdade", mas oferecer ao comitê de crédito a possibilidade de **comparar carteiras ótimas sob cenários distintos** (apetite mais conservador, horizonte de retenção menor, deterioração da regra $\rho$, etc.). Esse é exatamente o ganho mensurado pela seção 1 do entendimento de negócio: "criação de simulação de cenários como ferramenta decisória", inexistente nas abordagens tradicionais.
3. **Explicitação do trade-off risco × retorno.** Ao mostrar, por exemplo, quanto de receita esperada é cedida ao apertar o baseline de inadimplência financeira em 1 ponto percentual, ou quanto se gasta em PD adicional ao alongar o horizonte $T$, a sensibilidade transforma o trade-off — hoje implícito nos modelos não-lineares — em uma quantidade auditável que pode ser discutida entre Políticas de Crédito, Data Science e o comitê executivo.

Em resumo, **dado que a camada do projeto é complementar, a análise de sensibilidade não é um exercício acadêmico sobre o modelo, e sim o próprio modo de operação da solução**: o LP é executado repetidas vezes sob diferentes parametrizações, e o que se entrega ao time de políticas não é um único número de limite por cliente, mas o mapa de como esses limites se movem em função das premissas. É esse mapa que dá confiabilidade adicional às decisões existentes e fornece base quantitativa para discussões de governança que antes dependiam apenas de julgamento.

### 2) Variações na função objetivo

A função objetivo do modelo é dada por:

$$
\max Z = \sum_{i} L_i \cdot P\_contrato_i \cdot \left( T \cdot u \cdot r_{ic} - PD_i \cdot LGD \right)
$$

O coeficiente que multiplica $L_i$ para cada cliente $i$ é:

$$
P\_contrato_i \cdot (T \cdot u \cdot r_{ic} - PD_i \cdot LGD)
$$

Como $u$, $r_{ic}$ e $LGD$ são fixos por orientação do parceiro, a única alavanca da função objetivo é o horizonte $T$. Variações em $T$ e em $PD_i$ alteram diretamente o retorno esperado da concessão de crédito e podem modificar a composição ótima da carteira.

Os principais efeitos dessas variações são:

- **Magnitude da contribuição.** Quanto maior o coeficiente líquido, maior o incentivo para o solver aumentar $L_i$ até os limites impostos pelas restrições operacionais.
- **Sinal do coeficiente.** Se o termo $(T \cdot u \cdot r_{ic} - PD_i \cdot LGD)$ se torna negativo, o cliente passa a gerar prejuízo esperado por real concedido.
- **Sensibilidade do limiar de rentabilidade.** Existe um valor crítico de inadimplência dado por:

$$
PD^{*} = \frac{T \cdot u \cdot r_{ic}}{LGD}
$$

Clientes com $PD_i > PD^{*}$ tendem a ser descartados pelo modelo.


#### Exemplo numérico

Considere os seguintes parâmetros:

- $T = 22$ meses
- $u = 0{,}75$
- $r_{ic} = 0{,}0175$
- $T \cdot u \cdot r_{ic} = 0{,}28875$
- $LGD = 0{,}80$

Nesse cenário:

$$
PD^{*} = \frac{0{,}28875}{0{,}80}
\approx 0{,}361
$$

ou aproximadamente $36{,}1\%$, logo acima da média do `pd_produto` dos aprovados ($PD \approx 0{,}32$).

Considere dois clientes hipotéticos:

| Cliente | $PD_i$ | $P\_contrato_i$ |
|---|---|---|
| A | 0,30 | 0,70 |
| B | 0,38 | 0,70 |

Assuma, para fins ilustrativos:

$$
L_i = R\$ 5.000
$$


#### Cenário base ($T = 22$ meses)

#### Cliente A

Coeficiente unitário:

$$
0{,}28875 - 0{,}30 \cdot 0{,}80
$$

$$
= +0{,}04875
$$

Contribuição esperada:

$$
5.000 \cdot 0{,}70 \cdot 0{,}04875
\approx 170{,}63
$$

Como a contribuição é positiva, o cliente permanece economicamente viável e tende a receber oferta de crédito.


#### Cliente B

Coeficiente unitário:

$$
0{,}28875 - 0{,}38 \cdot 0{,}80
$$

$$
= -0{,}01525
$$

Contribuição esperada:

$$
5.000 \cdot 0{,}70 \cdot (-0{,}01525)
\approx -53{,}38
$$

Como a contribuição esperada é negativa, o solver tende a atribuir:

$$
L_B \approx 0
$$

e o cliente é removido da carteira.


#### Cenário sensibilizado 1 — redução de $T$ para 18 meses

Nos cenários a seguir é conveniente isolar o produto $u \cdot r_{ic} = 0{,}75 \times 0{,}0175 = 0{,}013125$ (receita unitária mensal por real de limite), de modo que o coeficiente de receita acumulada fica $T \cdot 0{,}013125$.

Considere:

$$
T = 18
$$

O novo limiar torna-se:

$$
PD^{*} = \frac{18 \cdot 0{,}013125}{0{,}80}
\approx 0{,}295
$$

O modelo torna-se mais conservador, com limiar abaixo da média dos aprovados ($PD = 0{,}32$).

##### Cliente A

Novo coeficiente:

$$
0{,}23625 - 0{,}30 \cdot 0{,}80
= -0{,}00375
$$

O cliente passa a ser descartado.

##### Cliente B

Novo coeficiente:

$$
0{,}23625 - 0{,}38 \cdot 0{,}80
= -0{,}06775
$$

O cliente permanece descartado, com prejuízo esperado ainda maior.


#### Cenário sensibilizado 2 — aumento de $T$ para 26 meses

Considere:

$$
T = 26
$$

Novo limiar:

$$
PD^{*} = \frac{26 \cdot 0{,}013125}{0{,}80}
\approx 0{,}427
$$

O modelo torna-se menos conservador.

##### Cliente A

Novo coeficiente:

$$
0{,}34125 - 0{,}30 \cdot 0{,}80
= +0{,}10125
$$

A contribuição esperada mais que dobra em relação ao cenário base.

##### Cliente B

Novo coeficiente:

$$
0{,}34125 - 0{,}38 \cdot 0{,}80
= +0{,}03725
$$

O coeficiente torna-se positivo. Assim, o cliente passa da condição de descarte para a condição de elegível à oferta.


#### Leitura dos resultados

A análise evidencia a existência de uma região de fronteira no modelo. A faixa de PD que muda de classificação entre os cenários considerados é exatamente o intervalo entre os limiares $PD^{*}_{T=18} \approx 0{,}295$ e $PD^{*}_{T=26} \approx 0{,}427$: dentro dessa faixa, a elegibilidade do cliente depende do valor adotado para $T$. Clientes com $PD_i < 0{,}295$ permanecem lucrativos mesmo no cenário mais conservador, enquanto clientes com $PD_i > 0{,}427$ permanecem inviáveis em qualquer cenário razoável. Em torno desse intervalo, pequenas alterações em $\rho$ ou nos baselines de inadimplência também podem reclassificar clientes na fronteira.

Vale notar que o efeito de $T$ não se limita à função objetivo. Como $T$ altera o limiar $PD^{*}$, ele muda implicitamente a composição da carteira $S$ que passa pelo pós-processamento, o que por sua vez muda a tensão das Restrições 1 e 2: um $T$ menor (mais conservador) reduz a carteira aceita e tende a folgar as restrições agregadas de inadimplência; um $T$ maior amplia a carteira, incluindo clientes de PD mais alta e apertando as restrições. Esse efeito cascata reforça a importância de $T$ como parâmetro gerencial estruturante, e não apenas como ajuste na escala da receita esperada.

##### Veredito: a carteira é moderadamente frágil ao parâmetro $T$

Com base nos cenários analisados, a solução ótima **não pode ser considerada robusta de forma uniforme**. Uma variação de ±18% no horizonte $T$ (de 22 para 18 ou 26 meses) — perfeitamente plausível em um contexto de mudanças de comportamento do cliente ou de estratégias de retenção — é suficiente para inverter a decisão de oferta de clientes com $PD$ na faixa de $[0{,}295; 0{,}427]$. Como a média do `pd_produto` dos aprovados na base é de aproximadamente $0{,}32$, **uma fração relevante da carteira recomendada está exatamente nessa zona de fronteira**, e não no núcleo robusto.

A leitura prática é a seguinte:

- A carteira recomendada deve ser entendida como composta por dois subconjuntos: um **núcleo robusto** ($PD_i < 0{,}295$), cuja oferta se mantém em qualquer cenário razoável de $T$, e uma **camada de fronteira** ($0{,}295 \leq PD_i \leq 0{,}427$), cuja oferta é sensível ao valor adotado para $T$.
- Como a camada de fronteira concentra a maior parte do volume da carteira, **o modelo é moderadamente frágil** em termos de composição final, ainda que seja robusto na seleção dos clientes de menor risco.
- Operacionalmente, isso implica que o valor de $T$ deve ser tratado como **decisão gerencial explícita do comitê de crédito**, e não apenas como input técnico do parceiro. Recomenda-se a execução do modelo em pelo menos três cenários ($T = 18$, $22$, $26$) antes de cada onda de ofertas, com a decisão final consolidada a partir da interseção dos resultados (núcleo robusto) e da decisão deliberada do comitê sobre a camada de fronteira.

Do ponto de vista gerencial, a análise de sensibilidade transforma a fragilidade identificada em insumo de governança: em vez de esconder a incerteza dentro de um único número de retorno esperado, ela explicita quais decisões podem ser delegadas ao modelo (núcleo robusto) e quais exigem julgamento humano (camada de fronteira).



#### Variação de demanda

A demanda no modelo é representada pelo $score\_propensao\_contrato$, normalizado em $P\_contrato_i \in [0, 1]$. Esse parâmetro entra como fator multiplicativo do coeficiente da função objetivo:

$$c_i = P\_contrato_i \cdot (u \cdot r_{ic} - PD_i \cdot LGD)$$

Variações em $P\_contrato_i$ não afetam restrições, apenas o coeficiente $c_i$ do cliente $i$ na função objetivo. Cenários reais que ocasionam essa variação vão desde campanhas de marketing que aumentam a propensão de aceite até mudanças no cenário competitivo (concorrentes ofertando produtos mais atrativos reduzem $P\_contrato$) ou recalibrações do próprio modelo de propensão pelo time de Data Science.

Para clientes **na carteira** (variáveis básicas), o range de variação de $c_i$ define a robustez da solução. Se $P\_contrato_i$ oscilar amplamente sem alterar a composição da carteira, a solução é robusta. Se uma pequena variação já desloca clientes da carteira, a solução é frágil naquele segmento.

Para clientes **descartados** (variáveis não-básicas), aplica-se o conceito de **custo reduzido** $\bar{c}_i$, que indica o quanto $c_i$ precisaria aumentar para o cliente entrar na base ótima. Como $c_i$ é linear em $P\_contrato_i$, é possível calcular diretamente o valor mínimo de $P\_contrato_i$ que viabiliza o cliente:

$$P\_contrato_i^{\text{mín}} = \frac{c_i + |\bar{c}_i|}{(u \cdot r_{ic} - PD_i \cdot LGD)}$$

(válido apenas quando o termo entre parênteses é positivo, ou seja, quando o cliente tem retorno por real positivo).

**Exemplo numérico:** considere um cliente com $PD_i = 0{,}35$, $LGD = 0{,}80$, $u = 0{,}75$, $r_{ic} = 0{,}0175$ e $P\_contrato_i = 0{,}20$ atualmente. O termo de retorno por real é:

$$u \cdot r_{ic} - PD_i \cdot LGD = 0{,}013125 - 0{,}35 \cdot 0{,}80 = 0{,}013125 - 0{,}280 = -0{,}267$$

Como o termo é negativo, esse cliente nunca entraria na carteira independentemente de $P\_contrato_i$, pois aumentar a propensão de um cliente com retorno por real negativo apenas amplifica a perda esperada.

Isso ilustra que a variação de demanda só é capaz de "salvar" clientes cujo termo de risco-retorno por real já é positivo. Para clientes com $PD_i$ muito alto e $LGD = 0{,}80$, a única alavanca é a melhora do score interno (que reduz $PD_i$).

Em contrapartida, um cliente com $PD_i = 0{,}015$ tem termo $0{,}013125 - 0{,}012 = 0{,}001125$, marginalmente positivo. Para esse cliente, pequenas variações em $P\_contrato_i$ alteram significativamente sua atratividade relativa, e ele é candidato natural a campanhas de ativação.

#### Variação de custos

Os custos do modelo estão concentrados no termo $PD_i \cdot LGD$ da função objetivo, que representa a perda esperada por real concedido. Considerando que o parceiro fornece $LGD = 0{,}80$ como parâmetro fixo de planejamento, a perda esperada por real para um cliente com $PD_i$ é $0{,}80 \cdot PD_i$. O coeficiente de cada cliente fica:

$$c_i = P\_contrato_i \cdot (0{,}013125 - 0{,}80 \cdot PD_i)$$

A variação dos custos pode vir por dois caminhos:

**Variação do LGD:** embora fornecido como fixo, o LGD reflete a expectativa de recuperação em caso de default, e essa expectativa muda com o ciclo econômico. Em recessões, a recuperação piora (clientes inadimplentes têm menos ativos para pagar, processos de cobrança rendem menos), e o LGD efetivo pode subir. Em expansões, o oposto. Sensibilidade ao LGD é, portanto, sensibilidade ao ciclo macroeconômico.

**Exemplo numérico:** considere um cliente com LGD de 0,80 (80%). O retorno por real é nulo quando:

$$0{,}013125 - 0{,}80 \cdot PD_i = 0 \implies PD_i = \frac{0{,}013125}{0{,}80} = 0{,}01641$$

Ou seja, com $LGD = 0{,}80$, apenas clientes com $PD_i < 1{,}64\%$ têm retorno por real positivo. Se um cenário recessivo elevar o LGD para 0,90, o ponto de quebra cai para $PD_i < 1{,}46\%$, e todos os clientes com $PD_i$ entre 1,46% e 1,64% saem da carteira. Inversamente, se uma melhora no ciclo reduzir o LGD para 0,70, o ponto de quebra sobe para $PD_i < 1{,}88\%$, ampliando o universo elegível.

A relação entre variação de $Z^*$ e variação de LGD, mantendo a base ótima, é linear e direta dentro do range de validade da base atual:

$$\Delta Z^* = -\Delta LGD \cdot \sum_{i \in \text{base}} P\_contrato_i \cdot PD_i \cdot L_i$$

**Variação da receita ($r_{ic}$):** a taxa de interchange é regulada pelo Banco Central do Brasil, e mudanças regulatórias (como o teto imposto em 2022 para cartões de débito, e a discussão em andamento sobre cartões de crédito) alteram diretamente a receita por real concedido. Uma queda de $r_{ic}$ de $0{,}0175$ para $0{,}0150$ reduz o termo de receita de $0{,}013125$ para $0{,}01125$, apertando o ponto de quebra para $PD_i < 1{,}41\%$ (com LGD 0,80) e reduzindo proporcionalmente o retorno esperado de todos os clientes da carteira.

#### Variação de política

A política do banco é representada no modelo pelos parâmetros $L_{\max,i}$ (teto de limite por perfil, Restrição 3) e $\alpha_i$ (multiplicador de alavancagem por faixa de risco, parâmetro da Restrição 5), além dos baselines de inadimplência física e financeira (Restrições 1 e 2). Diferentemente dos parâmetros de capacidade, demanda e custos, esses são parâmetros **decididos** pelo banco, e a análise de sensibilidade fornece o argumento quantitativo para defender ou contestar cada decisão.

**Teto de limite ($L_{\max,i}$):** se o banco quiser simular "vale a pena subir o teto de R\$ 25.000 para R\$ 30.000 para clientes de alta renda?", a resposta vem do preço-sombra $y_3^{(i)}$ da Restrição 3, dentro de seu range de validade. A relação é:

$$\Delta Z^* = y_3^{(i)} \cdot \Delta L_{\max,i}$$

**Exemplo numérico:** suponha que, para o segmento de alta renda, $y_3 = 0{,}006$ (ou seja, cada real adicional de teto rende 0,6 centavo de retorno esperado por cliente naquele segmento). Para uma elevação de $\Delta L_{\max} = R\$ 5.000$ e um segmento com 8.000 clientes, o ganho marginal total é:

$$\Delta Z^* = 8000 \cdot 0{,}006 \cdot 5000 = R\$ 240.000$$

A decisão de política passa, então, a ser informada: vale a pena subir o teto se o ganho de R\$ 240 mil supera o risco adicional capturado pela Restrição 2 de inadimplência financeira. Pela folga complementar, se a Restrição 3 está ativa para esse segmento ($y_3 > 0$) e a Restrição 2 não está ($y_2 = 0$), o aumento é dominantemente positivo. Se ambas estão ativas, há trade-off, e o ganho líquido depende da magnitude relativa dos preços-sombra.

**Baseline de inadimplência financeira ($InadFin_{\text{base}}$):** o preço-sombra $y_2$ da Restrição 2 quantifica quanto o banco "deixa de ganhar" pela tolerância atual de inadimplência. Se $y_2 = 0{,}015$, afrouxar o baseline em 1 ponto percentual rende $0{,}015 \times 0{,}01 \times \sum L_i$ unidades adicionais em $Z^*$. Para uma carteira de R\$ 100 milhões, isso equivale a R\$ 15 mil de retorno adicional por ponto percentual de tolerância, fornecendo ao time de políticas a base quantitativa para negociar com o time de risco.

---

Em conjunto, as quatro análises fornecem ao time de políticas de crédito respostas quantitativas para perguntas como: vale a pena aumentar o teto de limite? Qual o impacto de uma redução no LGD? Que segmentos podem ser ativados caso a propensão de contrato aumente? Como a carteira se reorganiza diante de uma piora na capacidade financeira média dos clientes?

Cada uma dessas decisões gera um custo ou ganho dentro do range de validade da base ótima. Para variações que ultrapassem esse range, o modelo deve ser reexecutado, e técnicas complementares podem ser consideradas para incorporar formalmente a incerteza paramétrica.

O modelo proposto depende de dados que não descrevem toda a carteira: `over30mob3` mede apenas atraso nos três primeiros meses e só existe para clientes que já contrataram. Isso limita a análise de inadimplência, pois clientes recusados ou sem contratação não entram no histórico observado.

Também há uma hipótese importante no uso do `score_propensao_contrato`: a normalização coloca o score entre 0 e 1, mas só muda a escala dos valores, sem calibrar esse número com a contratação observada. Por isso, ele não garante que represente a demanda real pelo cartão. Outro ponto é o tratamento do `delta_capacidade_pagamento` negativo, já que esses clientes são retirados antes da otimização, e não avaliados pelo próprio modelo.

Se o custo da inadimplência aumentar, a parcela $PD_i \cdot LGD$ cresce na função objetivo e reduz o retorno líquido esperado do cliente. Com isso, a solução ótima tende a conceder limites menores e a retirar clientes de maior risco da oferta. Se o `delta_capacidade_pagamento` diminuir ou ficar negativo, a restrição $L_i \leq \alpha_i \cdot CP_i$ reduz diretamente o limite possível ou leva o cliente para a pré-filtragem.

Na tomada de decisão da empresa, essas variações mudam quem recebe oferta e qual limite deve ser aprovado.

### 3. Restrições e preços sombra

### 4. Tomada de decisão em ambiente real

Considerando a formulação do modelo de otimização apresentada nas seções anteriores, a análise de sensibilidade se torna peça fundamental para orientar a tomada de decisão em ambientes reais, permitindo avaliar como variações em parâmetros impactam a solução ótima em cenários como baixa concessão de crédito. Os objetos de análise são:

1. **Coeficientes da função objetivo:** Indicam a sensibilidade da contribuição de cada cliente e o intervalo em que permanecem válidos.
2. **Lados‑direitos das restrições:** Mostram onde há folga ou aperto, por meio do preço‑sombra e seu range de validade.

Nesse sentido, esse range fornece ao gestor um mapa de quanto cada decisão de política custa ou rende em termos de retorno esperado da carteira. Por exemplo, se o banco quiser aumentar a concessão de crédito, ele pode aumentar os parâmetros de forma gradual e acompanhar a resposta do modelo.

Cabe ressaltar que a análise de sensibilidade clássica é **local**: cada preço-sombra e cada range de coeficiente vale apenas dentro de um intervalo em que a base ótima não muda. Para incertezas grandes, fora desse intervalo, a análise precisa ser reexecutada.

> **Observação:** ao analisar esses objetos, podemos ainda ganhar eficiência explorando a **dualidade** do modelo. Quando o número de variáveis (m) excede o número de restrições (n), a formulação dual apresenta menos restrições funcionais que a primal. Resolver o problema dual com o método simplex costuma demandar menos iterações, reduzindo significativamente o tempo de processamento e possibilitando simulações de política mais ágeis.

Por conseguinte, foram analisados quatro cenários aplicáveis em ambiente real:

#### Variação de capacidade

A capacidade do cliente está representada no modelo pelo $delta\_capacidade\_pagamento$ ($CP_i$), parâmetro da Restrição 5 de alavancagem dinâmica:

$$L_i \leq \alpha_i \cdot CP_i$$

$CP_i$ é uma variável estimada e sujeita a incerteza, pois depende da renda estimada do cliente e das dívidas abertas observadas em horizonte de 30 dias, ambas podendo variar entre safras. Alguns exemplos reais como perda de emprego, redução de renda informal, contratação de outros produtos de crédito no mesmo período ou choques macroeconômicos afetam essa variável.

O impacto direto da variação de $CP_i$ é o estreitamento (ou afrouxamento) do teto de alavancagem para aquele cliente. Como a Restrição 5 é geralmente ativa para clientes de baixo a médio risco, ou seja, o valor da variável está exatamente no limite imposto pela restrição, o preço-sombra $y_5^{(i)}$ associado a essa restrição é tipicamente positivo e a relação é:

$$\Delta Z^* = y_5^{(i)} \cdot \alpha_i \cdot \Delta CP_i$$

**Exemplo numérico:** considere um cliente com $\alpha_i = 3$ e $CP_i = R\$ 2.000$, recebendo $L_i = R\$ 6.000$ na solução atual. Se uma reestimativa indicar $CP_i = R\$ 1.700$ (queda de R\$ 300), o novo teto viável passa a $L_i \leq 3 \times 1700 = R\$ 5.100$. Supondo $y_5^{(i)} = 0{,}010$ (cada real adicional de capacidade rende 1 centavo de retorno esperado), a perda em $Z^*$ por esse cliente é $0{,}010 \times 3 \times 300 = R\$ 9$. Em escala de carteira, com milhares de clientes afetados, o efeito agregado é substancial.

Adicionalmente, se a queda de $CP_i$ for severa o suficiente para zerar ou tornar negativo o valor, o cliente sai da pré-filtragem e deixa de receber oferta, alterando estruturalmente a composição da carteira. Esse é o tipo de cenário em que o banco precisa decidir antecipadamente: revisar parâmetros $\alpha_i$ (multiplicador de alavancagem) para compensar ou aceitar a redução natural da carteira.

#### Variação de demanda

A demanda no modelo é representada pelo $score\_propensao\_contrato$, normalizado em $P\_contrato_i \in [0, 1]$. Esse parâmetro entra como fator multiplicativo do coeficiente da função objetivo:

$$c_i = P\_contrato_i \cdot (u \cdot r_{ic} - PD_i \cdot LGD)$$

Variações em $P\_contrato_i$ não afetam restrições, apenas o coeficiente $c_i$ do cliente $i$ na função objetivo. Cenários reais que ocasionam essa variação vão desde campanhas de marketing que aumentam a propensão de aceite até mudanças no cenário competitivo (concorrentes ofertando produtos mais atrativos reduzem $P\_contrato$) ou recalibrações do próprio modelo de propensão pelo time de Data Science.

Para clientes **na carteira** (variáveis básicas), o range de variação de $c_i$ define a robustez da solução. Se $P\_contrato_i$ oscilar amplamente sem alterar a composição da carteira, a solução é robusta. Se uma pequena variação já desloca clientes da carteira, a solução é frágil naquele segmento.

Para clientes **descartados** (variáveis não-básicas), aplica-se o conceito de **custo reduzido** $\bar{c}_i$, que indica o quanto $c_i$ precisaria aumentar para o cliente entrar na base ótima. Como $c_i$ é linear em $P\_contrato_i$, é possível calcular diretamente o valor mínimo de $P\_contrato_i$ que viabiliza o cliente:

$$P\_contrato_i^{\text{mín}} = \frac{c_i + |\bar{c}_i|}{(u \cdot r_{ic} - PD_i \cdot LGD)}$$

(válido apenas quando o termo entre parênteses é positivo, ou seja, quando o cliente tem retorno por real positivo).

**Exemplo numérico:** considere um cliente com $PD_i = 0{,}35$, $LGD = 0{,}80$, $u = 0{,}75$, $r_{ic} = 0{,}0175$ e $P\_contrato_i = 0{,}20$ atualmente. O termo de retorno por real é:

$$u \cdot r_{ic} - PD_i \cdot LGD = 0{,}013125 - 0{,}35 \cdot 0{,}80 = 0{,}013125 - 0{,}280 = -0{,}267$$

Como o termo é negativo, esse cliente nunca entraria na carteira independentemente de $P\_contrato_i$, pois aumentar a propensão de um cliente com retorno por real negativo apenas amplifica a perda esperada.

Isso ilustra que a variação de demanda só é capaz de "salvar" clientes cujo termo de risco-retorno por real já é positivo. Para clientes com $PD_i$ muito alto e $LGD = 0{,}80$, a única alavanca é a melhora do score interno (que reduz $PD_i$).

Em contrapartida, um cliente com $PD_i = 0{,}015$ tem termo $0{,}013125 - 0{,}012 = 0{,}001125$, marginalmente positivo. Para esse cliente, pequenas variações em $P\_contrato_i$ alteram significativamente sua atratividade relativa, e ele é candidato natural a campanhas de ativação.

#### Variação de custos

Os custos do modelo estão concentrados no termo $PD_i \cdot LGD$ da função objetivo, que representa a perda esperada por real concedido. Considerando que o parceiro fornece $LGD = 0{,}80$ como parâmetro fixo de planejamento, a perda esperada por real para um cliente com $PD_i$ é $0{,}80 \cdot PD_i$. O coeficiente de cada cliente fica:

$$c_i = P\_contrato_i \cdot (0{,}013125 - 0{,}80 \cdot PD_i)$$

A variação dos custos pode vir por dois caminhos:

**Variação do LGD (baseline 0,80):** embora fornecido como fixo, o LGD reflete a expectativa de recuperação em caso de default, e essa expectativa muda com o ciclo econômico. Em recessões, a recuperação piora (clientes inadimplentes têm menos ativos para pagar, processos de cobrança rendem menos), e o LGD efetivo pode subir. Em expansões, o oposto. Sensibilidade ao LGD é, portanto, sensibilidade ao ciclo macroeconômico.

**Exemplo numérico:** considere um cliente com LGD de 0,80 (80%). O retorno por real é nulo quando:

$$0{,}013125 - 0{,}80 \cdot PD_i = 0 \implies PD_i = \frac{0{,}013125}{0{,}80} = 0{,}01641$$

Ou seja, com $LGD = 0{,}80$, apenas clientes com $PD_i < 1{,}64\%$ têm retorno por real positivo. Se um cenário recessivo elevar o LGD para 0,90, o ponto de quebra cai para $PD_i < 1{,}46\%$, e todos os clientes com $PD_i$ entre 1,46% e 1,64% saem da carteira. Inversamente, se uma melhora no ciclo reduzir o LGD para 0,70, o ponto de quebra sobe para $PD_i < 1{,}88\%$, ampliando o universo elegível.

A relação entre variação de $Z^*$ e variação de LGD, mantendo a base ótima, é linear e direta dentro do range de validade da base atual:

$$\Delta Z^* = -\Delta LGD \cdot \sum_{i \in \text{base}} P\_contrato_i \cdot PD_i \cdot L_i$$

**Variação da receita ($r_{ic}$):** a taxa de interchange é regulada pelo Banco Central do Brasil, e mudanças regulatórias (como o teto imposto em 2022 para cartões de débito, e a discussão em andamento sobre cartões de crédito) alteram diretamente a receita por real concedido. Uma queda de $r_{ic}$ de $0{,}0175$ para $0{,}0150$ reduz o termo de receita de $0{,}013125$ para $0{,}01125$, apertando o ponto de quebra para $PD_i < 1{,}41\%$ (com LGD 0,80) e reduzindo proporcionalmente o retorno esperado de todos os clientes da carteira.

#### Variação de política

A política do banco é representada no modelo pelos parâmetros $L_{\max,i}$ (teto de limite por perfil, Restrição 3) e $\alpha_i$ (multiplicador de alavancagem por faixa de risco, parâmetro da Restrição 5), além dos baselines de inadimplência física e financeira (Restrições 1 e 2). Diferentemente dos parâmetros de capacidade, demanda e custos, esses são parâmetros **decididos** pelo banco, e a análise de sensibilidade fornece o argumento quantitativo para defender ou contestar cada decisão.

**Teto de limite ($L_{\max,i}$):** se o banco quiser simular "vale a pena subir o teto de R\$ 25.000 para R\$ 30.000 para clientes de alta renda?", a resposta vem do preço-sombra $y_3^{(i)}$ da Restrição 3, dentro de seu range de validade. A relação é:

$$\Delta Z^* = y_3^{(i)} \cdot \Delta L_{\max,i}$$

**Exemplo numérico:** suponha que, para o segmento de alta renda, $y_3 = 0{,}006$ (ou seja, cada real adicional de teto rende 0,6 centavo de retorno esperado por cliente naquele segmento). Para uma elevação de $\Delta L_{\max} = R\$ 5.000$ e um segmento com 8.000 clientes, o ganho marginal total é:

$$\Delta Z^* = 8000 \cdot 0{,}006 \cdot 5000 = R\$ 240.000$$

A decisão de política passa, então, a ser informada: vale a pena subir o teto se o ganho de R\$ 240 mil supera o risco adicional capturado pela Restrição 2 de inadimplência financeira. Pela folga complementar, se a Restrição 3 está ativa para esse segmento ($y_3 > 0$) e a Restrição 2 não está ($y_2 = 0$), o aumento é dominantemente positivo. Se ambas estão ativas, há trade-off, e o ganho líquido depende da magnitude relativa dos preços-sombra.

**Baseline de inadimplência financeira ($InadFin_{\text{base}}$):** o preço-sombra $y_2$ da Restrição 2 quantifica quanto o banco "deixa de ganhar" pela tolerância atual de inadimplência. Se $y_2 = 0{,}015$, afrouxar o baseline em 1 ponto percentual rende $0{,}015 \times 0{,}01 \times \sum L_i$ unidades adicionais em $Z^*$. Para uma carteira de R\$ 100 milhões, isso equivale a R\$ 15 mil de retorno adicional por ponto percentual de tolerância, fornecendo ao time de políticas a base quantitativa para negociar com o time de risco.

---

Em conjunto, as quatro análises fornecem ao time de políticas de crédito respostas quantitativas para perguntas como: vale a pena aumentar o teto de limite? Qual o impacto de uma redução no LGD? Que segmentos podem ser ativados caso a propensão de contrato aumente? Como a carteira se reorganiza diante de uma piora na capacidade financeira média dos clientes?

Cada uma dessas decisões gera um custo ou ganho dentro do range de validade da base ótima. Para variações que ultrapassem esse range, o modelo deve ser reexecutado, e técnicas complementares podem ser consideradas para incorporar formalmente a incerteza paramétrica.