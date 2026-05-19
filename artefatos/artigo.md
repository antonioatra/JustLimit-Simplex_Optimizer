## 1. Resumo
## 2. Introdução
## 3. Materiais e Métodos
## 4. Trabalhos relacionados

### 4.1. Trabalhos

### Managing Credit Lines and Prices for Bank One Credit Cards

**Referência**

TRENCH, M. S. et al. Managing credit lines and prices for Bank One credit cards.
*Interfaces*, Hanover, v. 33, n. 5, p. 4–21, 2003.
DOI: 10.1287/inte.33.5.4.19245.


&emsp; Entre os trabalhos de maior impacto e recorrência de citações na literatura de
otimização de limite de crédito com validação em ambiente real, destaca-se o
estudo de Trench et al. (2003). Os autores desenvolveram um método para gerenciar
as características de uma carteira de portadores de cartão de banco de forma
ótima, reconhecendo que tanto a taxa de juros (APR) quanto o limite de crédito
influenciam o uso do cartão e a lucratividade da instituição financeira
(TRENCH et al., 2003).

&emsp; O sistema resultante, denominado PORTICO (Portfolio Control and Optimization),
utiliza processos de decisão de Markov (MDP) para selecionar limites de crédito
e pontos de precificação para cada portador de cartão, com o objetivo de maximizar
o valor presente líquido (NPV) da carteira, empregando informações históricas em
nível de conta — compras, pagamentos, lucratividade e risco de inadimplência —
para determinar as mudanças de limite e precificação (TRENCH et al., 2003).
Em testes de benchmark competitivos realizados ao longo de mais de um ano, o
modelo PORTICO superou o método vigente do banco, demonstrando potencial para
incremento de mais de 75 milhões de dólares anuais em lucro (TRENCH et al., 2003).

&emsp; A semelhança com o projeto desenvolvido reside na estrutura central do problema:
decisões de limite são tomadas de forma otimizada, balanceando retorno esperado
e exposição ao risco de inadimplência (TRENCH et al., 2003). Diferentemente do
presente projeto, Trench et al. (2003) não explicitam a formação do tableau de
otimização nem permitem auditoria das etapas algorítmicas, uma vez que o PORTICO
opera como sistema proprietário integrado a mecanismos externos de otimização.

**Contribuições**

Trench et al. (2003) apresentam como principais contribuições: (1) aplicação
real em grande banco comercial com validação longitudinal por benchmark; (2)
modelo orientado a lucro e risco de crédito em nível de conta individual; (3)
consideração do comportamento dinâmico do cliente ao longo do tempo; e (4)
reconhecimento pelo prêmio Daniel H. Wagner da INFORMS, indicando elevada
relevância prática.

**Limitações**

Entre as principais limitações identificadas, destacam-se: (1) a complexidade
crescente com o número de estados, tipos de consumidores e períodos de tempo —
problema conhecido como "maldição da dimensionalidade"; (2) a exigência de grande
volume de dados históricos para estimação confiável das probabilidades de
transição entre estados; (3) a baixa transparência algorítmica do processo
interno de otimização, não auditável por equipes operacionais; e (4) a
dependência de mecanismos externos de otimização, sem implementação manual
auditável do algoritmo (TRENCH et al., 2003).

### 4.2. Estratégia de Busca Bibliográfica

A pesquisa bibliográfica foi conduzida em bases de dados acadêmicas reconhecidas
nas áreas de Pesquisa Operacional, Finanças Quantitativas e Ciência de Dados
Aplicada ao Crédito. Foram consultadas as plataformas Google Scholar, IEEE Xplore,
ScienceDirect, SpringerLink, INFORMS PubsOnline e ResearchGate.

Os trabalhos selecionados foram filtrados segundo os seguintes critérios:
(i) aderência ao problema de definição de limite de crédito;
(ii) utilização explícita de modelos matemáticos de otimização;
(iii) presença de métricas de risco de crédito ou inadimplência; e
(iv) relevância acadêmica e recorrência de citações na literatura especializada.

As buscas foram realizadas por meio das seguintes queries:
**credit limit optimization linear programming**,
**credit card portfolio optimization simplex**,
**loan portfolio optimization expected loss**,
**credit risk optimization linear programming**,
**credit card limit assignment optimization**,
**portfolio optimization under default probability** e
**credit line management Markov decision process**.


## 5. Resultados
## 6. Análise e discussão
## 7. Conclusão 
## 8. Referências

TRENCH, M. S. et al. Managing credit lines and prices for Bank One credit cards.
*Interfaces*, Hanover, v. 33, n. 5, p. 4–21, 2003.
DOI: 10.1287/inte.33.5.4.19245.