## 4. Implicações Estratégicas para o Banco Pan

A §1 leu a função objetivo, a §2 leu as restrições como políticas e a §3 leu as decisões
concretas do modelo. Esta seção sobe ao nível executivo: que postura de crédito o modelo
encarna, onde ele deve ser usado, quais riscos a adoção traz e se vale a pena implementá-lo.
O pano de fundo é o achado empírico das seções anteriores — **hoje a carteira é limitada por
capital, não por apetite a risco** (§2.11) —, que reordena toda a leitura estratégica.

### 4.1 O modelo é conservador, agressivo ou balanceado?

**Balanceado por desenho, conservador na operação atual — mas com vieses pró-risco
latentes.** A resposta muda conforme a camada que se olha.

- **O motor é agressivo.** A função objetivo persegue margem: ordena os clientes por `c_i`
  e despeja o limite máximo nos melhores até esgotar o orçamento (solução de canto, §1.5).
  Sozinha, ela tenderia a levar ao teto todo cliente elegível de `c_i` positivo, limitada
  apenas pelos filtros de elegibilidade e pelo teto individual (R2).
- **O cinturão é conservador.** O corte de rentabilidade `PD* ≈ 36,1%` nasce da própria FO
  (§1.4), e em volta dela as restrições R1–R5 travam elegibilidade, exposição *single-name*,
  alavancagem e perda esperada (§2). Mais decisivo: na calibragem testada o gargalo é o
  orçamento `B`, enquanto a inadimplência financeira (R3) ficou **não-ativa** — preço-sombra
  zero e folga de R$ 2.890 (§2.5). O modelo, neste cenário, deixou risco na mesa e esbarrou no capital, o que
  é, na prática, operar de forma conservadora.
- **O conservadorismo é parcialmente ilusório.** Os vieses da §1.6 mostram que a margem `c_i`
  não desconta custo de capital nem de captação (§1.6a) e usa `PD` e `LGD` fixos (§1.6,
  recessão). O modelo parece contido porque o orçamento o segura, não porque mede o risco por
  completo — medidos por RAROC, alguns clientes de `c_i` positivo destroem valor, e em
  recessão a perda realizada supera a esperada.

A conclusão estratégica é que a postura efetiva não está cravada na formulação: ela é
definida por dois parâmetros externos — o orçamento `B` (apetite de capital) e a calibragem
de R3/R4 (apetite de risco). O modelo desliza de conservador para agressivo no instante em
que o orçamento abre, sem que uma linha da função objetivo mude. Isso é flexibilidade e risco
de governança na mesma moeda.

### 4.2 Em que contexto ele deveria ser utilizado

O papel certo é o que a §1.5 já delimita: uma **camada de otimização de valor sobre a
política de score**, não um motor único de aprovação. Nesse papel, ele é forte em quatro
frentes:

- **Alocação de capital.** O preço-sombra do orçamento (entre R$ 0,13 e R$ 0,21 por R$ extra,
  válido na faixa R$ 9–15 mil) responde, com número, quanto rende cada real adicional de
  carteira. É o insumo que falta numa conversa de Tesouraria sobre quanto desembolsar no
  ciclo (§2.7).
- **Defesa quantitativa de política.** Como R3 tem folga, o modelo permite afirmar que, dentro
  da folga observada de R$ 2.890 e mantida a base ótima, apertar o *baseline* de perda esperada
  não reduz a receita projetada (§2.5) — conservadorismo de graça, e argumento direto para o
  CRO negociar apetite com o Comitê.
- **Priorização tática.** Pelo custo reduzido, o modelo separa quem entra na carteira com um
  pequeno empurrão de propensão dos clientes cujo `c_i` é estruturalmente negativo, que
  nenhuma campanha de ativação salva.
- **Simulação de cenários.** Por ser linear, decompõe choques simultâneos de orçamento,
  *interchange* e `LGD` de forma aditiva enquanto a base ótima não muda, respondendo *antes*
  de agir qual o efeito líquido de um trimestre adverso.

Os contextos em que ele **não** deve operar isolado:

- **Como aprovador único e automático.** A linearidade gera solução de canto e concentra a
  carteira (nos cenários restritivos, 2 aprovados de 34–42 mil elegíveis, §1.5). A decisão de
  limite precisa de supervisão humana sobre a concentração.
- **Como substituto do score.** O modelo consome `PD`, propensão e capacidade como insumos
  fixos; não os recalibra, e a normalização *min-max* da propensão é sensível à amostra
  (§1.6e).
- **Em janela de instabilidade do *interchange*** sem re-otimização frequente, já que `Z` é
  cerca de 8× mais sensível à tarifa do que ao risco (§1.6d): a consequência executiva é manter
  um gatilho de reotimização que dispara sempre que a tarifa mudar de forma relevante.
- **Como ferramenta de expansão para público novo.** Por construção ele otimiza *dentro* do
  já elegível e exclui perfis; não cria mercado em segmentos entrantes (§2.11b).

### 4.3 Principais riscos estratégicos da adoção

1. **Dependência da premissa comercial (*interchange*).** É o risco-rei. `Z` varia ±11,4%
   para ±10% na tarifa, contra ±1,4% para a `LGD` (§1.6d). A receita é 100% *interchange*,
   parâmetro dependente das bandeiras e do ambiente regulatório, fora do controle direto do
   banco; um corte
   regulatório derruba o resultado de uma vez. Não há régua que diversifique a fonte de
   receita (§2.10).

2. **Pró-ciclicidade.** `PD` e `LGD` entram fixos e os *baselines* de R3/R4 vêm do histórico
   recente; o corte de 36,1% também é fixo. Em recessão, a perda realizada supera a esperada e
   as recuperações pioram exatamente quando o risco sobe, mas o modelo continua aprovando
   clientes que já seriam deficitários (§1.6, recessão). Adotá-lo sem *buffer* anticíclico
   amplifica o ciclo; a mitigação direta é recalibrar `PD`/`LGD` de forma *forward-looking*,
   manter *buffer* anticíclico e submeter a parametrização a estresse macroeconômico periódico.

3. **Concentração e risco de cauda.** A solução de canto concentra o orçamento em poucos
   nomes e a FO ignora variância e perda extrema (§1.6c); não existe régua de concentração de
   *carteira*, apenas o teto *single-name* R2 (§2.10). A carteira ótima pode depender de uns
   poucos clientes e de eventos de cauda que nada no modelo enxerga.

4. **Subprecificação de capital.** A margem não desconta capital regulatório nem *funding*
   (§1.6a). Como o capital exigido cresce com o risco, ignorá-lo torna o cliente arriscado
   artificialmente atraente: por RAROC, parte da carteira "rentável" pode destruir valor.

5. **Risco de modelo.** `PD`, propensão, o fator de escala `ρ = 0,25` e os *baselines* são
   insumos fixos; nada protege contra descalibragem ou *drift*. O `ρ` agregado, que liga as
   duas escalas de inadimplência, é o elo mais frágil da formulação (modelagem §B, §2.10).

6. **Seleção adversa e conduta.** Como a receita modelada exclui os juros de rotativo e
   parcelado, o modelo pode subvalorizar perfis relevantes para a margem total do cartão — o
   pagador de rotativo, *pool* de lucro do cartão no Brasil — e supervalorizar perfis rentáveis
   apenas por *interchange*: seleção adversa contra a própria fonte de margem (§1.6d, §2.11b). Fora do *hard gate* R1, nada controla viés de
   seleção ou exclusão de perfis.

Soma-se a esses um risco operacional: o modelo só gera valor com re-otimização disciplinada
e gatilhos de re-execução (variação de *interchange* acima de 5%, de `LGD` acima de 10%, do
*baseline* acima de 0,5 p.p.). Sem essa rotina, ele vira um número defasado que pode gerar
falsa precisão decisória e enfraquecer a governança de crédito.

### 4.4 Recomendação

**Recomenda-se a implementação, de forma condicionada**, no papel para o qual o modelo foi
desenhado: camada de simulação, alocação de capital e governança de política, com a decisão
de limite **assistida**, e não autônoma. Não deve ser adotado como aprovador único nem como
ferramenta de expansão para público novo.

A justificativa é econômica antes de ser técnica. Na execução de escala total (safra M3), o
modelo identificou **1.639.207 clientes elegíveis**, com limite total recomendado de **R$ 2,81
bilhões** e rentabilidade líquida projetada de **R$ 371,33 milhões**, respeitando os
*baselines* históricos de inadimplência física e financeira. Mesmo descontando a incerteza
das *proxies*, a ordem de grandeza do retorno e o controle simultâneo das duas dimensões de
risco sustentam o uso. Mais relevante que o número final é o que o modelo torna explícito: o
**custo marginal de cada política de crédito**, auditável e reproduzível a cada ciclo (§1.5).
Abordagens de score puro entregam a previsão de risco, mas não dizem quanto custa apertar um
*baseline* ou subir um teto — e é essa informação que dá ao banco poder de negociação interno
e explicabilidade perante o regulador. Esse mesmo custo marginal sustenta decisões concretas do
ciclo: o orçamento de crédito, o apetite de risco e a defesa da política no Comitê de Crédito.

A recomendação é um **sim condicionado** a quatro pontos, todos coerentes com a calibração da
§2.12:

1. **Crescer pelo orçamento `B`**, a alavanca de retorno mais defensável no intervalo testado
   de preço-sombra positivo (R$ 0,13–0,21 por R$ extra), e calibrá-lo ao apetite de capital e
   RWA — não afrouxar o risco esperando crescimento.
2. **Apertar R3/R4** para capturar a folga sem custo de receita e criar *buffer* anticíclico,
   em vez de relaxá-las.
3. **Fechar as lacunas** que o LP não cobre: régua de concentração de carteira, monitoramento
   da dependência de *interchange* e recalibração *forward-looking* de `PD`/`LGD` (§2.10).
4. **Recalibrar `ρ` por segmento e a propensão** como prioridade de *roadmap*, por serem o
   ponto mais frágil, mantendo o modelo como **complemento** de validação cruzada aos modelos
   não-lineares já em uso.

Seria um **não** em dois cenários: se o objetivo for usá-lo como decisor único e automático
da concessão — papel que ele não cumpre com segurança, dada a concentração e a
subprecificação de capital; ou se a estratégia for crescer em segmentos novos e
sub-bancarizados, já que o modelo otimiza dentro do público elegível e exclui exatamente os
perfis que essa estratégia buscaria alcançar.

### 4.5 Síntese

| Pergunta da tarefa | Resposta |
|---|---|
| Conservador, agressivo ou balanceado? | **Balanceado por desenho, conservador na operação.** O motor (FO) é agressivo e busca margem, mas o gargalo hoje é o capital (`B` ativo) e o risco tem folga (R3 com preço-sombra zero). O conservadorismo é parcial: há vieses **pró-risco** (sem custo de capital) e **pró-cíclico** (`PD`/`LGD` fixos) que afloram se `B` abrir ou o ciclo virar. |
| Em que contexto deve ser usado? | Como **camada de otimização de valor e governança de capital** sobre a política de score: alocação de orçamento, defesa quantitativa de apetite, priorização tática e simulação *what-if*. Nunca como aprovador único nem para expandir em público novo. |
| Quais os principais riscos estratégicos? | Dependência do *interchange* (~8× mais sensível que o risco), **pró-ciclicidade**, **concentração/cauda** (solução de canto), **subprecificação de capital** (RAROC), **risco de modelo** (`ρ` agregado) e **seleção adversa** contra o pagador de rotativo. |
| Recomendaria a implementação? | **Sim, condicionado às quatro alavancas de calibração da §2.12:** crescer pelo orçamento `B`, apertar R3/R4 de graça, fechar as lacunas de concentração/*interchange*/ciclo e manter o modelo como complemento ao score — com a decisão de limite assistida, não autônoma. **Não**, se for usado como decisor único ou para crescer em público sub-bancarizado. |
