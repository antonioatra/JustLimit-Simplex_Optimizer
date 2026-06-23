# Interpretação Econômica

## 1. Interpretação Econômica da Função Objetivo

### 1.1. Formulação

As variáveis de decisão são os limites de crédito `L_i ≥ 0` (em R$) de cada cliente
elegível `i`. O otimizador (Decomposição de Dantzig-Wolfe + Simplex) maximiza o valor
total da carteira:

```
maximizar   Z = Σ_i  c_i · L_i
sujeito a   restrições R2–R5 e ao orçamento  Σ_i L_i ≤ B
```

O coeficiente `c_i` é o valor esperado de conceder R$ 1 de limite ao cliente `i`:

```
c_i = P_i · ( T · u · r_ic  −  PD_i · LGD )
        │       └────────┘    └────────┘
        │        receita        perda
        │        esperada       esperada
        └ propensão à contratação (0 a 1)
```

onde:

- **`P_i`** — propensão à contratação, levada ao intervalo [0, 1] por normalização
  *min-max* do score (`P_i = 1` quando todos os clientes têm o mesmo score);
- **`T · u · r_ic`** — receita de *interchange* esperada por R$ de limite ao longo do
  horizonte `T`;
- **`PD_i · LGD`** — perda esperada por R$ de limite. É a forma reduzida da perda
  esperada de crédito, `EL = PD · LGD · EAD`, com a exposição tomada como o próprio
  limite concedido.

Parâmetros definidos pelo parceiro
([objective.py](../apps/backend/app/modules/otimizador/objective.py)): `T = 22` meses,
`u = 0,75`, `r_ic = 1,75%`, `LGD = 0,80`, de onde `receita_unitária = T·u·r_ic = 0,28875`.

O sinal de `c_i` resume o regime de cada cliente: positivo, o modelo tende a conceder
o limite máximo permitido; negativo, concede zero; nulo, é indiferente.

### 1.2. Mapeamento termo a termo

Cada termo da função objetivo corresponde a um conceito econômico:

| Termo | Conceito econômico | O que representa |
|---|---|---|
| `L_i` | **Exposição de crédito** | Limite concedido ao cliente; é também a exposição usada no cálculo da perda esperada. |
| `T = 22` | **Horizonte de apuração** | Janela em que se acumulam a receita e a probabilidade de inadimplência. Base do *Customer Lifetime Value*. |
| `u = 0,75` | **Taxa de utilização** | Fração esperada do limite que vira saldo transacionado — limite concedido não é igual a faturamento. |
| `r_ic = 1,75%` | **Taxa de interchange** | Receita do banco emissor por R$ transacionado (parcela da taxa paga pelo lojista). |
| `T·u·r_ic = 0,28875` | **Receita unitária projetada** | Receita de *interchange* esperada por R$ de limite em `T` meses. É receita, não margem. |
| `PD_i` | **Probabilidade de inadimplência** | Risco de o cliente entrar em *default* no horizonte. |
| `LGD = 0,80` | **Perda dado o default** | Fração do crédito não recuperada em caso de inadimplência (recuperação implícita de 20%). |
| `PD_i·LGD` | **Perda esperada de crédito** | Componente de risco, descontado da receita dentro do coeficiente. |
| `T·u·r_ic − PD_i·LGD` | **Margem ajustada ao risco** | Receita projetada menos perda esperada, por R$ de exposição. |
| `P_i` | **Probabilidade de conversão** | Converte a margem condicional ("se o cliente aceitar") em valor esperado. |
| `c_i` | **Valor esperado por R$ de limite** | Margem ajustada ao risco, ponderada pela propensão à contratação. |
| `Z` | **Lucro esperado da carteira** | Soma do valor esperado de cada cliente, ponderada pelo limite concedido. |

Em resumo: **`c_i` = propensão à contratação × (receita de *interchange* esperada −
perda esperada de crédito)**, por R$ de limite; e `Z` agrega esse valor ao longo de
toda a carteira.

### 1.3. Proxy financeiro escolhido

Há três especificações usuais para o coeficiente da função objetivo. O modelo adota
a intermediária:

| Proxy | Coeficiente correspondente | É o do modelo? |
|---|---|---|
| Receita bruta | `P_i · T·u·r_ic` | Não |
| **Margem líquida de risco** (lucro esperado parcial) | `P_i · (T·u·r_ic − PD_i·LGD)` | **Sim** |
| Minimização de risco | `min Σ PD_i · L_i` | Não |

O proxy é a **margem líquida de risco esperada**: receita de *interchange* menos perda
esperada, ponderada pela conversão. Trata-se de uma **margem de contribuição parcial** —
ela exclui a receita de juros (rotativo e parcelado), o custo de captação (*funding*),
o custo de capital regulatório, as despesas operacionais e o valor do dinheiro no tempo.
Não é, portanto, um lucro econômico completo, mas um resultado líquido apenas da perda
esperada.

### 1.4. O modelo maximiza valor ou minimiza risco?

**Maximiza valor.** A função objetivo é o lucro esperado da carteira, e o risco não é
minimizado: ele entra de duas formas — **precificado** como o termo `PD_i·LGD` subtraído
em `c_i`, e **restringido** pelo teto individual (R2) e pelas regras de inadimplência
(R3 e R4). O risco é, assim, um desconto no valor de cada cliente e um limite à
concessão, não o objetivo.

**Corte de rentabilidade embutido.** Como `c_i > 0` apenas quando `T·u·r_ic > PD_i·LGD`,
existe uma probabilidade de inadimplência de equilíbrio:

```
PD* = (T·u·r_ic) / LGD = 0,28875 / 0,80 ≈ 0,361   (36,1%)
```

Clientes com `PD_i` acima de 36,1% têm coeficiente negativo e recebem limite zero por
otimalidade — um corte de crédito que nasce da própria função objetivo, antes de
qualquer restrição.

**Corte efetivo quando o orçamento aperta.** Quando o orçamento é a restrição ativa, o
modelo só concede limite a quem tem `c_i` acima do **preço-sombra do orçamento** (`λ`),
isto é, o valor de uma unidade adicional de orçamento. Nos cenários executados, `λ` ficou
entre **0,13 e 0,21**
([tabela_resultados_artigo.md](../apps/backend/scripts/resultados_otimizacao/tabela_resultados_artigo.md)),
bem acima de zero — ou seja, o corte efetivo é mais rígido que o break-even teórico.

**Evidência empírica.** Nesses cenários, o preço-sombra da restrição de inadimplência
financeira (R3) foi **zero** (a restrição tinha folga e não estava ativa), enquanto o
gargalo era o orçamento. Sob a calibragem testada, o modelo operou perseguindo margem;
o controle de risco só passa a pesar se R3 e R4 forem calibradas para isso.

### 1.5. Lógica de geração de valor: margem, volume ou risco-retorno?

A lógica é de **maximização de margem ajustada ao risco** — não de volume nem de
equilíbrio risco-retorno.

- **Margem, não volume.** O orçamento `Σ L_i ≤ B` é um teto, não um alvo: clientes cujo
  `c_i` não supera o preço-sombra ficam de fora, ou seja, o modelo recusa volume que não
  é rentável. O preço-sombra mede o ganho de margem de uma unidade adicional de orçamento,
  não uma meta de crescimento. Uma lógica de volume emprestaria até o teto independentemente
  de `c_i`.

- **Risco esperado, não risco-retorno.** A função objetivo usa apenas a perda *esperada*
  (`PD·LGD`). Não há termo de variância, de perda inesperada ou de aversão ao risco — logo,
  não se trata de uma otimização de média-variância (Markowitz), e sim de maximizar o
  retorno esperado já líquido da perda esperada.

- **Solução de canto (concentração).** Como a função objetivo é linear e cada cliente tem
  um teto, a solução ótima fica nos vértices da região viável: o modelo ordena os clientes
  por `c_i` e concede o limite máximo aos melhores até esgotar o orçamento; no máximo um
  cliente fica com limite parcial. Por isso a carteira ótima tende a se concentrar em poucos
  clientes (nos cenários restritivos de validação, com orçamento de R$ 10 mil, **2 aprovados
  de ~34–42 mil elegíveis** por safra; sob orçamento realista, em execução de escala total, a
  carteira não fica concentrada). Essa concentração é consequência estrutural da linearidade
  combinada a um orçamento apertado, não um erro numérico; suas implicações estão em §1.6.

**Conexão com métricas do banco**

| Métrica | Relação com o modelo | O que fica de fora |
|---|---|---|
| **Inadimplência esperada** (`Σ L·PD·LGD`) | É o próprio termo de perda da função objetivo e a base das restrições R3 e R4. | Apenas a perda esperada; não a perda inesperada (cauda). |
| **NIM** (margem financeira sobre ativos) | `c_i` é uma margem por R$ de exposição, no mesmo espírito, mas sobre receita de tarifa (*interchange*) e antes do custo de captação. O modelo maximiza a margem total, não o índice. | Receita de juros e custo de *funding*. |
| **RAROC / ROE** (retorno sobre capital) | A função objetivo corresponde ao numerador (receita menos perda esperada), mas não divide pelo capital alocado ao risco. | Consumo de capital regulatório, que cresce com o risco. |

Em síntese, o modelo maximiza uma **margem de contribuição esperada antes do capital**:
otimiza receita menos perda esperada, mas não chega até o ROE, porque não incorpora
capital, captação nem despesas.

**Score puro vs. otimização com função objetivo explícita**

| Dimensão | Score puro | Otimização com função objetivo explícita (este modelo) |
|---|---|---|
| **Critério de decisão** | Ordena/aprova por risco (PD ou score), com tabela de limite por faixa. | Ordena por margem ajustada ao risco (`c_i`) e aloca o orçamento de forma ótima. |
| **Dimensões** | Uma: risco. | Várias: risco, receita, propensão e capacidade de pagamento. |
| **Objetivo** | Implícito: conter risco e seguir política; não otimiza valor. | Explícito: maximizar o lucro esperado sob restrições. |
| **Alocação do orçamento** | Faixas fixas, sem noção de valor marginal. | Alocação global, com preços-sombra para o orçamento e os tetos. |
| **Limitação** | Subutiliza a receita potencial: concede limite a clientes seguros de baixo valor e sub-atende rentáveis de risco médio. | Persegue valor, mas tende a concentrar a carteira e é sensível às premissas (sobretudo o *interchange*). |
| **Governança** | Simples, transparente e auditável. | Mais poderosa, porém menos transparente e dependente da calibragem. |

No projeto, a visão de score ainda existe para **segmentação e relatório** (decil de
risco e perfil Baixo/Médio/Alto), mas a **decisão de limite** é da função objetivo. O
modelo acrescenta, portanto, uma camada de otimização de valor sobre a política de
score: em vez de "quanto a política manda conceder para esta faixa de risco", responde
"quanto vale a pena conceder a este cliente, considerando risco, receita, propensão e o
orçamento disponível".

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
coeficiente. Uma alternativa mais robusta a *outliers* seria a padronização por *z-score*
(subtrair a média e dividir pelo desvio padrão) — técnica-padrão em índices compostos como
o GSCPI (Fed de Nova York), que sintetiza 27 variáveis heterogêneas justamente por *z-score*
em vez do *min-max* dependente de mínimo e máximo amostrais.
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
  deficitários. Falta ao modelo um **sinal macro antecipatório** — um índice composto e
  *forward-looking* (no estilo do GSCPI, que capta pressão sistêmica antes de ela aparecer
  nos dados realizados) que ajustasse PD e LGD ao momento do ciclo. *Viés: pró-cíclico —
  subestima a perda e superestima a margem no pior momento do ciclo.*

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
| O que a FO representa economicamente? | O **lucro esperado da carteira**: para cada cliente, o limite concedido multiplicado pela receita de *interchange* esperada menos a perda esperada de crédito, ponderado pela propensão à contratação. |
| Qual proxy financeiro foi escolhido? | **Margem líquida de risco esperada** (lucro esperado parcial = receita de *interchange* menos perda esperada). Não é receita bruta nem minimização de risco. |
| Maximiza valor ou minimiza risco? | **Maximiza valor.** O risco é precificado (`PD·LGD`) e restringido (R2–R4), mas não é o objetivo; nos cenários, a restrição de risco financeiro nem estava ativa. |
| Qual a lógica de geração de valor? | **Maximização de margem ajustada ao risco** (não volume nem média-variância). Alimenta a inadimplência esperada e a margem total (próxima do NIM), mas não chega ao ROE (sem capital e captação). Supera o score puro por ser multidimensional, ao custo de concentração e de dependência das premissas. |
| Distorções e direção do viés? | **Pró-risco/otimista** (sem custo de capital e sem desconto temporal); **pró-cíclico** (PD e LGD fixos subestimam a perda em recessão); **contra clientes de juros** (receita só de *interchange*). O resultado é cerca de 8× mais sensível ao *interchange* do que à LGD. |

## 2. Interpretação das Restrições como Políticas de Negócio

As restrições do modelo não são artifícios matemáticos: são a tradução, em álgebra
linear, do arcabouço de governança de crédito do Banco Pan. Se a função objetivo é o
**motor comercial** — ela "quer" emprestar o máximo a quem dá margem —, as restrições são
o **compliance e o controle de risco embutidos no produto**: cada grupo representa uma
política interna, controla um risco específico e tem um dono na estrutura do banco. Esta
seção lê cada grupo como política, identifica o risco controlado e mostra o que acontece
economicamente quando a régua é afrouxada ou apertada.


### 2.1 Mapa executivo: restrição → política → dono

| Restrição | Forma | Política interna equivalente | Risco controlado | Dono | Natureza | Ref. modelagem |
|---|---|---|---|---|---|---|
| **R1 — Pré-filtragem** | `L_i = 0` se `flag_filtro=1` ou `CP_i ≤ 0` | Política de Crédito + Conformidade Regulatória (elegibilidade) | Legal/regulatório e superendividamento agudo | Crédito + Compliance/Regulatório | Regulatória (*hard gate*) | R6 |
| **R2 — Teto por renda** | `L_i ≤ L_máx,i` (padrão R$ 25.000) | Política de Crédito — exposição máxima individual | Concentração e exposição em um único nome (*single-name*) | Comitê de Crédito | Apetite/operacional | R3 |
| **R5 — Alavancagem dinâmica** | `L_i ≤ α_i · CP_i`, α = 3×/2×/1× por faixa de PD | Política de Crédito Responsável — comprometimento de renda | Superendividamento e *affordability* | Comitê de Crédito + Risco | Apetite + Regulatória | R5 |
| **R3 — Inadimplência financeira** | `Σ (ρ·PD_i − InadFin_base)·L_i ≤ 0` | Política de Apetite a Risco (RAS) — perda esperada da carteira | Deterioração da perda esperada em R$ (proxy de RWA) | Área de Risco (CRO) | Apetite | R2 |
| **R4 — Inadimplência física** | `InadFis_result ≤ InadFis_base` (pós-processo) | Política de Apetite a Risco (RAS) — taxa de *default* | Piora da taxa de inadimplência da safra | Área de Risco (CRO) | Apetite | R1 |
| **B — Orçamento / volume** | `Σ L_i ≤ B` | Planejamento de Capital e *Funding* (Basileia III — orçamento de RWA) | Consumo de capital, *funding* e meta de crescimento | Tesouraria/ALM + Comitê Executivo | Capital/estratégica | (ausente na modelagem) |
| **Discretização e piso** | `L̃_i = 50·⌊L_i/50⌋`; descarte se `< R$ 200` | Padrão operacional de sistemas e ticket mínimo | Inviabilidade operacional e custo de servir | Operações/TI de Crédito | Operacional | R4 |

**Leitura-chave do diagnóstico empírico.** Em todos os cenários executados, a restrição
**ativa** foi o **orçamento `B`** (preço-sombra entre **0,13 e 0,21** por R$), enquanto as
restrições de risco ficaram com **folga** (a financeira R3 teve preço-sombra **zero** e
folga de **R$ 2.890** no caso de referência). Em linguagem executiva: **hoje a carteira é
limitada por capital/funding, não por apetite a risco.** Essa constatação reordena as
prioridades de gestão — afrouxar o risco não faz a carteira crescer; só mais orçamento faz.

### 2.2 R1 — Pré-filtragem e elegibilidade

- **Política representada.** Política de Crédito combinada com Conformidade Regulatória: o
  banco não oferta a clientes vedados por norma (inadimplentes em outros produtos, em
  renegociação, sem critérios regulatórios mínimos — `flag_filtro=1`) nem a quem está em
  estresse de caixa de curto prazo (`delta_capacidade_pagamento ≤ 0`).
- **Dono.** Áreas de Crédito e de Compliance/Regulatório. É a única régua que **não admite
  exceção comercial** — opera como *hard gate* antes da otimização.
- **Risco controlado.** Risco legal/regulatório e *affordability* aguda: emprestar a quem
  já está acima da capacidade no horizonte de 30 dias agrava perda sem retorno.
- **Se relaxar.** Entram no funil clientes com retorno esperado estruturalmente negativo;
  além de perda de crédito, expõe o banco a sanção regulatória e a risco reputacional de
  superendividamento — custo que o modelo nem chega a precificar, porque está fora da FO.
- **Se apertar.** Reduz a base elegível (exclusão de perfis) e pode deixar dinheiro na
  mesa, mas com risco marginal. Trade-off **escala vs. conformidade**: cada filtro adicional
  encolhe o mercado endereçável em troca de carteira mais limpa.

### 2.3 R2 — Teto de limite por perfil de renda

- **Política representada.** Política de Crédito — limite máximo de exposição individual
  (padrão R$ 25.000, escalonado por renda). É o teto de "quanto o banco aceita arriscar em
  um único cliente".
- **Dono.** Comitê de Crédito.
- **Risco controlado.** Concentração e exposição *single-name*. Como a FO é linear e
  produz **solução de canto** (§1.5), sem esse teto o modelo despejaria todo o orçamento
  no cliente de maior `c_i`.
- **Se relaxar.** Ganho marginal real, porém pequeno e concentrador: no caso de referência,
  só o melhor cliente (9001) tinha o teto **ativo**, com preço-sombra de **R$ 0,046 por R$**
  — subir o teto em R$ 1.000 rende ~**R$ 46** a mais, válido na faixa de RHS R$ 4.000–10.000.
  O ganho vem **à custa de mais concentração** em um único nome.
- **Se apertar.** Força a carteira a se espalhar por mais clientes (diversifica), ao custo
  de trocar exposição rentável por exposição de menor `c_i`. Trade-off **rentabilidade vs.
  concentração**.

### 2.4 R5 — Alavancagem dinâmica por perfil de risco

- **Política representada.** Política de Crédito Responsável: o limite é limitado a um
  múltiplo da capacidade de pagamento líquida, `L_i ≤ α_i · CP_i`, com `α` **inversamente
  proporcional ao risco** — 3× para PD ≤ 30%, 2× para PD ≤ 45%, 1× acima disso. Materializa
  a regra "quanto pior o risco, menor a alavancagem permitida sobre a mesma renda".
- **Dono.** Comitê de Crédito em conjunto com a Área de Risco; tangencia a regulação de
  crédito responsável (prevenção ao superendividamento).
- **Risco controlado.** *Affordability* — superendividamento do cliente. Diferente de R2
  (teto absoluto), R5 amarra o limite à **realidade financeira individual**.
- **Se relaxar** (subir `α`). Mais limite por cliente e mais receita potencial, mas eleva
  o comprometimento de renda e, na prática, a PD futura (que o modelo trata como fixa —
  distorção (b)/(c) da §1.6). É o trade-off **conversão/volume vs. inadimplência** em nível
  de cliente.
- **Se apertar** (baixar `α`). Carteira mais segura e aderente à capacidade real, ao preço
  de tickets menores e menor receita de *interchange*. Para o perfil de PD alto, `α = 1×`
  já é o freio que impede alavancar quem menos pode pagar.

### 2.5 R3 — Controle de inadimplência financeira da carteira

- **Política representada.** Política de Apetite a Risco (*Risk Appetite Statement*): a
  **perda esperada em reais** da nova carteira não pode superar o baseline histórico. É a
  régua que protege a qualidade financeira do *book* — proxy direta do que, em capital
  regulatório, vira **RWA e provisão** (Basileia III / IFRS 9).
- **Dono.** Área de Risco (CRO) / Comitê de Risco.
- **Risco controlado.** Concentração de **volume** em poucos nomes de alto risco — o que o
  controle físico (R4) não pega, pois R4 conta clientes e R3 pondera por R$ exposto.
- **Se relaxar.** Permite carteira de perda esperada maior. **Mas, na calibragem testada,
  isso não traria ganho**: R3 estava **não-ativa** (preço-sombra **zero**, folga de
  R$ 2.890). O gargalo é o orçamento, não o risco.
- **Se apertar.** Aqui está o achado mais acionável: como há folga de R$ 2.890, o banco pode
  **endurecer o teto de perda esperada sem abrir mão de um real de receita** — conservadorismo
  "de graça". Só passaria a custar retorno se o aperto consumisse toda a folga. Trade-off
  **rentabilidade vs. inadimplência** que, neste ponto de operação, está **frouxo**.

### 2.6 R4 — Controle de inadimplência física da carteira

- **Política representada.** Política de Apetite a Risco na dimensão **taxa de *default***
  (quantos clientes inadimplem, não quanto em R$). Garante que a safra otimizada não piore
  o indicador de inadimplência que os *stakeholders* monitoram.
- **Dono.** Área de Risco (CRO).
- **Risco controlado.** Deterioração da **taxa** de inadimplência da carteira. Por depender
  de contagem de clientes, é aplicada como **critério de aceitação em pós-processamento**:
  se a carteira estoura o baseline, o modelo aperta R3 em passos de 1 p.p. e re-otimiza.
- **Se relaxar.** Aceita safras com taxa de *default* maior; nos testes a inadimplência
  física resultante (**2,0%–2,2%**) ficou **abaixo** do baseline, ou seja, a régua também
  tem folga.
- **Se apertar.** Reduz o tamanho admissível da carteira e exclui perfis de PD mais alta —
  trade-off **escala vs. qualidade da safra**. É o controle que evita que a maximização de
  margem se faça às custas do indicador público de inadimplência.

### 2.7 Orçamento / volume total da carteira (`B`)

- **Política representada.** Planejamento de Capital e *Funding* — o orçamento de crédito a
  desembolsar no ciclo. Economicamente é onde entram **custo de capital, RWA e captação**
  que a FO ignora (§1.6a): `B` é o racionamento que disciplina o crescimento do *book*.
- **Dono.** Tesouraria/ALM e Comitê Executivo (apetite de crescimento e alocação de capital);
  do ponto de vista de Basileia III, é o **orçamento de RWA** disponível.
- **Risco controlado.** Sobre-extensão da carteira além do capital e do *funding*
  disponíveis.
- **Se relaxar.** É a **única alavanca de crescimento com retorno garantido** na calibragem
  atual: cada R$ 1.000 adicionais de orçamento geram entre **R$ 133 e R$ 210** de valor
  (preço-sombra 0,13–0,21), e a regra vale enquanto `B` ficar na faixa **R$ 9.000–15.000**;
  acima disso a base ótima muda e o ganho marginal cai. Na produção, subir `B` de R$ 10 mil
  para R$ 15 mil elevou o valor de R$ 1.354 → R$ 1.938 (M1) e R$ 1.634 → R$ 2.351 (M2).
- **Se apertar.** Corte direto de receita à taxa do preço-sombra. É a restrição que **de
  fato governa o resultado** hoje — daí o trade-off central ser **crescimento (capital) vs.
  retorno**, e não risco vs. retorno.

### 2.8 Discretização e piso operacional

- **Política representada.** Padrão operacional dos sistemas (limites em múltiplos de R$ 50)
  e **ticket mínimo** de R$ 200 — abaixo do qual a oferta não cobre o custo de servir.
- **Dono.** Operações / TI de Crédito.
- **Risco controlado.** Inviabilidade operacional e ofertas economicamente irrelevantes.
- **Efeito econômico.** Marginal por desenho: o arredondamento para baixo custa no máximo
  R$ 49 por cliente e o piso apenas materializa a decisão de **não ofertar** (substitui a
  variável binária, mantendo o problema como LP puro — §1.5). Apertar o piso encolhe a base
  atendida; afrouxá-lo admite ofertas que não se pagam.

### 2.9 Classificação dos riscos controlados e mecanismo de controle

Cada restrição pode ser lida na taxonomia clássica de riscos bancários — **crédito,
liquidez, concentração, regulatório e operacional**. A tabela abaixo indica o risco
predominante de cada grupo, os riscos secundários que ele tangencia e o mecanismo pelo
qual o controle é exercido.

| Restrição | Risco predominante | Riscos secundários | Mecanismo de controle |
|---|---|---|---|
| **R1 — Pré-filtragem** | Regulatório | Crédito (*affordability* aguda), reputacional | Exclusão *ex-ante* (*hard gate*): zera `L_i` antes da otimização, sem exceção comercial |
| **R2 — Teto por renda** | Concentração | Crédito | Teto absoluto por nome (*single-name cap*), escalonado por renda |
| **R5 — Alavancagem** | Crédito | Regulatório (crédito responsável) | Amarra `L_i` a um múltiplo da capacidade líquida, decrescente no risco (3×/2×/1×) |
| **R3 — Inadimplência financeira** | Crédito (perda esperada) | Concentração (volume exposto) | Teto da perda esperada ponderada por R$ exposto — proxy de PDD/RWA |
| **R4 — Inadimplência física** | Crédito (taxa de *default*) | — | Teto da taxa de *default* por contagem de clientes; aperto iterativo em pós-processo |
| **B — Orçamento / volume** | Liquidez / *funding* | Regulatório (capital/RWA) | Teto de desembolso total da safra |
| **Discretização e piso** | Operacional | — | Arredondamento a R$ 50 e *ticket* mínimo de R$ 200 |

A leitura por taxonomia revela a **assimetria de cobertura** do modelo: o risco de
**crédito** é controlado em três frentes (R3, R4, R5), a **concentração** *single-name* em
uma (R2), o **regulatório de elegibilidade** em uma (R1) e o **operacional** de sistema em
uma (discretização). Já o risco de **liquidez** aparece apenas de forma indireta e agregada
— como teto de desembolso (`B`), e não como casamento de ativos e passivos —, e os riscos
de **mercado, modelo e cauda** não são endereçados por nenhuma régua. Essa assimetria é o
objeto da subseção seguinte.

### 2.10 Lacunas: riscos relevantes não cobertos por nenhuma restrição

Nenhuma restrição do modelo cobre os riscos abaixo. Não se trata de defeito de
implementação, e sim do escopo deliberado de um LP de perda *esperada* (§1.6); mas, para a
leitura executiva, são exatamente as exposições que **precisam de um controle fora do
modelo**.

| Risco descoberto | Classe | Por que importa no Banco Pan | Onde a §1 já sinaliza |
|---|---|---|---|
| **Perda inesperada / risco de cauda** | Crédito | FO e R3/R4 controlam só a perda *esperada* (`PD·LGD`); não há variância, *VaR* nem estresse. A solução de canto concentra a carteira em **2 nomes**, elevando a cauda. | §1.5, §1.6c |
| **Liquidez / descasamento ALM** | Liquidez | `B` é teto de desembolso, não casamento de prazos; o cartão é rotativo e o *funding* não está modelado. | §1.6a |
| **Mercado / taxa de juros** | Mercado | Custo de captação e Selic fora do modelo; alta de juros amplia o *gap* entre margem calculada e margem econômica real. | §1.6a, §1.6 (macro) |
| **Risco de modelo** | Operacional/modelo | `PD`, propensão, `ρ = 0,25` e os *baselines* entram como insumos fixos; nada protege contra descalibragem ou *drift*. O `ρ` agregado é o elo mais frágil. | modelagem §B |
| **Pró-ciclicidade** | Crédito | `PD` e `LGD` fixos; nenhuma régua *forward-looking* ou *through-the-cycle*. Em recessão, baselines calibrados em período benigno não apertam sozinhos. | §1.6 (recessão) |
| **Concentração de receita** | Concentração | Receita 100% *interchange*; nenhuma régua diversifica a fonte. Um corte regulatório da tarifa derruba `Z` (±11,4% para ±10%). | §1.6d, §1.6 (sensibilidade) |
| **Concentração setorial/geográfica/safra** | Concentração | R2 é apenas *single-name*; não há limite por segmento ou região, e as safras são tratadas de forma independente. | R2 |
| **Conduta / viés de seleção** | Regulatório/reputacional | Além do *hard gate* R1, nada restringe exclusão de perfis, viés ou seleção adversa. | §1.6d-e |

### 2.11 Trade-offs econômicos das restrições

A §2.9 mostrou *quais* riscos cada restrição controla; esta lê os **trade-offs econômicos**
que surgem ao mover cada régua. O pano de fundo é o diagnóstico empírico: a única restrição
**ativa** é o orçamento `B` (preço-sombra R$ 0,13–0,21 por R$), enquanto as réguas de risco
têm folga. Isso inverte o trade-off de fundo — **não é risco × retorno, e sim capital ×
retorno** — e condiciona a leitura dos três trade-offs clássicos a seguir.

#### (a) Rentabilidade × inadimplência — relaxar o risco aumenta a margem? a que custo de PDD?

Na calibragem testada, **não**. A restrição de inadimplência financeira (R3) está
**não-ativa** (preço-sombra zero, folga de R$ 2.890) e o gargalo é o orçamento `B`. Relaxar
R3/R4 não adiciona um real de margem — só adicionaria se `B` também subisse.

O custo em **PDD** (provisão para devedores duvidosos) mede o preço de afrouxar: a PDD
equivale à perda esperada `Σ L_i·PD_i·LGD`, ou seja, `PD·LGD` por R$ concedido. Cada
**ponto percentual de PD adicional** admitido custa `LGD × 1 p.p. = 0,8%` do limite em PDD.
Como a margem líquida do cliente médio aprovado (`PD = 0,32`) é de apenas **+3,3%** do
limite (`0,28875 − 0,256`), bastam **~4 p.p.** de PD a mais (`PD ≈ 0,36 = PD*`) para zerá-la.
A janela para relaxar o risco mantendo margem positiva é, portanto, estreita — e já é
capturada pelo corte `PD*` da própria função objetivo, não pelas réguas R3/R4. **A alavanca
de margem não é afrouxar o risco**: o risco já está precificado na FO e ainda tem folga nas
restrições.

#### (b) Conversão × risco — afrouxar a elegibilidade aumenta o volume, mas qual o perfil marginal? há seleção adversa?

Afrouxar R1 admite clientes com `flag_filtro = 1` ou `CP_i ≤ 0` — o **perfil marginal** é o
cliente financeiramente estressado ou regulatoriamente vedado, isto é, o **pior crédito**,
de retorno esperado estruturalmente negativo. O volume sobe, a qualidade despenca.

Há **seleção adversa** em duas formas:

1. **Propensão × risco.** Como `c_i = P_contrato_i × margem`, se quem mais deseja o cartão
   (alta propensão) for também quem mais precisa de crédito (maior `PD`), o modelo
   super-pondera o perfil ávido-e-arriscado.
2. **Receita só de *interchange*.** A FO ignora os juros de rotativo e parcelado (§1.6d),
   gerados justamente por quem não paga à vista (risco médio a alto). O modelo então
   seleciona bons pagadores de baixo valor e **exclui o pagador de rotativo** — uma seleção
   adversa *contra o próprio pool de lucro* do cartão no Brasil.

Como `B` é o gargalo, o volume extra obtido afrouxando a elegibilidade apenas **deslocaria
clientes melhores** dentro do mesmo orçamento. O trade-off conversão × risco, aqui, é
desfavorável: ganha-se volume ruim e perde-se composição.

#### (c) Escala × precisão — as restrições de concentração limitam o crescimento? como calibrar?

A combinação de R2 (*single-name cap*) com a linearidade da FO produz uma **solução de
canto** que concentra a carteira (**2 aprovados** em 34–42 mil elegíveis). R2 limita o
crescimento por nome; relaxá-lo, porém, rende pouco — apenas **R$ 46 por R$ 1.000** de teto
adicional no melhor cliente — e **concentra ainda mais**. A dimensão de *precisão* aparece no
*pipeline* de produção: para escalar a ~1 milhão de clientes, a Decomposição de
Dantzig-Wolfe agrupa a base em *clusters* (score, renda, idade); *clusters* mais grosseiros
dão mais escala ao custo de precisão por cliente.

A calibração recomendada decorre do diagnóstico: como o ganho de relaxar R2 é pequeno e
concentrador, e como **não existe** uma régua de concentração de *carteira* (lacuna §2.10),
o caminho não é afrouxar R2, e sim **adicionar** um teto de concentração por nome/segmento
expresso como percentual de `B`.

### 2.12 Recomendação de calibração para o Banco Pan

O diagnóstico empírico — carteira **limitada por capital, não por apetite a risco** —
inverte a ordem natural das alavancas. A recomendação de calibração segue essa inversão:

| Alavanca | Recomendação | Justificativa econômica | Dono |
|---|---|---|---|
| **Orçamento `B`** | Calibrar ao apetite de crescimento e ao orçamento de capital/RWA; é a alavanca de retorno garantido (R$ 0,13–0,21 por R$, válida até ~R$ 15 mil) | Única restrição **ativa**; retorno marginal positivo e mensurável | Comitê de Capital / ALM |
| **Apetite a risco (R3/R4)** | **Apertar** os *baselines* para capturar a folga (até −R$ 2.890 sem perda) e criar *buffer* anticíclico; **não afrouxar** | A folga atual é conservadorismo "de graça"; afrouxar não gera receita | Área de Risco (CRO) |
| **Concentração de carteira** (régua nova) | Adicionar teto por nome/segmento como % de `B` | A solução de canto concentra em 2 nomes; cobre a lacuna de cauda/concentração | Comitê de Crédito + Risco |
| **Dependência do *interchange*** (monitoramento novo) | Cenário de corte regulatório da tarifa e teto de dependência da receita | `Z` varia ±11,4% para ±10% no *interchange* | Comitê Executivo |
| **`PD`/`LGD` *forward-looking*** | *Buffer* ou recalibragem *through-the-cycle*, alimentado por um índice macro composto antecipatório (no estilo do GSCPI) | Cobre a lacuna de pró-ciclicidade | Risco + Data Science |
| **Teto R2 e alavancagem `α`** | Manter conservadores | Relaxar rende pouco e aumenta concentração/superendividamento | Comitê de Crédito |

Em uma frase, a calibragem recomendada é **"crescer pelo orçamento, apertar o risco de
graça e fechar as lacunas de concentração, receita e ciclo"** — coerente com o fato de a
carteira ser limitada por capital, e não por apetite a risco.

### 2.13 Síntese

| Pergunta da tarefa | Resposta |
|---|---|
| Quais políticas as restrições representam? | **Crédito** (teto por renda R2, alavancagem R5, piso/discretização), **Apetite a Risco/RAS** (inadimplência financeira R3 e física R4), **Conformidade Regulatória** (pré-filtragem R1) e **Planejamento de Capital/Funding — Basileia III** (orçamento `B`). |
| Quais riscos são controlados? | Concentração *single-name* (R2), superendividamento/*affordability* (R5, R1), perda esperada e taxa de *default* da carteira (R3, R4), consumo de capital e *funding* (`B`), inviabilidade operacional (discretização). |
| Como se classificam por taxonomia? | **Crédito** (R3, R4, R5), **concentração** *single-name* (R2), **regulatório** (R1), **liquidez/*funding*** de forma agregada (`B`) e **operacional** (discretização). Cobertura assimétrica — crédito em três frentes; liquidez só indireta. |
| Que riscos ficam descobertos? | Perda **inesperada**/cauda, **liquidez/ALM** real, **mercado**/juros, **modelo**, **pró-ciclicidade**, concentração de **receita** (*interchange*) e de **segmento/safra**, e **conduta/seleção** — todos fora do alcance de um LP de perda esperada (§2.10). |
| Quem é o dono de cada régua? | **Comitê de Crédito** (R2, R5, operacional), **Área de Risco/CRO** (R3, R4), **Compliance/Regulatório** (R1), **Tesouraria/ALM + Comitê Executivo** (`B`). |
| O que muda ao relaxar/apertar? | A alavanca econômica relevante é o **orçamento `B`** (R$ 0,13–0,21 por R$, válido em R$ 9–15 mil): é a única régua **ativa**. As réguas de **risco têm folga** — podem ser apertadas sem custo de receita (R3: −R$ 2.890 sem perda) e afrouxá-las não cresce a carteira. O teto R2 só morde no melhor cliente, com ganho pequeno e concentrador. |
| Qual o trade-off de fundo? | **Não é risco × retorno** (o risco não está ativo), e sim **capital/crescimento × retorno**: a carteira é limitada por orçamento, não por apetite a risco — o que move a decisão para o Comitê de Capital, não para o Comitê de Risco. |
| Que calibração se recomenda? | **Crescer pelo orçamento** `B` (alavanca ativa), **apertar R3/R4** para capturar a folga sem custo de receita e **criar réguas novas** de concentração de carteira, dependência de *interchange* e *buffer* anticíclico (§2.12). |
