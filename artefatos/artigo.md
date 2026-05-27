# Aplicação de Programação Linear para Recomendação de Limites Pré-aprovados de Cartão de Crédito

**Autores:** Antônio Augusto Tavares Ribeiro André, Caroline Moraes Paz, João Vitor Furtado de Freitas, Leunam Sousa de Jesus, Marco Ruas Sales Peixoto, Nicole Riedla Paiva Neves e Rafael Ryu Tati Nakahara.

##  1. Resumo
##  2. Introdução

&ensp; A definição de limites pré-aprovados de cartão de crédito representa uma decisão estratégica para instituições financeiras, pois envolve o equilíbrio entre dois objetivos frequentemente conflitantes: ampliar o potencial de retorno da carteira e controlar a exposição à inadimplência. Em operações de crédito massificado, essa decisão precisa ser tomada para grandes bases de clientes, considerando perfis distintos de renda, comportamento financeiro, propensão de contratação e capacidade de pagamento. No contexto brasileiro, a relevância desse problema é reforçada pela expansão do mercado de cartões: segundo o Banco Central do Brasil, em junho de 2022 havia 84,7 milhões de clientes com saldo devedor em cartões de crédito, número 30,9% superior ao observado em junho de 2019 (AGÊNCIA BRASIL, 2023). Esse crescimento do mercado, combinado ao aumento da inadimplência no crédito livre destinado às famílias, evidencia a necessidade de decisões de concessão e ajuste de limites mais precisas e orientadas por dados.

&ensp; Apesar dessa relevância, a definição de limites em larga escala ainda tende a ser conduzida, em muitos casos, por regras fixas de política ou por critérios empíricos apoiados na experiência das equipes de crédito. Segundo Thomas, Crook e Edelman (2017), decisões de concessão de crédito em instituições financeiras frequentemente combinam modelos estatísticos com políticas internas e regras de negócio definidas pelas áreas de risco e crédito, especialmente em operações massificadas. Embora tais práticas sejam operacionalmente simples, elas podem não explicitar uma função objetivo capaz de integrar, de forma sistemática, as variáveis que afetam simultaneamente risco e retorno. Em uma mesma carteira, clientes com bom potencial de contratação podem receber limites inferiores ao ideal, reduzindo a receita transacional esperada, enquanto clientes com maior exposição ao risco podem receber limites excessivos, ampliando perdas potenciais.

&ensp; Nesse cenário, a Pesquisa Operacional oferece um caminho adequado para estruturar o problema como uma decisão de alocação ótima sob restrições. A Programação Linear permite representar o limite concedido a cada cliente como variável de decisão, associando-o a uma função objetivo voltada à maximização do retorno líquido esperado da carteira e a restrições relacionadas à capacidade de pagamento, elegibilidade, exposição ao risco e regras operacionais de negócio. Essa abordagem é adequada porque transforma critérios de política de crédito em restrições explícitas, permitindo otimizar simultaneamente risco e retorno.

&ensp; A lacuna aplicada que motiva este trabalho está na formulação de um modelo interpretável e reproduzível para apoiar a definição de limites pré-aprovados, conectando explicitamente risco, retorno e restrições de política em uma única estrutura matemática. Diferentemente de abordagens preditivas voltadas à construção de scores de crédito, este estudo assume que variáveis como probabilidade de inadimplência, propensão de contratação e capacidade de pagamento já estão disponíveis como parâmetros de entrada. Assim, o foco não está em prever o comportamento do cliente, mas em utilizar essas informações para recomendar limites individualizados de forma otimizada.

&ensp; Com base nesse contexto, este trabalho propõe um modelo de otimização linear, resolvido pelo método Simplex, para apoiar a definição de limites pré-aprovados de cartão de crédito em uma base de clientes elegíveis. O modelo busca maximizar o retorno líquido esperado da carteira, considerando a receita transacional potencial, a propensão de contratação e a perda esperada por inadimplência, sem violar restrições de capacidade de pagamento, elegibilidade e controle de risco. Dessa forma, a proposta transforma uma decisão tradicionalmente apoiada em regras fixas em um procedimento algorítmico, estruturado e auditável, capaz de apoiar a análise de cenários e a calibração de políticas de crédito.

##  3. Materiais e Métodos

&emsp; Esta seção descreve os procedimentos adotados para o desenvolvimento e validação preliminar de um modelo de Programação Linear aplicado à recomendação de limites pré-aprovados de cartão de crédito. A metodologia foi organizada em seis etapas: (i) caracterização dos dados de entrada (Seção 3.1); (ii) pré-processamento e definição da população elegível (Seção 3.2); (iii) formulação matemática do problema (Seção 3.3); (iv) implementação do método Simplex (Seção 3.4); (v) pós-processamento das recomendações (Seção 3.5); e (vi) validação algorítmica por testes unitários, cenários controlados e comparação com solver de referência (Seção 3.6).

### 3.1. Contextualização e Origem dos Dados

&emsp; O estudo foi desenvolvido no contexto de um banco de varejo brasileiro com atuação em crédito massificado para pessoas físicas. A decisão modelada consiste em determinar o limite de crédito pré-aprovado a ser ofertado a clientes elegíveis ao produto cartão, considerando simultaneamente retorno esperado, risco de inadimplência, capacidade de pagamento e regras operacionais de concessão. A base de dados contém informações de diferentes safras de clientes correntistas elegíveis ao cartão de crédito, assumindo-se ausência de correlação entre clientes de safras distintas para fins de modelagem. Na análise exploratória, uma safra de referência apresentou 13.808.309 registros totais antes da seleção da amostra experimental; entretanto, o período calendário correspondente à safra não foi disponibilizado..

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
| `token` | Categórica anonimizada | Identificador anonimizado do cliente. | Chave de rastreabilidade da saída. |

<div align="center"> <sup>Variáveis utilizadas diretamente na modelagem e na validação do algoritmo.</sup> </div>

&emsp; As variáveis preditivas de risco e propensão são tratadas como parâmetros de entrada. Assim, o trabalho não tem como objetivo construir um score de crédito ou estimar inadimplência, mas utilizar indicadores já disponíveis para resolver o problema de alocação de limites sob restrições explícitas.

### 3.2. Pré-processamento e Elegibilidade

&emsp; O pipeline implementado lê arquivos em formato CSV e valida a presença das colunas esperadas. Campos numéricos vazios, ou representados por `null`, `none` e `nan`, são convertidos para zero antes da montagem do problema linear, padronizando a leitura e evitando falhas de execução. No caso de `delta_capacidade_pagamento`, essa decisão é conservadora: valores ausentes passam a ser tratados como ausência de margem líquida e, portanto, levam à exclusão pela regra de elegibilidade. Em seguida, aplica-se uma regra de elegibilidade: clientes com `flag_filtros = 1` ou `delta_capacidade_pagamento <= 0` são excluídos da concessão. Na matriz do modelo, essa exclusão é representada por limite superior igual a zero.

&emsp; A implementação experimental seleciona 10 clientes por execução. Essa escolha não tem finalidade inferencial nem pretende representar estatisticamente uma carteira de crédito massificada. Trata-se de uma simplificação da primeira versão do algoritmo, cujo objetivo é validar a montagem do problema linear, o funcionamento do Simplex manual, o controle das restrições e a equivalência com um solver de referência. Para garantir diversidade de perfis de risco na amostra reduzida, os clientes elegíveis são ordenados por `pd_produto` e selecionados em dez pontos igualmente espaçados da distribuição ordenada, preservando diferentes faixas de risco dentro da instância de teste.

&emsp; O `score_propensao_contrato` não é tratado como probabilidade absoluta de contratação, mas como medida relativa de propensão entre clientes. Por isso, ele é convertido para o intervalo $[0,1]$ por normalização min-max, calculada sobre a base inteira de clientes elegíveis, e não apenas sobre os 10 clientes selecionados. Essa transformação foi escolhida porque preserva a ordenação original do score, mantém a interpretação relativa entre clientes e produz um fator compatível com a função objetivo linear. A transformação é dada por:

$$
P_{contrato_i} =
\frac{score_{propensao_i} - \min(score_{propensao})}
{\max(score_{propensao}) - \min(score_{propensao})}
$$

### 3.3. Formulação Matemática

&emsp; O problema foi formulado como um modelo de Programação Linear. Para cada cliente $i$, a variável de decisão $L_i$ representa o limite de crédito recomendado. O objetivo é maximizar o retorno líquido esperado da carteira, combinando receita de interchange, propensão relativa de contratação e perda esperada por inadimplência.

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
| $B$ | R$ 10.000,00 | Controle agregado simplificado da versão reduzida do algoritmo; não representa orçamento produtivo. |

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

&emsp; Nessa formulação, $CP_i$ corresponde ao `delta_capacidade_pagamento`, e $\alpha_i$ é um multiplicador de alavancagem por risco: 3,0 para clientes com $PD_i \leq 0{,}30$, 2,0 para clientes com $PD_i \leq 0{,}45$ e 1,0 para os demais. O parâmetro $B$ representa, na instância experimental, um limite agregado de exposição utilizado para observar como o modelo distribui um volume restrito de crédito entre clientes com diferentes perfis de risco e retorno. Em aplicação produtiva, esse valor deve ser calibrado a partir do apetite de crédito da instituição ou do orçamento de carteira definido pela área responsável.

&emsp; A formulação incorpora hipóteses simplificadoras necessárias para preservar o problema como Programação Linear: receita proporcional ao limite concedido, taxa média de utilização uniforme, LGD constante, receita restrita ao interchange e fator $\rho$ agregado para toda a carteira. Essas hipóteses delimitam o alcance da versão atual do modelo e devem ser consideradas na interpretação dos resultados.

### 3.4. Implementação do Método Simplex

&emsp; O modelo foi resolvido por uma implementação manual do método Simplex em Python. Optou-se por não utilizar bibliotecas prontas de otimização na versão inicial para manter o modelo mais simples, transparente e controlável durante a etapa de validação algorítmica. Essa escolha favorece a rastreabilidade do procedimento, pois o funcionamento do tableau, das escolhas de pivô e das restrições pode ser acompanhado diretamente. Bibliotecas externas não são usadas para resolver o problema linear principal; `scipy.optimize.linprog` aparece apenas como solver de referência para validação, e NumPy é utilizado no fallback de enumeração de vértices do script de referência.

&emsp; A implementação recebe o problema no formato $\max c^T x$ sujeito a $Ax \leq b$ e $x \geq 0$, constrói o tableau inicial com variáveis de folga e executa pivoteamentos sucessivos. A coluna pivô é escolhida segundo a regra de Dantzig, que seleciona o coeficiente mais negativo da linha objetivo (DANTZIG, 1963). Já o pivoteamento é realizado por operações elementares de linha, equivalentes ao procedimento de eliminação de Gauss-Jordan (GOLUB; VAN LOAN, 2013).

&emsp; Em caso de empate, adotou-se uma regra determinística baseada no primeiro índice encontrado, estratégia simples de desempate inspirada na literatura de regras de pivoteamento para evitar ambiguidade operacional na execução do Simplex (BLAND, 1977). O laço principal é limitado por `max_iteracoes = 1000`; se esse limite for atingido, a execução sinaliza não convergência. Para identificação de colunas básicas, utiliza-se tolerância absoluta de $10^{-9}$, reduzindo erros de classificação decorrentes de aritmética de ponto flutuante.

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

&emsp; O critério de parada ocorre quando não há coeficientes negativos na linha objetivo, caracterizando otimalidade para o problema em forma padrão de maximização. Nos testes unitários, a tolerância de $10^{-9}$ é empregada nas comparações diretas de tableau, pivoteamento, solução e valor ótimo; a tolerância de $10^{-6}$ é usada em problemas sintéticos com mais variáveis, nos quais há maior acúmulo de erro numérico. A complexidade do Simplex não possui limite polinomial estrito em sua forma clássica, embora apresente desempenho prático eficiente em muitas instâncias de Programação Linear. Para a instância reduzida de validação com 10 variáveis, o custo computacional é compatível com o objetivo de prova de conceito.

### 3.5. Pós-processamento das Recomendações

&emsp; A solução do Simplex é contínua, enquanto a política operacional de crédito exige limites discretizados. Por isso, após a otimização, os limites são arredondados para baixo em múltiplos de R$ 50,00 e limites finais inferiores a R$ 200,00 são descartados. Esses valores foram definidos conforme parâmetros operacionais estabelecidos pela instituição parceira no início do projeto e formalizados no TAPI, documento de escopo em que o parceiro descreve o desafio, as restrições operacionais e os entregáveis esperados.

&emsp; Após o arredondamento, o algoritmo calcula receita esperada, perda esperada, resultado líquido e status final de cada cliente. Em seguida, verifica a inadimplência física da carteira recomendada, calculada pela média de $PD_i$ dos clientes aprovados convertida pela razão $\rho$. Caso essa métrica ultrapasse o baseline histórico, o algoritmo reduz progressivamente o baseline financeiro usado na restrição de risco e reexecuta o modelo. O passo de redução é definido como $\min(0{,}01, InadFin_{base})$, e a iteração é interrompida quando o controle físico é aprovado, quando o passo é nulo ou quando o baseline financeiro atinge zero. Esse procedimento torna a solução mais conservadora sem introduzir variáveis binárias no problema linear.

### 3.6. Validação Experimental

&emsp; A validação realizada nesta etapa deve ser interpretada como prova de conceito algorítmica, não como validação estatística de desempenho em crédito massificado. O uso de arquivos controlados com 10 clientes decorre da primeira versão do algoritmo e tem como finalidade verificar se a formulação é montada corretamente, se o Simplex manual converge para soluções coerentes, se as restrições são respeitadas e se o pós-processamento preserva as regras operacionais.

&emsp; O protocolo de validação combinou três frentes. A primeira foi composta por testes unitários da função objetivo e das etapas internas do Simplex, incluindo montagem do tableau, escolha de pivôs, pivoteamento, extração da solução, identificação de problema ilimitado e resolução de problemas lineares sintéticos com ótimos analíticos conhecidos. A segunda consistiu na comparação da solução contínua e dos status finais com um solver de referência baseado em `scipy.optimize.linprog(method="highs")`, executado sobre a mesma matriz $A$, vetor $b$, vetor $c$ e regras de pós-processamento. Diferenças entre os solvers são avaliadas por tolerância numérica, e não por igualdade matemática exata de ponto flutuante; na comparação reportada, diferenças contínuas são analisadas com precisão de $10^{-6}$, enquanto o fallback por enumeração de vértices utiliza tolerância de viabilidade de $10^{-7}$.

&emsp; A terceira frente utilizou três cenários CSV controlados, cada um com 10 clientes elegíveis: um cenário principal com baseline histórico positivo, um cenário com baseline de inadimplência igual a zero e um cenário de perfil alternativo, no qual valores de risco, propensão, limites superiores e histórico de inadimplência são modificados para alterar a composição ótima. Esses cenários foram construídos para exercitar comportamentos específicos do algoritmo: solução ótima positiva, solução nula por restrição de risco e redistribuição do volume entre clientes com perfis diferentes.

&emsp; Para cada cenário, foram registrados o número de iterações do Simplex, o valor ótimo contínuo, o volume final aprovado, a quantidade de clientes aprovados, o status do controle de inadimplência física e as diferenças entre a solução manual e a solução do solver de referência.

&emsp; A principal limitação da validação é a escala. Uma carteira de crédito massificado exige avaliação em bases muito maiores, análise de estabilidade por safra, calibração por segmentos e comparação com políticas reais de concessão. Portanto, os resultados obtidos nos cenários reduzidos sustentam a corretude inicial da implementação e da montagem do modelo, mas não são suficientes, isoladamente, para concluir desempenho produtivo ou impacto financeiro generalizável.

##  4. Trabalhos relacionados
## 5. Resultados
## 6. Análise e discussão
## 7. Conclusão 
## 8. Referências

AGÊNCIA BRASIL. *Mercado de cartão de crédito cresce 30,9% entre 2019 e 2022*. Brasília, 28 May 2023. URL https://agenciabrasil.ebc.com.br/economia/noticia/2023-05/mercado-de-cartao-de-credito-cresce-309-entre-2019-e-2022.

Lyn C. Thomas, Jonathan Crook, and David Edelman. *Credit Scoring and Its Applications, Second Edition*. SIAM, Philadelphia, 2017. DOI 10.1137/1.9781611974560.

DANTZIG, George B. *Linear Programming and Extensions*. Princeton: Princeton University Press, 1963. DOI 10.7249/R366.

BLAND, Robert G. New finite pivoting rules for the simplex method. *Mathematics of Operations Research*, v. 2, n. 2, p. 103-107, 1977. DOI 10.1287/moor.2.2.103.

GOLUB, Gene H.; VAN LOAN, Charles F. *Matrix Computations*. 4. ed. Baltimore: Johns Hopkins University Press, 2013. DOI 10.56021/9781421407944.
