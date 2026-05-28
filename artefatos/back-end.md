# Back-end e Otimizador

## 1. Objetivo do artefato

A entrega tem quatro objetivos técnicos:

- estruturar a aplicação dentro da pasta `apps`;
- preparar o back-end FastAPI para atender os fluxos esperados pelo front-end;
- disponibilizar um otimizador testável, implementado com algoritmo clássico exato, sem uso de solver pronto;
- definir uma integração assíncrona entre API e otimizador para que execuções pesadas não bloqueiem o restante da aplicação.

O projeto está organizado em três frentes principais:

| Frente | Pasta | Papel na entrega |
|---|---|---|
| Back-end | `apps/backend` | API FastAPI, configuração, banco, Celery, workers e contratos dos módulos de domínio. |
| Otimizador | `apps/algoritmo_simplex` | Implementação manual do Simplex, montagem do modelo, pós-processamento, CSV de entrada/saída e testes. |
| Front-end consumidor | `apps/frontend` | Interface React que demanda upload, simulação, comparação e histórico de resultados. |

## 2. Visão geral da solução

A aplicação apoia o time de políticas de crédito na definição de limites pré-aprovados de cartão. O modelo recebe uma base de clientes com variáveis de risco, capacidade de pagamento e propensão de contratação, monta um problema de programação linear e calcula limites recomendados que maximizam o retorno esperado da carteira sob restrições de risco e capacidade.

O back-end atua como camada de orquestração: recebe dados e parâmetros, registra cenários, dispara execuções de otimização e disponibiliza resultados para consulta. O otimizador atua como motor matemático: transforma os dados em uma formulação linear, resolve o problema pelo método Simplex e aplica regras operacionais de pós-processamento.

**Sobre o diagrama:** A Figura 1 é um diagrama de arquitetura geral. Esse tipo de diagrama apresenta os principais blocos de uma solução e mostra como eles se relacionam sem entrar no detalhe interno de cada módulo. Neste projeto, ele ajuda a entender que o back-end não atua apenas como API HTTP: ele também coordena armazenamento, fila de mensagens, workers e motor de otimização. Como referência conceitual, o [C4 Model](https://c4model.com/) propõe representar arquiteturas em níveis de abstração, começando pela visão geral do sistema e aprofundando gradualmente em containers e componentes.

<div align="center">
  <p><sub>Figura 1 - Visão arquitetural geral da aplicação</sub></p>
  <img src="../assets/diagramas/arquitetura.png" alt="Arquitetura geral do back-end e otimizador" width="720">
  <p><sup>Fonte: Elaborado pelos autores (2026).</sup></p>
</div>

**Explicação do diagrama:** A figura mostra que o front-end concentra a interação com o usuário, enquanto o back-end recebe as solicitações e coordena os demais componentes. A API se conecta ao banco e ao storage para registrar datasets, cenários, execuções e resultados, mas delega tarefas demoradas para a fila de mensagens. Os workers consomem essas tarefas e acionam o motor de otimização, evitando que a requisição HTTP fique aberta durante o processamento. Dessa forma, a aplicação continua disponível para consultas de status, histórico e outras operações mesmo enquanto uma otimização está em execução.

## 3. Estrutura de pastas

A estrutura criada sob `apps` concentra as partes executáveis da solução.

```text
apps/
├── algoritmo_simplex/
│   ├── algoritmo_simplex.py
│   ├── funcao_objetivo.py
│   ├── solver_referencia.py
│   ├── test_funcao_objetivo.py
│   ├── test_simplex.py
│   ├── test_solver_referencia.py
│   ├── requirements.txt
│   ├── analise_modelo/
│   │   ├── analise_sensibilidade.py
│   │   ├── analise_sensibilidade_numeros.md
│   │   └── csv_teste.csv
│   └── notebooks/
│       └── ler_parquet.ipynb
│
├── backend/
│   ├── .dockerignore
│   ├── Dockerfile
│   ├── docker-compose.yml
│   ├── app/
│   │   ├── main.py
│   │   ├── core/
│   │   │   ├── broker.py
│   │   │   ├── celery_app.py
│   │   │   ├── config.py
│   │   │   ├── database.py
│   │   │   ├── events.py
│   │   │   ├── exceptions.py
│   │   │   ├── observability.py
│   │   │   └── security.py
│   │   ├── modules/
│   │   │   ├── simulacao/
│   │   │   ├── otimizador/
│   │   │   │   ├── clustering.py
│   │   │   │   ├── constraints.py
│   │   │   │   ├── consumers.py
│   │   │   │   ├── dantzig_wolfe.py
│   │   │   │   ├── dw_pipeline.py
│   │   │   │   ├── jobs.py
│   │   │   │   ├── models.py
│   │   │   │   ├── objective.py
│   │   │   │   ├── repository.py
│   │   │   │   ├── router.py
│   │   │   │   ├── schemas.py
│   │   │   │   ├── service.py
│   │   │   │   └── solver.py
│   │   │   └── resultados/
│   │   ├── shared/
│   │   │   ├── csv_parser.py
│   │   │   ├── enums.py
│   │   │   ├── money.py
│   │   │   └── pagination.py
│   │   └── workers/
│   │       ├── optimization_worker.py
│   │       ├── results_worker.py
│   │       └── export_worker.py
│   ├── .env.example
│   ├── docs/
│   │   ├── estrutura_backend.md
│   │   ├── modulo_simulacao.md
│   │   ├── modulo_otimizador.md
│   │   └── modulo_resultados.md
│   ├── tests/
│   │   ├── integration/
│   │   │   ├── base_ref_m1_v2_flow.py
│   │   │   ├── test_base_ref_m1_v2_flow.py
│   │   │   └── fixtures/
│   │   │       └── base_ref_M1_v2_amostra.csv
│   │   ├── simulacao/
│   │   ├── smoke_flow.py
│   │   ├── simulacao_flow.py
│   │   ├── results_flow.py
│   │   └── test_otimizador.py
│   ├── pyproject.toml
│   ├── uv.lock
│   └── README.md
│
└── frontend/
    ├── src/
    ├── package.json
    └── vite.config.ts
```

O back-end e o otimizador foram mantidos separados porque possuem ciclos de execução diferentes. A API precisa responder rapidamente ao usuário, enquanto o otimizador pode executar em segundo plano sobre bases maiores.

**Sobre os diagramas:** As Figuras 2 e 3 são diagramas de containers. Nesse tipo de representação, um container é uma unidade executável ou implantável da arquitetura, como uma aplicação web, API, banco de dados, fila ou serviço de processamento. A referência usada é o nível de containers do [C4 Model](https://c4model.com/), que ajuda a separar responsabilidades entre aplicações e serviços antes de entrar no detalhe dos componentes internos.

<div align="center">
  <p><sub>Figura 2 - Containers principais da solução</sub></p>
  <img src="../assets/diagramas/container1.png" alt="Containers principais da aplicação" width="720">
  <p><sup>Fonte: Elaborado pelos autores (2026).</sup></p>
</div>

<div align="center">
  <p><sub>Figura 3 - Containers com comunicação entre API, workers e otimizador</sub></p>
  <img src="../assets/diagramas/container2.png" alt="Containers e comunicação entre componentes" width="720">
  <p><sup>Fonte: Elaborado pelos autores (2026).</sup></p>
</div>

**Explicação dos diagramas:** A Figura 2 mostra os containers principais e suas responsabilidades: o front-end apresenta os fluxos de uso, o back-end recebe e organiza as solicitações, o otimizador concentra a lógica matemática, e os containers de infraestrutura sustentam banco, storage e mensageria. A Figura 3 complementa essa visão mostrando a comunicação entre esses blocos, principalmente o caminho assíncrono entre API, fila, workers e otimizador. Quando o usuário solicita uma otimização, a API registra a execução e publica uma tarefa, sem precisar resolver o problema imediatamente dentro da mesma chamada. O worker consome essa tarefa, executa o otimizador e devolve os resultados para persistência e consulta posterior.

## 4. Back-end implementado

O back-end foi implementado em FastAPI e organizado como uma aplicação modular. A aplicação principal está em `apps/backend/app/main.py`, configura CORS, inicializa o banco no startup, expõe o endpoint de saúde `GET /health` e registra os routers dos módulos `simulacao`, `otimizador` e `resultados`.

No estado atual, os três módulos principais já possuem rotas, schemas e regras de domínio implementadas. O módulo `simulacao` recebe e valida CSVs, cria cenários e expõe métricas agregadas. O módulo `otimizador` cria execuções assíncronas, aciona o solver e controla status. O módulo `resultados` consulta resultados individuais, gera comparações, distribuições, histórico, auditoria e exportações CSV/Excel.

Componentes já criados:

| Componente | Arquivo ou pasta | Responsabilidade |
|---|---|---|
| Aplicação FastAPI | `app/main.py` | Inicializa a API, configura CORS, registra o endpoint de saúde e inclui routers implementados. |
| Configuração | `app/core/config.py` | Centraliza variáveis de ambiente, storage, banco, CORS e Celery. |
| Banco de dados | `app/core/database.py` | Cria engine SQLAlchemy, sessão e `Base` declarativa. |
| Celery | `app/core/celery_app.py` | Configura filas, broker, backend de resultado e registro de tasks. |
| Broker/eventos | `app/core/broker.py` e `app/core/events.py` | Scaffold de broker e padronização de payloads de eventos. |
| Observabilidade | `app/core/observability.py` | Configuração inicial de logs. |
| Segurança | `app/core/security.py` | Ponto de extensão para autenticação/autorização. |
| Workers | `app/workers/*.py` | Tasks Celery de otimização, materialização de resultados e exportação. |
| Módulos de domínio | `app/modules/*` | Estrutura modular para simulação, otimizador e resultados. |
| Rotas de simulação | `app/modules/simulacao/router.py` | Endpoints HTTP de upload, validação, preview, cenários, resumo, comparação e distribuições de simulação. |
| Rotas de otimização | `app/modules/otimizador/router.py` | Endpoints HTTP de criação de run, status, detalhe, cancelamento e reprocessamento. |
| Rotas de resultados | `app/modules/resultados/router.py` | Endpoints HTTP de histórico, clientes, comparação, distribuições, exportações e auditoria. |
| Serviço de resultados | `app/modules/resultados/service.py` | Orquestra casos de uso, validações, agregações, exportações e auditoria. |
| Repositório de resultados | `app/modules/resultados/repository.py` | Concentra consultas e gravações SQLAlchemy do módulo. |
| Modelos de resultados | `app/modules/resultados/models.py` | Define tabelas de resultados individuais, exportações, auditoria e métricas materializadas. |
| Exportador | `app/modules/resultados/exporter.py` | Gera arquivos CSV e Excel a partir dos resultados persistidos. |
| Utilitários | `app/shared/*` | Funções comuns de CSV, dinheiro, paginação e enums. |
| Dockerização | `Dockerfile` e `docker-compose.yml` | Sobe API FastAPI, PostgreSQL, Redis e worker Celery em containers. |

### 4.1 Arquitetura interna do back-end

A arquitetura do back-end combina uma aplicação modular por domínio com camadas internas bem definidas. A separação principal é:

```text
Requisição HTTP
  -> router.py
    -> service.py
      -> repository.py
        -> models.py
          -> banco de dados

Task Celery
  -> workers/*.py
    -> modules/*/consumers.py
      -> service.py
        -> repository.py
```

Essa organização cria um monólito modular: a aplicação é implantada como um único back-end FastAPI, mas o código é separado por contexto de domínio. Cada módulo concentra os arquivos necessários ao seu próprio fluxo, evitando que regras de resultados, simulação e otimização fiquem misturadas.

No módulo `resultados`, o fluxo implementado funciona da seguinte forma:

1. O router recebe a chamada HTTP, valida parâmetros com FastAPI/Pydantic e injeta dependências como sessão de banco e usuário atual.
2. O service executa o caso de uso, como listar clientes, consultar detalhe, comparar limites, gerar distribuições, solicitar exportação ou materializar métricas.
3. O repository encapsula as consultas e gravações SQLAlchemy.
4. Os models definem o schema persistido em PostgreSQL.
5. Consumers e workers reutilizam a mesma camada de serviço para processamentos assíncronos, evitando duplicação de regra entre HTTP e Celery.

### 4.2 Design patterns utilizados

Os principais padrões e decisões arquiteturais usados no back-end são:

| Padrão ou decisão | Onde aparece | Finalidade |
|---|---|---|
| Monólito modular | `app/modules/simulacao`, `app/modules/otimizador`, `app/modules/resultados` | Separar o sistema por domínios sem aumentar a complexidade operacional com múltiplos serviços. |
| Layered Architecture | `router -> service -> repository -> models` | Separar entrada HTTP, regra de aplicação, persistência e modelo de dados. |
| Router/Controller | `modules/*/router.py` | Receber requisições, declarar rotas e delegar regra de negócio ao service. |
| Service Layer | `modules/resultados/service.py` | Concentrar casos de uso e regras de aplicação do módulo. |
| Repository Pattern | `modules/resultados/repository.py` | Isolar acesso ao banco e evitar SQL/ORM espalhado nos routers. |
| DTO/Schema Pattern | `modules/resultados/schemas.py` | Definir contratos de entrada e saída com Pydantic. |
| Dependency Injection | `Depends(get_db)` e `Depends(get_current_user_id)` | Injetar sessão de banco e identificação do usuário nas rotas. |
| Session-per-request | `app/core/database.py` | Abrir uma sessão SQLAlchemy por operação HTTP e fechar ao final do processamento. |
| Factory Function | `create_app()` em `app/main.py` | Centralizar a criação da aplicação FastAPI. |
| Configuração cacheada | `get_settings()` com `lru_cache` | Carregar variáveis de ambiente uma vez e reaproveitar a configuração. |
| Event-driven / Async Worker | `app/core/celery_app.py` e `app/workers/*.py` | Executar tarefas demoradas fora do ciclo da requisição HTTP. |
| Consumer Pattern | `modules/resultados/consumers.py` | Adaptar payloads assíncronos para chamadas da camada de serviço. |
| Fallback resiliente | `ResultsService.request_export()` | Tentar enfileirar exportação no Celery e executar inline se o broker estiver indisponível. |
| Audit Trail | `AuditLog` e `create_audit()` | Registrar ações relevantes para rastreabilidade. |

Esses padrões deixam o back-end pronto para evoluir sem deslocar responsabilidades. Como `simulacao`, `otimizador` e `resultados` seguem a mesma estrutura de router, service, repository, models e consumers, novas regras podem ser adicionadas sem concentrar lógica diretamente nos endpoints.

**Sobre os diagramas:** As Figuras 4 e 5 são diagramas de componentes. Esse tipo de diagrama aprofunda um container específico e mostra como suas partes internas se organizam, como rotas, serviços, repositórios, modelos, workers e utilitários. A referência conceitual é o nível de componentes do [C4 Model](https://c4model.com/), usado para mostrar a estrutura interna de uma aplicação sem chegar ao nível de classes ou funções específicas.

<div align="center">
  <p><sub>Figura 4 - Componentes do back-end por módulo</sub></p>
  <img src="../assets/diagramas/componentes1.png" alt="Componentes do back-end por módulo" width="720">
  <p><sup>Fonte: Elaborado pelos autores (2026).</sup></p>
</div>

<div align="center">
  <p><sub>Figura 5 - Detalhamento dos componentes internos</sub></p>
  <img src="../assets/diagramas/componente2.png" alt="Detalhamento dos componentes internos" width="720">
  <p><sup>Fonte: Elaborado pelos autores (2026).</sup></p>
</div>

**Explicação dos diagramas:** A Figura 4 mostra a divisão do back-end em módulos de domínio: simulação, otimizador e resultados. O módulo de simulação concentra recebimento de CSV, validação e criação de cenários; o módulo de otimizador controla execuções, status e integração com o motor matemático; e o módulo de resultados disponibiliza consultas, métricas, histórico e exportações. A Figura 5 detalha como cada módulo se organiza internamente, separando entrada HTTP, regras de aplicação e persistência. Essa organização reduz acoplamento e evita que regras de negócio fiquem concentradas diretamente nos routers.

## 5. Operações necessárias para o front-end

O front-end possui três fluxos principais: simulador, comparação e histórico. Para atender esses fluxos, o back-end foi desenhado com operações de upload/validação, criação de cenário, execução assíncrona, consulta de resultados, comparação, auditoria e exportação.

No estado atual do código, o endpoint de saúde e as operações dos módulos `simulacao`, `otimizador` e `resultados` estão implementados e documentados no Swagger/OpenAPI.

### 5.1 Operações implementadas

| Método | Rota | Status | Uso |
|---|---|---|---|
| `GET` | `/health` | Implementado e testado | Verifica se a API está online e se a aplicação FastAPI inicializa. |
| `POST` | `/simulacoes/datasets/upload` | Implementado e testado | Recebe CSV de clientes e persiste o dataset validado. |
| `GET` | `/simulacoes/datasets/{dataset_id}/preview` | Implementado e testado | Retorna amostra paginada dos dados importados. |
| `GET` | `/simulacoes/datasets/{dataset_id}/validation` | Implementado e testado | Consulta erros e avisos da validação do dataset. |
| `POST` | `/simulacoes/cenarios` | Implementado e testado | Cria cenário com parâmetros econômicos e de risco. |
| `GET` | `/simulacoes/cenarios/{scenario_id}` | Implementado e testado | Recupera parâmetros de um cenário salvo. |
| `GET` | `/simulacoes/{run_id}/summary` | Implementado e testado | Retorna cards consolidados da execução. |
| `GET` | `/simulacoes/{run_id}/comparison` | Implementado e testado | Compara baseline e resultado otimizado. |
| `GET` | `/simulacoes/{run_id}/distributions` | Implementado e testado | Agrega resultados por renda, risco, safra ou decisão. |
| `GET` | `/simulacoes/{run_id}/risk-return-curve` | Implementado e testado | Retorna curva risco-retorno por decil. |
| `GET` | `/simulacoes/{run_id}/cluster-impact` | Implementado e testado | Retorna impacto por cluster/decil. |
| `POST` | `/otimizacoes` | Implementado e testado | Cria execução assíncrona de otimização. |
| `GET` | `/otimizacoes/{run_id}` | Implementado e testado | Consulta metadados da execução. |
| `GET` | `/otimizacoes/{run_id}/status` | Implementado e testado | Consulta status da execução. |
| `POST` | `/otimizacoes/{run_id}/cancel` | Implementado e testado | Cancela execução em andamento ou bloqueia runs finalizados. |
| `POST` | `/otimizacoes/{run_id}/retry` | Implementado e testado | Reprocessa execução com falha ou bloqueia runs finalizados. |
| `GET` | `/resultados/historico` | Implementado e testado | Lista execuções anteriores. |
| `GET` | `/resultados/historico/{run_id}` | Implementado e testado | Retorna metadados de uma execução específica. |
| `GET` | `/resultados/auditoria` | Implementado e testado | Lista eventos auditáveis, com filtro opcional por `run_id`. |
| `GET` | `/resultados/exports/{export_id}` | Implementado e testado | Consulta uma exportação diretamente pelo identificador. |
| `GET` | `/resultados/{run_id}/clientes` | Implementado e testado | Lista resultados individuais com filtros e paginação. |
| `GET` | `/resultados/{run_id}/clientes/{token}` | Implementado e testado | Consulta detalhe auditável de um cliente. |
| `POST` | `/resultados/{run_id}/exports` | Implementado e testado | Solicita exportação CSV ou Excel e registra auditoria. |
| `GET` | `/resultados/{run_id}/exports/{export_id}` | Implementado e testado | Consulta status da exportação dentro de uma execução. |

Resposta esperada de `GET /health`:

```json
{
  "status": "ok"
}
```

### 5.2 Contrato de simulação

| Método | Rota | Módulo | Uso pelo front-end |
|---|---|---|---|
| `POST` | `/simulacoes/datasets/upload` | `simulacao` | Receber CSV de clientes. |
| `GET` | `/simulacoes/datasets/{dataset_id}/preview` | `simulacao` | Exibir amostra dos dados importados. |
| `GET` | `/simulacoes/datasets/{dataset_id}/validation` | `simulacao` | Consultar erros e avisos da validação. |
| `POST` | `/simulacoes/cenarios` | `simulacao` | Criar cenário com LGD, taxa de uso, limites e tolerâncias. |
| `GET` | `/simulacoes/cenarios/{scenario_id}` | `simulacao` | Recuperar parâmetros de um cenário salvo. |
| `GET` | `/simulacoes/{run_id}/summary` | `simulacao` | Consultar resumo consolidado da execução. |
| `GET` | `/simulacoes/{run_id}/comparison` | `simulacao` | Comparar baseline e cenário otimizado. |
| `GET` | `/simulacoes/{run_id}/distributions` | `simulacao` | Agregar resultados por renda, risco, safra ou decisão. |
| `GET` | `/simulacoes/{run_id}/risk-return-curve` | `simulacao` | Exibir curva risco-retorno por decis de risco. |
| `GET` | `/simulacoes/{run_id}/cluster-impact` | `simulacao` | Exibir impacto por cluster/decil. |

### 5.3 Contrato de otimização

| Método | Rota | Módulo | Uso pelo front-end |
|---|---|---|---|
| `POST` | `/otimizacoes` | `otimizador` | Criar uma execução assíncrona de otimização a partir de um cenário. |
| `GET` | `/otimizacoes/{run_id}` | `otimizador` | Consultar metadados da execução. |
| `GET` | `/otimizacoes/{run_id}/status` | `otimizador` | Atualizar tela de progresso sem bloquear a interface. |
| `POST` | `/otimizacoes/{run_id}/cancel` | `otimizador` | Cancelar uma execução em andamento. |
| `POST` | `/otimizacoes/{run_id}/retry` | `otimizador` | Reexecutar uma otimização que falhou. |

### 5.4 Contrato de resultados

O módulo `resultados` já implementa o contrato necessário para as telas de comparação e histórico:

| Capacidade | Implementação |
|---|---|
| Listagem paginada | `GET /resultados/{run_id}/clientes`, com `page` e `page_size`. |
| Filtros de clientes | `search`, `decil_risco`, `perfil_risco`, `variacao`, `safra`, score, PD e renda. |
| Detalhe auditável | `GET /resultados/{run_id}/clientes/{token}` grava evento `CLIENT_DETAIL_VIEWED`. |
| Histórico | `GET /resultados/historico` e `GET /resultados/historico/{run_id}`. |
| Exportação | `POST /resultados/{run_id}/exports` cria job e dispara Celery ou fallback inline. |
| Auditoria | `GET /resultados/auditoria` retorna eventos persistidos em `audit_logs`. |

**Sobre os diagramas:** As Figuras 6, 7 e 8 são diagramas de fluxo. Esse tipo de diagrama representa uma sequência de etapas, decisões ou operações dentro de um processo, facilitando a leitura do caminho percorrido pelo usuário e pelo sistema.

<div align="center">
  <p><sub>Figura 6 - Fluxo de uso esperado pelo sistema</sub></p>
  <img src="../assets/diagramas/fluxo_sistema1.png" alt="Fluxo de uso esperado pelo sistema" width="680">
  <p><sup>Fonte: Elaborado pelos autores (2026).</sup></p>
</div>

<div align="center">
  <p><sub>Figura 7 - Fluxo de execução de simulação e otimização</sub></p>
  <img src="../assets/diagramas/fluxo_sistema2.png" alt="Fluxo de execução de simulação e otimização" width="620">
  <p><sup>Fonte: Elaborado pelos autores (2026).</sup></p>
</div>

<div align="center">
  <p><sub>Figura 8 - Fluxo de consulta e análise de resultados</sub></p>
  <img src="../assets/diagramas/fluxo_sistema3.png" alt="Fluxo de consulta e análise de resultados" width="680">
  <p><sup>Fonte: Elaborado pelos autores (2026).</sup></p>
</div>

**Explicação dos diagramas:** A Figura 6 apresenta o fluxo geral do usuário, começando pelo envio da base de clientes e passando pela configuração do cenário, solicitação da otimização e análise dos resultados. A Figura 7 aprofunda o momento de execução, mostrando que o dataset precisa ser validado, associado a parâmetros e transformado em uma run antes de chegar ao otimizador. A Figura 8 representa a etapa posterior à execução, quando os resultados já estão disponíveis para análise individual, comparação de estratégias, consulta de métricas e exportação. Em conjunto, esses diagramas demonstram que o front-end depende de operações de upload, validação, criação de cenário, execução assíncrona e consulta de resultados para funcionar de ponta a ponta.

## 6. Integração assíncrona

A execução do otimizador pode ser mais custosa que uma requisição HTTP comum. Por isso, a arquitetura adotada separa a criação da execução da execução matemática em si.

O fluxo esperado é:

1. O front-end solicita uma otimização.
2. O back-end valida o cenário e cria uma `optimization_run`.
3. O back-end publica um evento ou task em fila.
4. Um worker consome o evento.
5. O worker executa o otimizador.
6. Os resultados são persistidos.
7. O front-end acompanha a execução por consulta de status.

No código atual, essa decisão está implementada com Celery e usada pelos fluxos de otimização, materialização de resultados e exportação:

- `app/core/celery_app.py` cria a aplicação Celery e registra as tasks;
- a fila `optimization` executa `process_simulation_requested`, que carrega dataset e cenário, roda o solver e persiste resultados individuais;
- a fila `results` executa `materialize_simulation_completed`, que chama o consumer de resultados e grava métricas materializadas;
- a fila `exports` executa `process_export_requested`, que gera CSV ou Excel e atualiza o status da exportação;
- `ResultsService.request_export()` tenta publicar a tarefa no Celery e possui fallback inline para ambientes sem broker disponível;
- `tests/smoke_flow.py` valida que a API e o registro de tasks inicializam corretamente;
- `tests/results_flow.py` valida endpoints do módulo `resultados`, auditoria e exportação CSV;
- `tests/integration/base_ref_m1_v2_flow.py` valida o fluxo completo com CSV real.

**Sobre os diagramas:** As Figuras 9 e 10 representam a arquitetura orientada a eventos e o processamento assíncrono por workers. Em arquiteturas desse tipo, partes do sistema se comunicam por eventos, reduzindo acoplamento entre quem solicita uma ação e quem executa o processamento. Como referência, a AWS descreve arquitetura orientada a eventos como um estilo em que sistemas trabalham em conjunto emitindo e respondendo a eventos: [AWS EventBridge Events Reference](https://docs.aws.amazon.com/eventbridge/latest/ref/welcome.html).

<div align="center">
  <p><sub>Figura 9 - Eventos da arquitetura assíncrona</sub></p>
  <img src="../assets/diagramas/event1.png" alt="Eventos da arquitetura assíncrona" width="720">
  <p><sup>Fonte: Elaborado pelos autores (2026).</sup></p>
</div>

<div align="center">
  <p><sub>Figura 10 - Processamento assíncrono por workers</sub></p>
  <img src="../assets/diagramas/event2.png" alt="Processamento assíncrono por workers" width="720">
  <p><sup>Fonte: Elaborado pelos autores (2026).</sup></p>
</div>

**Explicação dos diagramas:** A Figura 9 mostra os eventos principais do ciclo assíncrono, como solicitação de simulação, início do processamento, conclusão, falha e exportação. Esses eventos permitem atualizar o status da execução e informar o front-end sem manter uma requisição longa aberta. A Figura 10 detalha como as filas separam responsabilidades: otimização, materialização de resultados e exportação podem ser processadas por workers distintos. Essa separação torna a aplicação mais resiliente, porque uma tarefa lenta de exportação, por exemplo, não precisa bloquear novas consultas ou novas simulações. Também permite escalar workers por tipo de carga, priorizando a fila mais crítica em cada momento.

## 7. Fluxo de dados

O fluxo de dados da solução parte de um CSV de clientes e termina em resultados individuais e métricas agregadas.

```text
CSV de clientes
  -> validação de colunas e tipos
  -> criação do dataset
  -> criação do cenário
  -> montagem do modelo linear
  -> execução do Simplex
  -> pós-processamento dos limites
  -> persistência/exportação dos resultados
```

As colunas obrigatórias do CSV são:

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

**Sobre o diagrama:** A Figura 11 é um diagrama de fluxo de dados. Esse tipo de diagrama mostra como as informações entram no sistema, por quais processos passam, quais transformações sofrem e quais saídas são geradas. Como referência, a IBM descreve o Data Flow Diagram como uma representação visual de como os dados se movem por um sistema ou processo: [What is a Data Flow Diagram?](https://www.ibm.com/think/topics/data-flow-diagram).

<div align="center">
  <p><sub>Figura 11 - Fluxo de dados da aplicação</sub></p>
  <img src="../assets/diagramas/fluxo_dados.png" alt="Fluxo de dados da aplicação" width="760">
  <p><sup>Fonte: Elaborado pelos autores (2026).</sup></p>
</div>

**Explicação do diagrama:** O fluxo começa com o upload do CSV, que representa a entrada bruta da aplicação. Depois, os dados passam por validação para garantir colunas obrigatórias, tipos numéricos e consistência mínima para execução. Na etapa de normalização, variáveis como propensão de contratação e campos monetários são preparadas para uso no modelo. A criação do cenário associa esses dados aos parâmetros escolhidos pelo usuário, como LGD, taxa de uso e limites operacionais. Após a otimização, os resultados são separados entre limites individuais, métricas agregadas e saídas para visualização ou exportação.

## 8. Otimizador implementado

O otimizador está implementado em `apps/backend/app/modules/otimizador`. O fluxo REST da aplicação (`POST /otimizacoes`) resolve o problema com o algoritmo clássico exato: Decomposição de Dantzig-Wolfe com Simplex (`dw_pipeline.run_dw_solver`). O mesmo pipeline DW também atende o caminho de execução em lote (Parquet) para grande volume. O solver MVP determinístico (`run_solver`, heurística gulosa) foi mantido apenas como baseline de comparação e não é mais o caminho do usuário. Tudo é implementado sem bibliotecas prontas de otimização (apenas numpy para operações vetorizadas e álgebra de matrizes).

Arquivos principais:

| Arquivo | Responsabilidade |
|---|---|
| `apps/backend/app/modules/otimizador/solver.py` | Implementa o algoritmo Simplex completo (`simplex_mestre`) com tableau, pivotação Gauss-Jordan e extração de preços duais, usado pelo PL mestre do DW; e o solver MVP determinístico (`run_solver`), heurística gulosa mantida como baseline de comparação (não é mais o fluxo REST). |
| `apps/backend/app/modules/otimizador/dantzig_wolfe.py` | Executa a geração de colunas de Dantzig-Wolfe: em cada iteração resolve o subproblema de precificação de forma vetorizada (O(N) com numpy), gera uma proposta de carteira e entrega ao Simplex mestre até convergência (tipicamente 2–10 iterações). |
| `apps/backend/app/modules/otimizador/dw_pipeline.py` | Liga o otimizador exato ao fluxo REST. `run_dw_solver` monta o LP a partir das linhas do dataset (respeitando LGD, taxa de uso e teto do cenário), executa o DW + Simplex com o laço de controle de inadimplência física (compartilhado com o caminho batch) e devolve os resultados por cliente. Quando não há histórico de inadimplência utilizável, a restrição financeira (R3) fica não-vinculante para não zerar a carteira. |
| `apps/backend/app/modules/otimizador/objective.py` | Calcula os coeficientes `c_i = P_contrato_i × (T × u × r_ic − PD_i × LGD)` de forma vetorizada (`calcular_c`) para o pipeline DW e de forma escalar (`objective_coefficient`) para o solver MVP. |
| `apps/backend/app/modules/otimizador/constraints.py` | Define todas as restrições do LP: máscara de elegibilidade, tetos individuais com multiplicador de risco por faixa de PD, baselines históricos de inadimplência física e financeira, pós-processamento discreto (múltiplo de R$ 50, piso de R$ 200) e cálculo de inadimplência física pós-processamento. |
| `apps/backend/app/modules/otimizador/clustering.py` | Atribui IDs de cluster a cada cliente elegível combinando bins de score interno (10 bins), renda estimada (5 bins por quantis) e faixa etária, para o relatório agregado por segmento. Não interfere na otimização. |
| `apps/backend/app/modules/otimizador/router.py` | Cinco rotas HTTP: `POST /otimizacoes` (cria e enfileira), `GET /otimizacoes/{run_id}` (metadados), `GET /otimizacoes/{run_id}/status` (progresso), `POST /otimizacoes/{run_id}/cancel` e `POST /otimizacoes/{run_id}/retry`. |
| `apps/backend/app/modules/otimizador/service.py` | Orquestra o fluxo: valida o cenário, cria o `OptimizationRun`, publica a task Celery via `jobs.py`, executa o otimizador exato (`run_dw_solver`) no consumer e aciona a materialização de resultados ao concluir. |
| `apps/backend/app/modules/otimizador/consumers.py` | Adapta o payload assíncrono recebido do worker Celery para chamadas da camada de serviço, abrindo e fechando a sessão de banco. |
| `apps/backend/app/modules/otimizador/jobs.py` | Publica a task `process_simulation_requested` na fila Celery `optimization`. |
| `apps/backend/app/modules/otimizador/models.py` | Modelos SQLAlchemy: `OptimizationRun`, `OptimizationError`, `OptimizationLog`, `EventMessage` e `DeadLetterEvent`. |
| `apps/backend/app/modules/otimizador/schemas.py` | Contratos Pydantic de entrada e saída das rotas HTTP do módulo. |
| `apps/backend/app/modules/otimizador/repository.py` | Encapsula consultas e gravações SQLAlchemy: criação de run, atualização de status, marcação de conclusão e falha. |
| `apps/backend/tests/test_otimizador.py` | Suíte de testes unitários e de performance com pytest cobrindo Simplex, DW, restrições, função objetivo e clustering. |

### 8.1 Natureza do problema

Para cada cliente `i`, o modelo decide:

```text
L_i = limite de crédito a conceder ao cliente i
```

O objetivo é maximizar a rentabilidade líquida esperada da carteira. A formulação usa:

- `pd_produto`: probabilidade de inadimplência no produto;
- `score_propensao_contrato`: propensão relativa de contratação, normalizada por min-max global sobre todo o dataset;
- `delta_capacidade_pagamento`: capacidade líquida de pagamento (define o teto individual por cliente);
- `flag_filtros`: restrição de elegibilidade de negócio;
- `over30mob3` e `limite_ofertado`: dados históricos para calcular os baselines de inadimplência;
- `LGD`, taxa de uso, taxa de interchange e horizonte de 22 meses: parâmetros econômicos fixados pelo parceiro.

### 8.2 Função objetivo

A função objetivo implementada em `objective.py` é:

```text
max Z = Σ L_i × c_i
```

onde:

```text
c_i = P_contrato_i × (T × u × r_ic − PD_i × LGD)
```

| Símbolo | Parâmetro no código | Valor padrão |
|---|---|---|
| `T` | `TEMPO_MEDIO_MESES` | `22` |
| `u` | `TAXA_UTILIZACAO` | `0.75` |
| `r_ic` | `TAXA_INTERCAMBIO` | `0.0175` |
| `LGD` | `LGD` | `0.80` |
| `P_contrato_i` | normalização min-max de `score_propensao_contrato` | calculado sobre todo o dataset |

Com os parâmetros padrão:

```text
T × u × r_ic = 22 × 0,75 × 0,0175 = 0,28875
```

Clientes com `PD_i` acima do limiar de rentabilidade (≈ 36,1%) recebem coeficiente negativo e tendem a ter limite zero na solução ótima.

### 8.3 Restrições do modelo

As restrições implementadas em `constraints.py` são:

| Restrição | Forma implementada | Finalidade |
|---|---|---|
| Elegibilidade | `flag_filtros == 0` e `delta_cap > 0` | Exclui clientes com restrição de negócio ou sem capacidade de pagamento. |
| Teto individual | `L_i ≤ min(delta_cap_i × mult_risco(PD_i), R$ 25.000)` | Limita a exposição por cliente conforme faixa de risco. |
| Inadimplência financeira | `Σ (ρ × PD_i − base_inad_fin) × L_i ≤ 0` | Mantém o risco financeiro ponderado por volume abaixo do histórico. |
| Inadimplência física | `ρ × média(PD_i \| aprovados) ≤ base_inad_fisica` | Verificada após pós-processamento; se violada, aperta a restrição financeira e re-resolve. |
| Não negatividade | `L_i ≥ 0` | Condição padrão do LP. |

O multiplicador de risco aplicado ao teto individual é:

```text
PD ≤ 0,30  →  multiplicador = 3×  (baixo risco)
PD ≤ 0,45  →  multiplicador = 2×  (médio risco)
PD > 0,45  →  multiplicador = 1×  (alto risco)
```

### 8.4 Pós-processamento

Após o LP contínuo ser resolvido, `pos_processar_limites` em `constraints.py` aplica:

- clipa valores negativos a zero por segurança numérica;
- arredonda para o múltiplo de R$ 50 imediatamente inferior;
- zera limites abaixo do piso operacional de R$ 200.

O arredondamento é sempre para baixo para garantir que os tetos individuais e o orçamento de volume permaneçam satisfeitos após a discretização. Se a inadimplência física calculada por `calcular_inadimplencia_fisica` exceder o baseline histórico, o solver aperta gradualmente o baseline financeiro e re-resolve, preservando a linearidade do problema.

### 8.5 Algoritmo clássico exato: Dantzig-Wolfe com Simplex

O algoritmo principal é a **Decomposição de Dantzig-Wolfe** com geração de colunas, usando o **Simplex** como solver do PL mestre. Ambos implementados sem bibliotecas de otimização prontas — apenas numpy para operações vetorizadas e inversão de matrizes.

**Por que Dantzig-Wolfe?**

O LP original tem uma variável `L_i` por cliente. Para 1 milhão de clientes, um tableau direto teria ~1M × 1M células. A decomposição trabalha com "propostas de carteira" (`λ_p`), onde cada proposta define quais clientes incluir e quanto conceder. O PL mestre tem apenas 3 restrições (volume, risco financeiro e convexidade) e P variáveis (P = número de iterações realizadas, tipicamente 2–10).

**Fluxo de execução em `dantzig_wolfe.py` e `solver.py`:**

1. inicializar com proposta vazia (nenhum cliente incluído);
2. resolver o PL mestre com `simplex_mestre`, extraindo preços duais (π_vol, π_risco, σ);
3. subproblema de precificação vetorizado O(N): `rc_i = c_i − π_vol − π_risco × coef_risco_i`;
4. incluir clientes com `rc_i > 0` na nova proposta;
5. se custo reduzido da proposta `≤ ε` → convergiu;
6. caso contrário, adicionar proposta ao mestre e repetir;
7. recuperar solução primal como combinação convexa das propostas geradas.

**Funções principais:**

| Função | Arquivo | Papel |
|---|---|---|
| `simplex_mestre(A, b, c)` | `solver.py` | Resolve o PL mestre pelo tableau Simplex com extração de preços duais. |
| `resolver(c, u, coef_risco, volume_max)` | `dantzig_wolfe.py` | Orquestra a geração de colunas DW e retorna a alocação ótima contínua. |
| `calcular_c(pd, score, score_min, score_max)` | `objective.py` | Calcula os coeficientes objetivo vetorizados para N clientes. |
| `calcular_mascara_elegivel(flag, delta_cap)` | `constraints.py` | Filtra clientes elegíveis por máscara booleana. |
| `calcular_limites_superiores(delta_cap, pd)` | `constraints.py` | Calcula tetos individuais com multiplicador de risco. |
| `calcular_bases(flag_contrato, over30, limite)` | `constraints.py` | Calcula baselines históricos de inadimplência física e financeira. |
| `pos_processar_limites(l_continuo)` | `constraints.py` | Discretiza limites contínuos para múltiplos de R$ 50 com piso de R$ 200. |
| `calcular_inadimplencia_fisica(pd, l_final, rho)` | `constraints.py` | Verifica a taxa de inadimplência física esperada pós-processamento. |
| `run_dw_solver(dataset_rows, parameters)` | `dw_pipeline.py` | Otimizador exato (DW + Simplex) usado pelo fluxo REST API; devolve os resultados por cliente. |
| `executar_dw_com_controle_fisico(...)` | `dw_pipeline.py` | Laço externo que re-resolve o DW apertando a restrição financeira até a inadimplência física ficar dentro do histórico. |
| `run_solver(dataset_rows, parameters)` | `solver.py` | Solver MVP guloso, mantido como baseline de comparação (não é mais o fluxo REST). |

**Sobre os diagramas:** As Figuras 12 e 13 são diagramas de fluxo de otimização. Eles representam as etapas internas do motor matemático, desde a preparação dos dados até a montagem do modelo linear, execução do algoritmo, validação e pós-processamento. Como referência para o tipo de representação, a ASQ descreve fluxogramas como diagramas de etapas sequenciais de um processo; para o método usado no otimizador, a Britannica define o Simplex como uma técnica de programação linear para resolver problemas com função objetivo e restrições lineares.

<div align="center">
  <p><sub>Figura 12 - Fluxo matemático do otimizador</sub></p>
  <img src="../assets/diagramas/otimizacao1.png" alt="Fluxo matemático do otimizador" width="620">
  <p><sup>Fonte: Elaborado pelos autores (2026).</sup></p>
</div>

<div align="center">
  <p><sub>Figura 13 - Montagem do modelo e validação do resultado</sub></p>
  <img src="../assets/diagramas/otimizacao2.png" alt="Montagem do modelo e validação do resultado" width="760">
  <p><sup>Fonte: Elaborado pelos autores (2026).</sup></p>
</div>

**Explicação dos diagramas:** A Figura 12 mostra o fluxo lógico do otimizador: filtragem de clientes elegíveis, cálculo vetorizado dos coeficientes da função objetivo, geração de colunas de Dantzig-Wolfe, resolução do PL mestre pelo Simplex e pós-processamento dos limites. Cada iteração DW adiciona uma proposta de carteira ao mestre até a convergência. A Figura 13 complementa essa visão mostrando como os parâmetros de entrada alimentam o modelo linear e como os resultados passam por validações antes de serem aceitos. A solução contínua obtida pelo DW é discretizada para múltiplos de R$ 50, verificada contra os baselines de inadimplência e, se necessário, o ciclo é repetido com restrição financeira mais apertada. O resultado final é um conjunto de limites recomendados por cliente, disponível para consulta, comparação e exportação pelo front-end.

## 9. Estado atual da integração back-end/otimizador

A integração entre o back-end FastAPI e o motor matemático está conectada de ponta a ponta para o fluxo REST API: o usuário envia o CSV, cria um cenário, solicita uma otimização, acompanha o status e consulta os resultados materializados.

Estado atual:

| Parte | Estado | Observação |
|---|---|---|
| API FastAPI | Implementada | Inicializa, configura CORS, cria tabelas e registra os routers de simulação, otimizador e resultados. |
| Módulo `resultados` | Implementado | Consulta resultados, compara estratégias, gera distribuições, exporta arquivos e registra auditoria. |
| Módulo `simulacao` | Implementado | Upload, validação de dataset, preview, cenários e métricas de simulação. |
| Módulo `otimizador` | Implementado | Router com 5 rotas, service, repository, models, schemas, consumers, solver (Simplex + MVP), Dantzig-Wolfe, constraints, objective, clustering e jobs. |
| Worker de otimização | Implementado | A task `workers.optimization.process_simulation_requested` roteia para dois caminhos, ambos executando o otimizador exato (DW + Simplex): DW via Parquet (grande volume) e DW via banco (`run_dw_solver`, fluxo REST). |
| Worker de resultados | Implementado | Materializa métricas com base nos resultados persistidos. |
| Worker de exportação | Implementado | Gera CSV ou Excel a partir dos resultados persistidos. |
| Otimizador Simplex standalone | Implementado | O motor em `apps/algoritmo_simplex` executa manualmente por script e possui suíte própria de 47 testes unitários. |

O fluxo de integração entre API e otimizador está implementado de ponta a ponta. Quando o front-end chama `POST /otimizacoes`, o service cria o `OptimizationRun`, enfileira a task `process_simulation_requested` via Celery, e o worker carrega os dados do banco, executa o otimizador exato (Dantzig-Wolfe + Simplex via `run_dw_solver`), persiste os resultados em `optimization_client_results` e aciona a materialização de métricas. Para execuções diretas de grande volume, o worker aceita também um payload com `file_path` e executa a Decomposição de Dantzig-Wolfe sobre o arquivo Parquet, retornando métricas de carteira sem gravar resultados individuais no banco.

## 10. Testes realizados

Os testes do back-end foram organizados em três níveis: testes unitários dos módulos, scripts de fluxo executáveis diretamente e teste de integração com CSV real. A suíte principal roda com `pytest`, enquanto os scripts de fluxo também podem ser executados isoladamente para validar cenários de ponta a ponta.

### 10.1 Como executar os testes do back-end

Na raiz do projeto, execute:

```bash
cd apps/backend
uv sync
uv run --with pytest python -m pytest tests
```

Para rodar o teste de integração completo com o CSV real:

```bash
cd apps/backend
uv run python tests/integration/base_ref_m1_v2_flow.py
```

Para validar compilação dos módulos Python:

```bash
cd apps/backend
uv run python -m compileall app tests
```

Testes e fluxos individuais úteis durante desenvolvimento:

```bash
cd apps/backend
uv run python tests/smoke_flow.py
uv run python tests/simulacao_flow.py
uv run python tests/results_flow.py
uv run --with pytest python -m pytest tests/test_otimizador.py -v
uv run --with pytest python -m pytest tests/integration/test_base_ref_m1_v2_flow.py -q
```

### 10.2 Validação Docker e Swagger

Também foi validada a execução containerizada do back-end com Docker Compose. A stack sobe quatro serviços:

- `backend`, executando FastAPI com Uvicorn;
- `postgres`, banco PostgreSQL usado pela aplicação;
- `redis`, broker e backend de resultado do Celery;
- `celery-worker`, worker Celery consumindo as filas `optimization`, `results`, `exports` e `default`.

Comandos de validação:

```bash
cd apps/backend
docker compose up -d --build
curl http://localhost:8000/health
curl http://localhost:8000/docs
curl http://localhost:8000/openapi.json
docker compose ps
docker compose logs --tail=80 celery-worker
```

Resultado esperado para a API:

```json
{"status":"ok"}
```

A documentação interativa fica disponível em:

```text
http://localhost:8000/docs
```

O OpenAPI foi validado com 25 operações HTTP documentadas com `summary` e `description`.

### 10.3 Teste de integração com CSV real

Foi criado o teste `apps/backend/tests/integration/base_ref_m1_v2_flow.py`, usando como fixture o arquivo `apps/backend/tests/integration/fixtures/base_ref_M1_v2_amostra.csv`.

O teste usa banco SQLite temporário, storage temporário e broker Celery em memória. Dessa forma, ele valida o fluxo completo sem depender de estado prévio do PostgreSQL ou do Redis.

O fluxo cobre:

- `GET /health`;
- `GET /docs` e `GET /openapi.json`;
- upload do CSV em `POST /simulacoes/datasets/upload`;
- validação e preview do dataset;
- criação e consulta de cenário;
- criação da otimização em `POST /otimizacoes`;
- execução da task `workers.optimization.process_simulation_requested`;
- consulta de status e metadados da otimização;
- telas de simulação: resumo, comparação, distribuições, curva risco-retorno e impacto por cluster;
- telas de resultados: clientes paginados, detalhe de cliente, histórico e auditoria;
- exportação CSV e consulta da exportação por run e por ID;
- regras de guarda para `cancel` e `retry` em run já concluído.

Resultado obtido com `base_ref_M1_v2_amostra.csv`:

| Métrica | Valor validado |
|---|---:|
| Linhas do arquivo | 1001, sendo 1000 registros de dados |
| Status do dataset | `VALID` |
| Erros de validação | `0` |
| Avisos de validação | `0` |
| Solver | `dantzig_wolfe_simplex` |
| Clientes processados | `1000` |
| Público elegível | `151` |
| Limite otimizado total | `846600.0` |
| Receita projetada | `244455.75` |
| Perda esperada | `147416.36` |
| Rentabilidade esperada / objetivo | `97039.39` |
| Exportação CSV | `COMPLETED` |

Saída esperada do script:

```text
base_ref_m1_v2 integration ok: dataset, scenario, optimization, simulation views, results views, guards and csv export
```

### 10.4 Relatório consolidado de testes

Última execução registrada: 27/05/2026.

| Validação | Comando | Resultado |
|---|---|---|
| Suíte principal do back-end | `uv run --with pytest python -m pytest tests` | `229 passed`, com warnings de depreciação do `FastAPI on_event` e `datetime.utcnow`. |
| Integração com CSV real | `uv run python tests/integration/base_ref_m1_v2_flow.py` | Passou. Dataset válido, otimização concluída, views e exportação funcionando. |
| Wrapper pytest da integração | `uv run --with pytest python -m pytest tests/integration/test_base_ref_m1_v2_flow.py -q` | `1 passed`. |
| Compilação Python | `uv run python -m compileall app tests` | Passou sem erro de sintaxe. |
| Smoke do back-end | `uv run python tests/smoke_flow.py` | Passou: health endpoint e registro de tasks Celery. |
| Fluxo de simulação | `uv run python tests/simulacao_flow.py` | Passou: upload, validação, cenário e endpoints de simulação. |
| Fluxo de resultados | `uv run python tests/results_flow.py` | Passou: endpoints, auditoria e exportação CSV. |
| Docker Compose | `docker compose up -d --build` | Passou: API, PostgreSQL, Redis e worker Celery iniciados. |
| Swagger/OpenAPI | `curl http://localhost:8000/docs` e `curl http://localhost:8000/openapi.json` | Passou: documentação acessível e 25 operações documentadas. |

### 10.5 Cobertura por módulo

| Módulo | Testes executados | Cobertura funcional validada |
|---|---|---|
| `simulacao` | `tests/simulacao/*`, `tests/simulacao_flow.py`, integração CSV real | Parser CSV, validação de colunas e tipos, criação de dataset, preview, cenário, métricas e views agregadas. |
| `otimizador` | `tests/test_otimizador.py`, integração CSV real | Simplex, Dantzig-Wolfe, função objetivo, restrições, pós-processamento, clustering, criação de run, status e conclusão da otimização. |
| `resultados` | `tests/results_flow.py`, integração CSV real | Listagem, detalhe auditável, comparação, distribuições, histórico, auditoria e exportação CSV. |
| `core/workers` | `tests/smoke_flow.py`, integração CSV real, Docker Compose | Inicialização FastAPI, tasks Celery, filas, execução do worker de otimização, materialização e exportação. |

### 10.6 Otimizador standalone

O otimizador standalone possui uma suíte automatizada com 47 testes unitários.

Comando:

```bash
python3 -m unittest discover apps/algoritmo_simplex
```

Resultado esperado:

```text
Ran 47 tests
OK
```

A suíte cobre:

- cálculo dos coeficientes da função objetivo;
- normalização de `score_propensao_contrato`;
- montagem do tableau;
- escolha de coluna e linha pivô;
- pivoteamento;
- extração da solução;
- problemas lineares com ótimos conhecidos;
- baselines históricos de inadimplência;
- restrição de inadimplência financeira;
- controle de inadimplência física;
- comparação com solver de referência.

## 11. Procedimento para executar a aplicação

### 11.1 Pré-requisitos

- Docker e Docker Compose para executar a stack containerizada;
- Python 3.9 ou superior e `uv`, caso o back-end seja executado localmente fora do Docker;
- Node.js e npm para o front-end;
- Redis e PostgreSQL locais apenas se a execução for feita sem Docker Compose.

### 11.2 Executar o back-end com Docker Compose

O modo recomendado para executar o back-end é com Docker Compose, pois ele sobe a API, o banco, o Redis e o worker Celery juntos.

```bash
cd apps/backend
docker compose up -d --build
```

Serviços iniciados:

| Serviço | Papel | Porta |
|---|---|---|
| `backend` | API FastAPI com Uvicorn | `8000` |
| `postgres` | Banco PostgreSQL da aplicação | `5432` |
| `redis` | Broker/backend de resultado do Celery | `6379` |
| `celery-worker` | Worker Celery das filas assíncronas | sem porta HTTP |

Verificar containers:

```bash
docker compose ps
```

Verificar API:

```bash
curl http://localhost:8000/health
```

Resposta esperada:

```json
{"status":"ok"}
```

Documentação interativa:

```text
http://localhost:8000/docs
```

Verificar logs do worker Celery:

```bash
docker compose logs -f celery-worker
```

O worker deve registrar as filas:

```text
default
exports
optimization
results
```

E as tasks:

```text
workers.export.process_export_requested
workers.optimization.process_simulation_requested
workers.results.materialize_simulation_completed
```

Para parar a stack:

```bash
docker compose down
```

### 11.3 Banco de dados no Docker

O banco de dados oficial da aplicação containerizada é PostgreSQL. O serviço fica definido no `docker-compose.yml` como `postgres`, usando a imagem `postgres:16-alpine`.

Configuração do serviço:

| Item | Valor |
|---|---|
| Container | `banco-pan-postgres` |
| Banco | `banco_pan` |
| Usuário | `banco_pan` |
| Senha | `banco_pan` |
| Porta publicada | `5432` |
| Volume persistente | `postgres_data` |
| Schema padrão | `public` |

Dentro da rede Docker, a API usa o hostname do serviço `postgres`:

```text
DATABASE_URL=postgresql+psycopg://banco_pan:banco_pan@postgres:5432/banco_pan
```

Quando a API é executada localmente fora do Docker, o `.env` usa o PostgreSQL publicado na máquina hospedeira:

```text
DATABASE_URL=postgresql+psycopg://banco_pan:banco_pan@localhost:5432/banco_pan
```

O driver usado pela aplicação é `psycopg`, instalado pelo pacote `psycopg[binary]`. A conexão é criada em `app/core/database.py` com SQLAlchemy:

```python
engine = create_engine(settings.database_url, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()
```

As rotas recebem sessões de banco pela dependência `get_db()`, que abre uma sessão SQLAlchemy por requisição e fecha a conexão ao final do processamento.

O banco é persistido no volume Docker `postgres_data`. Os arquivos gerados pela API, como datasets e exports, não ficam no PostgreSQL: eles são persistidos separadamente no volume `backend_storage`, montado em `/app/storage`.

#### Criação das tabelas

Ao iniciar a aplicação, o FastAPI executa o evento de startup definido em `app/main.py` e chama `init_db()`. Essa função está em `app/core/database.py` e executa:

```python
Base.metadata.create_all(bind=engine)
```

Com isso, as tabelas dos modelos SQLAlchemy registrados são criadas automaticamente no PostgreSQL. No estado atual do back-end, os módulos com modelos reais são `resultados` e `otimizador`, então as tabelas criadas são:

```text
optimization_client_results
exports
audit_logs
materialized_metrics
optimization_runs
optimization_errors
optimization_logs
event_messages
dead_letter_events
```

Esse mecanismo cria a estrutura inicial, mas não substitui uma ferramenta de migração. Alterações futuras de schema, como renomear colunas, remover campos ou alterar tipos existentes, devem ser versionadas com uma ferramenta como Alembic.

#### Tabelas atuais

| Tabela | Modelo SQLAlchemy | Finalidade |
|---|---|---|
| `optimization_client_results` | `OptimizationClientResult` | Guarda o resultado individual de otimização por cliente e por execução (`run_id`). |
| `exports` | `Export` | Controla solicitações e status de exportações CSV/Excel. |
| `audit_logs` | `AuditLog` | Registra eventos auditáveis, como visualização de detalhe de cliente e solicitação de exportação. |
| `materialized_metrics` | `MaterializedMetric` | Armazena métricas consolidadas materializadas por execução. |
| `optimization_runs` | `OptimizationRun` | Registra cada execução de otimização com status, solver, valor objetivo e metadados. |
| `optimization_errors` | `OptimizationError` | Registra erros ocorridos em execuções com código e mensagem de erro. |
| `optimization_logs` | `OptimizationLog` | Histórico de mudanças de status de uma execução (QUEUED → RUNNING → COMPLETED). |
| `event_messages` | `EventMessage` | Fila de eventos persistida no banco para rastreabilidade e reprocessamento. |
| `dead_letter_events` | `DeadLetterEvent` | Eventos que excederam tentativas e não puderam ser processados. |

##### `optimization_client_results`

Tabela principal de resultados individuais. Cada linha representa um cliente dentro de uma execução de otimização.

| Campo | Tipo lógico | Obrigatório | Observação |
|---|---|---|---|
| `id` | inteiro | sim | Chave primária autoincremental. |
| `run_id` | texto | sim | Identificador da execução. Possui índice. |
| `token` | texto | sim | Identificador/token do cliente. Possui índice. |
| `safra_ref_uso` | texto | não | Safra de referência. Possui índice. |
| `score_interno` | inteiro | não | Score interno do cliente. |
| `pd_produto` | decimal | não | Probabilidade de default do produto. Possui índice. |
| `renda_estimada` | decimal | não | Renda estimada. Possui índice. |
| `delta_capacidade_pagamento` | decimal | não | Variação ou margem de capacidade de pagamento. |
| `limite_atual` | decimal | sim | Limite vigente antes da otimização. Valor padrão `0.0`. |
| `novo_limite` | decimal | sim | Limite recomendado pela otimização. Valor padrão `0.0`. |
| `variacao_absoluta` | decimal | sim | Diferença absoluta entre limite novo e atual. Valor padrão `0.0`. |
| `variacao_percentual` | decimal | sim | Variação percentual entre limite novo e atual. Valor padrão `0.0`. |
| `decil_risco` | texto | não | Decil de risco. Possui índice. |
| `perfil_risco` | texto | não | Perfil de risco. Possui índice. |
| `decisao` | texto | sim | Decisão operacional associada ao cliente. |
| `receita_esperada` | decimal | sim | Receita esperada calculada. Valor padrão `0.0`. |
| `perda_esperada` | decimal | sim | Perda esperada calculada. Valor padrão `0.0`. |
| `rentabilidade_esperada` | decimal | sim | Rentabilidade esperada. Valor padrão `0.0`. |
| `raw_data` | JSON | sim | Dados brutos complementares do cliente. |
| `created_at` | data/hora | sim | Data de criação do registro. |

Essa tabela sustenta os endpoints de listagem, filtro, detalhe por cliente, comparação e distribuições do módulo `resultados`.

##### `exports`

Tabela de controle das exportações geradas a partir dos resultados de uma execução.

| Campo | Tipo lógico | Obrigatório | Observação |
|---|---|---|---|
| `id` | texto UUID | sim | Chave primária gerada automaticamente. |
| `run_id` | texto | sim | Execução exportada. Possui índice. |
| `job_id` | texto | sim | Identificador do job assíncrono. Possui índice. |
| `export_type` | texto | sim | Tipo de exportação, como `csv` ou `excel`. |
| `status` | texto | sim | Estado da exportação. |
| `storage_path` | texto | não | Caminho interno do arquivo gerado. |
| `download_url` | texto | não | URL de download, quando disponível. |
| `error_message` | texto longo | não | Mensagem de erro em caso de falha. |
| `created_at` | data/hora | sim | Data de criação da solicitação. |
| `completed_at` | data/hora | não | Data de conclusão da exportação. |

O arquivo exportado fica no storage (`/app/storage/exports` no container), enquanto a tabela guarda metadados, status e rastreabilidade.

##### `audit_logs`

Tabela de auditoria para registrar ações relevantes executadas por usuários ou workers.

| Campo | Tipo lógico | Obrigatório | Observação |
|---|---|---|---|
| `id` | inteiro | sim | Chave primária autoincremental. |
| `run_id` | texto | não | Execução relacionada ao evento. Possui índice. |
| `event_type` | texto | sim | Tipo do evento auditado. Possui índice. |
| `actor_id` | texto | sim | Usuário, sistema ou worker responsável. Valor padrão `system`. |
| `details` | JSON | sim | Detalhes estruturados do evento. |
| `created_at` | data/hora | sim | Data de criação do log. |

Exemplos de eventos auditáveis no módulo atual: visualização de detalhe de cliente, solicitação de exportação, exportação concluída, exportação com falha e materialização de métricas.

##### `materialized_metrics`

Tabela de métricas consolidadas por execução. Ela serve para persistir agregados calculados a partir dos resultados individuais.

| Campo | Tipo lógico | Obrigatório | Observação |
|---|---|---|---|
| `id` | inteiro | sim | Chave primária autoincremental. |
| `run_id` | texto | sim | Execução relacionada. Possui índice. |
| `metric_key` | texto | sim | Nome da métrica. |
| `metric_value` | decimal | sim | Valor numérico da métrica. |
| `dimension` | texto | não | Dimensão opcional de agrupamento. |
| `created_at` | data/hora | sim | Data de criação do registro. |

Essa tabela é preenchida pelo fluxo de materialização de resultados quando uma simulação ou otimização é concluída.

#### Índices e consultas

Os índices declarados nos modelos priorizam as consultas já existentes no módulo de resultados:

| Tabela | Campos indexados |
|---|---|
| `optimization_client_results` | `run_id`, `token`, `safra_ref_uso`, `pd_produto`, `renda_estimada`, `decil_risco`, `perfil_risco` |
| `exports` | `run_id`, `job_id` |
| `audit_logs` | `run_id`, `event_type` |
| `materialized_metrics` | `run_id` |
| `optimization_runs` | `job_id`, `scenario_id`, `dataset_id` |
| `optimization_errors` | `run_id` |
| `optimization_logs` | `run_id` |
| `event_messages` | `event_name`, `job_id`, `run_id` |

Esses índices ajudam principalmente nas telas de histórico, listagem paginada, filtros por perfil/decil/safra e consulta de detalhes por cliente.

Para verificar diretamente no banco:

```bash
docker exec banco-pan-postgres psql -U banco_pan -d banco_pan -c '\dt'
```

Para consultar a quantidade de registros por tabela:

```bash
docker exec banco-pan-postgres psql -U banco_pan -d banco_pan -c "
select 'optimization_client_results' as tabela, count(*) from optimization_client_results
union all select 'exports', count(*) from exports
union all select 'audit_logs', count(*) from audit_logs
union all select 'materialized_metrics', count(*) from materialized_metrics;
"
```

Observação: esse processo cria o schema, mas não popula registros automaticamente. As tabelas permanecem vazias até que algum endpoint, worker ou script grave dados.

### 11.4 Executar o back-end localmente, sem Docker

```bash
cd apps/backend
uv sync
cp .env.example .env
uv run uvicorn app.main:app --reload --port 8000
```

Nesse modo, o `.env` aponta para o PostgreSQL publicado pelo Compose em `localhost:5432`:

```text
DATABASE_URL=postgresql+psycopg://banco_pan:banco_pan@localhost:5432/banco_pan
```

Portanto, para rodar a API localmente sem container, mantenha pelo menos o serviço `postgres` ativo ou altere `DATABASE_URL` para outra instância PostgreSQL disponível.

Verificação:

```text
http://localhost:8000/health
```

Documentação interativa:

```text
http://localhost:8000/docs
```

### 11.5 Executar Redis localmente, sem Compose

```bash
docker run --rm --name banco-pan-redis -p 6379:6379 redis:7
```

### 11.6 Executar workers Celery localmente, sem Compose

Em outro terminal:

```bash
cd apps/backend
uv run celery -A app.core.celery_app:celery_app worker \
  --loglevel=INFO \
  -Q optimization,results,exports,default
```

Também é possível iniciar um worker por fila:

```bash
uv run celery -A app.core.celery_app:celery_app worker --loglevel=INFO -Q optimization
uv run celery -A app.core.celery_app:celery_app worker --loglevel=INFO -Q results
uv run celery -A app.core.celery_app:celery_app worker --loglevel=INFO -Q exports
```

### 11.7 Executar o otimizador manualmente

Na raiz do projeto:

```bash
python3 apps/algoritmo_simplex/algoritmo_simplex.py \
  apps/algoritmo_simplex/analise_modelo/csv_teste.csv \
  resultado_algoritmo_simplex.csv
```

Para imprimir também as matrizes `A`, `b` e `c`:

```bash
python3 apps/algoritmo_simplex/algoritmo_simplex.py \
  apps/algoritmo_simplex/analise_modelo/csv_teste.csv \
  resultado_algoritmo_simplex.csv \
  --detalhado
```

### 11.8 Validar com solver de referência

```bash
python3 apps/algoritmo_simplex/solver_referencia.py \
  apps/algoritmo_simplex/analise_modelo/csv_teste.csv \
  -o resultado_solver_referencia.csv \
  --manual-csv resultado_algoritmo_simplex.csv
```

### 11.9 Executar os testes

Para executar a suíte automatizada principal do back-end:

```bash
cd apps/backend
uv run --with pytest python -m pytest tests
```

Para executar apenas a integração com o CSV `base_ref_M1_v2_amostra.csv`:

```bash
cd apps/backend
uv run python tests/integration/base_ref_m1_v2_flow.py
```

Para rodar verificações rápidas por fluxo:

```bash
cd apps/backend
uv run python tests/smoke_flow.py
uv run python tests/simulacao_flow.py
uv run python tests/results_flow.py
```

Para testar apenas o módulo matemático do otimizador dentro do back-end:

```bash
cd apps/backend
uv run --with pytest python -m pytest tests/test_otimizador.py -v
```

Para validar sintaxe dos arquivos Python:

```bash
cd apps/backend
uv run python -m compileall app tests
```

### 11.10 Executar o front-end

```bash
cd apps/frontend
npm install
npm run dev
```

Por padrão, o Vite disponibiliza a interface em:

```text
http://localhost:5173
```
