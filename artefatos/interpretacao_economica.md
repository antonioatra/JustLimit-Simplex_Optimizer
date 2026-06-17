# Interpretação Econômica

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

### 1.5. A lógica de geração de valor: margem, volume ou risco-retorno?

**Resposta direta: maximização de margem (ajustada ao risco esperado).** O valor é
gerado *por R$ de limite*, e o modelo aloca o orçamento escasso de crédito aos
reais de maior margem unitária `c_i`. **Não** é maximização de volume, nem um
equilíbrio risco-retorno no sentido de Markowitz.

- **Margem, não volume.** O volume total (Σ `L_i`) é um **teto** (o orçamento
  `volume_max`), não o alvo. A prova está no corte embutido na FO: se `c_i < 0`
  (PD > 36,1%), o modelo prefere **não emprestar** a encher volume — ele recusa
  volume que não paga. E o preço-sombra do orçamento (≈ R$ 0,13–0,21 por R$, §1.4)
  é o *ganho de margem* do próximo real, não uma meta de crescimento. Uma lógica de
  volume emprestaria até o teto independentemente de `c_i`.

- **Margem ajustada ao risco esperado, não equilíbrio risco-retorno.** O risco
  entra **subtraindo** a perda esperada (`PD·LGD`) dentro de `c_i` e como restrições
  (R2–R4) — mas a FO é **neutra ao risco** (linear, sem termo de variância, de perda
  inesperada ou de aversão). Não há fronteira eficiente nem penalização de
  concentração. É, portanto, uma maximização de **retorno esperado líquido da perda
  esperada**, e não uma otimização média-variância.

- **Assinatura observável.** Por ser linear, o ótimo é "tudo ou nada"
  (*bang-bang*): concentra o orçamento em pouquíssimos clientes de maior `c_i`
  (nos cenários, **2 aprovados em 150 mil**). Concentrar em alta margem em vez de
  pulverizar por volume é a marca de uma lógica de **margem pura**. (As consequências
  críticas dessa concentração ficam para a entrega de *distorções*.)

#### Conexão com métricas do banco

| Métrica | Como a lógica do modelo se relaciona | O que captura / o que falta |
|---|---|---|
| **Inadimplência esperada** (*Expected Loss* = Σ `L·PD·LGD`) | **Explícita e central**: subtraída na FO (`PD·LGD`) e limitada por R3/R4 ao baseline histórico. | Captura bem a perda *esperada*; não modela perda *inesperada* (cauda). |
| **NIM** (margem por ativo) | `c_i` é uma **margem por R$ de exposição**, no espírito do NIM, mas sobre receita de *interchange* (tarifa), não de juros, e **bruta de funding**. Maximiza a **margem total** (≈ NIM × ativos), não o *índice* NIM. | Margem unitária sim; linha de receita de tarifa (não juros); ignora custo de captação. |
| **ROE / RAROC** (retorno sobre capital) | A FO alimenta o **numerador** (receita − perda esperada), mas **não divide pelo capital** alocado por risco. Maximiza contribuição absoluta de margem, não retorno sobre capital. | Não pondera consumo de capital regulatório — risco maior consome mais capital para a mesma margem. |

Em termos de painel executivo, o modelo é um maximizador de **margem de contribuição
esperada (pré-capital)**: puxa o componente *receita − inadimplência esperada* do
resultado, mas não fecha o ciclo até o **ROE**, porque não internaliza capital,
funding nem despesas operacionais.

#### Score puro vs. otimização com FO explícita

| Dimensão | Score puro | Otimização com FO explícita (este modelo) |
|---|---|---|
| **Critério de decisão** | Ordena/aprova por **risco** (PD ou score), com tabela de limite por faixa. | Ordena por **margem ajustada ao risco** `c_i` e **aloca** o orçamento de forma ótima. |
| **Dimensões** | Univariada: risco. | Multivariada: risco × receita × propensão × capacidade. |
| **Objetivo econômico** | Implícito: minimizar risco / seguir política; não otimiza valor. | Explícito: **maximizar lucro esperado** da carteira sob restrições. |
| **Alocação do orçamento** | Faixas fixas; sem noção de orçamento marginal. | Alocação global com **preços-sombra** (valor marginal do orçamento e dos tetos). |
| **Risco de cada um** | "Deixa dinheiro na mesa": dá limite a clientes seguros porém de baixo valor e sub-atende rentáveis de risco médio. | Persegue valor, mas tende a **concentrar** (bang-bang) e é sensível às premissas (ex.: interchange). |
| **Governança** | Simples, transparente, fácil de explicar ao regulador. | Mais poderosa, porém menos transparente e dependente da calibragem de parâmetros. |

No projeto, a visão de score ainda existe para **segmentação e relato** (decil de
PD, `perfil_risco` Baixo/Médio/Alto), mas a **decisão de limite** é tomada pela FO.
Ou seja, o modelo **acrescenta uma camada de otimização de valor** sobre o que uma
política de score puro faria: em vez de "quanto a política manda dar para esta faixa
de risco", responde "quanto vale a pena dar a este cliente, dados risco, receita,
propensão e o orçamento disponível".

### 1.6. Distorções econômicas da função objetivo

Maximizar lucro esperado de forma linear é transparente, mas embute incentivos que
enviesam as decisões. Cada distorção abaixo vem com a **direção do viés** — *otimista*
(superestima a margem), *pró-risco*, *pró-cíclico* ou *contra* determinado perfil de
cliente.

**(a) Ausência de custo de capital e de captação.**
A margem `c_i` desconta a perda esperada, mas não o custo de captar o dinheiro nem o
custo de capital regulatório alocado ao risco. Como o capital exigido cresce com o risco,
ignorá-lo torna os clientes arriscados artificialmente atraentes; medidos por RAROC ou
EVA, alguns clientes com `c_i` positivo podem, na verdade, destruir valor.
**Direção do viés:** otimista e pró-risco — superestima a rentabilidade, tanto mais
quanto maior o risco.

**(b) Miopia de curto prazo.**
Dois fatores: o modelo soma receitas e perdas sem **desconto temporal**, embora a
inadimplência tenda a ocorrer cedo e a receita se acumule ao longo do horizonte (descontar
penalizaria mais a perda); e usa um **horizonte fixo** de 22 meses para todos, ignorando
que clientes de baixo risco tendem a permanecer mais tempo e gerar mais valor.
**Direção do viés:** otimista para clientes de risco alto e pessimista quanto à retenção
dos bons clientes.

**(c) Neutralidade ao risco e concentração.**
A função objetivo considera apenas a perda esperada, sem nenhuma medida de variabilidade
ou de perda extrema. Somada à regra que concede até **3× de alavancagem** sobre a
capacidade aos clientes de menor risco e à solução de canto (§1.5), a carteira ótima se
concentra em poucos clientes. Não há incentivo à diversificação.
**Direção do viés:** pró-concentração — subestima o risco de a carteira depender de poucos
clientes e de eventos extremos.

**(d) Receita restrita ao interchange.**
A receita modelada considera apenas o *interchange* e ignora os **juros de rotativo e
parcelado**, principal fonte de receita de cartão no Brasil, que incide justamente sobre
quem não paga à vista (em geral, clientes de risco médio a alto).
**Direção do viés:** contra clientes que geram receita de juros — empurra a seleção para
clientes de baixo risco e baixo valor. (Esse viés compensa parcialmente os itens (a) e (c).)

**(e) Propensão como fator multiplicativo.**
Como `c_i = P_i × margem`, a propensão e a margem se misturam: um cliente muito rentável,
mas de baixa propensão, tem o coeficiente reduzido a quase zero — junta a decisão de
crédito com a de marketing. Além disso, a normalização *min-max* depende da amostra e é
sensível a valores extremos; o cliente de menor score recebe propensão zero, anulando seu
coeficiente.
**Direção do viés:** contra clientes rentáveis de baixa propensão; o ranking de valor muda
conforme a composição da base.

**Sensibilidade a cenários macroeconômicos**

- **Alta de juros.** O custo real de captação sobe, mas o coeficiente não se altera (a
  receita de *interchange* não depende da taxa básica e o *funding* não está no modelo).
  A diferença entre a margem calculada e a margem econômica real aumenta com os juros.
  *Viés: otimismo crescente com a alta de juros.*

- **Recessão.** A PD e a LGD entram como valores fixos. Se foram estimados em um período
  de economia aquecida, a inadimplência realizada supera a esperada justamente quando o
  risco aumenta, e as recuperações caem (LGD real acima de 0,80). Além disso, as
  restrições R3 e R4 se baseiam no histórico recente da carteira, e o corte de 36,1% é
  fixo — então o modelo continua aprovando clientes que, na recessão, já seriam
  deficitários. *Viés: pró-cíclico — subestima a perda e superestima a margem no pior
  momento do ciclo.*

- **Dependência da premissa comercial.** A análise de sensibilidade
  ([analise_sensibilidade_numeros.md](../apps/algoritmo_simplex/analise_modelo/analise_sensibilidade_numeros.md))
  mostra que o resultado varia **±11,4%** para uma variação de ±10% no *interchange*,
  contra apenas **±1,4%** para ±10% na LGD — cerca de 8 vezes mais sensível à receita do
  que ao risco. O resultado depende fortemente de um parâmetro comercial que o banco não
  controla totalmente (sujeito às bandeiras e à regulação das tarifas). *Viés: vulnerável
  a um corte regulatório do interchange e pouco reativo ao risco.*

**Resumo das distorções**

| Distorção | Mecanismo | Direção do viés |
|---|---|---|
| (a) Sem custo de capital/captação | A margem não desconta capital nem *funding* | Otimista, pró-risco |
| (b) Miopia de curto prazo | Sem desconto temporal; horizonte fixo para todos | Otimista para risco alto; subvaloriza retenção |
| (c) Neutralidade ao risco | Só perda esperada; até 3× de alavancagem | Pró-concentração |
| (d) Só *interchange* | Ignora juros de rotativo/parcelado | Contra clientes de risco médio/alto |
| (e) Propensão multiplicativa | `P_i × margem`; normalização dependente da amostra | Contra rentáveis de baixa propensão |
| Macro: alta de juros | *Funding* fora do modelo | Otimismo cresce com a taxa |
| Macro: recessão | PD e LGD fixos; histórico defasado | Pró-cíclico |

### 1.7. Síntese

| Pergunta da tarefa | Resposta |
|---|---|
| O que a FO representa economicamente? | O **lucro esperado agregado da carteira**: soma, por cliente, do limite alocado × (receita de *interchange* esperada − perda esperada de crédito), ponderado pela propensão a aceitar. |
| Qual proxy financeiro foi escolhido? | **Margem líquida de risco esperada** (lucro esperado *estreito* = interchange − perda esperada). **Não** é receita bruta nem minimização de risco. |
| Maximiza valor ou minimiza risco? | **Maximiza valor.** O risco é **precificado** em `c_i` e **restringido** por R2–R4, mas não é o objetivo — e nos cenários reais a restrição de risco nem estava ativa. |
| Qual a lógica de geração de valor? | **Maximização de margem ajustada ao risco esperado** (não volume, não média-variância): aloca o orçamento aos maiores `c_i`. Alimenta inadimplência esperada e NIM (margem total), mas não fecha o ROE (sem capital/funding). Supera o **score puro** por ser multivariada e otimizar valor, ao custo de concentração e dependência de premissas. |
