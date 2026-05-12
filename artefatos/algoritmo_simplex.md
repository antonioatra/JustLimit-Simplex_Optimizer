# Algoritmo Simplex

## 1. Objetivo

Este artefato documenta a implementacao de uma versao simplificada do problema de definicao de limites pre-aprovados de cartao de credito. A proposta da entrega e montar um modelo de programacao linear com quantidade reduzida de clientes e resolver esse modelo pelo metodo Simplex, sem o uso de bibliotecas prontas de otimizacao.

No estado atual, a aplicacao le os dados de entrada, seleciona uma amostra reduzida de clientes, calcula os parametros necessarios, monta a funcao objetivo, monta as restricoes lineares, resolve o LP pelo metodo Simplex e grava o resultado em CSV. O Simplex foi implementado sem bibliotecas de otimizacao, usando apenas `csv` e `math` da biblioteca padrao.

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

- o modelo usa 5 clientes por execucao;
- os clientes sao selecionados por estratificacao em quantis de `pd_produto`, garantindo perfis diferentes entre eles;
- se houver menos de 5 elegiveis, o codigo completa com os proximos registros disponiveis;
- cada cliente selecionado gera uma variavel de decisao `Li`, que representa o limite de credito ofertado;
- o min/max de `score_propensao_contrato` usado na normalizacao e' calculado na base inteira de elegiveis, nao na amostra de 5;
- a aplicacao trabalha com entrada em arquivo CSV e saida em CSV (alem da impressao no console).

A funcao objetivo esta isolada no modulo `apps/algoritmo_simplex/funcao_objetivo.py`, que oferece quatro funcoes publicas e e' coberto por 16 testes unittest. O Simplex em si esta em `apps/algoritmo_simplex/algoritmo_simplex.py`, com 22 testes adicionais cobrindo montagem de tableau, escolha de pivo, pivoteamento e LPs de referencia com otimos conhecidos.

## 3. Entrada da aplicacao

A entrada e feita por arquivo de texto no formato CSV. O caminho do arquivo pode ser informado pelo console:

```bash
python apps/algoritmo_simplex/algoritmo_simplex.py apps/base_ref_M1_v2_amostra.csv
```

Tambem e possivel informar um segundo argumento com o caminho do arquivo de saida:

```bash
python apps/algoritmo_simplex/algoritmo_simplex.py entrada.csv saida.csv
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
5. Calcula min/max global de `score_propensao_contrato` na base filtrada inteira.
6. Estratifica os elegiveis por `pd_produto` e seleciona 5 em quantis (perfis diferentes).
7. Calcula `p_contrato` por normalizacao min-max usando os limites globais.
8. Calcula o multiplicador de risco e o limite superior individual.
9. Monta a funcao objetivo via modulo `funcao_objetivo.py`.
10. Monta as restricoes lineares no formato `A x <= b`.
11. Imprime no console o modelo montado.
12. Resolve o LP pelo metodo Simplex e retorna a solucao otima.
13. Aplica pos-processamento (arredondamento para multiplo de R$50, descarte de limites abaixo de R$200).
14. Grava CSV de saida com colunas originais + `p_contrato`, `limite_superior`, `coef_objetivo`, `limite_continuo`, `limite_final`, `receita`, `perda`, `resultado` e `status`.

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

## 7. Implementacao do Simplex

As seis funcoes do metodo Simplex estao em `apps/algoritmo_simplex/algoritmo_simplex.py`:

| Funcao | Responsabilidade |
|---|---|
| `montar_tableau(A, b, c)` | Constroi tableau `(m+1) x (n+m+1)` no formato `[A \| I \| b]` + linha objetivo com `-c`. |
| `encontrar_coluna_pivo(tableau)` | Regra de Dantzig: escolhe a coluna com coef mais negativo na linha objetivo. Retorna `None` se otimalidade alcancada. |
| `encontrar_linha_pivo(tableau, col)` | Teste da razao minima sobre linhas com pivo positivo. Retorna `None` se LP ilimitado. |
| `pivotear(tableau, linha, col)` | Gauss-Jordan: divide a linha pivo pelo elemento pivo e zera a coluna pivo nas demais linhas. Retorna novo tableau sem mutar entrada. |
| `extrair_solucao(tableau, qtd_vars)` | Identifica colunas basicas (vetor unitario em linha de restricao) e atribui o RHS. Variaveis nao basicas valem zero. |
| `simplex(A, b, c, max_iter=1000)` | Orquestra o loop. Retorna `(solucao, valor_otimo, iteracoes)`. Levanta `ValueError` se ilimitado e `RuntimeError` se nao convergir. |

Decisoes de design:

- Implementacao funcional pura: `pivotear` retorna novo tableau em vez de mutar. Custo de copia e' irrelevante na escala do problema (5 variaveis, 7 restricoes) e o ganho em testabilidade compensa.
- Comparacoes com `math.isclose(abs_tol=1e-9)` em `extrair_solucao` evitam falsos negativos na deteccao de colunas basicas por erro de ponto flutuante.
- `max_iter=1000` serve como protecao contra ciclos em casos degenerados; nao foi necessario em nenhuma execucao real.

A suite de testes em `apps/algoritmo_simplex/test_simplex.py` cobre 22 cenarios: tableau inicial, escolha de pivo (Dantzig + razao minima), pivoteamento (Gauss-Jordan + nao mutacao), extracao de solucao (coluna basica, nao basica, descarte de folgas), e LPs de referencia 1D, 2D e 3D com otimos analiticos conhecidos. A execucao completa (`python -m unittest discover apps/algoritmo_simplex`) totaliza 38 testes verdes (16 da funcao objetivo + 22 do Simplex).

## 8. Solver de referencia para validacao

Em paralelo a implementacao manual, foi criado um segundo codigo que resolve o mesmo modelo usando uma biblioteca de otimizacao consolidada:

```text
apps/algoritmo_simplex/solver_referencia.py
```

Esse script reaproveita exatamente a mesma montagem do modelo de `algoritmo_simplex.py` -- mesmos clientes selecionados, mesma funcao objetivo, mesmas matrizes `A`, `b` e `c`. O objetivo e' confirmar que o Simplex manual chega ao mesmo otimo que um solver de mercado.

O caminho principal usa `scipy.optimize.linprog(method="highs")`. HiGHS e' um solver de programacao linear amplamente usado em mercado e pesquisa. Como fallback (caso SciPy nao esteja instalado), o codigo tem uma enumeracao de vertices com NumPy, viavel pra problemas pequenos como o de 5 variaveis.

Dependencias adicionais (alem da stdlib do Python):

```bash
python -m pip install -r apps/algoritmo_simplex/requirements.txt
```

Execucao basica:

```bash
python apps/algoritmo_simplex/solver_referencia.py apps/base_ref_M1_v2_amostra.csv -o resultado_solver_referencia.csv
```

Comparacao automatica com o resultado do Simplex manual:

```bash
python apps/algoritmo_simplex/solver_referencia.py apps/base_ref_M1_v2_amostra.csv -o resultado_solver_referencia.csv --manual-csv resultado_algoritmo_simplex.csv
```

A comparacao imprime, para cada cliente, o `limite_continuo` do solver de referencia, o `limite_continuo` do Simplex manual e a diferenca entre os dois. Diferenca proxima de zero indica que a implementacao manual converge para o mesmo otimo do HiGHS.

## 9. Saida da aplicacao

A aplicacao imprime no console o modelo montado (variaveis, funcao objetivo, clientes escolhidos com PD e `p_contrato`, restricoes individuais, restricao de volume, restricao de risco financeiro, matrizes `A`, `b`, `c`) e o resultado do Simplex (`valor_otimo` e numero de iteracoes).

Em paralelo, grava um CSV de saida com todas as colunas originais da entrada acrescidas de:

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

O caminho do CSV pode ser passado como segundo argumento na linha de comando. Default: `resultado_algoritmo_simplex.csv` no diretorio corrente.

## 10. Limitacoes documentadas

A entrega assume quatro simplificacoes em relacao a modelagem completa:

- `RISCO_FINANCEIRO_MAXIMO = 0.40` fixo em vez do baseline historico `InadFin_base = soma(over30mob3 * limite_ofertado) / soma(limite_ofertado)`.
- Controle de inadimplencia fisica nao implementado; sem reexecucao automatica do modelo quando o baseline e' violado.
- Teto maximo `LIMITE_MAXIMO = 25000` fixo em vez de variavel por perfil de renda.
- Restricao operacional adicional de volume total agregado (`L1 + ... + L5 <= 10000`) introduzida pelo time, fora do escopo da modelagem matematica original. Mantida como controle simples na versao reduzida.

As simplificacoes foram alinhadas com a professora orientadora para a primeira entrega.

## 11. Execucoes documentadas

Tres execucoes foram realizadas sobre subconjuntos diferentes da base. As duas ultimas usam shell Linux/Mac para filtrar a entrada via process substitution; em Windows e' possivel rodar o mesmo via Git Bash ou WSL, ou simplesmente passar um CSV ja filtrado como argumento.

### Execucao 1 - base completa

Comando:

```bash
python apps/algoritmo_simplex/algoritmo_simplex.py apps/base_ref_M1_v2_amostra.csv
```

Resultado:

```text
Funcao objetivo:
max Z = (-0.006759)*L1 + (-0.026928)*L2 + (-0.088415)*L3 + (-0.338083)*L4 + (-0.331305)*L5

Clientes escolhidos (estratificados por PD):
L1 | token=79  | pd=0.059 | p_contrato=0.198 | limite_superior=3450.00
L2 | token=3   | pd=0.253 | p_contrato=0.142 | limite_superior=1500.00
L3 | token=63  | pd=0.387 | p_contrato=0.298 | limite_superior=2150.00
L4 | token=61  | pd=0.596 | p_contrato=0.729 | limite_superior=100.00
L5 | token=387 | pd=0.899 | p_contrato=0.469 | limite_superior=150.00

RESULTADO
Valor otimo: 0.0
Iteracoes: 0
```

Interpretacao: os 5 clientes selecionados cobrem todo o espectro de risco (PD entre 0,059 e 0,899). Todos os coeficientes da funcao objetivo sao negativos. O Simplex identifica otimalidade na origem (`L_i = 0` para todos), e zero iteracoes sao executadas. Esse resultado e' matematicamente correto: sob `LGD = 0,80`, o limiar de rentabilidade individual e' `u * r_ic / LGD = 0,0164`, e o menor PD da base filtrada (340 elegiveis) e' 0,059 -- nenhum cliente cruza o limiar. O modelo recomenda nao ofertar credito sob esses parametros.

### Execucao 2 - recorte intermediario da base

Comando:

```bash
python apps/algoritmo_simplex/algoritmo_simplex.py <(awk 'NR==1 || (NR>=70 && NR<=90)' apps/base_ref_M1_v2_amostra.csv)
```

Resultado:

```text
Funcao objetivo:
max Z = (-0.008345)*L1 + (-0.007442)*L2 + (-0.075291)*L3 + (-0.287675)*L4 + (-0.045319)*L5

Clientes escolhidos:
L1 | token=79 | pd=0.059 | p_contrato=0.245 | limite_superior=3450.00
L2 | token=69 | pd=0.219 | p_contrato=0.046 | limite_superior=8175.00
L3 | token=78 | pd=0.275 | p_contrato=0.364 | limite_superior=3000.00
L4 | token=88 | pd=0.376 | p_contrato=1.000 | limite_superior=1100.00
L5 | token=68 | pd=0.449 | p_contrato=0.131 | limite_superior=500.00

RESULTADO
Valor otimo: 0.0
Iteracoes: 0
```

Interpretacao: subconjunto com clientes diferentes muda os coeficientes (limites superiores variam), mas o sinal de todos os `c_i` continua negativo pelo mesmo motivo da Execucao 1.

### Execucao 3 - clientes de maior risco (PD > 0,5)

Comando:

```bash
python apps/algoritmo_simplex/algoritmo_simplex.py <(awk -F, 'NR==1 || ($3+0 > 0.5 && $8+0 == 0 && $7+0 > 0)' apps/base_ref_M1_v2_amostra.csv)
```

Resultado:

```text
Funcao objetivo:
max Z = (-0.124646)*L1 + (-0.271715)*L2 + (-0.149868)*L3 + (-0.321190)*L4 + (-0.315266)*L5

Clientes escolhidos:
L1 | token=9   | pd=0.702 | limite_superior=225.00
L2 | token=10  | pd=0.738 | limite_superior=950.00
L3 | token=16  | pd=0.694 | limite_superior=225.00
L4 | token=21  | pd=0.650 | limite_superior=475.00
L5 | token=387 | pd=0.899 | limite_superior=150.00

Restricao de risco financeiro (todos positivos):
(0.104)*L1 + (0.186)*L2 + (0.257)*L3 + (0.359)*L4 + (0.499)*L5 <= 0

RESULTADO
Valor otimo: 0.0
Iteracoes: 0
```

Interpretacao: clientes com PD acima de 0,5 produzem coeficientes ainda mais negativos. Adicionalmente, a restricao de risco financeiro tem todos os coeficientes positivos, forcando `Li = 0` mesmo se houvesse `c_i` positivo. Coerente com a politica de credito: clientes muito arriscados sao automaticamente excluidos.

### Execucao 4 - solver de referencia (SciPy HiGHS)

Comando:

```bash
python apps/algoritmo_simplex/solver_referencia.py apps/base_ref_M1_v2_amostra.csv -o resultado_solver_ref.csv --manual-csv resultado_algoritmo_simplex.csv
```

Resultado:

```text
RESULTADO SOLVER DE REFERENCIA
Solver: SciPy linprog HiGHS
Valor otimo continuo: 0.00000000
L1 | token=79  | limite_continuo=0.000000
L2 | token=3   | limite_continuo=0.000000
L3 | token=63  | limite_continuo=0.000000
L4 | token=61  | limite_continuo=0.000000
L5 | token=387 | limite_continuo=0.000000

COMPARACAO COM SIMPLEX MANUAL
token=79  | continuo_ref=0.000000 | continuo_manual=0.000000 | diff=0.000000
token=3   | continuo_ref=0.000000 | continuo_manual=0.000000 | diff=0.000000
token=63  | continuo_ref=0.000000 | continuo_manual=0.000000 | diff=0.000000
token=61  | continuo_ref=0.000000 | continuo_manual=0.000000 | diff=0.000000
token=387 | continuo_ref=0.000000 | continuo_manual=0.000000 | diff=0.000000
```

Interpretacao: o solver HiGHS resolve o LP e chega ao mesmo otimo do Simplex manual (`L_i = 0` para todos, `Z = 0`). A diferenca em todos os tokens e' zero, confirmando que a implementacao manual converge corretamente. Como o HiGHS e' um solver consolidado de mercado, esse alinhamento e' a evidencia mais forte de que o algoritmo manual foi implementado sem erros matematicos.

### Verificacao do algoritmo

As tres execucoes em dados reais terminam em zero iteracoes porque os parametros atuais (`LGD = 0,80`) tornam todos os coeficientes negativos. Para verificar que o Simplex executa corretamente o loop de iteracoes, a suite de testes inclui LPs sinteticos com otimos analiticamente conhecidos:

- `max 3x + 5y` s.a. `x + y <= 10`, `2x + 3y <= 15`, `x, y >= 0` -> otimo em `(0, 5)`, `Z = 25` (1 iteracao);
- `max 2x + 3y + z` s.a. `x + y + z <= 4`, `2x + y <= 5`, `y + 2z <= 6` -> otimo em `(0, 4, 0)`, `Z = 12` (1 iteracao);
- LP ilimitado: `max x` s.a. `-x <= 5` -> levanta `ValueError`.

Esses casos provam que `montar_tableau`, `encontrar_coluna_pivo`, `encontrar_linha_pivo`, `pivotear` e `extrair_solucao` operam corretamente.

## 12. Resultado

O algoritmo Simplex foi implementado sem bibliotecas de otimizacao. Sobre a base real, o modelo identifica que, sob `LGD = 0,80`, nenhum cliente do conjunto filtrado e' rentavel individualmente: o otimo do LP e' `Li = 0` para todos. Esse resultado e' uma resposta valida do solver e indica duas decisoes a tomar na sprint seguinte -- revisar o valor de `LGD` com o time de risco do parceiro, ou incorporar termos adicionais de receita a funcao objetivo.

A entrega contempla:

- montagem do problema linear no formato `max c^T x` sujeito a `A x <= b`, `x >= 0`;
- selecao estratificada de 5 clientes com perfis diferentes;
- normalizacao do `p_contrato` com escopo global (fiel a modelagem matematica);
- implementacao manual do Simplex (tableau, regra de Dantzig, teste da razao minima, pivoteamento Gauss-Jordan, extracao de solucao);
- pos-processamento com arredondamento para multiplo de R$50, descarte de limites abaixo de R$200, calculo de receita esperada, perda esperada e resultado liquido;
- 38 testes unittest cobrindo a funcao objetivo e cada etapa do Simplex, todos verdes;
- gravacao do resultado em CSV pronto pra consumo por outras etapas da pipeline.
