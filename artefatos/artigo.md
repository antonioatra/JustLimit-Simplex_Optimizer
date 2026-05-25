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

&emsp; O sistema resultante, denominado PORTICO (*Portfolio Control and Optimization*),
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

### Optimization Strategy of Credit Line Management for Credit Card Business

**Referência**

SOHN, S. Y.; LIM, K. T.; JU, Y. Optimization strategy of credit line management
for credit card business. *Computers and Operations Research*, Oxford, v. 48,
p. 81–88, 2014. DOI: 10.1016/j.cor.2014.02.021.

&emsp; Publicado na *Computers and Operations Research*, o trabalho de Sohn, Lim e Ju
(2014) aborda diretamente o problema de definição ótima de limites de crédito
visando a maximização do lucro líquido em operações de cartão de crédito. Os
autores aplicam modelos de regressão para estimar a probabilidade de inadimplência
do cliente e o saldo atual como função do limite de crédito, utilizam uma árvore
de regressão para identificar grupos de clientes com o mesmo limite atribuído e
um algoritmo genético para encontrar o limite ótimo ajustado para cada grupo
(SOHN; LIM; JU, 2014).

&emsp; A estrutura do problema guarda semelhança com a do presente projeto: variáveis
de decisão representam limites por segmento de clientes, a função objetivo é
baseada em lucro esperado e a probabilidade de inadimplência entra diretamente
no modelo (SOHN; LIM; JU, 2014). Contudo, Sohn, Lim e Ju (2014) adotam
metaheurística para explorar o espaço de solução, enquanto o presente projeto
formula o problema como programação linear e implementa o método Simplex de
forma manual e rastreável. O custo operacional de cada iteração do tableau no
presente projeto cresce aproximadamente com o produto entre o número de
restrições e o número de variáveis de decisão, o que representa comportamento
computacional previsível e controlável para o porte da carteira modelada.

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

### Modelling the Profitability of Credit Cards by Markov Decision Processes

**Referência**

SO, M. M. C.; THOMAS, L. C. Modelling the profitability of credit cards by
Markov decision processes. *European Journal of Operational Research*, Amsterdam,
v. 212, n. 1, p. 123–130, 2011. DOI: 10.1016/j.ejor.2011.01.023.

&emsp; Publicado no *European Journal of Operational Research*, o trabalho de So e
Thomas (2011) é referência consolidada na área de otimização dinâmica de limites
de crédito. Os autores derivam um modelo de processo de decisão de Markov para
a lucratividade de cartões de crédito, permitindo que credores encontrem uma
política dinâmica ótima de limite de crédito cujos estados do sistema são baseados
no *behavioural score* — indicador mensal de risco de inadimplência do tomador
no horizonte de um ano — calculado pela maioria dos credores sobre suas carteiras
(SO; THOMAS, 2011).

&emsp; A principal contribuição do trabalho é demonstrar como esses modelos podem ser
usados para determinar políticas ótimas de limite de crédito, maximizando a
lucratividade esperada de cada tomador e permitindo a imposição de regras
operacionais, como a de nunca reduzir o limite de crédito (SO; THOMAS, 2011).
A abordagem é validada em um estudo de caso com uma carteira de cartão de crédito
de Hong Kong composta por mais de 1,4 milhão de contas (SO; THOMAS, 2011).

&emsp; Em relação ao presente projeto, a lógica de maximizar lucratividade controlando
a taxa de inadimplência individual é equivalente (SO; THOMAS, 2011). A diferença
estrutural está no horizonte temporal e na formulação: So e Thomas (2011) modelam
a evolução comportamental do cliente via cadeia de Markov e programação dinâmica,
enquanto o presente projeto adota formulação linear estática com restrição
explícita baseada na taxa média histórica de inadimplência da carteira,
implementada manualmente pelo método Simplex.

**Contribuições**

So e Thomas (2011) apresentam como principais contribuições: (1) forte
fundamentação matemática e reconhecimento amplo na literatura especializada;
(2) validação com dados reais de carteira de grande escala; (3) política dinâmica
com adaptação ao comportamento do cliente ao longo do tempo; e (4) referência
padrão amplamente citada na literatura posterior sobre gestão de limite de crédito.

**Limitações**

Entre as principais limitações identificadas, destacam-se: (1) complexidade
computacional elevada para grandes carteiras com muitos estados; (2) exigência
de estimação de numerosas probabilidades de transição entre estados, sensível
ao volume e à qualidade dos dados históricos; (3) baixa interpretabilidade
operacional para equipes não especializadas em programação dinâmica; e (4) a
resolução pressupõe uso de programação dinâmica ou mecanismos externos
especializados, sem implementação manual auditável (SO; THOMAS, 2011).

### 4.2. Tabela Comparativa de Benchmark

| Critério | Trench et al. (2003) | Sohn, Lim e Ju (2014) | So e Thomas (2011) | Projeto desenvolvido |
|:---|:---:|:---:|:---:|:---:|
| Objetivo | Maximizar NPV da carteira | Maximizar lucro líquido por grupo | Maximizar lucratividade por conta | Maximizar resultado esperado do limite |
| Método de otimização | MDP | Algoritmo Genético + Regressão | MDP | Programação Linear — Simplex manual |
| Complexidade computacional | Alta | Média | Alta | Proporcional ao produto restrições × variáveis por iteração |
| Horizonte temporal | Dinâmico | Estático | Dinâmico | Estático |
| Controle de risco | APR + inadimplência | PD por grupo | *Behavioural score* / PD | PD individual ponderada por taxa média histórica de inadimplência |
| Solver manual implementado | Não | Não | Não | Sim |
| Transparência algorítmica | Baixa | Média | Baixa | Alta |
| Rastreabilidade do tableau | Não aplicável | Não aplicável | Não aplicável | Sim — pivôs auditáveis |
| Dependência de mecanismo externo | Sim | Sim | Sim | Parcial (validação via HiGHS) |
| Pós-processamento operacional | Parcial | Não | Não | Sim |
| Validação cruzada | Benchmark interno | Não descrito | Estudo de caso | Sim (scipy / HiGHS) |
| Interpretabilidade operacional | Baixa | Média | Baixa | Alta |
| Reprodutibilidade acadêmica | Baixa | Média | Baixa | Alta |
| Escala de aplicação | Carteira real de banco | Grupos simulados | 1,4 milhão de contas reais | Carteira real de parceiro institucional |

### 4.3. Estratégia de Busca Bibliográfica

A pesquisa bibliográfica foi conduzida em bases de dados acadêmicas reconhecidas
nas áreas de Pesquisa Operacional, Finanças Quantitativas e Ciência de Dados
Aplicada ao Crédito. Foram consultadas as plataformas Google Scholar, IEEE Xplore,
ScienceDirect, SpringerLink, INFORMS PubsOnline e ResearchGate.

&emsp; Os trabalhos selecionados foram filtrados segundo os seguintes critérios:
(i) aderência ao problema de definição de limite de crédito;
(ii) utilização explícita de modelos matemáticos de otimização;
(iii) presença de métricas de risco de crédito ou inadimplência; e
(iv) relevância acadêmica e recorrência de citações na literatura especializada.

&emsp; As buscas foram realizadas por meio das seguintes queries:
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

SOHN, S. Y.; LIM, K. T.; JU, Y. Optimization strategy of credit line management
for credit card business. *Computers and Operations Research*, Oxford, v. 48,
p. 81–88, 2014. DOI: 10.1016/j.cor.2014.02.021.

SO, M. M. C.; THOMAS, L. C. Modelling the profitability of credit cards by
Markov decision processes. *European Journal of Operational Research*, Amsterdam,
v. 212, n. 1, p. 123–130, 2011. DOI: 10.1016/j.ejor.2011.01.023.