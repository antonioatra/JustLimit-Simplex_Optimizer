##  1. Resumo
##  2. Introdução

&ensp; A definição de limites pré-aprovados de cartão de crédito representa uma decisão estratégica para instituições financeiras, pois envolve o equilíbrio entre dois objetivos frequentemente conflitantes: ampliar o potencial de retorno da carteira e controlar a exposição à inadimplência. Em operações de crédito massificado, essa decisão precisa ser tomada para grandes bases de clientes, considerando perfis distintos de renda, comportamento financeiro, propensão de contratação e capacidade de pagamento. No contexto brasileiro, a relevância desse problema é reforçada pela expansão do mercado de cartões: segundo o Banco Central do Brasil, em junho de 2022 havia 84,7 milhões de clientes com saldo devedor em cartões de crédito, número 30,9% superior ao observado em junho de 2019. Esse crescimento do mercado, combinado ao aumento da inadimplência no crédito livre destinado às famílias, evidencia a necessidade de decisões de concessão e ajuste de limites mais precisas e orientadas por dados.

&ensp; Apesar dessa relevância, a definição de limites em larga escala ainda tende a ser conduzida, em muitos casos, por regras fixas de política ou por critérios empíricos apoiados na experiência das equipes de crédito. Embora tais práticas sejam operacionalmente simples, elas podem não explicitar uma função objetivo capaz de integrar, de forma sistemática, as variáveis que afetam simultaneamente risco e retorno. Em uma mesma carteira, clientes com bom potencial de contratação podem receber limites inferiores ao ideal, reduzindo a receita transacional esperada, enquanto clientes com maior exposição ao risco podem receber limites excessivos, ampliando perdas potenciais.

&ensp; Nesse cenário, a Pesquisa Operacional oferece um caminho adequado para estruturar o problema como uma decisão de alocação ótima sob restrições. A Programação Linear permite representar o limite concedido a cada cliente como variável de decisão, associando-o a uma função objetivo voltada à maximização do retorno líquido esperado da carteira e a restrições relacionadas à capacidade de pagamento, elegibilidade, exposição ao risco e regras operacionais de negócio. Essa abordagem é adequada porque transforma critérios de política de crédito em restrições explícitas, permitindo otimizar simultaneamente risco e retorno.

&ensp; A lacuna aplicada que motiva este trabalho está na formulação de um modelo interpretável e reproduzível para apoiar a definição de limites pré-aprovados, conectando explicitamente risco, retorno e restrições de política em uma única estrutura matemática. Diferentemente de abordagens preditivas voltadas à construção de scores de crédito, este estudo assume que variáveis como probabilidade de inadimplência, propensão de contratação e capacidade de pagamento já estão disponíveis como parâmetros de entrada. Assim, o foco não está em prever o comportamento do cliente, mas em utilizar essas informações para recomendar limites individualizados de forma otimizada.

&ensp; Com base nesse contexto, este trabalho propõe um modelo de otimização linear, resolvido pelo método Simplex, para apoiar a definição de limites pré-aprovados de cartão de crédito em uma base de clientes elegíveis. O modelo busca maximizar o retorno líquido esperado da carteira, considerando a receita transacional potencial, a propensão de contratação e a perda esperada por inadimplência, sem violar restrições de capacidade de pagamento, elegibilidade e controle de risco. Dessa forma, a proposta transforma uma decisão tradicionalmente apoiada em regras fixas em um procedimento algorítmico, estruturado e auditável, capaz de apoiar a análise de cenários e a calibração de políticas de crédito.


##  3. Materiais e Métodos
##  4. Trabalhos relacionados
## 5. Resultados
## 6. Análise e discussão
## 7. Conclusão 
## 8. Referências

AGÊNCIA BRASIL. *Mercado de cartão de crédito cresce 30,9% entre 2019 e 2022*. Brasília, 28 May 2023. URL [https://agenciabrasil.ebc.com.br/economia/noticia/2023-05/mercado-de-cartao-de-credito-cresce-309-entre-2019-e-2022](https://agenciabrasil.ebc.com.br/economia/noticia/2023-05/mercado-de-cartao-de-credito-cresce-309-entre-2019-e-2022).
