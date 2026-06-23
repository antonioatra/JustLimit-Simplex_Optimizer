# Documentação de Operações (OpsDoc)

Este documento descreve os procedimentos e boas práticas para implantar (fazer o *deploy*) as aplicações do projeto e disponibilizá-las para os usuários finais em um ambiente de produção.

A arquitetura do sistema é dividida em duas partes principais:
1. **Frontend (`webapp`)**: Uma aplicação estática (React + Vite).
2. **Backend (`otimizador`)**: Uma API REST (FastAPI) e workers (Celery), orquestrados via Docker.

---

## 1. Implantação do Frontend (`webapp`)

O frontend é uma Single Page Application (SPA). Em ambiente de produção, ele deve ser compilado e servido por um servidor web de alta performance ou uma CDN.

### 1.1. Processo de Build

Antes de publicar, é necessário gerar a versão otimizada da aplicação:

1. Acesse o diretório da aplicação:
   ```bash
   cd apps/webapp
   ```
2. Instale as dependências:
   ```bash
   npm install
   ```
3. Configure a variável de ambiente apontando para a API de produção no arquivo `.env`:
   ```env
   VITE_API_URL=https://api.seudominio.com
   ```
4. Gere o *build* de produção:
   ```bash
   npm run build
   ```
   *Isso criará uma pasta `dist/` contendo os arquivos estáticos prontos para produção.*

### 1.2. Hospedagem

Os arquivos da pasta `dist/` podem ser hospedados de diversas maneiras:

- **Plataformas PaaS/Serveless (Recomendado)**: Serviços como Vercel, Netlify, AWS Amplify ou GitHub Pages. Essas plataformas conectam-se diretamente ao repositório do Git e automatizam o processo de *build* e distribuição global.
- **Servidor Web Tradicional (Nginx / Apache)**: Copie os arquivos da pasta `dist` para o diretório `/var/www/html` do seu servidor e configure o Nginx para redirecionar todas as rotas para o `index.html` (comportamento de SPA).
- **Armazenamento em Nuvem + CDN**: Como AWS S3 (Static Website Hosting) combinado com AWS CloudFront.

---

## 2. Implantação do Backend (`otimizador`)

O backend é projetado para ser empacotado em contêineres e requer serviços de apoio (Banco de Dados e Redis).

### 2.1. Preparação do Servidor

1. Provisione uma máquina virtual (Ex: AWS EC2, DigitalOcean Droplet, Azure VM) rodando Linux (Ubuntu recomendado).
2. Instale o **Docker** e o **Docker Compose** no servidor.
3. Obtenha o código-fonte (via `git clone` ou CI/CD) no servidor.

### 2.2. Configuração do Ambiente

No servidor de produção, crie o arquivo `.env` dentro da pasta `apps/otimizador`. **ATENÇÃO:** Não utilize as credenciais padrão de desenvolvimento.

```env
# Exemplo de .env de produção
ENVIRONMENT=production
DATABASE_URL=postgresql://usuario:senha@host-banco:5432/nomedobanco
REDIS_URL=redis://host-redis:6379/0

# Outras chaves secretas...
```

*Nota: É recomendado usar instâncias gerenciadas para o banco de dados (ex: AWS RDS) e para o Redis (ex: AWS ElastiCache) em vez de rodá-los no mesmo servidor da aplicação.*

### 2.3. Execução dos Contêineres

Após configurar o `.env`, suba os contêineres da aplicação:

```bash
cd apps/otimizador
docker-compose -f docker-compose.yml up --build -d
```

### 2.4. Exposição Segura via Proxy Reverso

O FastAPI rodará em uma porta interna (geralmente 8000). Para expor a API de forma segura:

1. Instale e configure o **Nginx** na máquina virtual.
2. Configure um proxy reverso para redirecionar o tráfego da porta 80/443 para a porta 8000 do contêiner Docker.
3. Configure **Certificados SSL/TLS** (ex: Let's Encrypt / Certbot) para habilitar conexões HTTPS (obrigatório em produção).

---

## 3. CI/CD (Integração e Entrega Contínuas)

Para equipes profissionais, não é recomendado realizar *deploys* manuais. Considere criar pipelines utilizando o **GitHub Actions** ou ferramenta similar:

- **Pipeline do Frontend**: Ao realizar um push na branch `main`, roda os testes (`npm test`), faz o *build* e faz upload automático para o serviço de hospedagem.
- **Pipeline do Backend**: Ao realizar um push, executa os testes (`pytest`), constrói a imagem Docker, envia para um Container Registry (ex: Docker Hub, AWS ECR) e atualiza o serviço no servidor via SSH ou ECS.

## 4. Monitoramento e Manutenção

- **Logs**: Utilize o comando `docker logs -f <nome_do_container>` para visualizar os registros de acesso e erros do backend. Para sistemas em larga escala, considere o uso de ferramentas como Datadog ou a stack ELK.
- **Backups**: Implemente rotinas de *backup* diárias e automáticas para o banco de dados de produção.
