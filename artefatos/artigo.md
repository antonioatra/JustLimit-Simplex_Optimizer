## 1. Resumo
## 2. Introdução
## 3. Materiais e Métodos
## 4. Trabalhos Relacionados

### 4.1. Trabalhos

### Managing Credit Lines and Prices for Bank One Credit Cards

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

&emsp; Publicado na *Computers and Operations Research*, o trabalho de Sohn, Lim e Ju
(2014) aborda diretamente o problema de definição ótima de limites de crédito
visando a maximização do lucro líquido em operações de cartão de crédito. Sua
inclusão se justifica por ser o trabalho mais diretamente comparável ao presente
projeto em termos de formulação — incorporação explícita de probabilidade de
inadimplência na função objetivo de otimização de limite —, não tendo sido
identificado na literatura recente trabalho de escopo equivalente publicado em
periódico de igual impacto. Os autores aplicam modelos de regressão para estimar
a probabilidade de inadimplência do cliente e o saldo atual como função do limite
de crédito, utilizam uma árvore de regressão para identificar grupos de clientes
com o mesmo limite atribuído e um algoritmo genético para encontrar o limite ótimo
ajustado para cada grupo (SOHN; LIM; JU, 2014).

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

### Optimizing Credit Limit Adjustments Under Adversarial Goals Using Reinforcement Learning

&emsp; Publicado no *European Journal of Operational Research*, o trabalho de
Alfonso-Sánchez et al. (2024) representa o estado da arte em gestão automatizada
de limites de crédito. Os autores formulam o problema de ajuste de limite como
um problema de otimização em que o lucro esperado é maximizado, equilibrando
dois objetivos conflitantes: maximizar a receita da carteira e minimizar as
provisões decorrentes de inadimplência (ALFONSO-SÁNCHEZ et al., 2024). Para
resolver o problema, adotam técnicas de aprendizado por reforço (*reinforcement
learning* — RL) com estratégia de aprendizado offline, treinada sobre dados
históricos de uma super-app latino-americana que oferece produtos financeiros.

&emsp; A formulação do problema é estruturalmente próxima à do presente projeto:
em ambos os casos, o objetivo é maximizar o resultado esperado da carteira
sujeito a restrições de risco de inadimplência, e as decisões são tomadas em
nível individual de cliente (ALFONSO-SÁNCHEZ et al., 2024). A diferença central
está na abordagem de solução: Alfonso-Sánchez et al. (2024) adotam um agente
de RL que aprende a política ótima por interação com um simulador do ambiente,
enquanto o presente projeto adota formulação linear estática resolvida pelo
método Simplex implementado manualmente, priorizando rastreabilidade e
auditabilidade sobre capacidade adaptativa dinâmica.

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
RL é aprendida por interação com um simulador — qualquer viés na construção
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
| Método de otimização | MDP | Algoritmo Genético + Regressão | Aprendizado por Reforço (*offline*) | Programação Linear — Simplex manual |
| Complexidade computacional | Alta | Média | Alta (treinamento de agente) | Proporcional ao produto restrições × variáveis por iteração |
| Horizonte temporal | Dinâmico | Estático | Dinâmico | Estático |
| Controle de risco | APR + inadimplência | PD por grupo | Provisão IFRS 9 + inadimplência | PD individual ponderada por taxa média histórica de inadimplência |
| Solver manual implementado | Não | Não | Não | Sim |
| Transparência algorítmica | Baixa | Média | Baixa | Alta |
| Rastreabilidade do tableau | Não aplicável | Não aplicável | Não aplicável | Sim — pivôs auditáveis |
| Dependência de mecanismo externo | Sim | Sim | Sim | Parcial (validação via HiGHS) |
| Pós-processamento operacional | Parcial | Não | Não | Sim |
| Validação cruzada | Benchmark interno | Não descrito | Dados reais de super-app | Sim (scipy / HiGHS) |
| Interpretabilidade operacional | Baixa | Média | Baixa | Alta |
| Reprodutibilidade acadêmica | Baixa | Média | Baixa | Alta |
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
`"credit limit optimization linear programming"`,
`"credit card portfolio optimization simplex"`,
`"loan portfolio optimization expected loss"`,
`"credit risk optimization linear programming"`,
`"credit card limit assignment optimization"`,
`"portfolio optimization under default probability"` e
`"credit line management Markov decision process"`.

## 5. Resultados
## 6. Análise e discussão
## 7. Conclusão 
## 8. Referências

ALFONSO-SÁNCHEZ, S. et al. Optimizing credit limit adjustments under adversarial
goals using reinforcement learning. *European Journal of Operational Research*,
Amsterdam, v. 315, n. 2, p. 802–817, 2024.
DOI: 10.1016/j.ejor.2023.12.025.

SOHN, S. Y.; LIM, K. T.; JU, Y. Optimization strategy of credit line management
for credit card business. *Computers and Operations Research*, Oxford, v. 48,
p. 81–88, 2014. DOI: 10.1016/j.cor.2014.02.021.

TRENCH, M. S. et al. Managing credit lines and prices for Bank One credit cards.
*Interfaces*, Hanover, v. 33, n. 5, p. 4–21, 2003.
DOI: 10.1287/inte.33.5.4.19245.