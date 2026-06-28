# Frontend — Otimizador de Limites JustLimit

Interface React + Vite para o otimizador de limites pré-aprovados. Permite subir a base de clientes, configurar parâmetros (LGD, Taxa de Uso, etc.), rodar a otimização e comparar os resultados individuais contra o baseline.

## Pré-requisitos

- Node.js 18 ou superior
- Backend rodando em `http://localhost:8000`

## Instalação

```bash
cd apps/frontend
npm ci
```

## Variáveis de ambiente

Copie o arquivo de exemplo e ajuste se o backend estiver em outro endereço:

```bash
cp .env.example .env
```

| Variável | Padrão | Descrição |
|---|---|---|
| `VITE_API_BASE_URL` | `http://localhost:8000` | Endereço base da API |

## Scripts

| Script | O que faz |
|---|---|
| `npm run dev` | Inicia o servidor de desenvolvimento (Vite) |
| `npm run build` | Compila TypeScript e gera bundle de produção |
| `npm run preview` | Serve o bundle de produção localmente |
| `npm run lint` | Roda ESLint no projeto |
| `npm test` | Roda Vitest em modo watch |
| `npm run test:run` | Roda Vitest uma vez e encerra |

## Estrutura

```
src/
  app/          # Configuração de rotas e providers
  pages/        # Uma pasta por rota (simulador, comparacao, historico, ...)
  components/   # Componentes reutilizáveis agrupados por domínio
  hooks/        # Custom hooks
  layouts/      # Layouts de página
  services/     # Chamadas à API
```

## Fluxo de uso

1. Abrir `/simulador`
2. Preencher os parâmetros (LGD, Taxa de Uso, etc.)
3. Importar o CSV com a base de clientes
4. Executar a otimização
5. Ir para `/comparacao` (baseline vs otimizado) e `/historico` (execuções anteriores)
