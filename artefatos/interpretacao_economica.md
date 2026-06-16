# Interpretação Econômica

> Este documento avalia o modelo de otimização de limite de crédito do Banco Pan
> do ponto de vista **econômico** — o que o modelo "faz" em termos de decisão, e
> não como ele funciona matematicamente. Esta entrega cobre, dentro da **Parte 1**
> (Função Objetivo), a tarefa **"Definir o que a função objetivo representa
> economicamente"**: mapear cada termo da FO a um conceito financeiro, identificar
> o proxy escolhido e responder se o modelo maximiza valor ou minimiza risco.
> A *lógica de geração de valor* e as *distorções econômicas* da FO são tratadas
> em entregas próprias.

## 1. Interpretação Econômica da Função Objetivo

### 1.1. A função objetivo do modelo

O problema linear resolvido pelo otimizador (Dantzig-Wolfe + Simplex) é:

```
maximizar   Z = Σ_i  L_i · c_i

com         c_i = P_contrato_i · ( T · u · r_ic  −  PD_i · LGD )
                  └─────────────┘   └───────────┘   └─────────┘
                    propensão        receita por     perda por
                    a converter      R$ de limite    R$ de limite
```

onde, para cada cliente `i`:

- `L_i` é o **limite de crédito concedido** (a variável de decisão, em R$);
- `c_i` é o **retorno líquido esperado por R$1 de limite** concedido àquele cliente.

Os parâmetros (fixados pelo parceiro em [objective.py](../apps/backend/app/modules/otimizador/objective.py)):
`T = 22` meses, `u = 0,75`, `r_ic = 1,75%`, `LGD = 0,80`, de onde
`receita_unitária = T · u · r_ic = 0,28875`.

### 1.2. Mapeamento termo a termo: da matemática ao conceito econômico

Cada termo da FO corresponde a um conceito financeiro concreto:

| Termo matemático | Conceito econômico | O que mede, na prática |
|---|---|---|
| `L_i` (variável) | **Exposição / aposta de crédito** | Estoque de crédito renovável que o banco coloca à disposição do cliente. É "o tamanho da aposta". |
| `T = 22 meses` | **Horizonte de vida (lifetime)** | Tempo médio que o cliente permanece no produto. Conecta a FO ao conceito de *Customer Lifetime Value* (LTV). |
| `u = 0,75` | **Taxa de utilização** | Fração do limite que de fato vira saldo transacionado. Reconhece que limite concedido ≠ receita: só a parte usada gera faturamento. |
| `r_ic = 1,75%` | **Taxa de interchange** | Receita que o banco emissor captura a cada R$ transacionado (parcela da MDR paga pelo lojista). É a **fonte de receita** modelada. |
| `T · u · r_ic = 0,28875` | **Receita projetada por R$ de limite** | Receita bruta de *interchange* acumulada em 22 meses para cada R$1 de limite. É **receita de transação**, não margem cheia. |
| `PD_i` | **Probabilidade de inadimplência** | Risco de crédito do cliente (*ever-default*) no horizonte. |
| `LGD = 0,80` | **Perda dado o default** | Fração do crédito perdida quando o cliente quebra (80%). |
| `PD_i · LGD` | **Perda esperada de crédito** (*Expected Loss*) | Perda esperada por R$ de limite. É o componente de risco precificado dentro do retorno. |
| `(receita − PD_i·LGD)` | **Margem líquida de risco** | Spread por R$ de limite: receita projetada menos perda esperada. Retorno ajustado ao risco. |
| `P_contrato_i ∈ [0,1]` | **Propensão a converter** | Probabilidade de o cliente aceitar a oferta. Converte "lucro **se** aceitar" em "lucro **esperado**". É um fator de conversão comercial. |
| `c_i` | **Lucro esperado por R$ de limite** | Resultado da composição acima: margem líquida de risco ponderada pela chance de a oferta se concretizar. |
| `Z = Σ L_i·c_i` | **Lucro esperado agregado da carteira** | Soma das margens líquidas de risco esperadas de todos os clientes, ponderadas pelo limite alocado a cada um. |

Em uma frase:

> **`c_i` = (chance de o cliente aceitar) × (receita de interchange esperada − perda de crédito esperada), por R$ de limite.**
> A função objetivo soma esse lucro unitário multiplicado pelo limite de cada cliente — ou seja, **maximiza o lucro esperado total da carteira**.

### 1.3. Qual proxy financeiro foi escolhido?

Entre os candidatos usuais — **receita bruta**, **lucro esperado** ou **margem
líquida de risco** —, o modelo escolheu a **margem líquida de risco esperada**:

```
proxy = Receita de interchange esperada  −  Perda de crédito esperada
        (ponderada pela propensão de conversão)
```

Não é **receita bruta** (a perda esperada é subtraída) nem um **lucro econômico
completo**: a métrica é uma **margem de contribuição estreita**, restrita à
receita de *interchange* menos a perda esperada de crédito. Outras linhas de
receita (juros de rotativo/parcelado) e de custo (funding, capital regulatório,
despesas operacionais, valor do dinheiro no tempo) **não entram** na conta — o que
delimita o proxy como um lucro esperado *parcial*, e não o resultado econômico
final do cliente.

### 1.4. O modelo maximiza valor ou minimiza risco?

**Maximiza valor.** A arquitetura é a clássica de *maximização de retorno ajustado
ao risco sujeito a um orçamento de risco* — o risco **não** é o objetivo:

- **O risco não está na FO como algo a minimizar.** Ele aparece de duas formas:
  (a) **precificado** dentro de `c_i`, como a parcela subtrativa `PD_i·LGD` (o
  risco "encarece" o cliente, mas não é o alvo); e (b) como **restrições** externas
  — teto individual (R2), inadimplência financeira (R3) e física (R4). O risco é,
  portanto, um **limite** ao apetite por valor, não a função a otimizar.

- **A FO tem um corte de crédito embutido.** Como `c_i > 0` apenas quando
  `receita_unitária > PD_i·LGD`, existe um **PD de break-even**:

  ```
  PD* = receita_unitária / LGD = 0,28875 / 0,80 ≈ 0,361  (36,1%)
  ```

  Clientes com `PD > 36,1%` têm coeficiente negativo e recebem limite zero
  **automaticamente** — uma seleção de valor feita pela própria FO, antes de
  qualquer restrição.

- **Evidência empírica.** Nos cenários executados
  ([tabela_resultados_artigo.md](../apps/backend/scripts/resultados_otimizacao/tabela_resultados_artigo.md)),
  o **preço-sombra da restrição de risco financeiro foi zero** (a restrição tinha
  folga e nem estava ativa), enquanto o gargalo foi o **orçamento global de
  crédito**. Ou seja, na configuração testada o modelo operou perseguindo **margem**
  — o controle de risco só morde se as restrições forem calibradas para isso; a FO,
  sozinha, busca lucro esperado.

### 1.5. Síntese

| Pergunta da tarefa | Resposta |
|---|---|
| O que a FO representa economicamente? | O **lucro esperado agregado da carteira**: soma, por cliente, do limite alocado × (receita de *interchange* esperada − perda esperada de crédito), ponderado pela propensão a aceitar. |
| Qual proxy financeiro foi escolhido? | **Margem líquida de risco esperada** (lucro esperado *estreito* = interchange − perda esperada). **Não** é receita bruta nem minimização de risco. |
| Maximiza valor ou minimiza risco? | **Maximiza valor.** O risco é **precificado** em `c_i` e **restringido** por R2–R4, mas não é o objetivo — e nos cenários reais a restrição de risco nem estava ativa. |
