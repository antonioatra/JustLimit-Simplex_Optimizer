## A) Modelagem Matemática e Representação do Problema

### 1) Contexto do problema de otimização

O Banco Pan é uma instituição financeira brasileira voltada ao crédito massificado para pessoas físicas, com forte presença em financiamento de veículos, crédito consignado e cartões de crédito. Parte central de sua operação consiste na concessão de cartões de crédito para clientes correntistas de diferentes perfis socioeconômicos, produto estratégico tanto para a geração de receita quanto para a inclusão financeira de públicos historicamente subatendidos pelo sistema bancário tradicional.

No processo de concessão de cartões, o banco precisa determinar, para cada cliente elegível, qual será o limite de crédito pré-aprovado. Tal decisão deve equilibrar simultaneamente os interesses do banco, que busca maximizar retorno financeiro, com a capacidade real de pagamento do cliente e com o risco de inadimplência associado a cada perfil.

O problema central reside no fato de que a relação entre limite concedido e resultado financeiro não é linear. Um limite muito baixo pode frustrar o cliente, reduzir o uso do produto e diminuir a receita gerada pelo cartão, especialmente a receita de interchange, que depende diretamente do volume transacionado. Por outro lado, um limite muito alto pode incentivar um endividamento incompatível com a capacidade financeira do cliente, elevando a probabilidade de inadimplência e, consequentemente, aumentando as perdas da instituição. Encontrar o ponto ótimo entre esses dois extremos, de forma individualizada para milhares de clientes simultaneamente, é um desafio que ultrapassa a capacidade de análise manual.

Além da calibração individual do limite, o banco precisa decidir quais clientes devem ou não receber oferta de crédito. Nem todo cliente elegível é, de fato, rentável para a instituição; clientes com probabilidade de inadimplência muito elevada podem apresentar retorno esperado negativo, independentemente do limite concedido. A decisão de ofertar ou não crédito é, portanto, tão importante quanto a decisão de quanto ofertar.

Atualmente, esse processo é conduzido de forma empírica, com base em regras de negócio estabelecidas pelo time de políticas de crédito a partir de análises históricas e julgamento especializado. Embora funcional, essa abordagem não garante a otimização global da carteira, pode ser inconsistente entre diferentes analistas e não incorpora de forma sistemática as múltiplas variáveis disponíveis sobre cada cliente. A ausência de uma metodologia formal de otimização implica, na prática, que o banco pode estar perdendo receita ao ser conservador demais com clientes de bom perfil, ou assumindo risco desnecessário ao ser liberal com clientes de perfil mais arriscado.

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

**score_interno**
É o score de crédito desenvolvido internamente pelo banco, treinado com dados históricos de clientes que utilizaram o produto cartão. Trata-se do output de um modelo de machine learning cujo objetivo é discriminar a probabilidade de inadimplência no produto, ou seja, é a fonte a partir da qual o pd_produto é calibrado. No contexto do modelo de otimização, o score_interno não é utilizado diretamente como variável, mas sua importância é fundamental: é ele que garante a qualidade e a especificidade do pd_produto para o produto cartão, diferenciando-o dos scores genéricos de mercado disponíveis na base.

**score_propensao_contrato**
Representa a propensão do cliente a aceitar e contratar o produto cartão de crédito caso receba uma oferta. Trata-se de um score interno desenvolvido pelo banco para estimar a conversão de ofertas em contratos efetivos. Sua inclusão na função objetivo é fundamental para tornar o modelo economicamente realista: sem essa variável, o modelo assumiria que todo cliente ofertado necessariamente contrataria o produto, superestimando o retorno esperado. Na prática, a receita esperada de um cliente só se materializa se ele de fato contratar o cartão, de modo que o retorno de cada cliente deve ser ponderado pela sua probabilidade real de conversão.

Por estar expresso em escala ordinal de centenas, o score_propensao_contrato não representa diretamente uma probabilidade e precisa ser convertido para o intervalo $[0, 1]$ antes de entrar no modelo como parâmetro $P\_contrato_i$. A abordagem adotada é a normalização min-max:

$$P\_contrato_i = \frac{score\_propensao\_contrato_i - \min}{\max - \min}$$

Essa transformação preserva a ordenação original do score, clientes com score maior continuam tendo maior probabilidade de contratar, e é calculada antes da execução do modelo a partir dos valores mínimo e máximo observados na base.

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

O fator $P\_contrato_i$ escala o retorno líquido pela probabilidade de o cliente aceitar a oferta e contratar o cartão. Sem esse fator, o modelo assumiria conversão total da carteira, superestimando o retorno esperado. Por ser calculado a partir do score_propensao_contrato via normalização min-max antes da execução do modelo, $P\_contrato_i$ é um parâmetro fixo que não afeta a linearidade da formulação.

O fator $L_i$ amplifica todos os efeitos acima proporcionalmente: um limite maior aumenta tanto a receita quanto a perda esperada na mesma razão, e o solver encontra, para cada cliente, o valor de $L_i$ que maximiza a contribuição individual à carteira dentro dos limites impostos pelas restrições.



### 5) Objetivo do modelo

O modelo de otimização tem como objetivo determinar, de forma matemática e sistemática, qual limite pré-aprovado de cartão de crédito deve ser concedido a cada cliente correntista elegível, de modo a:

Maximizar a receita líquida esperada da carteira, considerando simultaneamente a probabilidade real de cada cliente contratar o produto, a receita de interchange gerada pelo uso do cartão e a perda esperada por inadimplência, ponderada pelo $LGD$ fornecido pelo parceiro, substituindo a atual definição empírica de limites por uma decisão baseada em evidências quantitativas.

Individualizar a decisão de concessão, encontrando para cada cliente o limite que otimiza sua contribuição esperada para a carteira, respeitando seu perfil de risco e capacidade financeira, ao invés de aplicar faixas genéricas de limite por segmento como ocorre em abordagens mais simplificadas. Clientes para os quais nenhum limite viável gera retorno positivo são identificados e descartados automaticamente no pós-processamento.

Controlar a qualidade da carteira resultante, garantindo que a inadimplência esperada da nova carteira, tanto em termos de quantidade de clientes inadimplentes quanto de volume financeiro exposto, não supere os níveis históricos da carteira atual, evitando que a maximização de receita ocorra à custa de um deterioramento inaceitável do risco.

Oferecer flexibilidade operacional ao time de políticas, permitindo que parâmetros como teto de limite por perfil de renda, multiplicador de alavancagem por faixa de risco e o próprio valor de $LGD$ sejam configuráveis antes de cada execução, adaptando o modelo às diferentes estratégias e ciclos de crédito do banco sem necessidade de reformulação matemática.



### 6) Restrições que impactam a solução ótima

#### Restrição 1 — Controle de inadimplência física da carteira


$$\text{InadFis}_{\text{resultado}} \leq \text{InadFis}_{\text{base}}$$

A inadimplência física mede a proporção média de clientes inadimplentes na carteira, de cada 100 clientes que receberem oferta e contratarem, quantos têm probabilidade de
não pagar. Por depender de uma contagem de clientes ofertados, essa métrica não possui
representação linear direta num LP puro sem variável binária de decisão de oferta.

O controle da inadimplência física é realizado em etapa de pós-processamento, após a
execução do modelo e o descarte dos clientes com $L_i < 200$. 

Se $\text{InadFis}_{\text{resultado}} \leq \text{InadFis}_{\text{base}}$, a carteira é
aceita. Caso contrário, o baseline da restrição financeira $\text{InadFin}_{\text{base}}$
é reduzido em pequenos incrementos e o modelo é reexecutado até que a inadimplência
física da carteira resultante respeite o limite histórico. Dessa forma, a restrição
financeira atua como mecanismo de controle principal dentro do solver, enquanto a
verificação física atua como critério de aceitação externo da solução, preservando
a linearidade do modelo sem abrir mão do controle sobre ambas as dimensões de risco.
Dado o conjunto $S$ de
clientes que compõem a carteira resultante, calcula-se:

$$\text{InadFis}_{\text{resultado}} = \frac{\sum_{i \in S} PD_i}{|S|}$$



O baseline é calculado a partir dos dados históricos da base antes da execução do modelo:

$$\text{InadFis}_{\text{base}} = \frac{\sum \text{over30mob3}}{n_{\text{concedidos}}}$$
A inadimplência física mede a proporção média de clientes inadimplentes na carteira. 

#### Restrição 2 — Controle de inadimplência financeira da carteira

$$\sum_{i} PD_i \cdot L_i \leq \text{InadFin}_{\text{base}} \cdot \sum_{i} L_i$$

A inadimplência financeira mede a proporção do volume total de crédito concedido exposta ao risco de inadimplência, ponderando a probabilidade de default de cada cliente pelo limite que ele recebeu. O baseline $\text{InadFin}_{\text{base}}$ é calculado antes da execução do modelo como:

$$\text{InadFin}_{\text{base}} = \frac{\sum \left( \text{over30mob3} \times L_{\text{concedido}} \right)}{\sum L_{\text{concedido}}}$$

Analogamente à Restrição 1, a expressão é linear e equivale a:

$$\sum_{i} \left( PD_i - \text{InadFin}_{\text{base}} \right) \cdot L_i \leq 0$$

Esta restrição complementa a inadimplência física: enquanto a Restrição 1 controla quantos clientes inadimplentes compõem a carteira, a Restrição 2 controla quanto em reais está exposto ao risco. Sem ela, o modelo poderia concentrar limites elevados em poucos clientes de alto risco sem violar o limite quantitativo. A combinação das duas garante controle simultâneo sobre as dimensões física e financeira do risco.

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

O modelo proposto depende de dados que não descrevem toda a carteira: `over30mob3` mede apenas atraso nos três primeiros meses e só existe para clientes que já contrataram. Isso limita a análise de inadimplência, pois clientes recusados ou sem contratação não entram no histórico observado.

Também há uma hipótese importante no uso do `score_propensao_contrato`: a normalização coloca o score entre 0 e 1, mas só muda a escala dos valores, sem calibrar esse número com a contratação observada. Por isso, ele não garante que represente a demanda real pelo cartão. Outro ponto é o tratamento do `delta_capacidade_pagamento` negativo, já que esses clientes são retirados antes da otimização, e não avaliados pelo próprio modelo.

Além disso, a solução ótima é sensível aos parâmetros econômicos utilizados na função objetivo, principalmente ao valor de $LGD$. Se o custo da inadimplência aumentar, a parcela $PD_i \cdot LGD$ cresce e reduz o retorno líquido esperado do cliente.

Com os parâmetros definidos no modelo, a receita esperada de interchange corresponde a:

$$
0{,}75 \times 0{,}0175 = 0{,}013125
$$

ou aproximadamente $1{,}31\%$ do limite concedido.

Se o banco trabalhar com $LGD = 0{,}80$, um cliente com $PD_i = 2\%$ terá perda esperada de:

$$
0{,}02 \times 0{,}80 = 0{,}016
$$

ou seja, $1{,}60\%$ do limite concedido, valor superior à receita esperada de $1{,}31\%$. Nesse caso, a contribuição líquida do cliente se torna negativa:

$$
0{,}013125 - 0{,}016 = -0{,}002875
$$

Com isso, o modelo tende a atribuir $L_i \approx 0$ para esse cliente, retirando-o automaticamente da carteira após o pós-processamento. Na prática, clientes de risco intermediário deixam de ser economicamente viáveis quando o custo da inadimplência aumenta.

Se o `delta_capacidade_pagamento` diminuir ou ficar negativo, a restrição $L_i \leq \alpha_i \cdot CP_i$ reduz diretamente o limite possível ou leva o cliente para a pré-filtragem.

Na tomada de decisão da empresa, essas variações mudam quem recebe oferta e qual limite deve ser aprovado. Isso mostra que o modelo não apenas encontra uma solução matemática ótima, mas também permite avaliar como mudanças nas condições econômicas alteram a composição da carteira e o perfil de risco assumido pelo banco.

## C) Análise de sensibilidade do modelo

### 1) Aplicação prática

A análise de sensibilidade é especialmente relevante no problema de concessão de cartão de crédito do Banco Pan porque os parâmetros que governam a função objetivo e as restrições do modelo não são valores estáticos: refletem condições de mercado, premissas operacionais e estimativas estatísticas que podem se alterar ao longo do tempo. Compreender quanto a solução ótima muda em resposta a essas variações é o que separa uma recomendação pontual de uma política de crédito robusta e auditável.

Três grupos de parâmetros concentram a maior parte da incerteza relevante para a tomada de decisão neste modelo:

- **$PD_i$ (probabilidade de inadimplência por cliente)**: é o output de um modelo de machine learning recalibrado periodicamente. Mudanças no perfil da safra, no cenário macroeconômico ou na própria recalibração do modelo podem deslocar os valores de $PD_i$ para cima ou para baixo, alterando o retorno líquido esperado de cada cliente.
- **$LGD$ (Loss Given Default)**: é fornecido pelo parceiro e reflete a eficiência do processo de cobrança e recuperação. Um aprimoramento desse processo, ou uma deterioração no contexto judicial e regulatório de cobrança, modifica diretamente o custo esperado da inadimplência.
- **$r_{ic}$ (interchange) e $u$ (utilização esperada)**: estão sujeitos a mudanças regulatórias do Banco Central, a alterações no comportamento de consumo dos clientes e a renegociações com bandeiras. Pequenas oscilações nesses parâmetros afetam linearmente a receita esperada por real de limite concedido.

Do ponto de vista decisório, a análise de sensibilidade permite que o time de políticas de crédito do Banco Pan:

1. **Avalie a robustez da carteira recomendada.** Se pequenas variações nos parâmetros levam a grandes alterações na composição da carteira, a recomendação é frágil e exige cautela na implementação. Se, ao contrário, a solução é estável dentro de um intervalo realista de variação, há maior segurança para colocar a política em produção.
2. **Identifique parâmetros críticos.** Nem todo parâmetro tem o mesmo impacto sobre a solução ótima. Saber qual deles, ao variar, mais afeta o retorno esperado da carteira orienta investimentos em melhoria de modelos de risco (PD), em parcerias e processos de cobrança (LGD) ou em iniciativas comerciais ($r_{ic}$, u).
3. **Construa cenários para o comitê de crédito.** Em vez de apresentar uma única solução, o time pode levar a recomendação acompanhada de cenários de stress (por exemplo, deterioração de 10% no PD médio da safra, aumento de 20% no LGD, ou queda regulatória do interchange), apoiando decisões em condições de incerteza e dando visibilidade do downside antes da execução.
4. **Reduza retrabalho operacional.** Conhecendo o intervalo de variação dos parâmetros para o qual a solução atual permanece ótima, evita-se reexecutar o modelo a cada pequena oscilação dos inputs, gerando previsibilidade para os times de execução e BI.

Em síntese, no contexto bancário em que parâmetros são estimativas e o ambiente é dinâmico, a análise de sensibilidade transforma o modelo de otimização de uma "caixa-preta de prescrição" em uma ferramenta de discussão estratégica, conectando o ótimo matemático à governança de crédito da instituição.

### 2) Variações na função objetivo

A função objetivo do modelo é dada por:

$$
\max Z = \sum_{i} L_i \cdot P\_contrato_i \cdot \left( u \cdot r_{ic} - PD_i \cdot LGD \right)
$$

O coeficiente que multiplica $L_i$ para cada cliente $i$ é:

$$
P\_contrato_i \cdot (u \cdot r_{ic} - PD_i \cdot LGD)
$$

Pequenas variações em qualquer um dos parâmetros que compõem esse coeficiente — $u$, $r_{ic}$, $PD_i$ ou $LGD$ — alteram diretamente o retorno esperado da concessão de crédito e podem modificar a composição ótima da carteira.

Os principais efeitos dessas variações são:

- **Magnitude da contribuição.** Quanto maior o coeficiente líquido, maior o incentivo para o solver aumentar $L_i$ até os limites impostos pelas restrições operacionais.
- **Sinal do coeficiente.** Se o termo $(u \cdot r_{ic} - PD_i \cdot LGD)$ se torna negativo, o cliente passa a gerar prejuízo esperado por real concedido.
- **Sensibilidade do limiar de rentabilidade.** Existe um valor crítico de inadimplência dado por:

$$
PD^{*} = \frac{u \cdot r_{ic}}{LGD}
$$

Clientes com $PD_i > PD^{*}$ tendem a ser descartados pelo modelo.


#### Exemplo numérico

Considere os seguintes parâmetros:

- $u = 0{,}75$
- $r_{ic} = 0{,}0175$
- $u \cdot r_{ic} = 0{,}013125$
- $LGD = 0{,}80$

Nesse cenário:

$$
PD^{*} = \frac{0{,}013125}{0{,}80}
\approx 0{,}0164
$$

ou aproximadamente $1{,}64\%$.

Considere dois clientes hipotéticos:

| Cliente | $PD_i$ | $P\_contrato_i$ |
|---|---|---|
| A | 0,014 | 0,70 |
| B | 0,018 | 0,70 |

Assuma, para fins ilustrativos:

$$
L_i = R\$ 5.000
$$


### Cenário base ($LGD = 0{,}80$)

#### Cliente A

Coeficiente unitário:

$$
0{,}013125 - 0{,}014 \cdot 0{,}80
$$

$$
= 0{,}001925
$$

Contribuição esperada:

$$
5.000 \cdot 0{,}70 \cdot 0{,}001925
\approx 6{,}74
$$

Como a contribuição é positiva, o cliente permanece economicamente viável e tende a receber oferta de crédito.


#### Cliente B

Coeficiente unitário:

$$
0{,}013125 - 0{,}018 \cdot 0{,}80
$$

$$
= -0{,}001275
$$

Contribuição esperada:

$$
5.000 \cdot 0{,}70 \cdot (-0{,}001275)
\approx -4{,}46
$$

Como a contribuição esperada é negativa, o solver tende a atribuir:

$$
L_B \approx 0
$$

e o cliente é removido da carteira.


### Cenário sensibilizado 1 — aumento de 10\% no $LGD$

Considere:

$$
LGD = 0{,}88
$$

O novo limiar torna-se:

$$
PD^{*} = \frac{0{,}013125}{0{,}88}
\approx 0{,}0149
$$

O modelo torna-se mais conservador.

#### Cliente A

Novo coeficiente:

$$
0{,}013125 - 0{,}014 \cdot 0{,}88
= 0{,}000805
$$

O cliente continua viável, mas sua contribuição esperada cai significativamente.

#### Cliente B

Novo coeficiente:

$$
0{,}013125 - 0{,}018 \cdot 0{,}88
= -0{,}002715
$$

O cliente permanece não lucrativo.


### Cenário sensibilizado 2 — redução de 10\% no $LGD$

Considere:

$$
LGD = 0{,}72
$$

Novo limiar:

$$
PD^{*} = \frac{0{,}013125}{0{,}72}
\approx 0{,}0182
$$

O modelo torna-se menos conservador.

#### Cliente A

Novo coeficiente:

$$
0{,}013125 - 0{,}014 \cdot 0{,}72
= 0{,}003045
$$

A contribuição esperada aumenta.

#### Cliente B

Novo coeficiente:

$$
0{,}013125 - 0{,}018 \cdot 0{,}72
= 0{,}000165
$$

O coeficiente torna-se positivo. Assim, o cliente passa da condição de descarte para a condição de elegível à oferta.


### Leitura dos resultados

A análise evidencia a existência de uma região de fronteira no modelo. Clientes muito abaixo do limiar de rentabilidade permanecem lucrativos mesmo em cenários mais conservadores, enquanto clientes muito acima permanecem inviáveis em qualquer cenário razoável.

Já clientes próximos do limiar podem mudar completamente de classificação com pequenas alterações em parâmetros econômicos como $LGD$, $PD_i$ ou $r_{ic}$. Isso mostra que a composição ótima da carteira não depende apenas do perfil dos clientes, mas também das hipóteses econômicas adotadas pelo banco.

Do ponto de vista gerencial, a análise de sensibilidade permite identificar quais clientes pertencem ao núcleo robusto da carteira e quais pertencem à camada de fronteira, cuja aprovação depende fortemente do cenário econômico considerado.