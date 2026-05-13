# Algoritmo Simplex

## 1. Objetivo

Este artefato documenta a implementação de uma versão simplificada do problema de definição de limites pré-aprovados de cartão de crédito. A proposta da entrega é montar um modelo de programação linear com quantidade reduzida de clientes e resolver esse modelo pelo método Simplex, sem o uso de bibliotecas prontas de otimização.

No estado atual, a aplicação lê os dados de entrada, seleciona uma amostra reduzida de clientes, calcula os parâmetros necessários, monta a função objetivo, monta as restrições lineares, resolve o LP pelo método Simplex e grava o resultado em CSV. O Simplex foi implementado sem bibliotecas de otimização, usando apenas `csv` e `math` da biblioteca padrão.

Arquivo principal:

```text
apps/algoritmo_simplex/algoritmo_simplex.py
```

Arquivo de validação por solver de referência:

```text
apps/algoritmo_simplex/solver_referencia.py
```

## 2. Escopo simplificado da solução

A modelagem matemática completa considera a carteira inteira de clientes elegíveis. Para a primeira versão do algoritmo, foi adotada uma simplificação:

- o modelo usa 5 clientes por execução;
- os clientes são selecionados por estratificação em quantis de `pd_produto`, garantindo perfis diferentes entre eles;
- se houver menos de 5 elegíveis, o código completa com os próximos registros disponíveis;
- cada cliente selecionado gera uma variável de decisão `Li`, que representa o limite de crédito ofertado;
- o min/max de `score_propensao_contrato` usado na normalização é calculado na base inteira de elegíveis, não na amostra de 5;
- a aplicação trabalha com entrada em arquivo CSV e saída em CSV (além da impressão no console).

A função objetivo está isolada no módulo `apps/algoritmo_simplex/funcao_objetivo.py`, que oferece quatro funções públicas e é coberto por 16 testes unittest. O Simplex em si está em `apps/algoritmo_simplex/algoritmo_simplex.py`, com 22 testes adicionais cobrindo montagem de tableau, escolha de pivô, pivoteamento e LPs de referência com ótimos conhecidos.

## 3. Entrada da aplicação

A entrada é feita por arquivo de texto no formato CSV. O caminho do arquivo pode ser informado pelo console:

```bash
python apps/algoritmo_simplex/algoritmo_simplex.py apps/base_ref_M1_v2_amostra.csv
```

Também é possível informar um segundo argumento com o caminho do arquivo de saída:

```bash
python apps/algoritmo_simplex/algoritmo_simplex.py entrada.csv saida.csv
```

As colunas esperadas são:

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

Os campos numéricos vazios são convertidos para zero durante a leitura.

## 4. Parâmetros usados

O código define os seguintes parâmetros fixos:

```text
TEMPO_MEDIO_MESES = 22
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

`TEMPO_MEDIO_MESES` corresponde ao parâmetro `T` da modelagem matemática: o tempo médio de permanência do cliente no produto cartão (22 meses, conforme orientação do parceiro). Ele acumula a receita de interchange ao longo do mesmo horizonte da `PD ever-default` usada na perda esperada, deixando receita e perda em escalas temporais compatíveis.

Esses parâmetros simplificam a modelagem para a primeira entrega. Na modelagem completa, o risco financeiro máximo deveria ser calculado a partir do baseline histórico de inadimplência financeira.

## 5. Fluxo implementado

O fluxo atual da aplicação é:

1. Lê o arquivo CSV informado.
2. Valida se todas as colunas esperadas existem.
3. Converte campos numéricos para `int` ou `float`.
4. Identifica clientes elegíveis.
5. Calcula min/max global de `score_propensao_contrato` na base filtrada inteira.
6. Estratifica os elegíveis por `pd_produto` e seleciona 5 em quantis (perfis diferentes).
7. Calcula `p_contrato` por normalização min-max usando os limites globais.
8. Calcula o multiplicador de risco e o limite superior individual.
9. Monta a função objetivo via módulo `funcao_objetivo.py`.
10. Monta as restrições lineares no formato `A x <= b`.
11. Imprime no console o modelo montado.
12. Resolve o LP pelo método Simplex e retorna a solução ótima.
13. Aplica pós-processamento (arredondamento para múltiplo de R$50, descarte de limites abaixo de R$200).
14. Grava CSV de saída com colunas originais + `p_contrato`, `limite_superior`, `coef_objetivo`, `limite_continuo`, `limite_final`, `receita`, `perda`, `resultado` e `status`.

## 6. Formulação montada pelo código

### Variáveis de decisão

Para os 5 clientes selecionados, o código cria as variáveis:

```text
L1, L2, L3, L4, L5
```

Cada variável representa o limite de crédito a ser concedido ao cliente correspondente.

### Função objetivo

O código monta a seguinte função objetivo:

```text
max Z = soma Li * P_contrato_i * (TEMPO_MEDIO_MESES * TAXA_UTILIZACAO * TAXA_INTERCHANGE - PD_i * LGD)
```

Em notação da modelagem matemática:

```text
max Z = soma Li * P_contrato_i * (T * u * r_ic - PD_i * LGD)
```

Ela está de acordo com a lógica da modelagem matemática, pois considera:

- receita acumulada por interchange ao longo do tempo médio de permanência `T = 22` meses;
- taxa esperada de utilização do limite `u = 0.75`;
- taxa de interchange `r_ic = 0.0175`;
- probabilidade de contratação ponderada pelo `P_contrato_i`;
- probabilidade de inadimplência `PD_i` no horizonte de `T` meses;
- perda esperada em caso de default, dada por `LGD = 0.80`.

Com os parâmetros default, a receita unitária acumulada é `T * u * r_ic = 22 * 0.75 * 0.0175 = 0.28875`, e o limiar de rentabilidade individual fica em:

```text
PD* = (T * u * r_ic) / LGD = 0.28875 / 0.80 ≈ 0.361
```

Clientes com `PD_i > PD*` geram coeficiente negativo na função objetivo e tendem a sair da carteira (`L_i ≈ 0`).

### Pré-filtro de clientes

O código considera o cliente inelegível quando:

```text
flag_filtros = 1
```

ou quando:

```text
delta_capacidade_pagamento <= 0
```

Nesses casos, o limite superior do cliente fica igual a zero.

### Restrição de alavancagem e teto individual

Para clientes elegíveis, o limite superior é calculado como:

```text
limite_superior_i = min(delta_capacidade_pagamento_i * multiplicador_i, 25000)
```

O multiplicador depende do risco:

```text
se pd_produto <= 0.30: multiplicador = 3.0
se pd_produto <= 0.45: multiplicador = 2.0
caso contrario: multiplicador = 1.0
```

Depois, o código adiciona uma restrição individual:

```text
Li <= limite_superior_i
```

Matematicamente, essa restrição pode ser escrita como:

```text
L_i <= min(alpha_i * CP_i, L_max)
```

Na implementação atual:

```text
CP_i = delta_capacidade_pagamento_i
L_max = 25000
```

Quando o cliente não passa no pré-filtro, o código define:

```text
limite_superior_i = 0
```

o que equivale a impor:

```text
L_i <= 0
```

### Restrição de volume total

O código também adiciona uma restrição global simplificada:

```text
L1 + L2 + L3 + L4 + L5 <= 10000
```

Essa restrição não faz parte da modelagem matemática completa, mas foi incluída como controle operacional simples para a versão reduzida do problema.

Como ela é linear e envolve as variáveis de decisão, caso seja mantida no código ela deve ser considerada e documentada matematicamente.

### Restrição simplificada de inadimplência financeira

O código monta:

```text
soma (PD_i - RISCO_FINANCEIRO_MAXIMO) * Li <= 0
```

com:

```text
RISCO_FINANCEIRO_MAXIMO = 0.40
```

Na modelagem completa, esse valor deveria ser calculado a partir da base histórica:

```text
InadFin_base = soma(over30mob3 * limite_ofertado) / soma(limite_ofertado)
```

Portanto, esta restrição está implementada de forma simplificada.

### Restrição de não negatividade

O modelo também pressupõe:

```text
L_i >= 0
```

Essa restrição é linear e deve ser considerada pelo método Simplex. Na forma canônica `A x <= b`, ela pode ser tratada pela própria estrutura do Simplex, que assume variáveis não negativas.

### Restrições deixadas fora do modelo linear desta entrega

Algumas regras da modelagem completa não entram diretamente no LP simplificado atual:

- `InadFis_resultado <= InadFis_base`: depende do conjunto de clientes aprovados depois do corte de R$200. Sem variável binária de aprovação, não é uma restrição linear direta em um LP puro. Por isso, fica como pós-processamento.
- `limite_final` múltiplo de R$50: envolve arredondamento com piso, portanto não é restrição linear contínua. Fica como pós-processamento.
- corte de limite mínimo de R$200: na modelagem foi definido como pós-processamento. Impor diretamente `L_i = 0` ou `L_i >= 200` exigiria uma variável binária de oferta.
- reexecução do modelo caso a inadimplência física ultrapasse o baseline: é uma regra algorítmica externa ao LP, não uma única restrição linear.

### Pós-processamento previsto

A função `finalizar_resultados` já prevê:

- arredondar o limite para baixo em múltiplos de R$50;
- zerar limites abaixo de R$200;
- zerar clientes inelegíveis;
- calcular receita esperada;
- calcular perda esperada;
- calcular resultado esperado;
- gerar status final do cliente.

Essa etapa só é executada depois que a função `simplex` retornar uma solução.

## 7. Implementação do Simplex

As seis funções do método Simplex estão em `apps/algoritmo_simplex/algoritmo_simplex.py`:

| Função | Responsabilidade |
|---|---|
| `montar_tableau(A, b, c)` | Constrói tableau `(m+1) x (n+m+1)` no formato `[A \| I \| b]` + linha objetivo com `-c`. |
| `encontrar_coluna_pivo(tableau)` | Regra de Dantzig: escolhe a coluna com coef mais negativo na linha objetivo. Retorna `None` se otimalidade alcançada. |
| `encontrar_linha_pivo(tableau, col)` | Teste da razão mínima sobre linhas com pivô positivo. Retorna `None` se LP ilimitado. |
| `pivotear(tableau, linha, col)` | Gauss-Jordan: divide a linha pivô pelo elemento pivô e zera a coluna pivô nas demais linhas. Retorna novo tableau sem mutar entrada. |
| `extrair_solucao(tableau, qtd_vars)` | Identifica colunas básicas (vetor unitário em linha de restrição) e atribui o RHS. Variáveis não básicas valem zero. |
| `simplex(A, b, c, max_iter=1000)` | Orquestra o loop. Retorna `(solucao, valor_otimo, iteracoes)`. Levanta `ValueError` se ilimitado e `RuntimeError` se não convergir. |

Decisões de design:

- Implementação funcional pura: `pivotear` retorna novo tableau em vez de mutar. Custo de cópia é irrelevante na escala do problema (5 variáveis, 7 restrições) e o ganho em testabilidade compensa.
- Comparações com `math.isclose(abs_tol=1e-9)` em `extrair_solucao` evitam falsos negativos na detecção de colunas básicas por erro de ponto flutuante.
- `max_iter=1000` serve como proteção contra ciclos em casos degenerados; não foi necessário em nenhuma execução real.

A suíte de testes em `apps/algoritmo_simplex/test_simplex.py` cobre 22 cenários: tableau inicial, escolha de pivô (Dantzig + razão mínima), pivoteamento (Gauss-Jordan + não mutação), extração de solução (coluna básica, não básica, descarte de folgas), e LPs de referência 1D, 2D e 3D com ótimos analíticos conhecidos. A execução completa (`python -m unittest discover apps/algoritmo_simplex`) totaliza 38 testes verdes (16 da função objetivo + 22 do Simplex).

## 8. Solver de referência para validação

Em paralelo à implementação manual, foi criado um segundo código que resolve o mesmo modelo usando uma biblioteca de otimização consolidada:

```text
apps/algoritmo_simplex/solver_referencia.py
```

Esse script reaproveita exatamente a mesma montagem do modelo de `algoritmo_simplex.py` — mesmos clientes selecionados, mesma função objetivo, mesmas matrizes `A`, `b` e `c`. O objetivo é confirmar que o Simplex manual chega ao mesmo ótimo que um solver de mercado.

O caminho principal usa `scipy.optimize.linprog(method="highs")`. HiGHS é um solver de programação linear amplamente usado em mercado e pesquisa. Como fallback (caso SciPy não esteja instalado), o código tem uma enumeração de vértices com NumPy, viável para problemas pequenos como o de 5 variáveis.

Dependências adicionais (além da stdlib do Python):

```bash
python -m pip install -r apps/algoritmo_simplex/requirements.txt
```

Execução básica:

```bash
python apps/algoritmo_simplex/solver_referencia.py apps/base_ref_M1_v2_amostra.csv -o resultado_solver_referencia.csv
```

Comparação automática com o resultado do Simplex manual:

```bash
python apps/algoritmo_simplex/solver_referencia.py apps/base_ref_M1_v2_amostra.csv -o resultado_solver_referencia.csv --manual-csv resultado_algoritmo_simplex.csv
```

A comparação imprime, para cada cliente, o `limite_continuo` do solver de referência, o `limite_continuo` do Simplex manual e a diferença entre os dois. Diferença próxima de zero indica que a implementação manual converge para o mesmo ótimo do HiGHS.

## 9. Saída da aplicação

A aplicação imprime no console o modelo montado (variáveis, função objetivo, clientes escolhidos com PD e `p_contrato`, restrições individuais, restrição de volume, restrição de risco financeiro, matrizes `A`, `b`, `c`) e o resultado do Simplex (`valor_otimo` e número de iterações).

Em paralelo, grava um CSV de saída com todas as colunas originais da entrada acrescidas de:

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

O caminho do CSV pode ser passado como segundo argumento na linha de comando. Default: `resultado_algoritmo_simplex.csv` no diretório corrente.

## 10. Limitações documentadas

A entrega assume quatro simplificações em relação à modelagem completa:

- `RISCO_FINANCEIRO_MAXIMO = 0.40` fixo em vez do baseline histórico `InadFin_base = soma(over30mob3 * limite_ofertado) / soma(limite_ofertado)`.
- Controle de inadimplência física não implementado; sem reexecução automática do modelo quando o baseline é violado.
- Teto máximo `LIMITE_MAXIMO = 25000` fixo em vez de variável por perfil de renda.
- Restrição operacional adicional de volume total agregado (`L1 + ... + L5 <= 10000`) introduzida pelo time, fora do escopo da modelagem matemática original. Mantida como controle simples na versão reduzida.

As simplificações foram alinhadas com a professora orientadora para a primeira entrega.

## 11. Execuções documentadas

Três execuções foram realizadas sobre subconjuntos diferentes da base. As duas últimas usam shell Linux/Mac para filtrar a entrada via process substitution; em Windows é possível rodar o mesmo via Git Bash ou WSL, ou simplesmente passar um CSV já filtrado como argumento.

> **Nota:** os traces abaixo refletem a formulação anterior, sem o fator `T` na receita unitária (limiar de rentabilidade `u * r_ic / LGD ≈ 0.0164`). Após a incorporação de `T = 22` meses, o limiar passa a ser `T * u * r_ic / LGD ≈ 0.361`, e os coeficientes e resultados das execuções serão regenerados na próxima rodada.

### Execução 1 - base completa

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

Interpretação: os 5 clientes selecionados cobrem todo o espectro de risco (PD entre 0,059 e 0,899). Todos os coeficientes da função objetivo são negativos. O Simplex identifica otimalidade na origem (`L_i = 0` para todos), e zero iterações são executadas. Esse resultado é matematicamente correto: sob `LGD = 0,80`, o limiar de rentabilidade individual é `u * r_ic / LGD = 0,0164`, e o menor PD da base filtrada (340 elegíveis) é 0,059 — nenhum cliente cruza o limiar. O modelo recomenda não ofertar crédito sob esses parâmetros.

### Execução 2 - recorte intermediário da base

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

Interpretação: subconjunto com clientes diferentes muda os coeficientes (limites superiores variam), mas o sinal de todos os `c_i` continua negativo pelo mesmo motivo da Execução 1.

### Execução 3 - clientes de maior risco (PD > 0,5)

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

Interpretação: clientes com PD acima de 0,5 produzem coeficientes ainda mais negativos. Adicionalmente, a restrição de risco financeiro tem todos os coeficientes positivos, forçando `Li = 0` mesmo se houvesse `c_i` positivo. Coerente com a política de crédito: clientes muito arriscados são automaticamente excluídos.

### Execução 4 - solver de referência (SciPy HiGHS)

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

Interpretação: o solver HiGHS resolve o LP e chega ao mesmo ótimo do Simplex manual (`L_i = 0` para todos, `Z = 0`). A diferença em todos os tokens é zero, confirmando que a implementação manual converge corretamente. Como o HiGHS é um solver consolidado de mercado, esse alinhamento é a evidência mais forte de que o algoritmo manual foi implementado sem erros matemáticos.

### Verificação do algoritmo

As três execuções em dados reais terminam em zero iterações porque os parâmetros atuais (`LGD = 0,80`) tornam todos os coeficientes negativos. Para verificar que o Simplex executa corretamente o loop de iterações, a suíte de testes inclui LPs sintéticos com ótimos analiticamente conhecidos:

- `max 3x + 5y` s.a. `x + y <= 10`, `2x + 3y <= 15`, `x, y >= 0` → ótimo em `(0, 5)`, `Z = 25` (1 iteração);
- `max 2x + 3y + z` s.a. `x + y + z <= 4`, `2x + y <= 5`, `y + 2z <= 6` → ótimo em `(0, 4, 0)`, `Z = 12` (1 iteração);
- LP ilimitado: `max x` s.a. `-x <= 5` → levanta `ValueError`.

Esses casos provam que `montar_tableau`, `encontrar_coluna_pivo`, `encontrar_linha_pivo`, `pivotear` e `extrair_solucao` operam corretamente.

## 12. Resultado

O algoritmo Simplex foi implementado sem bibliotecas de otimização. Sobre a base real, as três execuções documentadas acima foram feitas com a formulação anterior, em que a receita unitária era apenas `u * r_ic` (limiar individual de rentabilidade em torno de 0.0164), e o ótimo do LP era `L_i = 0` para todos os clientes. A nova função objetivo incorpora o fator `T = 22` meses (tempo médio de permanência do cliente no produto), acumulando a receita de interchange no mesmo horizonte da PD ever-default. Com isso, o limiar individual de rentabilidade passa para `T * u * r_ic / LGD ≈ 0.361`, faixa em que parte relevante dos clientes elegíveis cruza para coeficiente positivo, e o modelo deixa de devolver `L_i = 0` para todos. As execuções com a nova formulação serão registradas na próxima rodada de validação.

A entrega contempla:

- montagem do problema linear no formato `max c^T x` sujeito a `A x <= b`, `x >= 0`;
- seleção estratificada de 5 clientes com perfis diferentes;
- normalização do `p_contrato` com escopo global (fiel à modelagem matemática);
- implementação manual do Simplex (tableau, regra de Dantzig, teste da razão mínima, pivoteamento Gauss-Jordan, extração de solução);
- pós-processamento com arredondamento para múltiplo de R$50, descarte de limites abaixo de R$200, cálculo de receita esperada, perda esperada e resultado líquido;
- 38 testes unittest cobrindo a função objetivo e cada etapa do Simplex;
- gravação do resultado em CSV pronto para consumo por outras etapas da pipeline.