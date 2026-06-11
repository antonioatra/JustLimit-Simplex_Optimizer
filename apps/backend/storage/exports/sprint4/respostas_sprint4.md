# Respostas Sprint 4 - Otimizador

## 1) Funcao objetivo utilizada

A funcao objetivo utilizada na implementacao do otimizador nesta sprint foi:

```text
max Z = sum_i L_i * c_i
```

em que `L_i` representa o limite concedido ao cliente `i`, e `c_i` representa o retorno liquido esperado por real de limite concedido, ponderado pela propensao de contratacao do cliente.

O coeficiente `c_i` foi calculado por:

```text
c_i = P_contrato_i * (taxa_uso * taxa_interchange * tempo_medio_meses - PD_i * LGD)
```

Para os parametros utilizados na execucao:

```text
taxa_uso = 0,75
taxa_interchange = 0,0175
tempo_medio_meses = 22
LGD = 0,80
```

Logo:

```text
receita_unitaria = 0,75 * 0,0175 * 22 = 0,28875
c_i = P_contrato_i * (0,28875 - PD_i * 0,80)
```

A propensao de contratacao `P_contrato_i` e obtida pela normalizacao min-max da coluna `score_propensao_contrato`:

```text
P_contrato_i = (score_propensao_contrato_i - score_min) / (score_max - score_min)
```

O calculo dos coeficientes da funcao objetivo esta implementado no modulo:

https://git.inteli.edu.br/graduacao/2026-1b/t15/g02/-/blob/main/apps/backend/app/modules/otimizador/objective.py

No backend atual, a funcao principal e `calcular_c()`.

O solver do grupo, baseado em Dantzig-Wolfe + Simplex, utiliza esses coeficientes no modulo:

https://git.inteli.edu.br/graduacao/2026-1b/t15/g02/-/blob/main/apps/backend/app/modules/otimizador/dw_pipeline.py

## 2) Execucao com o algoritmo implementado pelo grupo

O arquivo utilizado foi:

```text
amostra-sprint4.parquet
```

O otimizador foi executado pelo backend usando o algoritmo implementado pelo grupo, isto e, Dantzig-Wolfe com Simplex.

### Procedimento executado no Swagger/backend

O procedimento foi feito pelo Swagger da API, disponivel em:

```text
http://localhost:8000/docs
```

#### Passo 1 - Upload do dataset

Endpoint chamado:

```text
POST /simulacoes/datasets/upload
```

Arquivo enviado:

```text
amostra-sprint4.parquet
```

Resposta esperada:

```text
dataset_id = 1
row_count = 282624
status = VALID
```

Esse endpoint salva o arquivo no storage do backend e valida as colunas obrigatorias do modelo.

#### Passo 2 - Criacao do cenario

Endpoint chamado:

```text
POST /simulacoes/cenarios
```

Payload utilizado:

```text
{
  "dataset_id": 1,
  "lgd": 0.8,
  "taxa_uso": 0.75,
  "multiplo_limite": 50,
  "limite_minimo": 15000,
  "limite_maximo": 25000,
  "volume_max": null,
  "piso_operacionalizacao": 200,
  "tolerancia_risco_fisico": 5,
  "tolerancia_risco_financeiro": 5
}
```

Resposta esperada:

```text
scenario_id = 1
```

#### Passo 3 - Execucao do otimizador do grupo

Endpoint chamado:

```text
POST /otimizacoes
```

Payload utilizado:

```text
{
  "scenario_id": 1,
  "solver": "dantzig_wolfe"
}
```

Esse endpoint enfileira a otimizacao usando o algoritmo implementado pelo grupo.

Resposta esperada:

```text
run_id = 1012cee0-9f01-4d15-8272-44c7dbcd9846
status = QUEUED ou PENDING
```

#### Passo 4 - Consulta do status do run

Endpoint chamado ate a execucao terminar:

```text
GET /otimizacoes/{run_id}/status
```

Para o run executado:

```text
GET /otimizacoes/1012cee0-9f01-4d15-8272-44c7dbcd9846/status
```

A execucao foi considerada finalizada quando o retorno apresentou:

```text
status = COMPLETED
results_ready = true
```

#### Passo 5 - Consulta dos dados completos da otimizacao

Endpoint chamado:

```text
GET /otimizacoes/{run_id}
```

Para o run executado:

```text
GET /otimizacoes/1012cee0-9f01-4d15-8272-44c7dbcd9846
```

Campos utilizados da resposta:

```text
objective_value
objective_function_value
objective_function_value_current_bank
objective_function_value_current_bank_eligible
objective_function_value_current_bank_all_clients
objective_function_value_final_solution
metadata.objective_function_value
metadata.valor_otimo_lp
metadata.n_elegiveis
metadata.n_aprovados
metadata.n_iteracoes_dw
metadata.volume_max
```

Nesse endpoint, o valor da funcao objetivo continua do LP aparece em:

```text
objective_function_value = 232779.31
metadata.objective_function_value = 232779.31
metadata.valor_otimo_lp = 232779.31
```

Depois do ajuste no backend, o mesmo endpoint tambem expõe os valores calculados para a carteira atual do banco e para a solucao final pos-processada:

```text
objective_function_value_current_bank = 32590.55
objective_function_value_current_bank_eligible = 32590.55
objective_function_value_current_bank_all_clients = 36070.35
objective_function_value_final_solution = 51333.67
```

#### Passo 6 - Consulta das metricas agregadas

Endpoint chamado:

```text
GET /simulacoes/{run_id}/summary
```

Para o run executado:

```text
GET /simulacoes/1012cee0-9f01-4d15-8272-44c7dbcd9846/summary
```

Esse endpoint retornou os cards agregados usados no front, como limite total, receita projetada, perda esperada e rentabilidade.

### Tratamento feito pelo backend

Durante a execucao, o backend filtrou os clientes elegiveis, considerando:

```text
flag_filtros = 0
delta_capacidade_pagamento > 0
```

Depois:

1. Foram calculados os coeficientes `c_i` da funcao objetivo.
2. Foram calculados os limites superiores individuais.
3. O algoritmo Dantzig-Wolfe + Simplex foi executado.
4. A solucao foi pos-processada, respeitando multiplos de R$ 50 e limite minimo operacional.

### Arquivo de resultados

O arquivo gerado com os resultados da execucao do algoritmo do grupo foi:

```text
storage/exports/sprint4/resultados_dantzig_wolfe_amostra_sprint4.parquet
```

### Resultado obtido

```text
Total de clientes na amostra: 282.624
Publico elegivel: 30.356 clientes
Clientes aprovados: 111
Volume final concedido: R$ 2.358.950,00
Receita projetada: R$ 681.146,89
Perda esperada: R$ 190.015,68
Rentabilidade esperada: R$ 491.131,23
```

O valor da funcao objetivo continua do problema linear, retornado no metadata do backend, foi:

```text
FO continua do LP = R$ 232.779,31
```

Esse valor aparece no Swagger em:

```text
GET /otimizacoes/{run_id}
metadata.objective_function_value
metadata.valor_otimo_lp
```

Tambem foi calculado o valor da funcao objetivo para a solucao final pos-processada:

```text
FO final pos-processada = R$ 51.333,67
```

A diferenca entre esses dois valores ocorre porque o valor de R$ 232.779,31 corresponde a solucao continua do LP, enquanto R$ 51.333,67 corresponde aos limites finais apos o pos-processamento operacional.

## 3) Execucao com HiGHS

Observacao: o enunciado menciona OR-Tools, mas o backend desta sprint possui como solver de referencia o HiGHS, acessado pelo parametro:

```text
solver = "highs"
```

Assim, a execucao comparativa foi feita usando HiGHS, mantendo a mesma funcao objetivo, as mesmas restricoes e o mesmo pos-processamento aplicado ao algoritmo do grupo.

### Procedimento executado no Swagger/backend

Foi utilizado o mesmo dataset e o mesmo cenario criados na questao 2:

```text
dataset_id = 1
scenario_id = 1
```

#### Opcao A - Comparacao direta entre Dantzig-Wolfe e HiGHS

Endpoint chamado:

```text
POST /otimizacoes/comparar
```

Payload utilizado:

```text
{
  "scenario_id": 1,
  "include_client_results": false
}
```

Esse endpoint executa, no mesmo cenario, os dois solvers:

```text
dantzig_wolfe
highs
```

Campos utilizados da resposta:

```text
solvers.dantzig_wolfe.objective_function_value
solvers.highs.objective_function_value
solvers.dantzig_wolfe.objective_value
solvers.highs.objective_value
comparison.objective_function_value_delta
```

O valor obtido para HiGHS foi:

```text
solvers.highs.objective_function_value = 232779.31
```

#### Opcao B - Executar um run separado usando HiGHS

Tambem e possivel executar o HiGHS pelo endpoint:

```text
POST /otimizacoes
```

Payload:

```text
{
  "scenario_id": 1,
  "solver": "highs"
}
```

Depois, o status e o resultado completo podem ser consultados pelos mesmos endpoints:

```text
GET /otimizacoes/{run_id}/status
GET /otimizacoes/{run_id}
GET /simulacoes/{run_id}/summary
```

### Tratamento feito pelo backend

O backend executou o solver de referencia HiGHS e aplicou o mesmo pos-processamento:

```text
multiplos de R$ 50
limite minimo = R$ 15.000
limite maximo = R$ 25.000
```

### Arquivo de resultados

O arquivo gerado com os resultados da execucao com HiGHS foi:

```text
storage/exports/sprint4/resultados_highs_amostra_sprint4.parquet
```

### Resultado obtido

```text
Total de clientes na amostra: 282.624
Publico elegivel: 30.356 clientes
Clientes aprovados: 111
Volume final concedido: R$ 2.358.950,00
Receita projetada: R$ 681.146,82
Perda esperada: R$ 190.015,68
Rentabilidade esperada: R$ 491.131,23
```

O valor da funcao objetivo continua do problema linear com HiGHS foi:

```text
FO continua do LP = R$ 232.779,31
```

O valor da funcao objetivo para a solucao final pos-processada foi:

```text
FO final pos-processada = R$ 51.333,67
```

Portanto, o HiGHS obteve o mesmo valor de funcao objetivo que o algoritmo implementado pelo grupo.

## 4) Funcao objetivo para os limites ja concedidos pelo banco

Para calcular o valor da funcao objetivo dos limites ja concedidos pelo banco, foi utilizada a mesma funcao objetivo do otimizador, substituindo o vetor de decisao pelos valores da coluna `limite_ofertado`.

Assim:

```text
FO_banco = sum_i limite_ofertado_i * c_i
```

com:

```text
c_i = P_contrato_i * (0,28875 - PD_i * 0,80)
```

Como o modulo da funcao objetivo assume que o input ja foi filtrado, o calculo principal foi feito considerando os clientes elegiveis:

```text
flag_filtros = 0
delta_capacidade_pagamento > 0
```

### Como esse valor foi obtido no fluxo atual

Depois do ajuste feito no backend, o Swagger passou a expor diretamente a funcao objetivo para a carteira atual do banco usando `limite_ofertado`.

O endpoint utilizado e:

```text
GET /otimizacoes/{run_id}
```

Campos adicionados na resposta:

```text
objective_function_value_current_bank
objective_function_value_current_bank_eligible
objective_function_value_current_bank_all_clients
objective_function_value_final_solution
```

Esses campos tambem aparecem dentro de `metadata`:

```text
metadata.objective_function_value_current_bank
metadata.objective_function_value_current_bank_eligible
metadata.objective_function_value_current_bank_all_clients
metadata.objective_function_value_final_solution
```

Interpretacao dos campos:

```text
objective_function_value_current_bank:
  FO do banco usando limite_ofertado somente nos clientes elegiveis.

objective_function_value_current_bank_eligible:
  Mesmo valor anterior, nome explicito para os elegiveis.

objective_function_value_current_bank_all_clients:
  FO do banco usando limite_ofertado em todos os clientes da base.

objective_function_value_final_solution:
  FO da solucao otimizada final, apos pos-processamento dos limites.
```

O calculo aplicado e:

```text
Z_banco = sum_i limite_ofertado_i * c_i
```

O valor obtido para a carteira atual do banco foi:

```text
FO banco, considerando clientes elegiveis = R$ 32.590,55
```

Tambem foi calculado o valor considerando todos os clientes da base, sem aplicar o filtro de elegibilidade:

```text
FO banco, considerando todos os clientes = R$ 36.070,35
```

Como a implementacao da funcao objetivo indica que o input deve estar previamente filtrado, o valor usado na comparacao principal foi:

```text
FO banco = R$ 32.590,55
```

## Comparacao final

Comparando a funcao objetivo do banco com os valores obtidos nas questoes 2 e 3:

| Caso | Valor da funcao objetivo |
| --- | ---: |
| Banco atual - `limite_ofertado`, clientes elegiveis | R$ 32.590,55 |
| Algoritmo do grupo - Dantzig-Wolfe, LP continuo | R$ 232.779,31 |
| HiGHS, LP continuo | R$ 232.779,31 |

Tambem e possivel comparar com a solucao final pos-processada:

| Caso | Valor da funcao objetivo final |
| --- | ---: |
| Banco atual - `limite_ofertado`, clientes elegiveis | R$ 32.590,55 |
| Algoritmo do grupo - Dantzig-Wolfe, final pos-processado | R$ 51.333,67 |
| HiGHS, final pos-processado | R$ 51.333,67 |

Portanto, mesmo comparando contra a solucao final pos-processada, a otimizacao apresentou ganho de:

```text
R$ 51.333,67 - R$ 32.590,55 = R$ 18.743,12
```

Isso representa um aumento aproximado de:

```text
57,51%
```

em relacao a funcao objetivo dos limites ja concedidos pelo banco para os clientes elegiveis.

## Observacao sobre o Swagger e o front

O front exibe metricas de negocio, como receita projetada, perda esperada e rentabilidade. Ele nao exibe diretamente a funcao objetivo.

No Swagger, depois do ajuste, o endpoint:

```text
GET /otimizacoes/{run_id}
```

exibe:

```text
objective_function_value
objective_function_value_current_bank
objective_function_value_current_bank_eligible
objective_function_value_current_bank_all_clients
objective_function_value_final_solution
metadata.objective_function_value
metadata.valor_otimo_lp
```

No run executado, os valores principais foram:

```text
objective_function_value = R$ 232.779,31
objective_function_value_current_bank = R$ 32.590,55
objective_function_value_current_bank_all_clients = R$ 36.070,35
objective_function_value_final_solution = R$ 51.333,67
```
