# Algoritmo Simplex

## 1. Objetivo

Este artefato documenta a implementacao de uma versao simplificada do problema de definicao de limites pre-aprovados de cartao de credito. A proposta da entrega e montar um modelo de programacao linear com quantidade reduzida de clientes e resolver esse modelo pelo metodo Simplex, sem o uso de bibliotecas prontas de otimizacao.

No estado atual, a aplicacao ja le os dados de entrada, seleciona uma amostra reduzida de clientes, calcula os parametros necessarios, monta a funcao objetivo e monta as restricoes lineares do problema. A parte numerica do Simplex ainda esta reservada para implementacao.

Arquivo principal:

```text
apps/algoritmo_simplex/algoritmo_simplex.py
```

Arquivo de validacao por solver de referencia:

```text
apps/algoritmo_simplex/solver_referencia.py
```

## 2. Escopo simplificado da solucao

A modelagem matematica completa considera a carteira inteira de clientes elegiveis. Para a primeira versao do algoritmo, foi adotada uma simplificacao:

- o modelo usa apenas 5 clientes por execucao;
- os 5 primeiros clientes elegiveis sao escolhidos;
- se houver menos de 5 elegiveis, o codigo completa com os proximos registros disponiveis;
- cada cliente selecionado gera uma variavel de decisao `Li`;
- `Li` representa o limite de credito ofertado ao cliente `i`;
- a aplicacao trabalha com entrada em arquivo CSV;
- a saida atual e impressa no console;
- a gravacao do CSV de saida ja esta prevista no codigo, mas depende da conclusao do Simplex.

Essa versao reduzida permite demonstrar a montagem do problema linear antes da aplicacao em escala maior.

## 3. Entrada da aplicacao

A entrada e feita por arquivo de texto no formato CSV. O caminho do arquivo pode ser informado pelo console:

```bash
python3 apps/algoritmo_simplex/algoritmo_simplex.py apps/base_ref_M1_v2_amostra.csv
```

Tambem e possivel informar um segundo argumento com o caminho do arquivo de saida:

```bash
python3 apps/algoritmo_simplex/algoritmo_simplex.py entrada.csv saida.csv
```

As colunas esperadas sao:

```text
safra_ref_uso
score_interno
pd_produto
score_generico_1
score_generico_2
capacidade_pagamento
delta_capacidade_pagamento
flag_filtros
score_propensao_contrato
score_credito_cross
renda_estimada
fx_idade
limite_ofertado
flag_contrato
flag_ativacao
over30mob3
token
```

Os campos numericos vazios sao convertidos para zero durante a leitura.

## 4. Parametros usados

O codigo define os seguintes parametros fixos:

```text
TAXA_UTILIZACAO = 0.75
TAXA_INTERCHANGE = 0.0175
LGD = 0.80
LIMITE_MINIMO = 200
LIMITE_MAXIMO = 25000
MULTIPLO_LIMITE = 50
VOLUME_TOTAL_MAXIMO = 10000
RISCO_FINANCEIRO_MAXIMO = 0.40
QTD_CLIENTES = 5
```

Esses parametros simplificam a modelagem para a primeira entrega. Na modelagem completa, o risco financeiro maximo deveria ser calculado a partir do baseline historico de inadimplencia financeira.

## 5. Fluxo implementado

O fluxo atual da aplicacao e:

1. Le o arquivo CSV informado.
2. Valida se todas as colunas esperadas existem.
3. Converte campos numericos para `int` ou `float`.
4. Identifica clientes elegiveis.
5. Seleciona ate 5 clientes para o modelo.
6. Normaliza `score_propensao_contrato` por min-max para obter `p_contrato`.
7. Calcula o multiplicador de risco com base em `pd_produto`.
8. Calcula o limite superior individual.
9. Monta a funcao objetivo.
10. Monta as restricoes lineares no formato `A x <= b`.
11. Imprime no console o modelo montado.
12. Interrompe na etapa do Simplex, que ainda esta pendente.

## 6. Formulacao montada pelo codigo

### Variaveis de decisao

Para os 5 clientes selecionados, o codigo cria as variaveis:

```text
L1, L2, L3, L4, L5
```

Cada variavel representa o limite de credito a ser concedido ao cliente correspondente.

### Funcao objetivo

O codigo monta a seguinte funcao objetivo:

```text
max Z = soma Li * P_contrato_i * (TAXA_UTILIZACAO * TAXA_INTERCHANGE - PD_i * LGD)
```

Ela esta de acordo com a logica da modelagem matematica, pois considera:

- receita esperada por interchange;
- probabilidade de contratacao;
- probabilidade de inadimplencia;
- perda esperada em caso de default.

### Pre-filtro de clientes

O codigo considera o cliente inelegivel quando:

```text
flag_filtros = 1
```

ou quando:

```text
delta_capacidade_pagamento <= 0
```

Nesses casos, o limite superior do cliente fica igual a zero.

### Restricao de alavancagem e teto individual

Para clientes elegiveis, o limite superior e calculado como:

```text
limite_superior_i = min(delta_capacidade_pagamento_i * multiplicador_i, 25000)
```

O multiplicador depende do risco:

```text
se pd_produto <= 0.30: multiplicador = 3.0
se pd_produto <= 0.45: multiplicador = 2.0
caso contrario: multiplicador = 1.0
```

Depois, o codigo adiciona uma restricao individual:

```text
Li <= limite_superior_i
```

Matematicamente, essa restricao pode ser escrita como:

```text
L_i <= min(alpha_i * CP_i, L_max)
```

Na implementacao atual:

```text
CP_i = delta_capacidade_pagamento_i
L_max = 25000
```

Quando o cliente nao passa no pre-filtro, o codigo define:

```text
limite_superior_i = 0
```

o que equivale a impor:

```text
L_i <= 0
```

### Restricao de volume total

O codigo tambem adiciona uma restricao global simplificada:

```text
L1 + L2 + L3 + L4 + L5 <= 10000
```

Essa restricao nao faz parte da modelagem matematica completa, mas foi incluida como controle operacional simples para a versao reduzida do problema.

Como ela e linear e envolve as variaveis de decisao, caso seja mantida no codigo ela deve ser considerada e documentada matematicamente.

### Restricao simplificada de inadimplencia financeira

O codigo monta:

```text
soma (PD_i - RISCO_FINANCEIRO_MAXIMO) * Li <= 0
```

com:

```text
RISCO_FINANCEIRO_MAXIMO = 0.40
```

Na modelagem completa, esse valor deveria ser calculado a partir da base historica:

```text
InadFin_base = soma(over30mob3 * limite_ofertado) / soma(limite_ofertado)
```

Portanto, esta restricao esta implementada de forma simplificada.

### Restricao de nao negatividade

O modelo tambem pressupoe:

```text
L_i >= 0
```

Essa restricao e linear e deve ser considerada pelo metodo Simplex. Na forma canonica `A x <= b`, ela pode ser tratada pela propria estrutura do Simplex, que assume variaveis nao negativas.

### Restricoes deixadas fora do modelo linear desta entrega

Algumas regras da modelagem completa nao entram diretamente no LP simplificado atual:

- `InadFis_resultado <= InadFis_base`: depende do conjunto de clientes aprovados depois do corte de R$200. Sem variavel binaria de aprovacao, nao e uma restricao linear direta em um LP puro. Por isso, fica como pos-processamento.
- `limite_final` multiplo de R$50: envolve arredondamento com piso, portanto nao e restricao linear continua. Fica como pos-processamento.
- corte de limite minimo de R$200: na modelagem foi definido como pos-processamento. Impor diretamente `L_i = 0` ou `L_i >= 200` exigiria uma variavel binaria de oferta.
- reexecucao do modelo caso a inadimplencia fisica ultrapasse o baseline: e uma regra algoritmica externa ao LP, nao uma unica restricao linear.

### Pos-processamento previsto

A funcao `finalizar_resultados` ja preve:

- arredondar o limite para baixo em multiplos de R$50;
- zerar limites abaixo de R$200;
- zerar clientes inelegiveis;
- calcular receita esperada;
- calcular perda esperada;
- calcular resultado esperado;
- gerar status final do cliente.

Essa etapa so e executada depois que a funcao `simplex` retornar uma solucao.

## 7. Espaco reservado para o Simplex

As funcoes abaixo estao reservadas para a implementacao manual do metodo Simplex:

```text
montar_tableau(A, b, c)
encontrar_coluna_pivo(tableau)
encontrar_linha_pivo(tableau, coluna_pivo)
pivotear(tableau, linha_pivo, coluna_pivo)
extrair_solucao(tableau, qtd_variaveis)
simplex(A, b, c)
```

O comportamento esperado para essa etapa e:

1. Montar o tableau inicial com variaveis de folga.
2. Inserir a funcao objetivo com coeficientes negativos.
3. Escolher a coluna pivo pelo coeficiente mais negativo da linha objetivo.
4. Escolher a linha pivo pelo teste da razao minima.
5. Normalizar a linha pivo.
6. Zerar os demais valores da coluna pivo.
7. Repetir ate nao existirem coeficientes negativos na linha objetivo.
8. Extrair os valores de `L1`, `L2`, `L3`, `L4` e `L5`.
9. Retornar a solucao, o valor otimo e o numero de iteracoes.

## 8. Solver de referencia para validacao

Para validar a implementacao manual do Simplex, foi criado um segundo codigo:

```text
apps/algoritmo_simplex/solver_referencia.py
```

Esse codigo reaproveita exatamente a mesma montagem do modelo feita em `algoritmo_simplex.py`, ou seja, usa os mesmos clientes selecionados, a mesma funcao objetivo, a mesma matriz `A`, o mesmo vetor `b` e o mesmo vetor `c`.

O caminho principal do solver de referencia usa:

```text
scipy.optimize.linprog(method="highs")
```

O HiGHS e um solver de programacao linear conhecido e usado em mercado e pesquisa. O script tambem possui um fallback por enumeracao de vertices com NumPy para resolver o caso pequeno de 5 variaveis caso o SciPy nao esteja instalado.

Dependencias do solver de referencia:

```bash
python3 -m pip install -r apps/algoritmo_simplex/requirements.txt
```

Comando de execucao:

```bash
python3 apps/algoritmo_simplex/solver_referencia.py apps/base_ref_M1_v2_amostra.csv -o resultado_solver_referencia.csv
```

Quando o Simplex manual estiver implementado e gerar um CSV, a comparacao pode ser feita com:

```bash
python3 apps/algoritmo_simplex/solver_referencia.py apps/base_ref_M1_v2_amostra.csv -o resultado_solver_referencia.csv --manual-csv resultado_algoritmo_simplex.csv
```

A comparacao mostra, para cada cliente, o limite continuo do solver de referencia, o limite continuo do Simplex manual e a diferenca entre eles.

## 9. Saida da aplicacao

No estado atual, a saida e apresentada no console. A aplicacao imprime:

- variaveis do modelo;
- funcao objetivo;
- clientes escolhidos;
- PD de cada cliente;
- `p_contrato` de cada cliente;
- limite superior de cada cliente;
- restricoes individuais;
- restricao de volume;
- restricao de risco financeiro;
- matriz `A`;
- vetor `b`;
- vetor `c`;
- mensagem informando que o Simplex esta pendente.

Apos a implementacao do Simplex, o codigo tambem deve salvar um CSV com:

```text
p_contrato
limite_superior
coef_objetivo
limite_continuo
limite_final
receita
perda
resultado
status
```

alem das colunas originais da entrada.

## 10. O que ainda nao foi implementado

As principais pendencias sao:

- implementacao completa do metodo Simplex;
- calculo real do baseline de inadimplencia financeira com `over30mob3` e `limite_ofertado`;
- controle de inadimplencia fisica no pos-processamento;
- reexecucao do modelo caso a inadimplencia fisica ultrapasse o baseline;
- teto maximo variavel por perfil de renda;
- aplicacao do min-max de `score_propensao_contrato` usando a base inteira, e nao apenas os 5 clientes selecionados;
- comparacao final com o CSV gerado pelo Simplex manual, assim que a implementacao manual estiver concluida.

## 11. Testes executados

Como a etapa do Simplex ainda esta pendente, os testes abaixo validam a leitura dos dados, a selecao dos clientes, a normalizacao da propensao, o calculo dos coeficientes e a montagem das restricoes.

### Execucao 1 - amostra completa

Comando:

```bash
python3 apps/algoritmo_simplex/algoritmo_simplex.py apps/base_ref_M1_v2_amostra.csv
```

Resultado resumido:

```text
Variaveis: L1, L2, L3, L4, L5

Funcao objetivo:
max Z = (-0.000000)*L1 + (-0.270875)*L2 + (-0.180262)*L3 + (-0.246835)*L4 + (-0.090329)*L5

Clientes escolhidos:
L1 token=0 | pd=0.343 | p_contrato=0.000 | limite_superior=6650.00
L2 token=1 | pd=0.355 | p_contrato=1.000 | limite_superior=1550.00
L3 token=3 | pd=0.253 | p_contrato=0.952 | limite_superior=1500.00
L4 token=5 | pd=0.353 | p_contrato=0.917 | limite_superior=2500.00
L5 token=6 | pd=0.266 | p_contrato=0.452 | limite_superior=2475.00

Restricao de volume:
L1 + L2 + L3 + L4 + L5 <= 10000

Restricao de risco financeiro:
(-0.057000)*L1 + (-0.045000)*L2 + (-0.147000)*L3 + (-0.047000)*L4 + (-0.134000)*L5 <= 0

SIMPLEX PENDENTE
```

Interpretacao: a aplicacao leu a base, escolheu 5 clientes elegiveis e montou corretamente a funcao objetivo e as restricoes. Todos os coeficientes da funcao objetivo ficaram menores ou iguais a zero, indicando que, com os parametros atuais, a perda esperada supera a receita esperada para esses clientes.

### Execucao 2 - recorte intermediario da base

Comando:

```bash
python3 apps/algoritmo_simplex/algoritmo_simplex.py <(awk 'NR==1 || (NR>=70 && NR<=90)' apps/base_ref_M1_v2_amostra.csv)
```

Resultado resumido:

```text
Funcao objetivo:
max Z = (-0.062407)*L1 + (-0.010248)*L2 + (-0.007356)*L3 + (-0.000000)*L4 + (-0.216475)*L5

Clientes escolhidos:
L1 token=68 | pd=0.449 | p_contrato=0.180 | limite_superior=500.00
L2 token=69 | pd=0.219 | p_contrato=0.063 | limite_superior=8175.00
L3 token=70 | pd=0.180 | p_contrato=0.056 | limite_superior=11850.00
L4 token=71 | pd=0.144 | p_contrato=0.000 | limite_superior=12375.00
L5 token=73 | pd=0.287 | p_contrato=1.000 | limite_superior=5250.00

Restricao de risco financeiro:
(0.049000)*L1 + (-0.181000)*L2 + (-0.220000)*L3 + (-0.256000)*L4 + (-0.113000)*L5 <= 0

SIMPLEX PENDENTE
```

Interpretacao: com outro conjunto de entrada, os clientes selecionados, os limites superiores e os coeficientes mudaram. A restricao de risco financeiro passou a ter um coeficiente positivo para `L1`, pois esse cliente tem `PD` maior que `0.40`.

### Execucao 3 - clientes de maior risco

Comando:

```bash
python3 apps/algoritmo_simplex/algoritmo_simplex.py <(awk -F, 'NR==1 || ($3+0 > 0.5 && $8+0 == 0 && $7+0 > 0)' apps/base_ref_M1_v2_amostra.csv)
```

Resultado resumido:

```text
Funcao objetivo:
max Z = (-0.548475)*L1 + (-0.000000)*L2 + (-0.269611)*L3 + (-0.092038)*L4 + (-0.255418)*L5

Clientes escolhidos:
L1 token=9  | pd=0.702 | p_contrato=1.000 | limite_superior=150.00
L2 token=10 | pd=0.738 | p_contrato=0.000 | limite_superior=75.00
L3 token=16 | pd=0.694 | p_contrato=0.497 | limite_superior=75.00
L4 token=21 | pd=0.650 | p_contrato=0.182 | limite_superior=300.00
L5 token=25 | pd=0.586 | p_contrato=0.561 | limite_superior=300.00

Restricao de risco financeiro:
(0.302000)*L1 + (0.338000)*L2 + (0.294000)*L3 + (0.250000)*L4 + (0.186000)*L5 <= 0

SIMPLEX PENDENTE
```

Interpretacao: nesse recorte, todos os clientes selecionados possuem `PD` superior a `0.40`. Por isso, todos os coeficientes da restricao de risco financeiro ficaram positivos. Como o lado direito da restricao e zero, a tendencia do modelo e limitar fortemente ou zerar os limites desses clientes quando o Simplex for implementado.

### Execucao 4 - solver de referencia

Comando:

```bash
python3 apps/algoritmo_simplex/solver_referencia.py apps/base_ref_M1_v2_amostra.csv -o /tmp/resultado_solver_referencia.csv
```

Resultado resumido:

```text
RESULTADO SOLVER DE REFERENCIA
Solver: SciPy linprog HiGHS
Valor otimo continuo: 0.00000000
L1 token=0 | limite_continuo=0.000000
L2 token=1 | limite_continuo=0.000000
L3 token=3 | limite_continuo=0.000000
L4 token=5 | limite_continuo=0.000000
L5 token=6 | limite_continuo=0.000000
```

Interpretacao: para a amostra testada, todos os coeficientes relevantes da funcao objetivo sao menores ou iguais a zero. Assim, a melhor solucao continua encontrada pelo solver de referencia e conceder limite zero, com valor otimo igual a zero.

## 12. Resultado obtido ate o momento

A aplicacao ainda nao entrega a solucao otima, porque o metodo Simplex nao foi implementado. Mesmo assim, ela ja apresenta uma etapa essencial da solucao: a transformacao dos dados reais da base em um problema linear no formato:

```text
max c^T x
sujeito a A x <= b
x >= 0
```

Assim, o estado atual da entrega pode ser classificado como "No caminho": a largada foi dada, a entrada e a montagem do modelo funcionam, mas falta concluir o algoritmo Simplex para chegar a uma solucao final.
