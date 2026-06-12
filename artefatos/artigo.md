# Aplicação de Programação Linear para Recomendação de Limites Pré-aprovados de Cartão de Crédito

**Autores:** Antônio Augusto Tavares Ribeiro André, Caroline Moraes Paz, João Vitor Furtado de Freitas, Leunam Sousa de Jesus, Marco Ruas Sales Peixoto, Nicole Riedla Paiva Neves e Rafael Ryu Tati Nakahara.

## 1. Resumo

&emsp; Este trabalho propõe um modelo de Programação Linear para recomendar limites pré-aprovados de cartão de crédito, problema relevante para instituições financeiras que precisam equilibrar retorno esperado, risco de inadimplência e capacidade de pagamento em carteiras massificadas. O modelo utiliza variáveis de risco, propensão de contratação, capacidade de pagamento e elegibilidade como entradas, formulando o limite de cada cliente como variável de decisão. A função objetivo maximiza o retorno líquido esperado, combinando receita de interchange, propensão de contratação e perda esperada, sujeita a restrições de volume global, inadimplência financeira, capacidade de pagamento e regras operacionais. A metodologia compreende pré-processamento, implementação do método Simplex validado contra o solver HiGHS, decomposição de Dantzig-Wolfe para escalabilidade, pós-processamento e validação cruzada. Os experimentos foram conduzidos em amostras de 150.000 registros das safras M1 e M2, alinhadas por tokens anonimizados apenas para controle operacional da seleção, e em uma execução total sobre a safra M3, com 13.868.729 registros. Os resultados mostraram que a restrição de volume foi o principal gargalo nos cenários amostrais, com preços-sombra positivos em todas as execuções restritivas. O valor final foi 20,64% maior em M2 do que em M1, e os cenários com maior orçamento apresentaram ganhos superiores a 43%. Na execução total da safra M3, o modelo identificou 1.639.207 clientes elegíveis, com limite total recomendado de R$ 2,81 bilhões e rentabilidade projetada de R$ 371,33 milhões. Conclui-se que a formulação permite estruturar a política de concessão como um procedimento algorítmico explícito, com diagnóstico quantitativo das restrições ativas e compatível com exigências de explicabilidade regulatória.

## 2. Introdução

&emsp; A definição de limites pré-aprovados de cartão de crédito representa uma decisão estratégica para instituições financeiras, pois envolve o equilíbrio entre dois objetivos frequentemente conflitantes: ampliar o potencial de retorno da carteira e controlar a exposição à inadimplência. Em operações de crédito massificado, essa decisão precisa ser tomada para grandes bases de clientes, considerando perfis distintos de renda, comportamento financeiro, propensão de contratação e capacidade de pagamento. No contexto brasileiro, a relevância desse problema é reforçada pela expansão do mercado de cartões: segundo o Banco Central do Brasil, em junho de 2022 havia 84,7 milhões de clientes com saldo devedor em cartões de crédito, número 30,9% superior ao observado em junho de 2019 (AGÊNCIA BRASIL, 2023). Esse crescimento do mercado, combinado ao aumento da inadimplência no crédito livre destinado às famílias, evidencia a necessidade de decisões de concessão e ajuste de limites mais precisas e orientadas por dados.

&emsp; Apesar dessa relevância, a definição de limites em larga escala já conta, em muitas instituições, com o suporte de modelos estatísticos de scoring e políticas de concessão orientadas por dados. Segundo Thomas, Crook e Edelman (2017), em obra de referência consolidada sobre credit scoring e ainda amplamente citada na literatura de risco de crédito, decisões de concessão em instituições financeiras frequentemente combinam modelos estatísticos com políticas internas e regras de negócio definidas pelas áreas de risco e crédito, especialmente em operações massificadas. Embora tais abordagens permitam incorporar indicadores individuais de risco, elas tipicamente não estruturam uma função objetivo explícita que integre, de forma conjunta e auditável, variáveis de risco e retorno sob restrições globais de carteira — o que limita a análise quantitativa do custo de oportunidade associado às políticas de concessão. Em uma mesma carteira, clientes com bom potencial de contratação podem receber limites inferiores ao ideal, reduzindo a receita transacional esperada, enquanto clientes com maior exposição ao risco podem receber limites excessivos, ampliando perdas potenciais.

&emsp; Nesse cenário, a Pesquisa Operacional oferece um caminho adequado para estruturar o problema como uma decisão de alocação ótima sob restrições. A Programação Linear, em particular, permite representar o limite concedido a cada cliente como variável de decisão, associando-o a uma função objetivo voltada à maximização do retorno líquido esperado da carteira e a restrições relacionadas à capacidade de pagamento, elegibilidade, exposição ao risco e regras operacionais de negócio. A escolha da formulação linear é motivada por três razões: a relação entre limite concedido e retorno esperado é linearizável sob hipóteses operacionais razoáveis; a formulação preserva a interpretabilidade direta dos multiplicadores das restrições ativas como preços-sombra, que quantificam o custo de oportunidade de cada política; e o método Simplex produz soluções exatas e replicáveis, compatíveis com exigências de transparência em decisões automatizadas de crédito. Essa abordagem transforma critérios de política de crédito em restrições explícitas, possibilitando otimizar simultaneamente risco e retorno.

&emsp; A lacuna aplicada que motiva este trabalho está na formulação de um modelo interpretável e reproduzível para apoiar a definição de limites pré-aprovados, conectando explicitamente risco, retorno e restrições de política em uma única estrutura matemática. Diferentemente de abordagens preditivas voltadas à construção de scores de crédito, este estudo assume que variáveis como probabilidade de inadimplência, propensão de contratação e capacidade de pagamento já estão disponíveis como parâmetros de entrada. Assim, o foco não está em prever o comportamento do cliente, mas em utilizar essas informações para recomendar limites individualizados de forma otimizada.

&emsp; Com base nesse contexto, este trabalho propõe um modelo de otimização linear, resolvido pelo método Simplex, para apoiar a definição de limites pré-aprovados de cartão de crédito em uma base de clientes elegíveis. O modelo busca maximizar o retorno líquido esperado da carteira, considerando a receita transacional potencial, a propensão de contratação e a perda esperada por inadimplência, sem violar restrições de capacidade de pagamento, elegibilidade e controle de risco. Dessa forma, a proposta complementa as abordagens existentes de scoring e política de crédito ao introduzir uma função objetivo explícita de otimização, estruturada e auditável, capaz de apoiar a análise de cenários e a calibração quantitativa de políticas de concessão.

## 3. Materiais e Métodos

Esta seção descreve os procedimentos adotados para o desenvolvimento e validação de um modelo de Programação Linear aplicado à recomendação de limites pré-aprovados de cartão de crédito. A metodologia foi organizada em oito etapas: (1) caracterização dos dados de entrada (Seção 3.1); (2) pré-processamento e definição da população elegível (Seção 3.2); (3) formulação matemática do problema (Seção 3.3); (4) implementação dos algoritmos de otimização, incluindo o método Simplex manual e a decomposição de Dantzig-Wolfe para escalabilidade (Seção 3.4); (5) pós-processamento das recomendações (Seção 3.5); (6) segmentação dos clientes para análise dos resultados (Seção 3.6); (7) arquitetura de implementação e infraestrutura de execução (Seção 3.7); e (8) validação algorítmica por testes unitários, cenários controlados e comparação com solver de referência (Seção 3.8).

&emsp; O sistema foi desenvolvido em duas versões incrementais, ambas concluídas e descritas em conjunto nas subseções a seguir. A Tabela 3 resume os escopos correspondentes.

**Tabela 3: Versões implementadas do sistema**

| Versão | Escopo principal | Algoritmo de otimização | Volume de dados |
|:---|:---|:---|:---|
| v1 — Prova de conceito | Validação da formulação matemática, da implementação manual do Simplex e da integração entre as camadas de aplicação, persistência e infraestrutura assíncrona. | Simplex manual em Python, com comparação contra solver de referência. | 10 clientes em cenários CSV controlados. |
| v2 — Execução produtiva | Calibração dos parâmetros do solver, execução sobre a base massificada e análise agregada dos ganhos de carteira. | Decomposição de Dantzig-Wolfe descrita na Seção 3.4.2. | Safra histórica completa (ordem de $10^7$ registros). |

<div align="center"> <sup>Versões incrementais implementadas no projeto.</sup> </div>

&emsp; As duas versões compartilham a mesma formulação matemática (Seção 3.3), o pós-processamento (Seção 3.5), a segmentação (Seção 3.6) e a arquitetura de implementação (Seção 3.7), diferenciando-se apenas pelo motor de otimização adotado e pela escala da base utilizada. A versão v1 foi voltada à validação algorítmica em cenários controlados, enquanto a versão v2 entrega o motor de produção aplicado à carteira completa.

### 3.1. Contextualização e Origem dos Dados

O estudo foi desenvolvido no contexto de um banco de varejo brasileiro com atuação em crédito massificado para pessoas físicas. A decisão modelada consiste em determinar o limite de crédito pré-aprovado a ser ofertado a clientes elegíveis ao produto cartão, considerando simultaneamente retorno esperado, risco de inadimplência, capacidade de pagamento e regras operacionais de concessão. A base de dados contém informações de diferentes safras de clientes correntistas elegíveis ao cartão de crédito, assumindo-se ausência de correlação entre clientes de safras distintas para fins de modelagem. A execução total utilizada nos resultados correspondeu à safra M3, com 13.868.729 registros antes da aplicação dos critérios de elegibilidade. O período calendário correspondente às safras não foi disponibilizado.

**Tabela 1: Variáveis utilizadas na modelagem**

| Variável | Tipo | Descrição | Uso no modelo |
|:---|:---|:---|:---|
| `pd_produto` | Numérica contínua | Probabilidade de inadimplência do cliente no produto cartão, derivada do score interno da instituição parceira. | Parâmetro de risco na função objetivo e nas restrições de inadimplência. |
| `score_propensao_contrato` | Numérica ordinal | Score que representa a propensão relativa de contratação do cartão. | Normalizado para compor $P_{contrato_i}$ na função objetivo. |
| `delta_capacidade_pagamento` | Numérica monetária | Capacidade líquida de pagamento após compromissos financeiros observados em horizonte de 30 dias. | Parâmetro de teto individual de limite. |
| `flag_filtros` | Binária | Indicador de restrição operacional ou de política para concessão. | Critério de elegibilidade. |
| `limite_ofertado` | Numérica monetária | Limite historicamente ofertado ao cliente. | Usado no cálculo do baseline financeiro de inadimplência. |
| `flag_contrato` | Binária | Indicador de contratação histórica do produto. | Define o recorte usado para cálculo dos baselines históricos. |
| `over30mob3` | Binária | Indicador de atraso superior a 30 dias observado nos três primeiros meses após a contratação. | Base para inadimplência física e financeira observada. |
| `token` | Categórica anonimizada | Identificador anonimizado do registro dentro da safra; tokens iguais em safras distintas não garantem a mesma pessoa. | Chave de rastreabilidade da saída dentro de cada safra. |

<div align="center"> <sup>Variáveis utilizadas diretamente na modelagem e na validação do algoritmo.</sup> </div>

&emsp; As variáveis preditivas de risco e propensão são tratadas como parâmetros de entrada. Assim, o trabalho não tem como objetivo construir um score de crédito ou estimar inadimplência, mas utilizar indicadores já disponíveis para resolver o problema de alocação de limites sob restrições explícitas.

### 3.2. Pré-processamento e Elegibilidade

O pipeline implementado lê arquivos em formato CSV e valida a presença das colunas esperadas. Campos numéricos vazios, ou representados por `null`, `none` e `nan`, são convertidos para zero antes da montagem do problema linear, padronizando a leitura e evitando falhas de execução. No caso de `delta_capacidade_pagamento`, essa decisão é conservadora: valores ausentes passam a ser tratados como ausência de margem líquida e, portanto, levam à exclusão pela regra de elegibilidade. Em seguida, aplica-se uma regra de elegibilidade: clientes com `flag_filtros = 1` ou `delta_capacidade_pagamento <= 0` são excluídos da concessão. Na matriz do modelo, essa exclusão é representada por limite superior igual a zero.

&emsp; Na validação algorítmica da versão v1, a implementação experimental seleciona 10 clientes por execução. Essa escolha não tem finalidade inferencial nem pretende representar estatisticamente uma carteira de crédito massificada. Trata-se de uma simplificação da primeira versão do algoritmo, cujo objetivo é validar a montagem do problema linear, o funcionamento do Simplex manual, o controle das restrições e a equivalência com um solver de referência. Para garantir diversidade de perfis de risco na amostra reduzida, os clientes elegíveis são ordenados por `pd_produto` e selecionados em dez pontos igualmente espaçados da distribuição ordenada, preservando diferentes faixas de risco dentro da instância de teste. Na versão v2, utilizada nos resultados amostrais e na execução total, essa seleção reduzida é substituída pelos recortes massificados descritos na Seção 5.

&emsp; O `score_propensao_contrato` não é tratado como probabilidade absoluta de contratação, mas como medida relativa de propensão entre clientes. Por isso, ele é convertido para o intervalo $[0,1]$ por normalização min-max, calculada sobre a base inteira de clientes elegíveis, e não apenas sobre os 10 clientes selecionados. Essa transformação foi escolhida porque preserva a ordenação original do score, mantém a interpretação relativa entre clientes e produz um fator compatível com a função objetivo linear. Como limitação, a normalização min-max pode ser sensível a outliers, pois valores extremos de mínimo ou máximo deslocam a escala de todos os demais clientes. A transformação é dada por:

$$
P_{contrato_i} =
\frac{score_{propensao_i} - \min(score_{propensao})}
{\max(score_{propensao}) - \min(score_{propensao})}
$$

### 3.3. Formulação Matemática

O problema foi formulado como um modelo de Programação Linear. Para cada cliente $i$, a variável de decisão $L_i$ representa o limite de crédito recomendado. O objetivo é maximizar o retorno líquido esperado da carteira, combinando receita de interchange, propensão relativa de contratação e perda esperada por inadimplência.

&emsp; A função objetivo é:

$$
\max Z = \sum_i L_i \cdot P_{contrato_i} \cdot (T \cdot u \cdot r_{ic} - PD_i \cdot LGD)
$$

**Tabela 2: Parâmetros do modelo**

| Parâmetro | Valor | Justificativa |
|:---|:---:|:---|
| $T$ | 22 meses | Tempo médio de permanência no produto informado pelo parceiro; compatibiliza a receita acumulada com a escala da PD ever-default. |
| $u$ | 0,75 | Valor central da faixa operacional de utilização de limite de 70% a 80%, informada na reunião inicial do projeto. |
| $r_{ic}$ | 0,0175 | Taxa de interchange informada na reunião inicial do projeto e compatível com referências de mercado do setor de cartões. |
| $LGD$ | 0,80 | Parâmetro fixo fornecido pelo parceiro para perda dado o default. |
| $\rho$ | 0,25 | Aproximação operacional fornecida pelo parceiro para compatibilizar a escala de `pd_produto` com a inadimplência observada em `over30mob3`. |
| $L_{max}$ | R$ 25.000,00 | Limite máximo informado pelo parceiro. |
| $L_{min}$ | R$ 200,00 | Piso operacional de concessão definido como política do projeto. |
| Múltiplo operacional | R$ 50,00 | Regra operacional de arredondamento definida como política do projeto. |
| $B$ | R$ 10.000,00 | Controle agregado utilizado nos cenários controlados da versão v1; na versão v2, é calibrado a partir do apetite de crédito da instituição parceira. |

<div align="center"> <sup>Resumo dos principais parâmetros utilizados no modelo.</sup> </div>

&emsp; O fator $\rho$ representa a razão operacional observada entre a inadimplência em `over30mob3` e a probabilidade de inadimplência do produto. Em termos práticos, ele permite comparar uma carteira otimizada em escala de $PD_i$ com baselines históricos calculados a partir de inadimplência observada.

&emsp; Com os parâmetros de referência, a receita unitária acumulada é $T \cdot u \cdot r_{ic} = 0{,}28875$. O limiar de rentabilidade individual é:

$$
PD^* = \frac{T \cdot u \cdot r_{ic}}{LGD}
= \frac{0{,}28875}{0{,}80}
\approx 0{,}361
$$

&emsp; Dessa forma, clientes com $PD_i$ superior ao limiar tendem a apresentar coeficiente negativo na função objetivo, sendo naturalmente preteridos pelo solver quando há alternativas com retorno esperado positivo.

&emsp; O modelo consolidado implementado pode ser descrito como:

$$
\max Z = \sum_i L_i \cdot P_{contrato_i} \cdot (T \cdot u \cdot r_{ic} - PD_i \cdot LGD)
$$

Sujeito a:


$$
L_i \leq \min(\alpha_i \cdot CP_i,\ L_{max}) \quad \forall i
$$

$$
\sum_i L_i \leq B
$$

$$
\sum_i (\rho \cdot PD_i - InadFin_{base}) \cdot L_i \leq 0
$$

$$
L_i \geq 0 \quad \forall i
$$

&emsp; Nessa formulação, $CP_i$ corresponde ao `delta_capacidade_pagamento`, e $\alpha_i$ é um multiplicador de alavancagem por risco: 3,0 para clientes com $PD_i \leq 0{,}30$, 2,0 para clientes com $PD_i \leq 0{,}45$ e 1,0 para os demais. O parâmetro $B$ representa, na versão v1, um limite agregado de exposição utilizado para observar como o modelo distribui um volume restrito de crédito entre clientes com diferentes perfis de risco e retorno. Na versão v2, esse valor é calibrado a partir do apetite de crédito da instituição parceira ou do orçamento de carteira definido pela área responsável.

&emsp; A formulação incorpora hipóteses simplificadoras necessárias para preservar o problema como Programação Linear: receita proporcional ao limite concedido, taxa média de utilização uniforme, LGD constante, receita restrita ao interchange e fator $\rho$ agregado para toda a carteira. Essas hipóteses delimitam o alcance do modelo e devem ser consideradas na interpretação dos resultados.

### 3.4. Algoritmos de Otimização

A resolução do problema formulado na Seção 3.3 foi implementada em duas variantes complementares: (i) uma implementação manual do método Simplex, utilizada para validar a corretude da formulação e da montagem do problema linear em instâncias reduzidas (Seção 3.4.1); e (ii) uma decomposição de Dantzig-Wolfe baseada em geração de colunas, adotada como motor de produção para suportar a escala da carteira massificada de cartões (Seção 3.4.2). As duas implementações partem da mesma formulação matemática e produzem soluções equivalentes nas instâncias em que ambas são aplicáveis, o que é explorado no procedimento de validação descrito na Seção 3.8.

#### 3.4.1. Implementação Manual do Método Simplex

O ponto de partida foi uma implementação manual do método Simplex em Python. Optou-se por não utilizar bibliotecas prontas de otimização na versão inicial para manter o modelo mais simples, transparente e controlável durante a etapa de validação algorítmica. Essa escolha favorece a rastreabilidade do procedimento, pois o funcionamento do tableau, das escolhas de pivô e das restrições pode ser acompanhado diretamente. Bibliotecas externas não são usadas para resolver o problema linear principal; `scipy.optimize.linprog` aparece apenas como solver de referência para validação, e NumPy é utilizado no fallback de enumeração de vértices do script de referência.

&emsp; A implementação recebe o problema no formato $\max c^T x$ sujeito a $Ax \leq b$ e $x \geq 0$, constrói o tableau inicial com variáveis de folga e executa pivoteamentos sucessivos. A coluna pivô é escolhida segundo a regra de Dantzig, que seleciona o coeficiente mais negativo da linha objetivo, formulada na obra seminal que estabelece o método Simplex e ainda canônica na literatura de Programação Linear (DANTZIG, 1963). Já o pivoteamento é realizado por operações elementares de linha, equivalentes ao procedimento de eliminação de Gauss-Jordan, descrito de forma padrão na obra de referência em computação matricial (GOLUB; VAN LOAN, 2013).

&emsp; Em caso de empate, adotou-se uma regra determinística baseada no primeiro índice encontrado, estratégia simples inspirada nas regras clássicas de desempate formalizadas para garantir terminação finita do Simplex e ainda referência usual nas implementações modernas do método (BLAND, 1977). O laço principal é limitado por `max_iteracoes = 1000`; se esse limite for atingido, a execução sinaliza não convergência. Para identificação de colunas básicas, utiliza-se tolerância absoluta de $10^{-9}$, reduzindo erros de classificação decorrentes de aritmética de ponto flutuante.

&emsp; O procedimento implementado pode ser resumido no pseudocódigo a seguir.

```text
Entrada: matriz A, vetor b, vetor c, max_iteracoes
Construir tableau inicial [A | I | b] e linha objetivo [-c | 0 | 0]
Enquanto houver coeficiente negativo na linha objetivo:
    selecionar coluna pivô pelo coeficiente mais negativo
    selecionar linha pivô pelo teste da razão mínima
    se não houver linha pivô válida:
        sinalizar problema ilimitado
    normalizar a linha pivô
    zerar a coluna pivô nas demais linhas
    incrementar contador de iterações
    se contador atingir max_iteracoes:
        sinalizar não convergência
Extrair solução pelas colunas básicas
Retornar solução, valor ótimo e número de iterações
```

&emsp; O critério de parada ocorre quando não há coeficientes negativos na linha objetivo, caracterizando otimalidade para o problema em forma padrão de maximização. Nos testes unitários, a tolerância de $10^{-9}$ é empregada nas comparações diretas de tableau, pivoteamento, solução e valor ótimo; a tolerância de $10^{-6}$ é usada em problemas sintéticos com mais variáveis, nos quais há maior acúmulo de erro numérico.

#### 3.4.2. Decomposição de Dantzig-Wolfe para Escalabilidade

A implementação descrita na Seção 3.4.1 é suficiente para validar a formulação em instâncias reduzidas, mas não escala para a base de clientes utilizada em produção. Em cenários de crédito massificado, uma única safra pode envolver milhões de registros, regime no qual a aplicação direta do Simplex tabular se torna inviável: a memória requerida pelo tableau cresce na ordem de $N \times N$, comprometendo a viabilidade computacional.

&emsp; Para endereçar essa limitação sem alterar a formulação matemática da Seção 3.3, foi implementada uma variante baseada na Decomposição de Dantzig-Wolfe, cuja formulação original permanece a referência canônica da técnica e ainda é citada como base teórica das implementações modernas de geração de colunas (DANTZIG; WOLFE, 1960). A técnica explora uma característica estrutural do problema: a maior parte das restrições é separável por cliente — os limites superiores individuais $L_i \leq u_i$ — enquanto apenas duas restrições acoplam todos os clientes simultaneamente: o volume agregado $\sum_i L_i \leq B$ e a inadimplência financeira $\sum_i (\rho \cdot PD_i - InadFin_{base}) \cdot L_i \leq 0$. Essa decomposição em "muitas restrições simples + poucas restrições complicadas" é precisamente o cenário em que a geração de colunas se mostra eficiente, conforme sistematizado no survey de referência sobre o tema, que permanece o panorama consolidado das aplicações da técnica (LÜBBECKE; DESROSIERS, 2005).

&emsp; A solução é reescrita como combinação convexa de propostas extremas de carteira $\lambda_p$, cada uma representando uma alocação viável em termos dos limites individuais. Em vez de operar sobre $N$ variáveis $L_i$, o problema mestre passa a operar sobre poucas variáveis $\lambda_p$ e apenas três restrições (volume, inadimplência financeira e simplex de convexidade), reduzindo drasticamente a dimensão do problema linear resolvido a cada iteração. As novas colunas $\lambda_p$ são geradas iterativamente por um subproblema de precificação que, dado o vetor de preços duais $(\pi_{vol}, \pi_{risco}, \sigma)$ extraído da solução atual do mestre, decide para cada cliente o limite que maximiza o custo reduzido:

$$
rc_i = c_i - \pi_{vol} - \pi_{risco} \cdot (\rho \cdot PD_i - InadFin_{base})
$$

$$
L_i = u_i \text{ se } rc_i > 0,\ 0 \text{ caso contrário}
$$

&emsp; A iteração se encerra quando o custo reduzido máximo da nova coluna é não positivo dentro de uma tolerância $\varepsilon$, condição de otimalidade equivalente à do Simplex padrão (LÜBBECKE; DESROSIERS, 2005). A solução contínua final é então recuperada como $L_i = \sum_p \lambda_p^* \cdot u_i \cdot mask_{p,i}$, sobre a qual se aplicam o pós-processamento operacional (Seção 3.5) e o laço externo de controle de inadimplência física descrito a seguir.

&emsp; O pseudocódigo do procedimento é apresentado a seguir.

```text
Entrada: coeficientes c, limites u, coeficientes de risco, volume B
Inicializar mestre com 1 coluna trivial (lambda_0)
Repetir:
    resolver LP mestre -> obter lambda* e preços duais (pi_vol, pi_risco, sigma)
    para cada cliente i (vetorizado):
        rc_i = c_i - pi_vol - pi_risco * coef_risco_i
        L_i = u_i se rc_i > 0, senão 0
    calcular custo reduzido rc_col da nova coluna
    se rc_col <= epsilon:
        sinalizar otimalidade e parar
    senão:
        adicionar a nova coluna ao mestre
Recuperar solução L_i = soma_p lambda_p* * u_i * mask_p_i
Retornar L, valor ótimo, número de iterações
```

&emsp; Como a restrição de inadimplência física não é linear (depende da média condicional de $PD_i$ entre os aprovados) e, portanto, não pode ser incorporada diretamente ao problema linear, foi implementado um laço externo de controle. Após o pós-processamento, a métrica física é recalculada; caso ultrapasse o baseline histórico, o baseline financeiro $InadFin_{base}$ utilizado pela restrição linear é reduzido em $\min(0{,}01,\ InadFin_{base})$, e a decomposição é reexecutada. Em condições normais, observou-se convergência em zero a três iterações externas.

&emsp; A vetorização do subproblema de precificação por meio de NumPy permite que cada iteração da decomposição seja processada em complexidade linear em $N$, mesmo para bases na ordem de $10^7$ registros. Como o problema mestre opera apenas sobre o número de colunas geradas (tipicamente entre duas e dez), seu custo computacional é desprezível diante do subproblema. Essa propriedade tornou viável a execução da versão v2 sobre a base massificada em segundo plano, dentro da janela operacional definida para rotinas de calibração de política de crédito.

### 3.5. Pós-processamento das Recomendações

A solução do Simplex é contínua, enquanto a política operacional de crédito exige limites discretizados. Por isso, após a otimização, os limites são arredondados para baixo em múltiplos de R$ 50,00 e limites finais inferiores a R$ 200,00 são descartados. Esses valores foram definidos conforme parâmetros operacionais estabelecidos pela instituição parceira no início do projeto e formalizados no TAPI, documento de escopo em que o parceiro descreve o desafio, as restrições operacionais e os entregáveis esperados.

&emsp; Após o arredondamento, o algoritmo calcula receita esperada, perda esperada, resultado líquido e status final de cada cliente. Em seguida, verifica a inadimplência física da carteira recomendada, calculada pela média de $PD_i$ dos clientes aprovados convertida pela razão $\rho$. Caso essa métrica ultrapasse o baseline histórico, o algoritmo reduz progressivamente o baseline financeiro usado na restrição de risco e reexecuta o modelo. O passo de redução é definido como $\min(0{,}01, InadFin_{base})$, e a iteração é interrompida quando o controle físico é aprovado, quando o passo é nulo ou quando o baseline financeiro atinge zero. Esse procedimento torna a solução mais conservadora sem introduzir variáveis binárias no problema linear.

### 3.6. Segmentação dos Clientes para Análise de Resultados

A solução do problema de otimização produz uma recomendação individual de limite por cliente, mas a interpretação operacional dessas recomendações exige agregação em grupos analíticos compreensíveis para as equipes de crédito. Para isso, foi implementado um módulo de segmentação que classifica os clientes em clusters discretos a partir de três dimensões já reconhecidas pela instituição parceira: faixa de score interno de risco, faixa de renda estimada e faixa etária.

&emsp; A segmentação não interfere na decisão de otimização — ela é aplicada exclusivamente sobre a saída do solver e tem como finalidade apoiar a análise agregada dos limites recomendados, da perda esperada, da taxa de aprovação e da rentabilidade líquida por perfil de carteira. Cada cliente recebe um identificador composto no formato `S{n}|R{n}|{faixa}`, em que `S{n}` representa o decil de score, `R{n}` a faixa de renda e `{faixa}` a categoria etária. Esse identificador permite agrupar os resultados sem expor a identidade individual dos clientes e viabiliza comparações consistentes entre execuções com diferentes parâmetros do modelo.

&emsp; Optou-se por uma segmentação determinística baseada em regras de negócio, em detrimento de métodos não supervisionados como $k$-means ou DBSCAN, por três razões principais. Em primeiro lugar, a interpretabilidade direta dos clusters facilita o diálogo com a equipe de crédito, que já opera com essas faixas em sua rotina analítica. Em segundo lugar, a estabilidade dos identificadores entre execuções é necessária para a auditoria e a comparação histórica de cenários, característica que métodos baseados em distância não garantem quando a base de entrada se altera. Em terceiro lugar, a ausência de hiperparâmetros a calibrar simplifica a manutenção em ambiente produtivo e elimina a necessidade de reavaliação periódica de modelos auxiliares.

&emsp; O módulo de clusterização é implementado de forma vetorizada com NumPy e opera em complexidade $O(N)$ sobre a base de saída. Em uma base de $10^6$ clientes, o tempo típico de construção dos identificadores fica abaixo de um segundo, o que torna a segmentação compatível com o ciclo de execução assíncrona descrito na Seção 3.7.

### 3.7. Arquitetura de Implementação

A solução foi implementada como uma aplicação modular composta por três camadas principais: um motor de otimização em Python, uma camada de aplicação que orquestra requisições e persiste resultados, e uma infraestrutura assíncrona que executa cargas pesadas fora do ciclo de requisição HTTP. A decisão de separar essas camadas decorre de uma diferença operacional: a interação com o usuário precisa ser responsiva, enquanto a execução do solver sobre a base completa pode levar segundos a minutos. Manter ambos os fluxos no mesmo processo síncrono comprometeria a disponibilidade da aplicação durante execuções longas.

&emsp; **Motor de otimização.** Foi desenvolvido em Python e organizado em módulos com responsabilidades bem delimitadas: a função objetivo, as restrições e funções de elegibilidade, a implementação manual do Simplex descrita na Seção 3.4.1 e a decomposição de Dantzig-Wolfe descrita na Seção 3.4.2. NumPy é utilizado para vetorização do subproblema de precificação e das operações sobre vetores de coeficientes, restrições e baselines, permitindo processar bases na ordem de $10^7$ registros com tempo compatível com o ciclo de calibração de política. SciPy é utilizado apenas como solver de referência (`scipy.optimize.linprog` com método HiGHS) para validação cruzada da implementação manual em instâncias reduzidas, conforme detalhado na Seção 3.8.

&emsp; **Camada de aplicação.** A interface HTTP foi implementada com FastAPI, framework Python ASGI escolhido pela validação automática de contratos de entrada e saída via Pydantic, pela geração nativa de documentação OpenAPI e pelo desempenho compatível com cargas concorrentes. A persistência utiliza PostgreSQL acessado por meio do ORM SQLAlchemy, opção adotada pela necessidade de transações consistentes em operações de gravação concorrente de resultados, exportações e logs de auditoria. A arquitetura interna segue um padrão em camadas (router → service → repository → models), separando explicitamente entrada HTTP, regras de aplicação, persistência e mapeamento de dados. Essa separação evita que regras de negócio se acumulem nos controladores HTTP e permite reutilizar a camada de serviço tanto a partir de requisições síncronas quanto a partir de tarefas assíncronas.

&emsp; **Infraestrutura assíncrona.** Para desacoplar a chamada HTTP da execução matemática, foi adotado o padrão de fila de tarefas. Celery foi escolhido como framework de workers em segundo plano, com Redis atuando simultaneamente como broker de mensagens e backend de resultados. O fluxo segue o padrão *event-driven*: ao receber uma requisição de otimização, a API registra a execução com status `PENDING`, publica uma tarefa em uma fila dedicada e retorna imediatamente com o identificador da execução; um worker dedicado consome a tarefa, executa o solver, persiste os resultados em PostgreSQL e atualiza o status. O cliente acompanha a execução por polling em um endpoint de status, transitando por `PENDING → QUEUED → VALIDATING_DATASET → RUNNING_OPTIMIZATION → SAVING_RESULTS → COMPLETED` (ou `FAILED` em caso de erro). Filas separadas (`optimization`, `results` e `exports`) garantem isolamento entre cargas distintas: uma exportação demorada não bloqueia a execução de uma nova otimização nem o registro de novos cenários.

&emsp; **Containerização e reprodutibilidade.** A aplicação é distribuída via Docker, com Docker Compose orquestrando quatro serviços: a API FastAPI, o banco PostgreSQL, o broker Redis e o worker Celery. Essa configuração permite reproduzir o ambiente de execução localmente e padronizar o deploy, ao isolar dependências em imagens versionadas. Variáveis de ambiente concentradas em arquivos `.env` controlam parâmetros como URL do banco, broker do Celery, política de CORS e diretórios de armazenamento, facilitando a transição entre ambientes de desenvolvimento, teste e produção.

&emsp; **Qualidade de código.** A implementação é controlada por uma suíte automatizada com cobertura tanto unitária quanto de integração. No nível unitário, são testados os módulos individuais: montagem do tableau e operações do Simplex, cálculo dos coeficientes da função objetivo, funções de elegibilidade, geração de colunas da decomposição de Dantzig-Wolfe e regras de pós-processamento. No nível de integração, são executados fluxos *end-to-end* envolvendo a API, a persistência, a geração de exportações em CSV e Excel, e os consumidores das filas Celery. Os testes utilizam `pytest` e `unittest`, com banco SQLite temporário e broker em memória para garantir isolamento e reprodutibilidade.

### 3.8. Validação Experimental

A validação realizada nesta etapa deve ser interpretada como prova de conceito algorítmica, não como validação estatística de desempenho em crédito massificado. O uso de arquivos controlados com 10 clientes decorre da primeira versão do algoritmo e tem como finalidade verificar se a formulação é montada corretamente, se o Simplex manual converge para soluções coerentes, se as restrições são respeitadas e se o pós-processamento preserva as regras operacionais.

&emsp; O protocolo de validação combinou três frentes. A primeira foi composta por testes unitários da função objetivo e das etapas internas do Simplex, incluindo montagem do tableau, escolha de pivôs, pivoteamento, extração da solução, identificação de problema ilimitado e resolução de problemas lineares sintéticos com ótimos analíticos conhecidos. A segunda consistiu na comparação da solução contínua e dos status finais com um solver de referência baseado em `scipy.optimize.linprog(method="highs")`, executado sobre a mesma matriz $A$, vetor $b$, vetor $c$ e regras de pós-processamento. Diferenças entre os solvers são avaliadas por tolerância numérica, e não por igualdade matemática exata de ponto flutuante; na comparação reportada, diferenças contínuas são analisadas com precisão de $10^{-6}$, enquanto o fallback por enumeração de vértices utiliza tolerância de viabilidade de $10^{-7}$.

&emsp; A terceira frente utilizou três cenários CSV controlados, cada um com 10 clientes elegíveis: um cenário principal com baseline histórico positivo, um cenário com baseline de inadimplência igual a zero e um cenário de perfil alternativo, no qual valores de risco, propensão, limites superiores e histórico de inadimplência são modificados para alterar a composição ótima. Esses cenários foram construídos para exercitar comportamentos específicos do algoritmo: solução ótima positiva, solução nula por restrição de risco e redistribuição do volume entre clientes com perfis diferentes.

&emsp; Para cada cenário, foram registrados o número de iterações do Simplex, o valor ótimo contínuo, o volume final aprovado, a quantidade de clientes aprovados, o status do controle de inadimplência física e as diferenças entre a solução manual e a solução do solver de referência.

&emsp; Os procedimentos descritos acima cobrem a validação algorítmica da versão v1 indicada na Tabela 3, focada na corretude da implementação em cenários controlados. Para a versão v2, executada sobre a base massificada por meio da decomposição de Dantzig-Wolfe, foi adotado um protocolo complementar de validação cruzada: a equivalência numérica entre a solução produzida pelo motor de produção e a solução do Simplex manual foi verificada em subamostras controladas, garantindo que o algoritmo escalável converge para os mesmos ótimos do algoritmo de referência. As métricas de desempenho, estabilidade e ganho de carteira observadas na execução da v2 são reportadas nas seções subsequentes.

## 4. Trabalhos Relacionados

&emsp; Esta seção apresenta os trabalhos identificados como mais relevantes para o problema de otimização de limites de crédito. Foram selecionados estudos que formulam explicitamente o problema de definição de limite como uma decisão de otimização, incorporam métricas de risco de inadimplência e foram publicados em periódicos de impacto reconhecido em Pesquisa Operacional ou Finanças Quantitativas. A estratégia de busca bibliográfica está detalhada na Seção 4.3. A Seção 4.1 analisa os três estudos selecionados e a Seção 4.2 apresenta uma tabela comparativa com os critérios que distinguem cada abordagem.

### 4.1. Estudos analisados

#### Managing Credit Lines and Prices for Bank One Credit Cards

&emsp; Entre os trabalhos de maior impacto e recorrência de citações na literatura de
otimização de limite de crédito com validação em ambiente real, destaca-se o
estudo de Trench et al. (2003). Apesar de sua antiguidade, o trabalho permanece
referência primária na área por ser o único a demonstrar, com validação empírica
em banco real e reconhecimento formal da comunidade de Pesquisa Operacional, a
viabilidade de sistemas de otimização simultânea de limite e precificação em
escala industrial. Os autores desenvolveram um método para gerenciar as
características de uma carteira de portadores de cartão de banco de forma
ótima, reconhecendo que tanto a taxa de juros (APR) quanto o limite de crédito
influenciam o uso do cartão e a lucratividade da instituição financeira
(TRENCH et al., 2003).

&emsp; O sistema resultante, denominado PORTICO (*Portfolio Control and Optimization*),
utiliza processos de decisão de Markov (MDP) para selecionar limites de crédito
e pontos de precificação para cada portador de cartão, com o objetivo de maximizar
o valor presente líquido (NPV) da carteira, empregando informações históricas em
nível de conta, como compras, pagamentos, lucratividade e risco de inadimplência,
para determinar as mudanças de limite e precificação (TRENCH et al., 2003).
Em testes de benchmark competitivos realizados ao longo de mais de um ano, o
modelo PORTICO superou o método vigente do banco, demonstrando potencial para
incremento de mais de 75 milhões de dólares anuais em lucro (TRENCH et al., 2003).

&emsp; A semelhança com o projeto desenvolvido reside na estrutura central do problema:
decisões de limite são tomadas de forma otimizada, balanceando retorno esperado
e exposição ao risco de inadimplência (TRENCH et al., 2003). A diferença central
de abordagem reside no tipo de modelo adotado: o PORTICO emprega um MDP que
captura a evolução dinâmica do comportamento do cliente ao longo do tempo, enquanto
o presente projeto opta por uma formulação linear estática que produz soluções exatas
com interpretação direta dos coeficientes e preços-sombra das restrições ativas
a cada ciclo de execução.

**Contribuições**

Trench et al. (2003) apresentam como principais contribuições: (1) aplicação
real em grande banco comercial com validação longitudinal por benchmark; (2)
modelo orientado a lucro e risco de crédito em nível de conta individual; (3)
consideração do comportamento dinâmico do cliente ao longo do tempo; e (4)
reconhecimento pelo prêmio Daniel H. Wagner da INFORMS, indicando elevada
relevância prática.

**Limitações**

Entre as principais limitações identificadas, destacam-se: (1) a complexidade
crescente com o número de estados, tipos de consumidores e períodos de tempo,
problema conhecido como "maldição da dimensionalidade"; (2) a exigência de grande
volume de dados históricos para estimação confiável das probabilidades de
transição entre estados; (3) a operação como sistema proprietário, sem descrição
explícita do processo interno de otimização na publicação; e (4) a dependência
de mecanismos externos de otimização, cujos passos de resolução não são
detalhados (TRENCH et al., 2003).

#### Optimization Strategy of Credit Line Management for Credit Card Business

&emsp; Publicado na *Computers and Operations Research*, o trabalho de Sohn, Lim e Ju
(2014) aborda diretamente o problema de definição ótima de limites de crédito
visando a maximização do lucro líquido em operações de cartão de crédito. Sua
inclusão se justifica por ser o trabalho mais diretamente comparável ao presente
projeto em termos de formulação, por incorporar explicitamente a probabilidade de
inadimplência na função objetivo de otimização de limite. Na literatura recente, não foi
identificado trabalho de escopo equivalente publicado em periódico de igual impacto.
Os autores aplicam modelos de regressão para estimar
a probabilidade de inadimplência do cliente e o saldo atual como função do limite
de crédito, utilizam uma árvore de regressão para identificar grupos de clientes
com o mesmo limite atribuído e um algoritmo genético para encontrar o limite ótimo
ajustado para cada grupo (SOHN; LIM; JU, 2014).

&emsp; A estrutura do problema guarda semelhança com a do presente projeto: variáveis
de decisão representam limites por segmento de clientes, a função objetivo é
baseada em lucro esperado e a probabilidade de inadimplência entra diretamente
no modelo (SOHN; LIM; JU, 2014). Contudo, Sohn, Lim e Ju (2014) adotam
metaheurística para explorar o espaço de solução, enquanto o presente projeto
formula o problema como programação linear e o resolve pelo método Simplex,
obtendo soluções exatas e determinísticas. O custo computacional do método por
iteração cresce com o produto entre o número de restrições e o número de variáveis
de decisão, comportamento previsível e controlável para instâncias de médio porte.

&emsp; O processo proposto pelos autores requer intervenções manuais e a estimação de
custos ignora a perda esperada total decorrente da natureza rotativa do produto
de cartão de crédito (SOHN; LIM; JU, 2014). Essa limitação é relevante, pois
modelos que desconsideram o risco sistêmico da carteira podem subestimar a
exposição real ao crédito inadimplente (SOHN; LIM; JU, 2014).

**Contribuições**

Sohn, Lim e Ju (2014) apresentam como principais contribuições: (1) modelo
holístico orientado diretamente ao problema de negócio de cartão de crédito;
(2) incorporação explícita da probabilidade de inadimplência na função objetivo;
(3) segmentação de clientes por grupos, tornando o modelo operacionalmente
interpretável; e (4) publicação em periódico de alto impacto em Pesquisa
Operacional.

**Limitações**

Entre as principais limitações identificadas, destacam-se: (1) o uso de
algoritmo genético resulta em solução não determinística, dificultando auditoria
e reprodutibilidade; (2) intervenções manuais no processo reduzem o potencial de
automação; (3) o modelo ignora perdas esperadas pelo caráter rotativo da dívida
(*revolving*); e (4) a ausência de implementação explícita do algoritmo de
otimização torna o processo de resolução não integralmente rastreável
(SOHN; LIM; JU, 2014).

#### Optimizing Credit Limit Adjustments Under Adversarial Goals Using Reinforcement Learning

&emsp; Publicado no *European Journal of Operational Research*, o trabalho de
Alfonso-Sánchez et al. (2024) representa o estado da arte em gestão automatizada
de limites de crédito. Os autores formulam o problema de ajuste de limite como
um problema de otimização em que o lucro esperado é maximizado, equilibrando
dois objetivos conflitantes: maximizar a receita da carteira e minimizar as
provisões decorrentes de inadimplência. Para resolver o problema, adotam 
técnicas de aprendizado por reforço (RL) com estratégia de aprendizado 
offline, treinada sobre dados históricos de uma super-app latino-americana 
que oferece produtos financeiros.

&emsp; A formulação do problema é estruturalmente próxima à do presente projeto:
em ambos os casos, o objetivo é maximizar o resultado esperado da carteira
sujeito a restrições de risco de inadimplência, e as decisões são tomadas em
nível individual de cliente (ALFONSO-SÁNCHEZ et al., 2024). A diferença central
está na abordagem de solução: Alfonso-Sánchez
et al. (2024) adotam um agente de RL que aprende a política ótima por interação 
com um simulador do ambiente, enquanto o presente projeto adota formulação 
linear estática resolvida pelo método Simplex, priorizando a interpretabilidade
direta dos coeficientes e das restrições ativas sobre a capacidade adaptativa dinâmica.

&emsp; O trabalho também evidencia uma lacuna relevante na literatura: a maioria dos
estudos anteriores negligencia a natureza rotativa das exposições de cartão de
crédito e as regras de provisionamento impostas por normas contábeis internacionais,
como o IFRS 9 (ALFONSO-SÁNCHEZ et al., 2024). O presente projeto, ao incorporar
a taxa média histórica de inadimplência financeira como restrição explícita do
modelo, busca endereçar parcialmente essa lacuna em contexto de formulação linear.

**Contribuições**

Alfonso-Sánchez et al. (2024) apresentam como principais contribuições: (1)
formulação do problema de ajuste de limite como problema de otimização de lucro
esperado com restrição de provisão; (2) uso de aprendizado por reforço offline
com dados históricos reais; (3) consideração explícita da natureza rotativa da
dívida e das regras de provisionamento; e (4) validação empírica em dados reais
de super-app latino-americana.

**Limitações**

Entre as principais limitações identificadas, destacam-se: (1) a política de
RL é aprendida por interação com um simulador; assim, qualquer viés na construção
do simulador propaga-se para a política resultante; (2) o processo de aprendizado
não é diretamente auditável ou interpretável por equipes operacionais não
especializadas em RL; (3) a abordagem requer infraestrutura computacional
significativa para treinamento e manutenção do agente; e (4) a generalização
da política para outros contextos ou carteiras exige retreinamento completo
(ALFONSO-SÁNCHEZ et al., 2024).

### 4.2. Tabela Comparativa de Benchmark

| Critério | Trench et al. (2003) | Sohn, Lim e Ju (2014) | Alfonso-Sánchez et al. (2024) | Projeto desenvolvido |
|:---|:---:|:---:|:---:|:---:|
| Objetivo | Maximizar NPV da carteira | Maximizar lucro líquido por grupo | Maximizar lucro esperado com controle de provisão | Maximizar resultado esperado do limite |
| Método de otimização | MDP | Algoritmo Genético + Regressão | Aprendizado por Reforço (*offline*) | Programação Linear (Simplex) |
| Complexidade computacional | Alta | Média | Alta (treinamento de agente) | Proporcional ao produto restrições × variáveis por iteração |
| Horizonte temporal | Dinâmico | Estático | Dinâmico | Estático |
| Controle de risco | APR + inadimplência | PD por grupo | Provisão IFRS 9 + inadimplência | PD individual ponderada por taxa média histórica de inadimplência |
| Solução exata e determinística | Sim (MDP) | Não (metaheurística) | Não (política RL) | Sim (Simplex) |
| Algoritmo de resolução descrito na publicação | Não | Parcial | Não | Sim |
| Decisão em nível individual por cliente | Sim | Não (por grupo) | Sim | Sim |
| Preços-sombra das restrições reportados | Não | Não | Não | Sim |
| Dependência de mecanismo externo | Sim | Sim | Sim | Parcial (validação via HiGHS) |
| Pós-processamento operacional | Parcial | Não | Não | Sim |
| Validação cruzada | Benchmark interno | Não descrito | Dados reais de super-app | Sim (scipy / HiGHS) |
| Escala de aplicação | Carteira real de banco | Grupos simulados | Dados reais de super-app | Carteira real de parceiro institucional |

### 4.3. Estratégia de Busca Bibliográfica

&emsp; A pesquisa bibliográfica foi conduzida em bases de dados acadêmicas reconhecidas
nas áreas de Pesquisa Operacional, Finanças Quantitativas e Ciência de Dados
Aplicada ao Crédito. Foram consultadas as plataformas Google Scholar, IEEE Xplore,
ScienceDirect, SpringerLink, INFORMS PubsOnline e ResearchGate.

&emsp; Os trabalhos selecionados foram filtrados segundo os seguintes critérios:
(i) aderência ao problema de definição de limite de crédito;
(ii) utilização explícita de modelos matemáticos de otimização;
(iii) presença de métricas de risco de crédito ou inadimplência; e
(iv) relevância acadêmica e recorrência de citações na literatura especializada.

&emsp; As buscas foram realizadas por meio das seguintes queries:
*"credit limit optimization linear programming"*,
*"credit card portfolio optimization simplex"*,
*"loan portfolio optimization expected loss"*,
*"credit risk optimization linear programming"*,
*"credit card limit assignment optimization"*,
*"portfolio optimization under default probability"*,
*"credit line management Markov decision process"*.

## 5. Resultados

&emsp; Esta seção apresenta os resultados obtidos com a aplicação do modelo de otimização sobre três recortes de execução. A primeira bateria utiliza duas safras amostrais de clientes e organiza a análise de acordo com dois objetivos experimentais: (i) verificar se a restrição global de volume de crédito, representada por `volume_max`, atua como fator limitante da solução; e (ii) observar como o modelo se comporta diante de dois tipos de variação, uma temporal, associada à mudança da safra M1 para a safra M2, e outra paramétrica, associada à alteração de premissas globais do cenário. A segunda bateria, denominada **cenário C**, aplica o motor escalável à base total da safra M3, com 13.868.729 registros, para avaliar o comportamento agregado do modelo em escala operacional.

&emsp; Antes da apresentação dos indicadores, é importante delimitar a escala do experimento. Os valores de `volume_max` utilizados na primeira bateria são propositalmente restritivos: R$ 10.000 nos cenários base e R$ 15.000 nos cenários de sensibilidade para amostras de 150.000 registros por safra. Isso equivale, respectivamente, a cerca de R$ 0,07 e R$ 0,10 de orçamento médio por registro amostrado, valores incompatíveis com uma política operacional ampla de concessão. Portanto, os resultados dos cenários A, B, A2 e B2 devem ser interpretados principalmente como teste do comportamento do modelo sob escassez severa de orçamento, e não como simulação de uma régua real de aprovação em carteira massificada. Essa escolha explica, desde o início, por que todos esses cenários aprovam apenas 2 clientes. O cenário C, por outro lado, tem natureza complementar: trata-se de uma execução total sobre a safra M3, voltada a observar métricas agregadas de carteira em escala real.

&emsp; As safras M1 e M2 possuem 500.000 registros cada uma e reutilizam a mesma numeração de tokens anonimizados. Essa coincidência de token não deve ser interpretada como identidade longitudinal da pessoa: o token 100 na safra M1, por exemplo, não representa necessariamente a mesma pessoa associada ao token 100 na safra M2. Para controlar apenas o critério operacional de recorte, foram selecionados 150.000 tokens em cada safra, mantendo a mesma lista de identificadores numéricos entre M1 e M2. A partir dessa seleção, o **recorte A** corresponde às observações da safra M1, enquanto o **recorte B** corresponde às observações da safra M2. Dessa forma, a comparação A versus B contrasta duas populações amostrais de safras distintas sob o mesmo procedimento de seleção e os mesmos parâmetros, mas não deve ser lida como acompanhamento das mesmas pessoas ao longo do tempo.

&emsp; Inicialmente, o modelo foi executado nos recortes A e B mantendo os parâmetros globais de referência: LGD igual a 0,80, `volume_max` igual a R$ 10.000, taxa de uso igual a 0,75, taxa de interchange igual a 0,0175, tempo médio igual a 22 meses e limite máximo individual igual a R$ 25.000. Em seguida, foram definidos dois cenários de sensibilidade. O cenário **A2** utiliza a mesma safra do recorte A, mas com LGD igual a 0,90 e `volume_max` igual a R$ 15.000. O cenário **B2** utiliza a mesma safra do recorte B com esses mesmos parâmetros alterados. Assim, A versus A2 mede a sensibilidade paramétrica na safra M1, B versus B2 mede a sensibilidade paramétrica na safra M2, e a comparação entre os incrementos A2 - A e B2 - B indica se o efeito da mudança de parâmetros é consistente entre as safras.

&emsp; A escolha de alterar `volume_max` foi orientada pela análise dos preços-sombra dos cenários base. Nos dois recortes, a restrição de volume total permaneceu ativa após o pós-processamento, com preço-sombra de 0,132992 no cenário A e 0,160496 no cenário B. Em contrapartida, a restrição de inadimplência financeira apresentou preço-sombra igual a zero nos dois casos. Esse resultado indica que, sob os parâmetros base, o principal limitador da solução ótima foi o orçamento global de crédito, e não a restrição financeira de risco. Por esse motivo, os cenários alternativos aumentaram `volume_max` em 50%, de R$ 10.000 para R$ 15.000, combinando essa expansão com um estresse conservador de LGD, de 0,80 para 0,90.

&emsp; Em resumo, o **cenário A** testou a safra M1 com os parâmetros base, isto é, LGD de 0,80 e `volume_max` de R$ 10.000. O modelo encontrou 34.382 clientes elegíveis, aprovou 2 clientes, consumiu R$ 9.950 do orçamento disponível e alcançou valor final de R$ 1.354,45, com inadimplência física de 2,2375% e preço-sombra positivo de 0,132992 para a restrição de volume. O **cenário B** repetiu exatamente os mesmos parâmetros na safra M2, preservando a comparação temporal. Nessa execução, houve 41.816 elegíveis, também 2 aprovados e o mesmo volume final de R$ 9.950, mas o valor final subiu para R$ 1.633,97, com inadimplência física menor, de 2,0375%, e preço-sombra de 0,160496. Portanto, B mostrou que a safra M2 apresentou maior potencial de retorno sob as mesmas regras e o mesmo orçamento.

&emsp; O **cenário A2** testou a sensibilidade paramétrica na safra M1, mantendo a mesma base do cenário A, mas aumentando `volume_max` para R$ 15.000 e elevando a LGD para 0,90. O resultado manteve 34.382 elegíveis e 2 aprovados, porém o volume final aumentou para R$ 14.950 e o valor final chegou a R$ 1.938,18, crescimento de R$ 583,73 ou 43,10% em relação a A. O preço-sombra caiu para 0,127871, mas permaneceu positivo, indicando que o orçamento continuou sendo o gargalo. O **cenário B2** aplicou a mesma sensibilização na safra M2: LGD de 0,90 e `volume_max` de R$ 15.000. Foram mantidos 41.816 elegíveis e 2 aprovados, com volume final de R$ 14.950 e valor final de R$ 2.350,87, aumento de R$ 716,91 ou 43,88% em relação a B. Assim como em A2, o preço-sombra permaneceu positivo, em 0,153832, reforçando que a expansão de orçamento aumentou o retorno, mas ainda não eliminou a restrição de volume.

**Tabela 4: Resultados agregados dos cenários de otimização**

| Cenário | Safra | LGD | `volume_max` | Elegíveis | Aprovados | Volume final | Valor final | Inadimplência física | Preço-sombra de `volume_max` |
|:---|:---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A_base_M1 | M1 | 0,80 | R$ 10.000,00 | 34.382 | 2 | R$ 9.950,00 | R$ 1.354,45 | 2,2375% | 0,132992 |
| B_base_M2 | M2 | 0,80 | R$ 10.000,00 | 41.816 | 2 | R$ 9.950,00 | R$ 1.633,97 | 2,0375% | 0,160496 |
| A2_sens_M1 | M1 | 0,90 | R$ 15.000,00 | 34.382 | 2 | R$ 14.950,00 | R$ 1.938,18 | 2,2375% | 0,127871 |
| B2_sens_M2 | M2 | 0,90 | R$ 15.000,00 | 41.816 | 2 | R$ 14.950,00 | R$ 2.350,87 | 2,0375% | 0,153832 |

<div align="center"> <sup>Fonte: elaborado pelos autores a partir dos resultados agregados dos cenários A, B, A2 e B2.</sup> </div>

![Figura 1: Resultados dos cenários de otimização](../assets/artigo/resultados_cenarios_otimizacao.png)

<div align="center"> <sup>Figura 1: Comparação entre volume aprovado, valor final da função objetivo, clientes elegíveis, clientes aprovados e preço-sombra da restrição de volume.</sup> </div>

&emsp; A Tabela 4 e a Figura 1 mostram que a restrição de volume global foi praticamente consumida nos quatro cenários amostrais. Nos cenários base, o volume final aprovado foi de R$ 9.950, frente a um `volume_max` de R$ 10.000. Nos cenários de sensibilidade, o volume final foi de R$ 14.950, frente a um `volume_max` de R$ 15.000. A diferença residual de R$ 50 decorre da regra operacional de arredondamento dos limites em múltiplos de R$ 50 e reforça que a solução ficou encostada no teto global disponível. Esse comportamento é compatível com os preços-sombra positivos da restrição de volume, pois um preço-sombra positivo indica que a ampliação marginal do orçamento de crédito tenderia a aumentar o valor da função objetivo.

&emsp; Na comparação **A versus B**, os parâmetros globais são mantidos constantes e a diferença observada decorre da mudança de safra e da população amostral correspondente a cada período. O recorte B apresentou 41.816 clientes elegíveis, contra 34.382 no recorte A, uma diferença de 7.434 clientes, equivalente a 21,62% a mais. Apesar disso, ambos os cenários aprovaram apenas 2 clientes e consumiram o mesmo volume final de R$ 9.950. O valor final da função objetivo, entretanto, foi maior em B: R$ 1.633,97 contra R$ 1.354,45 em A, aumento de R$ 279,52, ou 20,64%. Além disso, a inadimplência física final foi menor em B, com 2,0375% contra 2,2375% em A. Em termos econômicos, isso indica que, sob o mesmo procedimento de seleção, as mesmas regras e o mesmo orçamento, a safra M2 apresentou uma combinação mais favorável de elegibilidade, risco e retorno esperado entre os poucos clientes selecionados pelo orçamento disponível.

&emsp; A comparação **A versus A2** avalia a sensibilidade do modelo na safra M1 quando se aumenta `volume_max` e, simultaneamente, se aplica um LGD mais conservador. O número de elegíveis permaneceu em 34.382, pois a população de entrada e as regras de elegibilidade não foram alteradas. O número de aprovados também permaneceu em 2, mas o volume final aumentou de R$ 9.950 para R$ 14.950. O valor final da função objetivo passou de R$ 1.354,45 para R$ 1.938,18, crescimento de R$ 583,73, ou 43,10%. Como a LGD maior reduz a rentabilidade unitária esperada dos clientes, o aumento do resultado não decorre de uma premissa econômica mais favorável, mas da liberação de orçamento global adicional. Ainda assim, o preço-sombra de `volume_max` permaneceu positivo, embora tenha caído de 0,132992 para 0,127871, redução de 3,85%, indicando que a restrição de volume continuou ativa mesmo após a expansão do teto.

&emsp; A comparação **B versus B2** apresenta comportamento semelhante na safra M2. O número de elegíveis permaneceu em 41.816 e o número de aprovados continuou igual a 2, enquanto o volume final aumentou de R$ 9.950 para R$ 14.950. O valor final da função objetivo cresceu de R$ 1.633,97 para R$ 2.350,87, acréscimo de R$ 716,91, ou 43,88%. O preço-sombra de `volume_max` diminuiu de 0,160496 para 0,153832, queda de 4,15%, mas permaneceu acima de zero. Portanto, mesmo com o aumento de 50% no orçamento global e com a LGD mais severa, a safra M2 continuou limitada pela disponibilidade de volume, e não pela restrição financeira de inadimplência.

&emsp; A inadimplência física permanece idêntica entre A e A2 e entre B e B2 porque a composição da carteira aprovada não muda: em cada safra, os mesmos 2 clientes continuam sendo selecionados, apenas com limites maiores após a expansão de `volume_max`. Como a métrica física é calculada pela média de $PD_i$ dos clientes aprovados multiplicada por $\rho$, alterações de LGD afetam a função objetivo e a perda esperada, mas não alteram essa taxa enquanto o conjunto de clientes aprovados permanecer constante.

**Tabela 5: Incrementos dos cenários de sensibilidade em relação aos cenários base**

| Comparação | Variação de `volume_max` | Variação do volume final | Variação do valor final | Crescimento do valor final | Variação do preço-sombra |
|:---|---:|---:|---:|---:|---:|
| A2 - A (M1) | +R$ 5.000,00 | +R$ 5.000,00 | +R$ 583,73 | +43,10% | -3,85% |
| B2 - B (M2) | +R$ 5.000,00 | +R$ 5.000,00 | +R$ 716,91 | +43,88% | -4,15% |

<div align="center"> <sup>Fonte: elaborado pelos autores a partir dos resultados agregados dos cenários A, B, A2 e B2.</sup> </div>

![Figura 2: Incrementos dos cenários de sensibilidade](../assets/artigo/incrementos_sensibilidade_otimizacao.png)

<div align="center"> <sup>Figura 2: Comparação do ganho incremental de valor final entre as safras M1 e M2 após a expansão de `volume_max` e o aumento de LGD.</sup> </div>

&emsp; A Tabela 5 e a Figura 2 evidenciam a consistência do efeito paramétrico entre safras. Em ambos os casos, a alteração dos parâmetros elevou o volume final em R$ 5.000 e preservou o número de aprovados. Entretanto, o ganho de valor final foi maior na safra M2: B2 - B resultou em R$ 716,91, enquanto A2 - A resultou em R$ 583,73. A diferença de R$ 133,18 indica que o mesmo aumento de orçamento gerou retorno incremental 22,81% maior em M2 do que em M1. Essa diferença é coerente com a comparação base A versus B, na qual M2 já apresentava maior valor objetivo e maior preço-sombra da restrição de volume.

&emsp; Além dos cenários amostrais, foi executado o **cenário C** sobre a base total da safra M3, composta por 13.868.729 registros. Diferentemente dos cenários A, B, A2 e B2, o objetivo dessa execução não foi comparar preços-sombra sob orçamentos artificiais restritivos, mas verificar a capacidade do modelo de produzir uma recomendação agregada em escala operacional. O processamento identificou 1.639.207 clientes elegíveis e resultou em limite total recomendado de R$ 2.807.959.700,00. O limite médio reportado foi de R$ 6.335,15, com receita projetada de R$ 810.798.363,38, perda esperada de R$ 439.469.608,32 e rentabilidade líquida de R$ 371.328.755,06. A inadimplência física projetada foi de 5,29%, enquanto a inadimplência financeira ficou em 4,89%.

**Tabela 6: Resultado agregado da execução total na safra M3**

| Métrica | Valor |
|:---|---:|
| Registros processados | 13.868.729 |
| Público elegível | 1.639.207 clientes |
| Limite total recomendado | R$ 2.807.959.700,00 |
| Limite médio reportado | R$ 6.335,15 |
| Receita projetada | R$ 810.798.363,38 |
| Perda esperada | R$ 439.469.608,32 |
| Rentabilidade líquida | R$ 371.328.755,06 |
| Inadimplência física | 5,29% |
| Inadimplência financeira | 4,89% |

<div align="center"> <sup>Fonte: elaborado pelos autores a partir da execução total do cenário C na safra M3.</sup> </div>

&emsp; O cenário C altera a leitura prática dos resultados porque demonstra que a mesma formulação, antes observada em cenários restritivos de validação, também é capaz de gerar indicadores de carteira em escala massificada. A diferença de escala é relevante: enquanto os cenários A, B, A2 e B2 servem para diagnosticar o comportamento marginal do modelo diante de restrições de volume, o cenário C aproxima a análise de uma situação de uso operacional, na qual interessa avaliar o público elegível, a exposição total recomendada, a receita esperada, a perda esperada e a rentabilidade líquida resultante.

&emsp; O módulo de segmentação descrito na Seção 3.6 foi concebido como etapa de pós-processamento analítico, isto é, ele não participa da otimização nem altera a solução do Dantzig-Wolfe. Nos cenários A, B, A2 e B2, a segmentação por score, renda e faixa etária não foi reportada como tabela de resultados, pois cada cenário aprovou apenas 2 clientes. Uma desagregação por segmento nesse contexto produziria células praticamente unitárias e não permitiria inferência operacional sobre perfis de carteira. No cenário C, por sua vez, a escala da execução torna tecnicamente pertinente a leitura de distribuições por renda, faixa de risco, limite novo otimizado e limite atual ofertado. Como os dados agregados dessas distribuições não foram consolidados em tabela no presente artigo, optou-se por reportar apenas os indicadores globais da execução total; ainda assim, a disponibilidade dessas visualizações no front-end indica que a análise segmentada passa a ser viável como aprofundamento operacional da safra M3.

&emsp; É válido ressaltar que M1 e M2 foram executadas separadamente, sem empilhamento no mesmo run REST, para evitar distorções decorrentes de tokens repetidos nas métricas agregadas. Como os tokens são reutilizados entre safras e não identificam necessariamente a mesma pessoa, seu uso deve ser entendido como mecanismo de seleção e rastreabilidade intrassafra, não como chave longitudinal de cliente. Assim, as comparações entre M1 e M2 são comparações entre safras submetidas ao mesmo procedimento amostral, e não comparações pareadas de indivíduos.

&emsp; Em síntese, os resultados estão alinhados aos objetivos do experimento. Primeiro, a restrição `volume_max` mostrou-se efetivamente restritiva: o volume aprovado ficou praticamente igual ao teto global nos quatro cenários amostrais, e o preço-sombra da restrição de volume permaneceu positivo nessas execuções. Segundo, a comparação temporal entre A e B mostrou que a mudança de safra altera o potencial de retorno do modelo sob os mesmos parâmetros globais e o mesmo procedimento de seleção, sem assumir que os tokens repetidos correspondem às mesmas pessoas. Terceiro, a comparação paramétrica entre A/A2 e B/B2 mostrou que a expansão do orçamento aumenta o valor final da solução, mesmo quando combinada a uma LGD mais conservadora. Por fim, o cenário C demonstrou a aplicação em escala total, com 1.639.207 clientes elegíveis e rentabilidade líquida projetada de R$ 371.328.755,06. Assim, os cenários restritivos sustentam a interpretação econômica das restrições, enquanto a execução total evidencia o potencial de uso do modelo em carteira massificada.

## 6. Análise e discussão

### 6.1. Resultados em relação aos objetivos do trabalho

&emsp; O objetivo central deste trabalho foi estruturar a decisão de concessão de limites pré-aprovados como um problema de otimização linear explícito, capaz de integrar risco, retorno e restrições de política em uma única formulação matemática e produzir diagnósticos quantitativos sobre o custo de cada restrição ativa. Os resultados obtidos permitem avaliar em que medida esse objetivo foi atingido e quais aspectos da solução merecem aprofundamento.

&emsp; O comportamento do preço-sombra da restrição de volume total (`volume_max`) é o resultado mais diretamente alinhado ao objetivo declarado. Nos cenários base, os preços-sombra foram de 0,132992 para a safra M1 e de 0,160496 para a safra M2. Esses valores têm interpretação operacional direta: cada R$ 1,00 adicional no orçamento global de crédito tenderia a gerar, respectivamente, R$ 0,13 e R$ 0,16 de acréscimo no retorno esperado da carteira. Esse tipo de informação quantitativa sobre o custo marginal de cada restrição de política não é produzido por abordagens que aplicam modelos preditivos de scoring sem uma etapa explícita de otimização — nestas, o resultado esperado da carteira não vem acompanhado de diagnóstico sobre o custo de cada restrição ativa. A decisão de expandir ou reduzir o orçamento global passa a ter uma métrica associada, auditável e reproduzível a cada ciclo de execução.

&emsp; A restrição de inadimplência financeira, por sua vez, apresentou preço-sombra igual a zero nos cenários amostrais, indicando que essa restrição não se tornou ativa sob os parâmetros testados. Esse resultado não representa uma falha do modelo, mas revela uma característica do experimento: o orçamento global foi exaurido antes que qualquer composição de portfólio violasse o teto de risco financeiro. Na prática, o risco foi controlado passivamente pela escassez de volume, e não pela restrição de inadimplência. No cenário C, em escala total, a inadimplência financeira projetada foi de 4,89% e a inadimplência física de 5,29%, valores que permitem avaliar o risco agregado da recomendação em uma carteira massificada. Esse comportamento reforça que o controle explícito de inadimplência deve ser analisado em conjunto com a calibração do orçamento e com a composição efetiva da população elegível.

&emsp; A comparação temporal entre os recortes A e B demonstra que o modelo captura diferenças de potencial de carteira entre safras quando os parâmetros globais e o procedimento de seleção são mantidos constantes. Essa leitura não depende de assumir que os tokens repetidos representem as mesmas pessoas, pois a unidade comparada é a safra amostral, não uma trajetória individual. O valor final da função objetivo foi R$ 279,52, ou 20,64%, maior em M2 do que em M1. Como detalhado na Seção 5, essa diferença reflete uma combinação mais favorável de elegibilidade, risco e retorno esperado na safra M2: maior número de clientes elegíveis (41.816 contra 34.382) e menor taxa de inadimplência física (2,04% contra 2,24%), o que permitiu ao solver selecionar clientes com retorno esperado superior sob o mesmo orçamento. Essa sensibilidade à safra é coerente com o objetivo de apoiar a calibração de políticas de crédito ao longo do tempo: executado a cada ciclo, o modelo oferece uma medida comparável do potencial de retorno da base, sem depender de julgamento subjetivo.

&emsp; A análise de sensibilidade paramétrica, por sua vez, revelou consistência entre safras. O incremento de retorno gerado pela expansão de `volume_max` de R$ 10.000 para R$ 15.000, combinada ao aumento de LGD de 0,80 para 0,90, foi de R$ 583,73 em M1 e de R$ 716,91 em M2. A diferença de R$ 133,18 entre os incrementos é coerente com a diferença de preço-sombra observada nos cenários base: como M2 apresentava maior preço-sombra desde o início, era esperado que a expansão do orçamento gerasse retorno incremental maior nessa safra. Essa consistência interna reforça a confiabilidade do comportamento do solver entre execuções.

&emsp; Em conjunto, esses resultados indicam que o objetivo central foi atingido: o modelo integra risco, retorno e restrições de política em uma única formulação matemática, produzindo preços-sombra operacionalmente interpretáveis e comportamento consistente entre safras e cenários. A execução total da safra M3 complementa essa conclusão ao demonstrar que a formulação também produz métricas agregadas de negócio em escala real, incluindo público elegível, limite total recomendado, receita, perda esperada, rentabilidade e inadimplência projetada. A análise segmentada detalhada, embora tecnicamente viável a partir do cenário C, permanece como aprofundamento a ser consolidado em tabelas próprias quando as distribuições por renda, risco e limites forem formalmente incorporadas ao artigo.

### 6.2. Comparação com trabalhos relacionados

&emsp; A tabela comparativa da Seção 4.2 sintetiza as dimensões comparativas entre o presente trabalho e as três referências selecionadas. A análise a seguir discute os pontos de convergência e divergência mais relevantes.

&emsp; Em relação a Trench et al. (2003), a diferença fundamental está no horizonte temporal. O modelo de Markov adotado pelos autores captura a evolução dinâmica do comportamento do cliente ao longo do tempo, permitindo decisões de ajuste de limite que consideram transições entre estados de risco. O presente trabalho adota horizonte estático, o que simplifica a formulação e reduz o custo computacional, mas limita a capacidade de modelar clientes que migram de perfil após a concessão inicial. Em contrapartida, a formulação de Programação Linear oferece interpretabilidade direta dos coeficientes da função objetivo e dos multiplicadores das restrições, característica ausente em modelos de decisão sequencial como o MDP.

&emsp; A comparação com Sohn, Lim e Ju (2014) evidencia uma diferença de granularidade. Os autores operam sobre grupos de clientes com características semelhantes, maximizando o lucro líquido agregado por grupo. O presente trabalho resolve o problema no nível individual: cada cliente recebe uma variável de decisão própria, com limites superior e inferior derivados de suas características específicas. Essa granularidade tem implicação direta na interpretabilidade operacional da saída, pois a recomendação pode ser rastreada até os coeficientes individuais de risco e propensão de cada cliente. A desvantagem relativa está na ausência de modelagem de interações dentro de grupos, como efeitos de concentração de risco em segmentos específicos.

&emsp; Do ponto de vista dos resultados empíricos, a diferença é ainda mais acentuada. Sohn, Lim e Ju (2014) conseguem demonstrar ganhos diferenciados por segmento de cliente porque operam com volume e base suficientes para que múltiplos grupos acumulem aprovações. Na primeira bateria do presente trabalho, o valor de `volume_max` adotado — entre R$ 10.000 e R$ 15.000 sobre amostras de 150.000 registros por safra — resultou em apenas 2 clientes aprovados por safra, o que inviabiliza qualquer análise por segmento. O cenário C reduz essa limitação ao aplicar o modelo à base total da safra M3 e identificar 1.639.207 clientes elegíveis, escala compatível com análise por grupos. Ainda assim, como as distribuições segmentadas não foram consolidadas numericamente neste artigo, a comparação segmentada com os trabalhos relacionados permanece limitada aos indicadores globais reportados.

&emsp; Em relação a Alfonso-Sánchez et al. (2024), a distinção mais relevante é a natureza do modelo de comportamento. O aprendizado por reforço adotado pelos autores trata explicitamente a adversarialidade: clientes podem reagir à política de limite, e o agente aprende uma política ótima considerando esse comportamento adaptativo. A formulação linear proposta não modela reação do cliente e assume que os parâmetros de entrada, probabilidade de inadimplência e propensão de contratação, são estáticos ao longo do ciclo de decisão. Essa hipótese é defensável em contextos de curto prazo, mas pode subestimar o risco em carteiras com alta rotatividade de comportamento. Em contrapartida, o modelo produz soluções exatas e determinísticas, com interpretação direta dos preços-sombra das restrições ativas e descrição explícita do processo de resolução — propriedades que a abordagem de aprendizado por reforço não oferece nativamente.

&emsp; Em síntese, o presente trabalho não supera as referências em sofisticação do modelo de risco nem em capacidade de capturar dinâmicas temporais. Seu posicionamento diferenciado está na combinação de características que as três referências não reúnem simultaneamente: solução exata e determinística, descrição explícita do processo de resolução e pós-processamento operacional documentado — incluindo arredondamento de limites, verificação de regras de negócio, extração de preços-sombra, análise de sensibilidade paramétrica e execução total em carteira massificada. Essas propriedades tornam a abordagem mais adequada a contextos em que a explicabilidade da decisão de crédito é uma exigência regulatória ou institucional, mesmo que o modelo de risco subjacente seja mais simples do que os adotados nos trabalhos comparados. Em termos de resultado empírico, o presente trabalho avança na interpretação quantitativa das restrições de política via preços-sombra e, com o cenário C, também apresenta uma leitura agregada de negócio em escala real — dimensões que os trabalhos comparados não exploram com o mesmo nível de detalhe operacional.

### 6.3. Discussão e possíveis aplicações

&emsp; O cenário de aplicação mais imediato do modelo proposto não é a substituição direta da decisão de concessão, mas o apoio à calibração de política de crédito antes da execução de uma safra. Os preços-sombra produzidos pelo solver fornecem à equipe de risco uma medida quantitativa do custo de oportunidade associado ao orçamento global: reduzir `volume_max` em R$ 1.000 implica uma perda previsível de retorno esperado proporcional ao preço-sombra vigente. Essa informação é produzida automaticamente a cada execução e pode orientar decisões de alocação de orçamento entre produtos ou segmentos de carteira sem exigir reexecução manual de cenários.

&emsp; Uma segunda aplicação relevante está na auditabilidade regulatória das decisões de crédito. O tableau do Simplex é auditável pivô a pivô, e cada recomendação de limite pode ser rastreada até os coeficientes da função objetivo e os valores das restrições ativas. Em um ambiente regulatório que exige explicabilidade das decisões automatizadas de crédito, essa propriedade representa uma vantagem estrutural sobre modelos baseados em aprendizado de máquina, cujas decisões são difíceis de justificar individualmente.

&emsp; Quanto às limitações que devem ser consideradas em qualquer extensão do modelo, destacam-se cinco. As três primeiras são estruturais e independem dos parâmetros experimentais adotados. A primeira é o horizonte estático: o modelo não captura a evolução do comportamento do cliente após a concessão e, portanto, não reage a mudanças de risco ao longo do ciclo de crédito. A segunda é a hipótese de independência entre clientes: a formulação não modela correlação de portfólio, de modo que inadimplências simultâneas em clientes de mesmo segmento podem gerar perdas maiores do que as previstas pela perda esperada individual. A terceira é a dependência da qualidade dos parâmetros de entrada: a solução ótima é tão confiável quanto os scores de probabilidade de inadimplência e de propensão de contratação fornecidos como parâmetros; o modelo não estima essas variáveis e assume que estão disponíveis com precisão suficiente.

&emsp; As duas limitações restantes são diretamente relacionadas à configuração experimental e ao nível de consolidação dos resultados. A quarta é a sensibilidade ao valor de `volume_max`: orçamentos muito restritivos em relação à base elegível produzem soluções degeneradas, nas quais poucos clientes concentram todo o volume disponível, limitando a utilidade analítica dos resultados. Essa limitação aparece claramente nos cenários A, B, A2 e B2, mas é mitigada no cenário C pela execução sobre a base total da safra M3. A quinta limitação, portanto, deixa de ser a ausência de escala para segmentação e passa a ser a ausência de consolidação tabular das distribuições segmentadas no artigo. Embora o front-end apresente distribuições por renda, faixa de risco, limite novo otimizado e limite atual ofertado, esses dados ainda não foram incorporados como tabelas analíticas formais. Assim, a interpretação segmentada permanece dependente de consolidação adicional, e não de uma restrição estrutural do modelo.

&emsp; As extensões mais naturais do trabalho apontam em quatro direções. A primeira, de curto prazo e diretamente motivada pela quinta limitação, é consolidar no artigo as distribuições segmentadas já disponibilizadas na interface, incluindo renda, faixa de risco, limite novo otimizado e limite atual ofertado, de modo a transformar as visualizações do cenário C em evidências tabulares comparáveis. A segunda é a incorporação de horizonte dinâmico, seguindo a linha de Trench et al. (2003), para modelar a evolução do portfólio ao longo de múltiplos ciclos de safra. A terceira é a integração com um módulo de estimação de probabilidade de inadimplência e de propensão de contratação, fechando o pipeline de ponta a ponta e eliminando a dependência de scores externos. A quarta, de caráter mais próximo da implantação do que do desenvolvimento algorítmico, é a validação empírica posterior: comparar os limites recomendados pelo modelo com a inadimplência e a contratação efetivamente observadas em safras subsequentes, avaliando o desempenho da carteira otimizada fora da amostra de calibração. Essas extensões preservariam a estrutura de Programação Linear e a interpretabilidade dos resultados, adicionando progressivamente capacidade analítica e preditiva sem abrir mão da explicabilidade que caracteriza a abordagem proposta.

## 7. Conclusão

&emsp; Este trabalho propôs e implementou um modelo de Programação Linear, resolvido pelo método Simplex com extensão via decomposição de Dantzig-Wolfe para escalabilidade, voltado à recomendação de limites pré-aprovados de cartão de crédito. A contribuição central foi formular o problema de concessão como uma decisão de alocação ótima sob restrições explícitas, complementando abordagens existentes de scoring ao introduzir uma função objetivo que integra risco e retorno de forma conjunta, e produzindo preços-sombra que quantificam o custo marginal de cada restrição de política.

&emsp; Os resultados obtidos confirmam o comportamento esperado da abordagem em duas dimensões. Algoritmicamente, o método Simplex convergiu para soluções equivalentes ao solver de referência HiGHS sob tolerância de $10^{-6}$, e a decomposição de Dantzig-Wolfe viabilizou a execução sobre bases na ordem de $10^7$ registros. Experimentalmente, sobre amostras de 150.000 registros em duas safras, alinhadas por tokens anonimizados que não caracterizam a mesma pessoa entre M1 e M2, o valor da função objetivo foi 20,64% maior em M2 do que em M1 sob os mesmos parâmetros, com preços-sombra de 0,132992 e 0,160496 para a restrição de volume. Nos cenários amostrais, apenas 2 clientes foram aprovados e o volume final ficou encostado no teto global: R$ 9.950 dos R$ 10.000 disponíveis nos cenários base e R$ 14.950 dos R$ 15.000 nos cenários de sensibilidade. A análise de sensibilidade demonstrou ganhos de 43,10% em M1 e 43,88% em M2 com a expansão do orçamento global, com o incremento 22,81% maior na safra de maior potencial — comportamento internamente consistente com os preços-sombra dos cenários base. Esses números evidenciam que `volume_max` foi o gargalo principal nas execuções restritivas. Complementarmente, o cenário C processou 13.868.729 registros da safra M3, identificou 1.639.207 clientes elegíveis e projetou limite total de R$ 2.807.959.700,00, receita de R$ 810.798.363,38, perda esperada de R$ 439.469.608,32 e rentabilidade líquida de R$ 371.328.755,06.

&emsp; As implicações desses resultados para aplicação prática e o posicionamento do trabalho frente à literatura foram discutidos na Seção 6. Em síntese, a abordagem não rivaliza com referências de maior sofisticação dinâmica, como MDP ou aprendizado por reforço, mas ocupa um nicho específico: solução exata e determinística com interpretabilidade direta das restrições via preços-sombra, propriedades relevantes em contextos de explicabilidade regulatória das decisões de crédito.

&emsp; Para trabalhos futuros, quatro extensões são prioritárias: a validação empírica posterior, comparando os limites recomendados pelo modelo com a inadimplência e a contratação efetivamente observadas em safras subsequentes, de modo a verificar se a carteira recomendada apresenta desempenho fora da amostra experimental conforme o esperado; a consolidação das distribuições segmentadas da execução total, permitindo comparar por renda, faixa de risco, limite novo otimizado e limite atual ofertado; a incorporação de horizonte dinâmico via processo de decisão de Markov para capturar a evolução do comportamento do cliente ao longo do ciclo de crédito; e a integração de um módulo de estimação de probabilidade de inadimplência e propensão de contratação, eliminando a dependência de scores externos.

&emsp; Em sua forma atual, o trabalho estabelece que é possível estruturar a política de concessão de limites como um procedimento algorítmico com função objetivo explícita, cujos parâmetros de restrição têm interpretação operacional direta via preços-sombra. Essa propriedade, que complementa abordagens de scoring sem substituí-las, e que contrasta com modelos de caixa-preta por oferecer diagnóstico quantitativo de cada restrição ativa, representa a contribuição central do trabalho e o ponto de partida para as extensões que ampliarão sua aplicabilidade prática.

## 8. Referências

AGÊNCIA BRASIL. *Mercado de cartão de crédito cresce 30,9% entre 2019 e 2022*. Brasília, 28 maio 2023. Disponível em: https://agenciabrasil.ebc.com.br/economia/noticia/2023-05/mercado-de-cartao-de-credito-cresce-309-entre-2019-e-2022. Acesso em: 26 maio 2026.

ALFONSO-SÁNCHEZ, S. et al. Optimizing credit limit adjustments under adversarial
goals using reinforcement learning. *European Journal of Operational Research*,
Amsterdam, v. 315, n. 2, p. 802–817, 2024.
DOI: 10.1016/j.ejor.2023.12.025.

BLAND, Robert G. New finite pivoting rules for the simplex method. *Mathematics of Operations Research*, v. 2, n. 2, p. 103-107, 1977. DOI: 10.1287/moor.2.2.103.

DANTZIG, George B. *Linear Programming and Extensions*. Princeton: Princeton University Press, 1963. DOI: 10.7249/R366.

DANTZIG, George B.; WOLFE, Philip. Decomposition principle for linear programs. *Operations Research*, v. 8, n. 1, p. 101-111, 1960. DOI: 10.1287/opre.8.1.101.

GOLUB, Gene H.; VAN LOAN, Charles F. *Matrix Computations*. 4. ed. Baltimore: Johns Hopkins University Press, 2013. DOI: 10.56021/9781421407944.

LÜBBECKE, Marco E.; DESROSIERS, Jacques. Selected topics in column generation. *Operations Research*, v. 53, n. 6, p. 1007-1023, 2005. DOI: 10.1287/opre.1050.0234.

THOMAS, Lyn C.; CROOK, Jonathan; EDELMAN, David. *Credit Scoring and Its Applications*. 2. ed. Philadelphia: SIAM, 2017. DOI: 10.1137/1.9781611974560.

TRENCH, M. S. et al. Managing credit lines and prices for Bank One credit cards.
*Interfaces*, Hanover, v. 33, n. 5, p. 4–21, 2003.
DOI: 10.1287/inte.33.5.4.19245.

SOHN, S. Y.; LIM, K. T.; JU, Y. Optimization strategy of credit line management
for credit card business. *Computers and Operations Research*, Oxford, v. 48,
p. 81–88, 2014. DOI: 10.1016/j.cor.2014.02.021.
