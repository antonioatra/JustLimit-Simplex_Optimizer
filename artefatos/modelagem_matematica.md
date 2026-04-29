# Modelagem Matemática e Representação do Problema

## Sumário

[1. Contexto do problema de otimização](#1-contexto-do-problema-de-otimização)  
[2. Dados relevantes para a modelagem](#2-dados-relevantes-para-a-modelagem)  
[3. Definição das variáveis de decisão](#3-definição-das-variáveis-de-decisão)  
[4. Formulação matemática da tomada de decisão](#4-formulação-matemática-da-tomada-de-decisão)  
[5. Objetivo do modelo](#5-objetivo-do-modelo)  
[6. Restrições que impactam a solução ótima](#6-restrições-que-impactam-a-solução-ótima)  


## 1) Contexto do problema de otimização

O Banco Pan é uma instituição financeira brasileira voltada ao crédito massificado para pessoas físicas, com forte presença em financiamento de veículos, crédito consignado e cartões de crédito. Parte central de sua operação consiste na concessão de cartões de crédito para clientes correntistas de diferentes perfis socioeconômicos, produto estratégico tanto para a geração de receita quanto para a inclusão financeira de públicos historicamente subatendidos pelo sistema bancário tradicional.

No processo de concessão de cartões, o banco precisa determinar, para cada cliente elegível, qual será o limite de crédito pré-aprovado. Tal decisão deve equilibrar simultaneamente os interesses do banco, que busca maximizar retorno financeiro, com a capacidade real de pagamento do cliente e com o risco de inadimplência associado a cada perfil.

O problema central reside no fato de que a relação entre limite concedido e resultado financeiro não é linear. Um limite muito baixo pode frustrar o cliente, reduzir o uso do produto e diminuir a receita gerada pelo cartão, especialmente a receita de interchange, que depende diretamente do volume transacionado. Por outro lado, um limite muito alto pode incentivar um endividamento incompatível com a capacidade financeira do cliente, elevando a probabilidade de inadimplência e, consequentemente, aumentando as perdas da instituição. Encontrar o ponto ótimo entre esses dois extremos, de forma individualizada para milhares de clientes simultaneamente, é um desafio que ultrapassa a capacidade de análise manual.

Além da calibração individual do limite, o banco precisa decidir quais clientes devem ou não receber oferta de crédito. Nem todo cliente elegível é, de fato, rentável para a instituição; clientes com probabilidade de inadimplência muito elevada podem apresentar retorno esperado negativo, independentemente do limite concedido. A decisão de ofertar ou não crédito é, portanto, tão importante quanto a decisão de quanto ofertar.

Atualmente, esse processo é conduzido de forma empírica, com base em regras de negócio estabelecidas pelo time de políticas de crédito a partir de análises históricas e julgamento especializado. Embora funcional, essa abordagem não garante a otimização global da carteira, pode ser inconsistente entre diferentes analistas e não incorpora de forma sistemática as múltiplas variáveis disponíveis sobre cada cliente. A ausência de uma metodologia formal de otimização implica, na prática, que o banco pode estar perdendo receita ao ser conservador demais com clientes de bom perfil, ou assumindo risco desnecessário ao ser liberal com clientes de perfil mais arriscado.

O desafio, portanto, é formular esse problema de decisão como um problema de otimização matemática que, dado um conjunto de clientes elegíveis com seus respectivos perfis de risco, propensão ao produto e capacidade de pagamento, determine simultaneamente quem deve receber oferta e qual limite deve ser concedido a cada um, de forma a maximizar o retorno esperado ajustado ao risco de toda a carteira, respeitando as restrições operacionais e de política de crédito da instituição.


## 2) Dados relevantes para a modelagem

A base de dados contém informações de diferentes safras de clientes correntistas elegíveis ao cartão de crédito. Cada linha da base representa um cliente em uma safra específica, sem correlação entre clientes de safras diferentes. A seguir, são descritas as variáveis relevantes para a modelagem matemática do problema.

| safra_ref_uso | score_interno | pd_produto | score_generico_1 | score_generico_2 | capacidade_pagamento | delta_capacidade_pagamento | flag_filtros | score_propensao_contrato | score_credito_cross | renda_estimada | fx_idade | limite_ofertado | flag_contrato | flag_ativacao | over30mob3 | token |
|--------------|--------------|------------|------------------|------------------|----------------------|----------------------------|--------------|--------------------------|---------------------|----------------|----------|------------------|----------------|----------------|-------------|--------|
| M2 | 657 | 0.343 | 798 | 743 | 4600.0 | 3325.0 | 0 | 30.0 | 916 | 5450.0 | 21-30 | null | 0 | 0 | null | 0 |
| M2 | 645 | 0.355 | 715 | 753 | 775.0 | 775.0 | 0 | 114.0 | 897 | 1600.0 | 18-20 | null | 0 | 0 | null | 1 |
| M2 | 457 | 0.543 | 639 | 747 | 1100.0 | 975.0 | 1 | 515.0 | 887 | 2025.0 | 21-30 | null | 0 | 0 | null | 2 |
| M2 | 747 | 0.253 | 558 | 808 | 3175.0 | 500.0 | 0 | 110.0 | 881 | 2125.0 | 31-40 | null | 0 | 0 | null | 3 |
| M2 | 409 | 0.591 | 599 | 747 | 725.0 | -125.0 | 1 | 360.0 | 876 | 1625.0 | 31-40 | null | 0 | 0 | null | 4 |
| M2 | 647 | 0.353 | 849 | 692 | 2175.0 | 1250.0 | 0 | 107.0 | 943 | 3825.0 | 31-40 | null | 0 | 0 | null | 5 |

**`pd_produto`**
Representa a probabilidade de inadimplência do cliente no produto cartão de crédito, derivada do `score_interno`. Na prática bancária, o padrão é trabalhar com probabilidades de default (PD) específicas por produto, pois um mesmo cliente pode ser excelente pagador no crédito consignado, cujas parcelas são descontadas diretamente em folha, e apresentar risco elevado no cartão de crédito, produto sem garantia e de uso discricionário. Por essa razão, o `pd_produto` é a variável mais adequada para representar o risco no contexto deste projeto, sendo utilizado diretamente como parâmetro de perda esperada na função objetivo.

**`score_interno`**
É o score de crédito desenvolvido internamente pelo banco, treinado com dados históricos de clientes que utilizaram o produto cartão. Trata-se do output de um modelo de machine learning cujo objetivo é discriminar a probabilidade de inadimplência no produto, ou seja, é a fonte a partir da qual o `pd_produto` é calibrado. No contexto do modelo de otimização, o `score_interno` não é utilizado diretamente como variável, mas sua importância é fundamental, é ele que garante a qualidade e a especificidade do `pd_produto` para o produto cartão, diferenciando-o dos scores genéricos de mercado disponíveis na base.
 
Vale notar que o `score_interno` está expresso em escala ordinal de centenas e não representa diretamente uma probabilidade. A conversão para `pd_produto` no intervalo $[0, 1]$ já é realizada pelo banco via calibração isotônica, que ajusta uma função monótona sobre as taxas de inadimplência observadas por faixa de score. Essa etapa de calibração é prévia à otimização e seu resultado é o campo `pd_produto`, que já entra no modelo como probabilidade calibrada.
 

**`score_propensao_contrato`**
Representa a propensão do cliente a aceitar e contratar o produto cartão de crédito caso receba uma oferta. Trata-se de um score interno desenvolvido pelo banco para estimar a conversão de ofertas em contratos efetivos. Sua inclusão na função objetivo é fundamental para tornar o modelo economicamente realista, sem essa variável, o modelo assumiria que todo cliente ofertado necessariamente contrataria o produto, superestimando o retorno esperado. Na prática, a receita esperada de um cliente só se materializa se ele de fato contratar o cartão, de modo que o retorno de cada cliente deve ser ponderado pela sua probabilidade real de conversão.
 
Por estar expresso em escala ordinal de centenas o `score_propensao_contrato` não representa diretamente uma probabilidade e precisa ser convertido para o intervalo $[0, 1]$ antes de entrar no modelo como parâmetro $P\_contrato_i$. A abordagem adotada é a calibração isotônica: ajusta-se uma função monótona não-decrescente sobre as taxas de contratação históricas observadas por faixa de score, mapeando cada valor de score para a probabilidade de contratação correspondente naquela faixa. Essa abordagem preserva a ordenação original do score, clientes com score maior continuam tendo maior probabilidade de contratar, e produz probabilidades realistas ancoradas nos dados históricos, sem assumir nenhuma forma funcional paramétrica para a relação entre score e probabilidade.
 

**`delta_capacidade_pagamento`**
É uma estimativa interna da capacidade de pagamento líquida do cliente, calculada como a capacidade de pagamento bruta deduzindo os saldos de dívidas ainda abertas em um horizonte de 30 dias. Diferentemente da capacidade de pagamento bruta, que considera apenas a renda disponível, o `delta_capacidade_pagamento` reflete o quanto o cliente efetivamente ainda suporta de novo endividamento no momento da oferta. Essa variável não entra na função objetivo, mas é utilizada como parâmetro nas restrições de alavancagem do modelo, garantindo que o limite sugerido seja compatível com a real capacidade financeira do cliente naquele momento.
 
Um ponto relevante observado na base é a presença de valores negativos para essa variável, o que indica que o cliente já está comprometido além da sua capacidade de pagamento no horizonte de 30 dias, suas dívidas abertas superam a capacidade bruta disponível. Para esses clientes, a restrição de alavancagem $L_i \leq \alpha_i \cdot CP_i$ se tornaria infactível para qualquer valor de limite, já que o lado direito seria negativo enquanto o limite mínimo é R\$200. O tratamento adotado é a exclusão desses clientes na etapa de pré-filtragem, antes da execução do modelo, pela mesma lógica aplicada ao `flag_filtro`, a oferta de novo crédito a um cliente em estresse financeiro de curto prazo agravaria o risco sem perspectiva de retorno, sendo economicamente incoerente independentemente do score de crédito.


 
**`flag_filtro`**
É um indicador binário que sinaliza clientes com restrição de negócio para concessão de crédito, por exemplo, clientes em situação de inadimplência em outros produtos do banco, clientes em processo de renegociação de dívidas ou clientes que não atendem a critérios regulatórios mínimos. Clientes com `flag_filtro = 1` são excluídos da base antes da execução do modelo de otimização, pois a concessão de crédito para esses clientes é vedada por política interna independentemente do retorno esperado. Essa pré-filtragem não faz parte do problema de otimização em si, mas é uma etapa necessária para garantir que o modelo opere apenas sobre a população elegível.
 
 
**`over30mob3`**
Indica se o cliente registrou atraso superior a 30 dias nas três primeiras parcelas após a contratação do cartão, sendo uma variável binária (1 = inadimpliu, 0 = não inadimpliu). Essa variável não é utilizada diretamente na otimização, mas desempenha papel fundamental na calibração das restrições de controle de inadimplência: a partir dela, calculam-se os baselines históricos de inadimplência física e financeira da carteira atual, que servem como limites máximos que a nova carteira otimizada não pode ultrapassar. Por representar um evento passado observado, seu uso é livre de qualquer risco de vazamento de dados.
 

 
**`renda_estimada` e `fx_idade`**
São estimativas internas de renda e faixa etária dos clientes, respectivamente. No modelo de otimização, essas variáveis têm dois usos complementares. O primeiro é a definição do teto máximo de limite por perfil de renda (`L_max,i`), clientes de renda mais elevada podem receber tetos maiores, enquanto clientes de renda mais baixa têm tetos mais conservadores. O segundo uso é a segmentação em clusters para ganho de eficiência computacional, junto ao score interno, renda estimada e faixa etária são as principais dimensões de agrupamento dos clientes em perfis homogêneos.
 

 
**`limite_ofertado`**
Representa o limite de crédito que foi efetivamente ofertado ao cliente na decisão de políticas anterior à execução do modelo. Essa variável não é utilizada como insumo do modelo de otimização, fazê-lo configuraria uma forma de vazamento de dados, pois o limite anterior pode ter sido definido com base em informações não disponíveis no momento da nova decisão. Contudo, ela é fundamental para a etapa de avaliação dos resultados, a comparação entre o limite sugerido pelo modelo e o `limite_ofertado` histórico é o principal critério de validação utilizado pelos líderes executivos do time de Data Science do banco para avaliar a qualidade da solução proposta.
 

 
**`score_generico_1` e `score_generico_2`**
São scores de crédito genéricos fornecidos por bureaus de crédito externos, como a Serasa. Diferentemente do `score_interno`, que é treinado especificamente para o produto cartão com dados do próprio banco, os scores genéricos refletem o comportamento de crédito do cliente no mercado de forma ampla, considerando múltiplos produtos e instituições. No contexto deste projeto, esses scores têm uso secundário, podem ser utilizados em análises exploratórias e na definição de restrições segmentadas, mas não entram diretamente na função objetivo, pois o `pd_produto` — derivado do `score_interno`, já captura de forma mais precisa o risco específico do produto cartão.
 
Assim como os demais scores da base, `score_generico_1` e `score_generico_2` estão expressos em escala ordinal de centenas e não representam probabilidades diretamente. Caso sejam utilizados em análises auxiliares que exijam comparabilidade com outras variáveis do modelo, devem ser normalizados previamente, recomenda-se a calibração isotônica sobre a taxa de inadimplência observada por faixa de score, que preserva a ordenação e produz valores interpretáveis como probabilidades sem assumir nenhuma forma funcional paramétrica.


## 3) Definição das variáveis de decisão

O modelo de otimização possui duas variáveis de decisão por cliente $i$, que juntas definem a estratégia de oferta de crédito para cada indivíduo da base.


### Variável $L_i$ — Limite de crédito ofertado

$$L_i \in \{200, 250, 300, \ldots, L_{\max,i}\}$$

$L_i$ representa o valor do limite de crédito pré-aprovado a ser ofertado ao cliente $i$, expresso em reais. Esta é a variável contínua do modelo — embora, na prática, seja restrita a valores discretos múltiplos de R\$50, conforme exigência operacional do banco. O limite mínimo é R\$200, abaixo do qual a oferta não é realizada por política interna. O teto máximo $L_{\max,i}$ é parametrizável e varia por perfil de renda do cliente, com valor padrão de R\$25.000.

A escolha de $L_i$ determina diretamente tanto a receita potencial quanto a perda esperada: um limite maior gera mais receita de interchange (pois há mais crédito disponível para uso) mas também aumenta a exposição financeira ao risco de inadimplência. O modelo precisa encontrar, para cada cliente, o valor de $L_i$ que maximiza a contribuição líquida para o objetivo global da carteira.


### Variável $x_i$ — Decisão de oferta

$$x_i \in \{0, 1\}$$

$x_i$ é uma variável binária que representa a decisão de ofertar ou não o cartão de crédito ao cliente $i$. Quando $x_i = 1$, o cliente recebe uma oferta com limite $L_i$; quando $x_i = 0$, o cliente não recebe oferta e sua contribuição para o objetivo é nula.

Na prática, o valor de $x_i$ é determinado pelo próprio processo de otimização, não por uma regra pré-definida. O modelo irá naturalmente atribuir $x_i = 1$ a clientes cuja inclusão na carteira aumenta o valor da função objetivo, ou seja, clientes com retorno esperado positivo, e $x_i = 0$ a clientes que reduziriam o valor do objetivo ou que, embora individualmente lucrativos, pressionariam as restrições de inadimplência a ponto de comprometer a seleção de clientes ainda melhores.


### Variável auxiliar $z_i$ — Linearização

Como $L_i$ é uma variável contínua e $x_i$ é uma variável binária, o produto $L_i \cdot x_i$ que aparece na função objetivo cria não-linearidade. Para preservar a estrutura de programação linear do modelo, introduz-se a variável auxiliar:

$$z_i = L_i \cdot x_i$$

Com as seguintes restrições de linearização (método big-M):

$$z_i \leq L_{\max,i} \cdot x_i$$

$$z_i \leq L_i$$

$$z_i \geq L_i - L_{\max,i} \cdot (1 - x_i)$$

$$z_i \geq 0$$

O funcionamento dessas restrições é direto: quando $x_i = 0$, a primeira restrição força $z_i \leq 0$ e a quarta garante $z_i \geq 0$, logo $z_i = 0$, nenhum limite é concedido. Quando $x_i = 1$, a primeira e a terceira restrição se tornam $z_i \leq L_i$ e $z_i \geq L_i$, forçando $z_i = L_i$, o limite é exatamente o valor decidido pelo modelo. Dessa forma, $z_i$ captura o limite efetivamente concedido ao cliente $i$, com linearidade garantida.


## 4) Formulação matemática da tomada de decisão

### Função objetivo

$$\max Z = \sum_{i} z_i \cdot P\_contrato_i \cdot \left( u \cdot r_{ic} - PD_i \right)$$

A função objetivo busca maximizar a soma das contribuições líquidas esperadas de todos os clientes da carteira. Para entender sua construção, é útil decompô-la em suas partes:

**O termo $u \cdot r_{ic}$** representa a receita esperada por unidade de limite concedido. $r_{ic} = 0{,}0175$ é a taxa fixa de interchange, a receita que o banco obtém a cada transação realizada com o cartão, cobrada sobre o valor da compra. $u = 0{,}75$ é a taxa de utilização esperada do limite, fixada no ponto central do intervalo operacional de 70% a 80%: representa a proporção do limite disponível que o cliente efetivamente utiliza em transações. O produto $u \cdot r_{ic} = 0{,}75 \times 0{,}0175 = 0{,}013125$ é, portanto, a receita de interchange esperada por real de limite concedido.

**O termo $PD_i$** representa a perda esperada por unidade de limite concedido. É a probabilidade de inadimplência do cliente $i$ no produto cartão, derivada do `pd_produto`. Em termos econômicos, se um cliente tem $PD_i = 0{,}05$ e recebe um limite de R\$1.000, a perda esperada pela instituição é de R\$50, independentemente de qualquer receita gerada. O modelo trata essa perda como proporcional ao limite concedido, o que é uma simplificação necessária para manter a linearidade.

**O termo $(u \cdot r_{ic} - PD_i)$** é o retorno líquido esperado por real de limite concedido para o cliente $i$. Quando positivo, o cliente contribui para o lucro da carteira; quando negativo, o cliente gera prejuízo líquido. Esse valor varia entre clientes, clientes de baixo risco têm $PD_i$ pequeno, tornando o retorno líquido próximo de $u \cdot r_{ic}$; clientes de alto risco têm $PD_i$ elevado, podendo tornar o retorno líquido negativo.

**O termo $P\_contrato_i$** é a probabilidade de o cliente aceitar a oferta e contratar o cartão, derivada do `score_propensao_contrato`. Ele escala todo o retorno líquido esperado: um cliente com retorno líquido alto mas propensão de contratação baixa contribui pouco para o objetivo, pois é improvável que a receita se materialize. Esse fator é fundamental para que o modelo não desperdice limite em clientes que dificilmente vão contratar o produto.

**O termo $z_i$** é o limite efetivamente concedido ao cliente $i$ (variável de decisão). Ele amplifica todos os efeitos acima: um limite maior aumenta tanto a receita esperada quanto a perda esperada, de forma proporcional.

Em síntese, a função objetivo premia clientes com alta probabilidade de contratar, alto volume de uso esperado e baixo risco de inadimplência, alocando a eles os maiores limites possíveis. Clientes com perfil oposto, baixa propensão de contratação e alto risco, são penalizados naturalmente, podendo ter $x_i = 0$ na solução ótima.


## 5) Objetivo do modelo

O modelo de otimização tem como objetivo determinar, de forma matemática e sistemática, quais clientes correntistas elegíveis devem receber oferta de cartão de crédito e qual deve ser o limite pré-aprovado de cada um. Para isso, os objetivos específicos são:

**Maximizar a receita líquida esperada da carteira**, considerando simultaneamente a probabilidade real de cada cliente contratar o produto, a receita de interchange gerada pelo uso do cartão e a perda esperada por inadimplência.

**Individualizar a decisão de concessão**, encontrando para cada cliente o limite que otimiza sua contribuição esperada para a carteira, respeitando seu perfil de risco e capacidade financeira, ao invés de aplicar faixas genéricas de limite por segmento, como ocorre em abordagens mais simplificadas.

**Controlar a qualidade da carteira resultante**, garantindo que a inadimplência esperada da nova carteira, tanto em termos de quantidade de clientes inadimplentes quanto de volume financeiro exposto, não supere os níveis históricos da carteira atual, evitando que a maximização de receita ocorra à custa de um deterioramento inaceitável do risco.

**Oferecer flexibilidade operacional ao time de políticas**, permitindo que parâmetros como teto de limite por perfil de renda e multiplicador de alavancagem por faixa de risco sejam configuráveis antes de cada execução, adaptando o modelo às diferentes estratégias e ciclos de crédito do banco sem necessidade de reformulação matemática.



## 6) Restrições que impactam a solução ótima

### Restrição 1 — Controle de inadimplência física da carteira

$$\sum_{i} PD_i \cdot x_i \leq \text{InadFis}_{\text{base}} \cdot \sum_{i} x_i$$

A inadimplência física mede a proporção média de clientes inadimplentes na carteira, em outras palavras, de cada 100 clientes que receberem oferta e contratarem, quantos têm probabilidade de não pagar. O baseline $\text{InadFis}_{\text{base}}$ é calculado a partir dos dados históricos da base: $\text{over30mob3} / n_{\text{concedidos}}$, ou seja, o número de clientes que atrasaram mais de 30 dias nas três primeiras parcelas dividido pelo total de clientes que contrataram o produto.

Esta restrição impacta diretamente a solução ótima porque impede que o modelo selecione indiscriminadamente clientes de alto risco mesmo que, individualmente, ainda apresentem retorno esperado positivo. Sem ela, o modelo tenderia a incluir qualquer cliente com $(u \cdot r_{ic} - PD_i) > 0$, o que poderia elevar a inadimplência média da carteira acima do nível aceito pelo banco. Quando a restrição está ativa, ou seja, quando ela efetivamente limita a solução, o modelo é forçado a priorizar clientes de menor risco, mesmo que isso implique renunciar a alguma receita marginal de clientes mais arriscados.


### Restrição 2 — Controle de inadimplência financeira da carteira

$$\sum_{i} PD_i \cdot z_i \leq \text{InadFin}_{\text{base}} \cdot \sum_{i} z_i$$

A inadimplência financeira mede a proporção do volume total de crédito concedido que está exposta ao risco de inadimplência, ponderando a probabilidade de default de cada cliente pelo limite que ele recebeu. O baseline $\text{InadFin}_{\text{base}}$ é calculado como $\sum(\text{over30mob3} \times L_{\text{concedido}}) / \sum(L_{\text{concedido}})$, a média ponderada pelo limite dos clientes que inadimpliram na carteira atual.

Esta restrição complementa a inadimplência física e tem impacto diferente na solução ótima. Enquanto a restrição física controla *quantos* clientes inadimplentes há na carteira, a restrição financeira controla *quanto em reais* está exposto ao risco. Sem ela, o modelo poderia, mesmo respeitando o limite de inadimplência física, concentrar limites muito elevados em clientes de alto risco, pois individualmente cada um deles passaria no filtro de quantidade. A restrição financeira evita exatamente esse comportamento, impedindo que a otimização de limite amplifique a exposição a clientes arriscados. A combinação das duas restrições garante controle simultâneo sobre a dimensão quantitativa e financeira do risco da carteira.


### Restrição 3 — Limite mínimo e máximo por cliente

$$200 \leq L_i \leq L_{\max,i}$$

O piso de R\$200 é uma restrição de política interna do banco: ofertas abaixo desse valor não têm viabilidade operacional e não são percebidas como atrativas pelo cliente, inviabilizando qualquer uso real do produto. O teto $L_{\max,i}$ é parametrizável e varia por perfil de renda, clientes de renda mais elevada podem receber limites maiores, refletindo sua maior capacidade de endividamento responsável. Esta restrição delimita o espaço de busca do modelo para cada cliente individualmente, garantindo que a solução encontrada seja operacionalmente viável e compatível com a política de crédito vigente.


### Restrição 4 — Discretização do limite

$$L_i = 50 \cdot k_i, \quad k_i \in \mathbb{Z}, \quad 4 \leq k_i \leq 500$$

O banco opera com limites expressos em múltiplos de R\$50 por razões operacionais, valores como R\$1.350 ou R\$2.275 criam complexidade desnecessária tanto na comunicação quanto nos sistemas internos. Esta restrição garante que todos os limites sugeridos pelo modelo sejam valores redondos e operacionalmente padronizados. Na prática, o modelo pode ser resolvido com $L_i$ contínuo e o resultado arredondado para o múltiplo de R\$50 imediatamente inferior, garantindo que todas as demais restrições, em especial o teto de limite por perfil de renda e a restrição de alavancagem, sejam respeitadas. A perda em relação ao ótimo contínuo é de no máximo R\$50 por cliente, o que é marginal e aceitável para os fins do modelo.


### Restrição 5 — Alavancagem dinâmica por perfil de risco
 
$$L_i \leq \alpha_i \cdot CP_i$$
 
Onde $CP_i$ é o `delta_capacidade_pagamento` do cliente $i$ e $\alpha_i$ é um multiplicador configurável que varia inversamente com o risco do cliente. Esta restrição garante que o limite concedido seja compatível com a capacidade real de pagamento do cliente, evitando superendividamento. O multiplicador $\alpha_i$ é dinâmico e reflete um princípio fundamental da política de crédito do banco, clientes de menor risco (PD baixo) podem receber limites maiores em relação à sua capacidade de pagamento, pois a probabilidade de uso irresponsável é menor, enquanto clientes de maior risco (PD alto) têm seu limite mais restrito em relação à mesma capacidade. Isso significa que dois clientes com a mesma capacidade de pagamento podem receber limites diferentes dependendo de seus respectivos perfis de risco.
 
Esta restrição pressupõe que $CP_i > 0$. Clientes com `delta_capacidade_pagamento` $\leq 0$ tornam o lado direito da inequação negativo, criando uma infactibilidade direta com o piso de R\$200 estabelecido na Restrição 3. Por essa razão, tais clientes são excluídos na etapa de pré-filtragem, antes da execução do modelo, sua presença na otimização inviabilizaria qualquer solução factível para esses indivíduos.

### Restrição 6 — Pré-filtragem por flag de restrição de negócio

$$x_i = 0 \quad \forall\ i\ \text{tal que}\ \text{flag\_filtro}_i = 1$$

Clientes com `flag_filtro = 1` apresentam restrições de negócio que impedem a concessão de crédito independentemente de qualquer análise de risco ou rentabilidade, por exemplo, clientes inadimplentes em outros produtos do banco, clientes em processos de renegociação ou clientes que não atendem a critérios regulatórios mínimos. Esses clientes são excluídos da base antes da execução do modelo, o que equivale a forçar $x_i = 0$ para eles. Embora tecnicamente simples, esta restrição tem impacto relevante na solução ao reduzir a população elegível, concentrando a otimização nos clientes para os quais a oferta é de fato viável, e garantindo que o modelo opere em conformidade com as políticas internas e regulatórias do banco.




