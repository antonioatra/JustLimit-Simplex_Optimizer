# Integração dos Módulos de Simulação e Resultados

Este documento descreve como os módulos implementados `simulacao` e
`resultados` se integram no backend FastAPI.

O objetivo é deixar claro:

- quais rotas cada módulo expõe;
- quais tabelas cada módulo usa;
- qual é o contrato entre dataset, cenário, run e resultado;
- como um CSV percorre o backend;
- como resultados individuais, métricas, histórico, auditoria e exportação se conectam;
- quais testes validam a integração atual.

## Status atual

Os módulos implementados e registrados na aplicação são:

- `app.modules.simulacao`
- `app.modules.resultados`
- `app.modules.otimizador`

A integração atual cobre:

- upload, validação e preview de datasets;
- criação e consulta de cenários;
- execução assíncrona da otimização (`POST /otimizacoes`) com o algoritmo exato
  (Dantzig-Wolfe + Simplex), que gera o `run_id`, calcula os novos limites, salva
  os resultados individuais e persiste as métricas agregadas;
- leitura das métricas agregadas de simulação;
- consulta de resultados individuais;
- histórico, auditoria e exportação dos resultados.

## Visão geral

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
    ClientResults --> ResultViews["GET /resultados/{run_id}/clientes, clientes/{token}"]
    ClientResults --> Export["POST /resultados/{run_id}/exports"]
    ResultViews --> Audit["audit_logs"]
    Export --> ExportFiles["storage/exports"]
```

## Contrato principal

### `dataset_id`

`dataset_id` identifica o CSV importado.

No módulo de simulação ele é inteiro, gerado automaticamente pela tabela
`datasets`.

Uso principal:

- `GET /simulacoes/datasets/{dataset_id}/preview`
- `GET /simulacoes/datasets/{dataset_id}/validation`
- `POST /simulacoes/cenarios`

### `scenario_id`

`scenario_id` identifica os parâmetros de simulação ligados a um dataset.

Ele é inteiro e vem da tabela `scenarios`.

Uso principal:

- `GET /simulacoes/cenarios/{scenario_id}`
- associação das métricas em `simulation_metrics`, `distribution_metrics` e
  `cluster_metrics`

### `run_id`

`run_id` identifica uma execução de otimização/simulação.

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

Essa é a chave lógica que conecta os dois módulos.

## Módulo de Simulação

### Responsabilidades

O módulo `simulacao` é responsável por:

- receber o CSV;
- validar colunas obrigatórias e regras básicas;
- salvar linhas normalizadas;
- listar preview;
- expor erros e warnings;
- criar cenários de parâmetros;
- expor métricas agregadas de um `run_id`.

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

| Método | Rota | Descrição |
| --- | --- | --- |
| `POST` | `/simulacoes/datasets/upload` | Importa CSV, valida e cria dataset |
| `GET` | `/simulacoes/datasets/{dataset_id}/preview` | Retorna amostra das linhas importadas |
| `GET` | `/simulacoes/datasets/{dataset_id}/validation` | Retorna erros, warnings e status |
| `POST` | `/simulacoes/cenarios` | Cria cenário com parâmetros |
| `GET` | `/simulacoes/cenarios/{scenario_id}` | Consulta cenário salvo |
| `GET` | `/simulacoes/{run_id}/summary` | Cards principais do run |
| `GET` | `/simulacoes/{run_id}/comparison` | Compara baseline e resultado otimizado |
| `GET` | `/simulacoes/{run_id}/distributions?by=renda` | Distribuições agregadas |
| `GET` | `/simulacoes/{run_id}/risk-return-curve` | Curva risco vs retorno |
| `GET` | `/simulacoes/{run_id}/cluster-impact` | Impacto por decil/cluster |

### Colunas obrigatórias do CSV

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

### Regras de validação do CSV

O CSV é considerado `VALID` quando não existem erros.

Principais erros bloqueantes:

- coluna obrigatória ausente;
- `pd_produto` não numérico;
- `pd_produto` fora do intervalo `0..1`;
- valores negativos em `limite_ofertado`, `capacidade_pagamento` ou
  `renda_estimada`;
- flags binárias diferentes de `0` ou `1`;
- `token` vazio;
- `token` duplicado dentro da mesma safra.

CSV sem linhas gera warning, não erro.

### Tabelas de simulação

| Tabela | Função |
| --- | --- |
| `datasets` | Metadados do CSV importado |
| `dataset_rows` | Linhas normalizadas do CSV |
| `dataset_validation_issues` | Erros e warnings por linha/campo |
| `scenarios` | Parâmetros de simulação por dataset |
| `simulation_metrics` | Métricas agregadas por `run_id` |
| `distribution_metrics` | Buckets agregados por dimensão e `run_id` |
| `cluster_metrics` | Impacto por decil/cluster e `run_id` |

## Módulo de Resultados

### Responsabilidades

O módulo `resultados` é responsável por:

- consultar resultados individuais por `run_id`;
- aplicar filtros e paginação;
- exibir detalhe de cliente;
- criar auditoria de acessos;
- listar histórico;
- exportar resultados em CSV ou Excel;
- materializar métricas simples de runs concluídos.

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

| Método | Rota | Descrição |
| --- | --- | --- |
| `GET` | `/resultados/historico` | Lista runs conhecidos |
| `GET` | `/resultados/historico/{run_id}` | Detalhe histórico do run |
| `GET` | `/resultados/auditoria` | Lista logs de auditoria |
| `GET` | `/resultados/exports/{export_id}` | Consulta export por ID |
| `GET` | `/resultados/{run_id}/clientes` | Lista resultados individuais paginados |
| `GET` | `/resultados/{run_id}/clientes/{token}` | Detalhe de cliente e auditoria de acesso |
| `POST` | `/resultados/{run_id}/exports` | Solicita exportação CSV ou Excel |
| `GET` | `/resultados/{run_id}/exports/{export_id}` | Consulta exportação do run |

### Tabelas de resultados

| Tabela | Função |
| --- | --- |
| `optimization_client_results` | Resultado individual por cliente e `run_id` |
| `exports` | Controle de exportações solicitadas |
| `audit_logs` | Eventos auditáveis |
| `materialized_metrics` | Métricas materializadas por `run_id` |

## Fluxo de integração atual

### 1. Upload do CSV

Requisição:

```http
POST /simulacoes/datasets/upload
Content-Type: multipart/form-data
```

Campo esperado:

```text
file=<arquivo csv>
```

Resposta esperada para CSV válido:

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

Persistência:

- cria registro em `datasets`;
- cria registros em `dataset_rows`;
- cria registros em `dataset_validation_issues` se existirem erros/warnings.

### 2. Validação e preview

Validação:

```http
GET /simulacoes/datasets/{dataset_id}/validation
```

Preview:

```http
GET /simulacoes/datasets/{dataset_id}/preview?limit=20&offset=0
```

Mesmo datasets inválidos podem ser visualizados no preview. Campos inválidos ou
vazios podem aparecer como `null`.

### 3. Criação do cenário

Requisição:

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

- cenário só pode ser criado para dataset `VALID`;
- dataset `INVALID` retorna `422`.

### 4. Geração do run

O `run_id` representa a execução que conecta simulação e resultados.

Quando o frontend chama `POST /otimizacoes` com um `scenario_id`, o backend cria
o `run_id` e enfileira a otimização. O worker então executa o pipeline:

1. lê `scenario_id`;
2. recupera `dataset_id` e parâmetros;
3. gera um `run_id` string;
4. calcula os novos limites com o otimizador exato (Dantzig-Wolfe + Simplex);
5. salva resultados individuais em `optimization_client_results`;
6. salva métricas agregadas em `simulation_metrics`;
7. salva distribuições em `distribution_metrics`;
8. salva impacto por cluster em `cluster_metrics`;
9. registra eventos em `audit_logs`.

### 5. Consulta das métricas de simulação

Depois que as métricas existem, o módulo de simulação expõe:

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

Se não houver métricas para o `run_id`, o backend retorna `404`.

### 6. Consulta de resultados individuais

Depois que `optimization_client_results` existe para o mesmo `run_id`, o módulo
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

### 7. Comparação e distribuições de resultados

Comparação e distribuições são servidas pelo módulo de simulação, a partir das
métricas agregadas gravadas após a otimização:

```http
GET /simulacoes/{run_id}/comparison
GET /simulacoes/{run_id}/distributions?by=renda
GET /simulacoes/{run_id}/distributions?by=risco
GET /simulacoes/{run_id}/distributions?by=safra
GET /simulacoes/{run_id}/distributions?by=decisao
```

Os endpoints duplicados `/resultados/{run_id}/comparison` e `/distributions`
foram removidos; o frontend consome as versões em `/simulacoes`.

### 8. Exportação

Criar exportação:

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

Consultar exportação:

```http
GET /resultados/{run_id}/exports/{export_id}
GET /resultados/exports/{export_id}
```

Eventos de auditoria relacionados:

- `EXPORT_REQUESTED`
- `EXPORT_COMPLETED`
- `EXPORT_FAILED`

## Persistência esperada para integrar os dois módulos

### Resultado individual

Cada linha em `optimization_client_results` deve conter no mínimo:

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

### Métricas agregadas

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

### Distribuições

`distribution_metrics` guarda o JSON de buckets por dimensão:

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

Para curva risco-retorno, a dimensão usada é:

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

Existem workers registrados para resultados e exportação:

```text
workers.results.materialize_simulation_completed
workers.export.process_export_requested
```

### Materialização de resultados

Worker:

```text
workers.results.materialize_simulation_completed
```

Consumer:

```text
app.modules.resultados.consumers.handle_simulation_completed
```

Serviço chamado:

```text
results_service.materialize_simulation_completed
```

Esse fluxo lê `optimization_client_results` do `run_id`, calcula um resumo
simples e substitui registros em `materialized_metrics`.

### Exportação

Worker:

```text
workers.export.process_export_requested
```

Consumer:

```text
app.modules.resultados.consumers.handle_export_requested
```

Serviço chamado:

```text
results_service.process_export_requested
```

Esse fluxo gera CSV ou Excel a partir de `optimization_client_results`.

## Validação com `csv_teste.csv`

O arquivo abaixo foi validado contra o backend:

```text
algoritmo_simplex/analise_modelo/csv_teste.csv
```

Resultado da validação:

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
- validação;
- preview;
- criação de cenário.

## Scripts de verificação

Rodar a compilação:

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

Fluxo de simulação:

```bash
UV_CACHE_DIR=/tmp/uv-cache PYTHONPYCACHEPREFIX=/tmp/pycache-backend \
uv run python tests/simulacao_flow.py
```

## Pontos de atenção

### Banco existente

`init_db()` usa `Base.metadata.create_all()`. Esse método cria tabelas novas,
mas não altera colunas existentes.

Se um banco já tiver sido criado antes da mudança de `run_id` para texto, será
necessário migrar ou recriar as colunas:

```text
simulation_metrics.run_id
distribution_metrics.run_id
cluster_metrics.run_id
```

## Resumo operacional

Fluxo completo que já funciona:

```text
1. POST /simulacoes/datasets/upload
2. GET /simulacoes/datasets/{dataset_id}/validation
3. GET /simulacoes/datasets/{dataset_id}/preview
4. POST /simulacoes/cenarios
5. POST /otimizacoes (gera o run_id e executa o otimizador exato)
6. GET /otimizacoes/{run_id}/status (polling até COMPLETED)
7. GET /simulacoes/{run_id}/summary
8. GET /resultados/{run_id}/clientes
9. POST /resultados/{run_id}/exports
```

Contrato mais importante:

```text
O mesmo run_id string deve ser usado em todas as tabelas de métricas, resultados,
exports e auditoria.
```
