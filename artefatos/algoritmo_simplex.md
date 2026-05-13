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

- o modelo usa 10 clientes por execução;
- os clientes são selecionados por estratificação em quantis de `pd_produto`, garantindo perfis diferentes entre eles;
- se houver menos de 10 elegíveis, o código completa com os próximos registros disponíveis;
- cada cliente selecionado gera uma variável de decisão `Li`, que representa o limite de crédito ofertado;
- o min/max de `score_propensao_contrato` usado na normalização é calculado na base inteira de elegíveis, não na amostra de 10;
- a aplicação trabalha com entrada em arquivo CSV e saída em CSV, além da impressão no console.

A função objetivo está isolada no módulo `apps/algoritmo_simplex/funcao_objetivo.py`, que oferece quatro funções públicas e é coberto por 18 testes unittest. O Simplex em si está em `apps/algoritmo_simplex/algoritmo_simplex.py`, com 27 testes adicionais cobrindo montagem de tableau, escolha de pivô, pivoteamento, LPs de referência com ótimos conhecidos e as regras de inadimplência física/financeira. O solver de referência possui 2 testes próprios.

## 3. Entrada da aplicação

A entrada é feita por arquivo de texto no formato CSV. O caminho do arquivo pode ser informado pelo console:

```bash
python apps/algoritmo_simplex/algoritmo_simplex.py apps/csv_teste.csv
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

Os campos numéricos vazios são convertidos para zero durante a leitura. Também são tratados como vazios os valores textuais `null`, `none` e `nan`.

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
RHO_INADIMPLENCIA = 0.25
QTD_CLIENTES = 10
```

`TEMPO_MEDIO_MESES` corresponde ao parâmetro `T` da modelagem matemática: o tempo médio de permanência do cliente no produto cartão, definido como 22 meses. Ele acumula a receita de interchange ao longo do mesmo horizonte da `PD ever-default` usada na perda esperada, deixando receita e perda em escalas temporais compatíveis.

O parâmetro `RHO_INADIMPLENCIA = 0.25` converte a carteira otimizada, expressa em `pd_produto`, para a escala histórica de `over30mob3`. A base de entrada precisa conter histórico de contratos para que os baselines sejam calculados; o código não utiliza baseline fixo quando esse histórico está ausente.

## 5. Fluxo implementado

O fluxo atual da aplicação é:

1. Lê o arquivo CSV informado.
2. Valida se todas as colunas esperadas existem.
3. Converte campos numéricos para `int` ou `float`.
4. Identifica clientes elegíveis.
5. Calcula min/max global de `score_propensao_contrato` na base filtrada inteira.
6. Estratifica os elegíveis por `pd_produto` e seleciona 10 em quantis.
7. Calcula os baselines históricos de inadimplência física e financeira em escala `over30mob3`.
8. Calcula `p_contrato` por normalização min-max usando os limites globais.
9. Calcula o multiplicador de risco e o limite superior individual.
10. Monta a função objetivo via módulo `funcao_objetivo.py`.
11. Monta as restrições lineares no formato `A x <= b`, incluindo a restrição financeira com `rho * PD_i`.
12. Resolve o LP pelo método Simplex e retorna a solução ótima.
13. Aplica pós-processamento: arredondamento para múltiplo de R$50, descarte de limites abaixo de R$200 e validação da inadimplência física.
14. Se a inadimplência física ultrapassar o baseline, reduz o baseline financeiro em pequenos incrementos e reexecuta o modelo.
15. Imprime no console o modelo final montado.
16. Grava CSV de saída com colunas originais, métricas de limite/resultado e métricas de controle de inadimplência.

## 6. Formulação montada pelo código

### Variáveis de decisão

Para os 10 clientes selecionados, o código cria as variáveis:

```text
L1, L2, L3, L4, L5, L6, L7, L8, L9, L10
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

Ela considera:

- receita acumulada por interchange ao longo do tempo médio de permanência `T = 22` meses;
- taxa esperada de utilização do limite `u = 0.75`;
- taxa de interchange `r_ic = 0.0175`;
- probabilidade de contratação ponderada por `P_contrato_i`;
- probabilidade de inadimplência `PD_i` no horizonte de `T` meses;
- perda esperada em caso de default, dada por `LGD = 0.80`.

Com os parâmetros default, a receita unitária acumulada é:

```text
T * u * r_ic = 22 * 0.75 * 0.0175 = 0.28875
```

O limiar de rentabilidade individual fica em:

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
L1 + L2 + L3 + L4 + L5 + L6 + L7 + L8 + L9 + L10 <= 10000
```

Essa restrição não faz parte da modelagem matemática completa, mas foi incluída como controle operacional simples para a versão reduzida do problema. Como ela é linear e envolve as variáveis de decisão, deve ser considerada e documentada matematicamente enquanto permanecer no código.

### Baselines históricos de inadimplência

Antes de montar a restrição financeira, o código calcula os baselines históricos usando apenas clientes com:

```text
flag_contrato = 1
```

A inadimplência física de referência é:

```text
InadFis_base = soma(over30mob3) / n_concedidos
```

A inadimplência financeira de referência é:

```text
InadFin_base = soma(over30mob3 * limite_ofertado) / soma(limite_ofertado)
```

Se não houver contratos históricos na base de entrada, ou se a soma de `limite_ofertado` dos contratados for zero, o algoritmo interrompe a execução com erro explícito. Essa decisão evita rodar a otimização com um baseline artificial.

### Restrição de inadimplência financeira

O código monta:

```text
soma (RHO_INADIMPLENCIA * PD_i - InadFin_base) * Li <= 0
```

com:

```text
RHO_INADIMPLENCIA = 0.25
```

Essa forma é equivalente a:

```text
soma (RHO_INADIMPLENCIA * PD_i * Li) <= InadFin_base * soma(Li)
```

O fator `rho` é necessário porque o baseline histórico é calculado em escala `over30mob3`, enquanto a carteira otimizada usa `pd_produto`.

### Restrição de não negatividade

O modelo também pressupõe:

```text
L_i >= 0
```

Essa restrição é linear e é tratada pela própria estrutura do Simplex, que assume variáveis não negativas.

### Regras tratadas fora do LP contínuo

Algumas regras da modelagem completa não entram diretamente como linhas da matriz `A`, mas são tratadas depois da solução contínua:

- `limite_final` múltiplo de R$50: envolve arredondamento com piso, portanto não é restrição linear contínua. Fica como pós-processamento.
- corte de limite mínimo de R$200: na modelagem foi definido como pós-processamento. Impor diretamente `L_i = 0` ou `L_i >= 200` exigiria uma variável binária de oferta.
- `InadFis_resultado <= InadFis_base`: depende do conjunto de clientes aprovados depois do corte de R$200. O código calcula essa métrica no pós-processamento e, se ela ultrapassar o baseline, reexecuta o modelo apertando gradualmente `InadFin_base`.

### Pós-processamento previsto

A função `finalizar_resultados` prevê:

- arredondar o limite para baixo em múltiplos de R$50;
- zerar limites abaixo de R$200;
- zerar clientes inelegíveis;
- calcular receita esperada;
- calcular perda esperada;
- calcular resultado esperado;
- calcular a inadimplência física em escala `over30mob3`;
- comparar `InadFis_resultado` com `InadFis_base`;
- gerar status final do cliente.

Essa etapa só é executada depois que a função `simplex` retornar uma solução.

## 7. Implementação do Simplex

As seis funções do método Simplex estão em `apps/algoritmo_simplex/algoritmo_simplex.py`:

| Função | Responsabilidade |
|---|---|
| `montar_tableau(A, b, c)` | Constrói tableau `(m+1) x (n+m+1)` no formato `[A \| I \| b]` + linha objetivo com `-c`. |
| `encontrar_coluna_pivo(tableau)` | Regra de Dantzig: escolhe a coluna com coeficiente mais negativo na linha objetivo. Retorna `None` se a otimalidade foi alcançada. |
| `encontrar_linha_pivo(tableau, col)` | Teste da razão mínima sobre linhas com pivô positivo. Retorna `None` se o LP for ilimitado. |
| `pivotear(tableau, linha, col)` | Gauss-Jordan: divide a linha pivô pelo elemento pivô e zera a coluna pivô nas demais linhas. Retorna novo tableau sem mutar entrada. |
| `extrair_solucao(tableau, qtd_vars)` | Identifica colunas básicas e atribui o RHS. Variáveis não básicas valem zero. |
| `simplex(A, b, c, max_iteracoes=1000)` | Orquestra o loop. Retorna `(solucao, valor_otimo, iteracoes)`. Levanta `ValueError` se ilimitado e `RuntimeError` se não convergir. |

Decisões de design:

- Implementação funcional pura: `pivotear` retorna novo tableau em vez de mutar. Custo de cópia é irrelevante na escala do problema e o ganho em testabilidade compensa.
- Comparações com `math.isclose(abs_tol=1e-9)` em `extrair_solucao` evitam falsos negativos na detecção de colunas básicas por erro de ponto flutuante.
- `max_iteracoes=1000` serve como proteção contra ciclos em casos degenerados.

A suíte de testes em `apps/algoritmo_simplex/test_funcao_objetivo.py` cobre 18 cenários da função objetivo. A suíte em `apps/algoritmo_simplex/test_simplex.py` cobre 27 cenários: tableau inicial, escolha de pivô, pivoteamento, extração de solução, LPs de referência 1D, 2D e 3D com ótimos analíticos conhecidos e validações das regras de inadimplência. Há ainda 2 testes em `apps/algoritmo_simplex/test_solver_referencia.py`, cobrindo a função objetivo da referência e o controle físico. A execução completa (`python -m unittest discover apps/algoritmo_simplex`) totaliza 47 testes verdes.

## 8. Solver de referência para validação

Em paralelo à implementação manual, foi criado um segundo código que resolve o mesmo modelo usando uma biblioteca de otimização consolidada:

```text
apps/algoritmo_simplex/solver_referencia.py
```

Esse script reaproveita a mesma seleção de clientes, as mesmas restrições, os mesmos baselines históricos e o mesmo controle de inadimplência física com reexecução quando necessário. A função objetivo também usa o horizonte médio `T = 22`, de modo que o solver de referência serve como conferência do ótimo contínuo contra um solver de mercado.

O caminho principal usa `scipy.optimize.linprog(method="highs")`. HiGHS é um solver de programação linear amplamente usado em mercado e pesquisa. Como fallback, caso SciPy não esteja instalado, o código tem uma enumeração de vértices com NumPy, viável para problemas pequenos como o de 10 variáveis.

Dependências adicionais, além da stdlib do Python:

```bash
python -m pip install -r apps/algoritmo_simplex/requirements.txt
```

Execução básica:

```bash
python apps/algoritmo_simplex/solver_referencia.py apps/csv_teste.csv -o resultado_solver_referencia.csv
```

Comparação automática com o resultado do Simplex manual:

```bash
python apps/algoritmo_simplex/solver_referencia.py apps/csv_teste.csv -o resultado_solver_referencia.csv --manual-csv resultado_algoritmo_simplex.csv
```

A comparação imprime, para cada cliente, o `limite_continuo`, `limite_final`, `status`, `controle_inad_fisica`, `inad_fis_resultado` e `inad_fin_base` do solver de referência contra o CSV do Simplex manual. Diferenças próximas de zero e status iguais indicam que a implementação manual converge para o mesmo ótimo do HiGHS e preserva o mesmo pós-processamento.

## 9. Saída da aplicação

A aplicação imprime no console o modelo montado, incluindo variáveis, função objetivo, clientes escolhidos com PD e `p_contrato`, restrições individuais, restrição de volume, restrição de risco financeiro com `rho`, matrizes `A`, `b`, `c`, resultado do Simplex, tentativas de controle físico e comparação da inadimplência física com seu baseline.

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
rho_inadimplencia
inad_fis_resultado
inad_fis_base
inad_fin_base
controle_inad_fisica
```

O caminho do CSV pode ser passado como segundo argumento na linha de comando. Default: `resultado_algoritmo_simplex.csv` no diretório corrente.

## 10. Limitações documentadas

A entrega assume duas simplificações principais em relação à modelagem completa:

- Teto máximo `LIMITE_MAXIMO = 25000` fixo em vez de variável por perfil de renda.
- Restrição operacional adicional de volume total agregado (`L1 + ... + L10 <= 10000`) introduzida pelo time, fora do escopo da modelagem matemática original.

Não há fallback fixo para inadimplência financeira ou física. O arquivo de entrada deve permitir o cálculo de `InadFis_base` e `InadFin_base`.

## 11. Execuções documentadas

As execuções abaixo foram preservadas do histórico da documentação para não perder evidências de validação anteriores. Algumas delas refletem versões anteriores da formulação; quando houver mudança de base ou parâmetros, os traces devem ser regenerados.

### Execução 1 - base completa

Comando:

```bash
python apps/algoritmo_simplex/algoritmo_simplex.py apps/base_ref_M1_v2_amostra.csv
```

Resultado histórico:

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
Tentativas controle fisico: 0
Inadimplencia fisica: 0.0 <= 0.0
```

Interpretação histórica: os 5 clientes selecionados cobrem todo o espectro de risco. Todos os coeficientes da função objetivo eram negativos na formulação registrada, então o Simplex identificava otimalidade na origem (`L_i = 0` para todos).

Nesta amostra, o único contrato histórico possuía `over30mob3` vazio, tratado como zero. Por isso, os baselines calculados ficavam `InadFis_base = 0` e `InadFin_base = 0`; a solução sem aprovados respeitava o controle físico.

### Execução 2 - recorte intermediário da base

Comando:

```bash
python apps/algoritmo_simplex/algoritmo_simplex.py <(awk 'NR==1 || (NR>=70 && NR<=90)' apps/base_ref_M1_v2_amostra.csv)
```

Resultado histórico:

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

Interpretação histórica: subconjunto com clientes diferentes mudava os coeficientes e limites superiores, mas o sinal de todos os `c_i` continuava negativo pelo mesmo motivo da Execução 1.

### Execução 3 - clientes de maior risco (PD > 0,5)

Comando:

```bash
python apps/algoritmo_simplex/algoritmo_simplex.py <(awk -F, 'NR==1 || ($3+0 > 0.5 && $8+0 == 0 && $7+0 > 0)' apps/base_ref_M1_v2_amostra.csv)
```

Resultado:

```text
ValueError: Nao ha clientes com flag_contrato = 1 para calcular os baselines historicos de inadimplencia.
```

Interpretação: esse recorte não contém clientes com `flag_contrato = 1`, portanto não permite calcular `InadFis_base` nem `InadFin_base`. O comportamento esperado é interromper a execução em vez de usar um baseline fixo artificial.

### Execução 4 - solver de referência (SciPy HiGHS)

Comando:

```bash
python apps/algoritmo_simplex/solver_referencia.py apps/base_ref_M1_v2_amostra.csv -o resultado_solver_ref.csv --sem-fallback
```

Resultado histórico:

```text
Funcao objetivo:
max Z = (0.026534)*L1 + (0.017102)*L2 + (-0.004747)*L3 + (-0.043583)*L4 + (-0.065212)*L5

Clientes escolhidos:
L1 | token=16  | pd=0.073 | p_contrato=0.115 | limite_superior=9975.00
L2 | token=45  | pd=0.229 | p_contrato=0.162 | limite_superior=4800.00
L3 | token=267 | pd=0.397 | p_contrato=0.165 | limite_superior=750.00
L4 | token=406 | pd=0.574 | p_contrato=0.256 | limite_superior=525.00
L5 | token=760 | pd=0.868 | p_contrato=0.161 | limite_superior=50.00

Restricao de risco financeiro:
Baseline financeiro=0.000000 | rho=0.25
(0.018250)*L1 + (0.057250)*L2 + (0.099250)*L3 + (0.143500)*L4 + (0.217000)*L5 <= 0

RESULTADO SOLVER DE REFERENCIA
Solver: SciPy linprog HiGHS
Valor otimo continuo: 0.00000000
L1 | token=16  | limite_continuo=0.000000
L2 | token=45  | limite_continuo=0.000000
L3 | token=267 | limite_continuo=0.000000
L4 | token=406 | limite_continuo=0.000000
L5 | token=760 | limite_continuo=0.000000
Tentativas controle fisico: 0
Inadimplencia fisica: 0.0 <= 0.0
```

Interpretação: mesmo com coeficientes positivos para parte dos clientes, a solução ótima continuou `L_i = 0` porque os contratos históricos presentes na base tinham `over30mob3` igual a zero ou vazio. Isso gerou `InadFis_base = 0` e `InadFin_base = 0`; com baseline financeiro zero, a restrição `soma(rho * PD_i - InadFin_base) * Li <= 0` ficou com todos os coeficientes positivos e só permitiu a origem.

### Execução 5 - CSV controlado com ótimo positivo

Para validar que o Simplex manual produz solução diferente de zero quando a base permite, foi criado um CSV controlado com 10 clientes:

```text
apps/csv_teste.csv
```

Esse arquivo possui 10 contratos históricos (`flag_contrato = 1`), todos com `limite_ofertado = 1000`, e 3 registros com `over30mob3 = 1`. Portanto:

```text
InadFis_base = 3 / 10 = 0.30
InadFin_base = (3 * 1000) / 10000 = 0.30
```

Comando do Simplex manual:

```bash
python apps/algoritmo_simplex/algoritmo_simplex.py apps/csv_teste.csv resultado_algoritmo_simplex_10_clientes.csv
```

Resultado:

```text
Valor otimo: 2521.4531250000005
Iteracoes: 2
Tentativas controle fisico: 0
Inadimplencia fisica: 0.015 <= 0.3
```

Comando do solver de referência comparando com o CSV manual:

```bash
python apps/algoritmo_simplex/solver_referencia.py apps/csv_teste.csv -o resultado_solver_referencia_10_clientes.csv --manual-csv resultado_algoritmo_simplex_10_clientes.csv --sem-fallback
```

Resultado do solver de referência:

```text
Valor otimo continuo: 2521.45312500
L1 | token=9001 | limite_continuo=9000.000000
L2 | token=9002 | limite_continuo=0.000000
L3 | token=9003 | limite_continuo=1000.000000
L4 | token=9004 | limite_continuo=0.000000
L5 | token=9005 | limite_continuo=0.000000
L6 | token=9006 | limite_continuo=0.000000
L7 | token=9007 | limite_continuo=0.000000
L8 | token=9008 | limite_continuo=0.000000
L9 | token=9009 | limite_continuo=0.000000
L10 | token=9010 | limite_continuo=0.000000
```

Comparação com o Simplex manual:

```text
token=9001 | continuo_ref=9000.000000 | continuo_manual=9000.000000 | diff=0.000000 | final_ref=9000.00 | final_manual=9000.00
token=9002 | continuo_ref=0.000000    | continuo_manual=0.000000    | diff=0.000000 | final_ref=0.00    | final_manual=0.00
token=9003 | continuo_ref=1000.000000 | continuo_manual=1000.000000 | diff=0.000000 | final_ref=1000.00 | final_manual=1000.00
token=9004 | continuo_ref=0.000000    | continuo_manual=0.000000    | diff=0.000000 | final_ref=0.00    | final_manual=0.00
token=9005 | continuo_ref=0.000000    | continuo_manual=0.000000    | diff=0.000000 | final_ref=0.00    | final_manual=0.00
token=9006 | continuo_ref=0.000000    | continuo_manual=0.000000    | diff=0.000000 | final_ref=0.00    | final_manual=0.00
token=9007 | continuo_ref=0.000000    | continuo_manual=0.000000    | diff=0.000000 | final_ref=0.00    | final_manual=0.00
token=9008 | continuo_ref=0.000000    | continuo_manual=0.000000    | diff=0.000000 | final_ref=0.00    | final_manual=0.00
token=9009 | continuo_ref=0.000000    | continuo_manual=0.000000    | diff=0.000000 | final_ref=0.00    | final_manual=0.00
token=9010 | continuo_ref=0.000000    | continuo_manual=0.000000    | diff=0.000000 | final_ref=0.00    | final_manual=0.00
```

Interpretação: o Simplex manual e o HiGHS chegam ao mesmo ótimo contínuo e aos mesmos limites finais. O modelo usa todo o volume disponível (`10000`), primeiro no cliente `9001`, que tem o maior coeficiente positivo, e depois no cliente `9003`, que tem o segundo melhor coeficiente positivo. Essa execução valida que a implementação manual não está presa à origem; o zero observado na base real ocorre por restrição/baseline da base, não por erro no algoritmo.

### Verificação do algoritmo

Para verificar que o Simplex executa corretamente o loop de iterações, a suíte de testes inclui LPs sintéticos com ótimos analiticamente conhecidos:

- `max 3x + 5y` s.a. `x + y <= 10`, `2x + 3y <= 15`, `x, y >= 0` → ótimo em `(0, 5)`, `Z = 25`;
- `max 2x + 3y + z` s.a. `x + y + z <= 4`, `2x + y <= 5`, `y + 2z <= 6` → ótimo em `(0, 4, 0)`, `Z = 12`;
- LP ilimitado: `max x` s.a. `-x <= 5` → levanta `ValueError`.

Esses casos provam que `montar_tableau`, `encontrar_coluna_pivo`, `encontrar_linha_pivo`, `pivotear` e `extrair_solucao` operam corretamente.

## 12. Resultado

O algoritmo Simplex foi implementado sem bibliotecas de otimização. A função objetivo atual incorpora `T = 22` meses, acumulando a receita de interchange no mesmo horizonte da PD ever-default. A restrição financeira usa baselines históricos da base e conversão `rho * PD_i`, sem fallback fixo.

A entrega contempla:

- montagem do problema linear no formato `max c^T x` sujeito a `A x <= b`, `x >= 0`;
- seleção estratificada de 10 clientes com perfis diferentes;
- normalização do `p_contrato` com escopo global;
- função objetivo com horizonte médio `T = 22`;
- cálculo de baselines históricos de inadimplência física e financeira em escala `over30mob3`;
- restrição financeira com conversão `rho * PD_i`;
- controle de inadimplência física em pós-processamento, com reexecução quando necessário;
- implementação manual do Simplex;
- solver de referência com SciPy HiGHS para validação;
- pós-processamento com arredondamento para múltiplo de R$50, descarte de limites abaixo de R$200, cálculo de receita esperada, perda esperada e resultado líquido;
- 47 testes unittest cobrindo função objetivo, etapas do Simplex, regras de inadimplência e solver de referência;
- gravação do resultado em CSV pronto para consumo por outras etapas da pipeline.
