# Documentação de Desenvolvimento (DevDoc)

Este documento contém as instruções necessárias para que um desenvolvedor configure seu computador, baixe o código do projeto, realize alterações e teste as aplicações neste ambiente de desenvolvimento.

## 1. Pré-requisitos

Certifique-se de que seu ambiente de desenvolvimento atenda aos seguintes requisitos antes de iniciar:

- **Git**: Controle de versão para baixar o repositório.
- **Node.js (v18 ou superior)** e **npm**: Necessários para rodar o frontend (`webapp`).
- **Python (v3.9 ou superior)**: Necessário para os scripts de algoritmos e backend em Python.
- **Docker** e **Docker Compose**: Para subir os serviços do backend (`otimizador`), como banco de dados e Celery, de forma isolada.
- **uv** (Opcional, mas recomendado): Gerenciador de pacotes rápido para Python, usado no projeto do `otimizador`.

## 2. Clonando o Repositório

Abra o terminal e clone o repositório do projeto para sua máquina local:

```bash
git clone <URL_DO_REPOSITORIO>
cd g02
```

A estrutura principal do código está contida na pasta `apps/`, que possui três aplicações distintas: `webapp` (Frontend), `otimizador` (Backend) e `algoritmo-simplex` (Algoritmos e modelagem matemática).

---

## 3. Configurando e Executando as Aplicações

### 3.1. Frontend (`apps/webapp`)

A aplicação web utiliza React e Vite. Para rodá-la localmente:

1. Acesse o diretório da aplicação:
   ```bash
   cd apps/webapp
   ```

2. Crie uma cópia do arquivo de configuração de ambiente (se aplicável):
   ```bash
   cp .env.example .env
   ```

3. Instale as dependências do projeto:
   ```bash
   npm install
   ```

4. Inicie o servidor de desenvolvimento:
   ```bash
   npm run dev
   ```
   A aplicação estará disponível em `http://localhost:5173/` (ou outra porta indicada no terminal). Qualquer alteração no código (`src/`) recarregará a página automaticamente (Hot Module Replacement).

5. Para rodar os testes:
   ```bash
   npm test
   ```

### 3.2. Backend (`apps/otimizador`)

O backend é construído com FastAPI e Celery, com as dependências geridas preferencialmente pela ferramenta `uv`. A forma mais fácil de executar este projeto integrado é via Docker.

1. Acesse o diretório do backend:
   ```bash
   cd apps/otimizador
   ```

2. Configure as variáveis de ambiente:
   ```bash
   cp .env.example .env
   ```

3. **Subindo via Docker (Recomendado)**:
   ```bash
   docker-compose up --build -d
   ```
   Isso subirá os serviços da API FastAPI, o worker Celery e dependências como o Redis/Banco de dados.
   A API ficará exposta (geralmente em `http://localhost:8000/`), onde você pode acessar a documentação automática no endpoint `/docs`.

4. **Rodando localmente sem Docker** (necessário Python 3.9+ ou `uv`):
   ```bash
   # Utilizando uv para instalar e sincronizar o ambiente virtual
   uv venv
   # No Windows: .venv\Scripts\activate
   # No Linux/Mac: source .venv/bin/activate
   uv sync
   
   # Para executar o servidor de desenvolvimento
   uvicorn app.main:app --reload
   ```

### 3.3. Algoritmo Simplex (`apps/algoritmo-simplex`)

Pasta focada nas modelagens matemáticas e scripts do algoritmo Simplex.

1. Acesse o diretório:
   ```bash
   cd apps/algoritmo-simplex
   ```

2. Crie e ative um ambiente virtual (venv):
   ```bash
   # Windows
   python -m venv venv
   venv\Scripts\activate
   
   # Linux/Mac
   python3 -m venv venv
   source venv/bin/activate
   ```

3. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```

4. Para rodar a execução principal e testes:
   ```bash
   python algoritmo_simplex.py
   pytest
   ```

## 4. Padrões de Código e Versionamento

- Crie ramificações (`branches`) a partir da `main` com nomes descritivos (ex: `feature/nova-tela`, `bugfix/erro-calculo`).
- Ao finalizar as alterações, garanta que os testes continuam passando.
- Faça o push para a sua branch e abra um *Pull Request* para revisão de código.

## 5. Resolução de Problemas (Troubleshooting)

- **Erro de Porta Ocupada**: Caso portas como 5173 ou 8000 estejam ocupadas, garanta que outros processos não as estão usando ou modifique o arquivo `.env`/`docker-compose.yml` para expor o serviço em portas diferentes.
- **Docker Não Inicia**: Confirme se o Docker Engine está ativo no sistema operacional antes de rodar os comandos do compose.
- **Erros de Dependência no Python**: Apague a pasta `.venv` ou `venv` e reinstale os pacotes a partir do zero utilizando os arquivos de trava de dependência atualizados.