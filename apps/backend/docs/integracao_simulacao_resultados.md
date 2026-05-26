# Integracao dos Modulos de Simulacao e Resultados

Este documento descreve como os modulos implementados `simulacao` e
`resultados` se integram no backend FastAPI.

O objetivo e deixar claro:

- quais rotas cada modulo expoe;
- quais tabelas cada modulo usa;
- qual e o contrato entre dataset, cenario, run e resultado;
- como um CSV percorre o backend;
- como resultados individuais, metricas, historico, auditoria e exportacao se conectam;
- quais testes validam a integracao atual.

## Status atual

Os modulos implementados e registrados na aplicacao sao:

- `app.modules.simulacao`
- `app.modules.resultados`

O modulo `otimizador` ainda esta como scaffold. Portanto, a integracao atual
cobre:

- upload, validacao e preview de datasets;
- criacao e consulta de cenarios;
- leitura de metricas agregadas de simulacao quando elas ja existem;
- consulta de resultados individuais quando eles ja existem;
- comparacao, distribuicoes, historico, auditoria e exportacao dos resultados.

O pipeline automatico completo ainda depende da implementacao do otimizador para
gerar `run_id`, calcular novos limites, salvar resultados individuais e persistir
metricas agregadas.

## Visao geral

```mermaid
flowchart LR
    CSV["CSV de entrada"] --> Upload["POST /simulacoes/datasets/upload"]
    Upload --> Dataset["datasets / dataset_rows / dataset_validation_issues"]
    Dataset --> Preview["GET /simulacoes/datasets/{dataset_id}/preview"]
    Dataset --> Validacao["GET /simulacoes/datasets/{dataset_id}/validation"]
    Dataset --> Cenario["POST /simulacoes/cenarios"]
    Cenario --> Scenario["scenarios"]

    Scenario --> Run["run_id"]
    Run --> SimMetrics["simulation_metrics / distribution_metrics / cluster_metrics"]
    Run --> ClientResults["optimization_client_results"]

    SimMetrics --> SimViews["GET /simulacoes/{run_id}/summary, comparison, distributions, risk-return, cluster-impact"]
    ClientResults --> ResultViews["GET /resultados/{run_id}/clientes, comparison, distributions"]
    ClientResults --> Export["POST /resultados/{run_id}/exports"]
    ResultViews --> Audit["audit_logs"]
    Export --> ExportFiles["storage/exports"]
```

## Contrato principal

### `dataset_id`

`dataset_id` identifica o CSV importado.

No modulo de simulacao ele e inteiro, gerado automaticamente pela tabela
`datasets`.

Uso principal:

- `GET /simulacoes/datasets/{dataset_id}/preview`
- `GET /simulacoes/datasets/{dataset_id}/validation`
- `POST /simulacoes/cenarios`

### `scenario_id`

`scenario_id` identifica os parametros de simulacao ligados a um dataset.

Ele e inteiro e vem da tabela `scenarios`.

Uso principal:

- `GET /simulacoes/cenarios/{scenario_id}`
- associacao das metricas em `simulation_metrics`, `distribution_metrics` e
  `cluster_metrics`

### `run_id`

`run_id` identifica uma execucao de otimizacao/simulacao.

O contrato atual entre `simulacao` e `resultados` usa `run_id` como `string`.
Isso permite usar identificadores como UUIDs ou IDs externos, por exemplo:

```text
run-results-test
run-simulacao-test
6f0d2a8c-8a6d-4a6c-84ea-7e7ff1b0f602
```

O mesmo `run_id` deve ser usado em:

- `simulation_metrics.run_id`
- `distribution_metrics.run_id`
- `cluster_metrics.run_id`
- `optimization_client_results.run_id`
- `exports.run_id`
- `audit_logs.run_id`
- `materialized_metrics.run_id`

Essa e a chave logica que conecta os dois modulos.

## Modulo de Simulacao

### Responsabilidades

O modulo `simulacao` e responsavel por:

- receber o CSV;
- validar colunas obrigatorias e regras basicas;
- salvar linhas normalizadas;
- listar preview;
- expor erros e warnings;
- criar cenarios de parametros;
- expor metricas agregadas de um `run_id`.

### Arquivos principais

```text
app/modules/simulacao/
  router.py
  schemas.py
  service.py
  repository.py
  models.py
  validators.py
  metrics.py
```

### Rotas

| Metodo | Rota | Descricao |
| --- | --- | --- |
| `POST` | `/simulacoes/datasets/upload` | Importa CSV, valida e cria dataset |
| `GET` | `/simulacoes/datasets/{dataset_id}/preview` | Retorna amostra das linhas importadas |
| `GET` | `/simulacoes/datasets/{dataset_id}/validation` | Retorna erros, warnings e status |
| `POST` | `/simulacoes/cenarios` | Cria cenario com parametros |
| `GET` | `/simulacoes/cenarios/{scenario_id}` | Consulta cenario salvo |
| `GET` | `/simulacoes/{run_id}/summary` | Cards principais do run |
| `GET` | `/simulacoes/{run_id}/comparison` | Compara baseline e resultado otimizado |
| `GET` | `/simulacoes/{run_id}/distributions?by=renda` | Distribuicoes agregadas |
| `GET` | `/simulacoes/{run_id}/risk-return-curve` | Curva risco vs retorno |
| `GET` | `/simulacoes/{run_id}/cluster-impact` | Impacto por decil/cluster |

### Colunas obrigatorias do CSV

O parser exige as seguintes colunas:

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

### Regras de validacao do CSV

O CSV e considerado `VALID` quando nao existem erros.

Principais erros bloqueantes:

- coluna obrigatoria ausente;
- `pd_produto` nao numerico;
- `pd_produto` fora do intervalo `0..1`;
- valores negativos em `limite_ofertado`, `capacidade_pagamento` ou
  `renda_estimada`;
- flags binarias diferentes de `0` ou `1`;
- `token` vazio;
- `token` duplicado dentro da mesma safra.

CSV sem linhas gera warning, nao erro.

### Tabelas de simulacao

| Tabela | Funcao |
| --- | --- |
| `datasets` | Metadados do CSV importado |
| `dataset_rows` | Linhas normalizadas do CSV |
| `dataset_validation_issues` | Erros e warnings por linha/campo |
| `scenarios` | Parametros de simulacao por dataset |
| `simulation_metrics` | Metricas agregadas por `run_id` |
| `distribution_metrics` | Buckets agregados por dimensao e `run_id` |
| `cluster_metrics` | Impacto por decil/cluster e `run_id` |

## Modulo de Resultados

### Responsabilidades

O modulo `resultados` e responsavel por:

- consultar resultados individuais por `run_id`;
- aplicar filtros e paginacao;
- exibir detalhe de cliente;
- criar auditoria de acessos;
- calcular comparacoes e distribuicoes a partir dos resultados individuais;
- listar historico;
- exportar resultados em CSV ou Excel;
- materializar metricas simples de runs concluidos.

### Arquivos principais

```text
app/modules/resultados/
  router.py
  schemas.py
  service.py
  repository.py
  models.py
  filters.py
  exporter.py
  audit.py
  consumers.py
```

### Rotas

| Metodo | Rota | Descricao |
| --- | --- | --- |
| `GET` | `/resultados/historico` | Lista runs conhecidos |
| `GET` | `/resultados/historico/{run_id}` | Detalhe historico do run |
| `GET` | `/resultados/auditoria` | Lista logs de auditoria |
| `GET` | `/resultados/exports/{export_id}` | Consulta export por ID |
| `GET` | `/resultados/{run_id}/clientes` | Lista resultados individuais paginados |
| `GET` | `/resultados/{run_id}/clientes/{token}` | Detalhe de cliente e auditoria de acesso |
| `GET` | `/resultados/{run_id}/comparison` | Compara baseline e resultado otimizado |
| `GET` | `/resultados/{run_id}/distributions` | Distribuicoes por decil, perfil, safra ou decisao |
| `POST` | `/resultados/{run_id}/exports` | Solicita exportacao CSV ou Excel |
| `GET` | `/resultados/{run_id}/exports/{export_id}` | Consulta exportacao do run |

### Tabelas de resultados

| Tabela | Funcao |
| --- | --- |
| `optimization_client_results` | Resultado individual por cliente e `run_id` |
| `exports` | Controle de exportacoes solicitadas |
| `audit_logs` | Eventos auditaveis |
| `materialized_metrics` | Metricas materializadas por `run_id` |

## Fluxo de integracao atual

### 1. Upload do CSV

Requisicao:

```http
POST /simulacoes/datasets/upload
Content-Type: multipart/form-data
```

Campo esperado:

```text
file=<arquivo csv>
```

Resposta esperada para CSV valido:

```json
{
  "dataset_id": 1,
  "filename": "csv_teste.csv",
  "row_count": 10,
  "status": "VALID",
  "error_count": 0,
  "warning_count": 0,
  "created_at": "2026-05-26T19:32:32.414556"
}
```

Persistencia:

- cria registro em `datasets`;
- cria registros em `dataset_rows`;
- cria registros em `dataset_validation_issues` se existirem erros/warnings.

### 2. Validacao e preview

Validacao:

```http
GET /simulacoes/datasets/{dataset_id}/validation
```

Preview:

```http
GET /simulacoes/datasets/{dataset_id}/preview?limit=20&offset=0
```

Mesmo datasets invalidos podem ser visualizados no preview. Campos invalidos ou
vazios podem aparecer como `null`.

### 3. Criacao do cenario

Requisicao:

```http
POST /simulacoes/cenarios
Content-Type: application/json
```

Payload:

```json
{
  "dataset_id": 1,
  "lgd": 0.5,
  "taxa_uso": 0.25,
  "multiplo_limite": 50,
  "limite_minimo": 200,
  "limite_maximo": 5000,
  "piso_operacionalizacao": null,
  "tolerancia_risco_fisico": 5,
  "tolerancia_risco_financeiro": 5
}
```

Resposta:

```json
{
  "id": 1,
  "dataset_id": 1,
  "lgd": 0.5,
  "taxa_uso": 0.25,
  "multiplo_limite": 50,
  "limite_minimo": 200.0,
  "limite_maximo": 5000.0,
  "piso_operacionalizacao": null,
  "tolerancia_risco_fisico": 5,
  "tolerancia_risco_financeiro": 5,
  "created_at": "2026-05-26T19:32:32.430497"
}
```

Regra importante:

- cenario so pode ser criado para dataset `VALID`;
- dataset `INVALID` retorna `422`.

### 4. Geracao do run

O `run_id` representa a execucao que conecta simulacao e resultados.

Como o modulo `otimizador` ainda nao foi implementado, hoje o `run_id` precisa
ser criado pelo processo que salva os resultados/metricas.

Contrato esperado para esse processo:

1. ler `scenario_id`;
2. recuperar `dataset_id` e parametros;
3. gerar um `run_id` string;
4. calcular novos limites;
5. salvar resultados individuais em `optimization_client_results`;
6. salvar metricas agregadas em `simulation_metrics`;
7. salvar distribuicoes em `distribution_metrics`;
8. salvar impacto por cluster em `cluster_metrics`;
9. opcionalmente criar eventos em `audit_logs`.

### 5. Consulta das metricas de simulacao

Depois que as metricas existem, o modulo de simulacao expõe:

```http
GET /simulacoes/{run_id}/summary
GET /simulacoes/{run_id}/comparison
GET /simulacoes/{run_id}/distributions?by=renda
GET /simulacoes/{run_id}/distributions?by=risco
GET /simulacoes/{run_id}/distributions?by=safra
GET /simulacoes/{run_id}/distributions?by=decisao
GET /simulacoes/{run_id}/risk-return-curve
GET /simulacoes/{run_id}/cluster-impact
```

Se nao houver metricas para o `run_id`, o backend retorna `404`.

### 6. Consulta de resultados individuais

Depois que `optimization_client_results` existe para o mesmo `run_id`, o modulo
de resultados expõe:

```http
GET /resultados/{run_id}/clientes?page=1&page_size=20
```

Filtros suportados:

```text
search
decil_risco
perfil_risco
variacao=aumento|reducao|manutencao
safra
score_min
score_max
pd_min
pd_max
renda_min
renda_max
```

Detalhe de cliente:

```http
GET /resultados/{run_id}/clientes/{token}
```

Essa rota cria um evento `CLIENT_DETAIL_VIEWED` em `audit_logs`.

### 7. Comparacao e distribuicoes de resultados

Comparacao baseada em resultados individuais:

```http
GET /resultados/{run_id}/comparison
```

Distribuicoes baseadas em resultados individuais:

```http
GET /resultados/{run_id}/distributions?dimension=decil_risco
GET /resultados/{run_id}/distributions?dimension=perfil_risco
GET /resultados/{run_id}/distributions?dimension=safra
GET /resultados/{run_id}/distributions?dimension=decisao
```

Se nao houver resultados individuais para o `run_id`, o backend retorna `404`.

### 8. Exportacao

Criar exportacao:

```http
POST /resultados/{run_id}/exports
Content-Type: application/json
```

Payload:

```json
{
  "export_type": "csv",
  "user_id": "anonymous"
}
```

Tipos aceitos:

- `csv`
- `excel`

O arquivo gerado fica em:

```text
storage/exports/{run_id}-{export_id}.csv
storage/exports/{run_id}-{export_id}.xlsx
```

Consultar exportacao:

```http
GET /resultados/{run_id}/exports/{export_id}
GET /resultados/exports/{export_id}
```

Eventos de auditoria relacionados:

- `EXPORT_REQUESTED`
- `EXPORT_COMPLETED`
- `EXPORT_FAILED`

## Persistencia esperada para integrar os dois modulos

### Resultado individual

Cada linha em `optimization_client_results` deve conter no minimo:

```json
{
  "run_id": "run-simulacao-test",
  "token": "9001",
  "safra_ref_uso": "M_TESTE",
  "score_interno": 910,
  "pd_produto": 0.04,
  "renda_estimada": 6000.0,
  "delta_capacidade_pagamento": 3000.0,
  "limite_atual": 1000.0,
  "novo_limite": 1500.0,
  "variacao_absoluta": 500.0,
  "variacao_percentual": 0.5,
  "decil_risco": "D1",
  "perfil_risco": "baixo",
  "decisao": "AUMENTAR_LIMITE",
  "receita_esperada": 100.0,
  "perda_esperada": 20.0,
  "rentabilidade_esperada": 80.0,
  "raw_data": {}
}
```

### Metricas agregadas

Cada run deve ter um registro em `simulation_metrics`:

```json
{
  "run_id": "run-simulacao-test",
  "scenario_id": 1,
  "publico_elegivel": 2,
  "limite_total": 2500.0,
  "limite_medio_atual": 900.0,
  "limite_medio_novo": 1250.0,
  "receita_projetada": 10.94,
  "perda_esperada": 95.0,
  "rentabilidade_esperada": -84.06,
  "inadimplencia_fisica": 0.115,
  "inadimplencia_financeira": 0.076,
  "baseline_limite_total": 1800.0,
  "baseline_limite_medio": 900.0,
  "baseline_receita": 7.88,
  "baseline_perda": 97.0,
  "baseline_inadimplencia_fisica": 0.115,
  "baseline_inadimplencia_financeira": 0.108
}
```

### Distribuicoes

`distribution_metrics` guarda o JSON de buckets por dimensao:

```json
{
  "run_id": "run-simulacao-test",
  "scenario_id": 1,
  "dimension": "renda",
  "data": [
    {
      "label": "2k-5k",
      "count": 2,
      "limite_medio": 1250.0,
      "receita": 10.94
    }
  ]
}
```

Para curva risco-retorno, a dimensao usada e:

```text
risk_return
```

Formato:

```json
[
  {
    "pd_medio": 0.115,
    "rentabilidade": -84.06,
    "decil": "D1",
    "client_count": 2
  }
]
```

### Impacto por cluster

`cluster_metrics` guarda as linhas por decil/cluster:

```json
{
  "run_id": "run-simulacao-test",
  "scenario_id": 1,
  "decil": "D1",
  "client_count": 2,
  "limite_medio_atual": 900.0,
  "limite_medio_novo": 1250.0,
  "variacao_percentual": 0.3889,
  "inadimplencia_media": 0.115
}
```

## Workers e eventos

Existem workers registrados para resultados e exportacao:

```text
workers.results.materialize_simulation_completed
workers.export.process_export_requested
```

### Materializacao de resultados

Worker:

```text
workers.results.materialize_simulation_completed
```

Consumer:

```text
app.modules.resultados.consumers.handle_simulation_completed
```

Servico chamado:

```text
results_service.materialize_simulation_completed
```

Esse fluxo le `optimization_client_results` do `run_id`, calcula um resumo
simples e substitui registros em `materialized_metrics`.

### Exportacao

Worker:

```text
workers.export.process_export_requested
```

Consumer:

```text
app.modules.resultados.consumers.handle_export_requested
```

Servico chamado:

```text
results_service.process_export_requested
```

Esse fluxo gera CSV ou Excel a partir de `optimization_client_results`.

## Validacao com `csv_teste.csv`

O arquivo abaixo foi validado contra o backend:

```text
algoritmo_simplex/analise_modelo/csv_teste.csv
```

Resultado da validacao:

```text
upload_status = 201
row_count = 10
status = VALID
error_count = 0
warning_count = 0
preview_status = 200
scenario_status = 201
```

Isso confirma que o CSV de teste funciona para:

- upload;
- validacao;
- preview;
- criacao de cenario.

## Scripts de verificacao

Rodar a compilacao:

```bash
UV_CACHE_DIR=/tmp/uv-cache PYTHONPYCACHEPREFIX=/tmp/pycache-backend \
uv run python -m compileall app tests
```

Smoke test:

```bash
UV_CACHE_DIR=/tmp/uv-cache PYTHONPYCACHEPREFIX=/tmp/pycache-backend \
uv run python tests/smoke_flow.py
```

Fluxo de resultados:

```bash
UV_CACHE_DIR=/tmp/uv-cache PYTHONPYCACHEPREFIX=/tmp/pycache-backend \
uv run python tests/results_flow.py
```

Fluxo de simulacao:

```bash
UV_CACHE_DIR=/tmp/uv-cache PYTHONPYCACHEPREFIX=/tmp/pycache-backend \
uv run python tests/simulacao_flow.py
```

## Pontos de atencao

### Banco existente

`init_db()` usa `Base.metadata.create_all()`. Esse metodo cria tabelas novas,
mas nao altera colunas existentes.

Se um banco ja tiver sido criado antes da mudanca de `run_id` para texto, sera
necessario migrar ou recriar as colunas:

```text
simulation_metrics.run_id
distribution_metrics.run_id
cluster_metrics.run_id
```

### Otimizador ainda nao implementado

O backend ja consegue consumir e expor os dados dos dois modulos implementados,
mas a geracao automatica dos resultados ainda depende do modulo `otimizador`.

Enquanto o otimizador nao existir, os dados de `optimization_client_results` e
as metricas de `simulation_metrics`, `distribution_metrics` e `cluster_metrics`
precisam ser inseridos por um processo externo, seed, script de teste ou futura
implementacao do solver.

## Resumo operacional

Fluxo minimo que ja funciona:

```text
1. POST /simulacoes/datasets/upload
2. GET /simulacoes/datasets/{dataset_id}/validation
3. GET /simulacoes/datasets/{dataset_id}/preview
4. POST /simulacoes/cenarios
5. Inserir metricas e resultados para um run_id string
6. GET /simulacoes/{run_id}/summary
7. GET /resultados/{run_id}/clientes
8. POST /resultados/{run_id}/exports
```

Contrato mais importante:

```text
O mesmo run_id string deve ser usado em todas as tabelas de metricas, resultados,
exports e auditoria.
```
