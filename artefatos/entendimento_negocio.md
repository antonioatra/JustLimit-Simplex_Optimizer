# Entendimento do Negócio

&emsp; Este projeto propõe o desenvolvimento de uma solução orientada por dados para apoiar a definição de limites de crédito para clientes pessoa física do Banco Pan. A concessão de crédito é uma das decisões mais relevantes dentro da operação bancária, pois afeta diretamente a rentabilidade, o risco de inadimplência e a sustentabilidade da carteira. Nesse contexto, o uso de modelos quantitativos e técnicas de otimização torna-se essencial para tornar o processo mais consistente, escalável e alinhado à estratégia do parceiro.

&emsp; O projeto está inserido na indústria financeira, mais especificamente no segmento de crédito para pessoa física, um dos principais pilares de receita dos bancos brasileiros. Em um ambiente competitivo e regulado, decisões de crédito deixaram de depender apenas de avaliações manuais e passaram a exigir modelos analíticos, regras automatizadas e infraestrutura digital. O Banco Pan, parceiro do projeto e instituição controlada pelo BTG Pactual, possui forte atuação em crédito massificado e vem ampliando sua presença digital, consolidando-se como um agente estratégico no varejo bancário.

&emsp; Nesse cenário, a definição de limites de crédito precisa equilibrar retorno financeiro, controle de risco e adequação à capacidade de pagamento do cliente, respeitando restrições operacionais, regulatórias e estratégicas. Além disso, o setor financeiro brasileiro vem avançando rapidamente na digitalização dos processos de concessão e monitoramento de crédito, impulsionado pelo uso intensivo de dados e pela evolução dos modelos preditivos. Assim, soluções robustas, explicáveis e aderentes ao negócio tornam-se diferenciais competitivos relevantes para instituições como o Banco Pan.

## 1. Matriz de avaliação de valor - Oceano Azul
...ESCREVER AQUI...

## 2. Matriz de risco

&emsp; A matriz de risco foi construída para identificar, classificar e interpretar os principais fatores que podem comprometer a efetividade da solução proposta. No contexto deste projeto, essa análise é especialmente relevante porque a definição de limites de crédito é uma atividade sensível, com impacto direto sobre a rentabilidade da carteira, o risco de inadimplência e a aderência às políticas internas do banco. Além de mapear ameaças, a matriz também permite evidenciar oportunidades associadas ao uso de uma abordagem quantitativa e otimizada no processo de concessão, apoiando a priorização de esforços, orientando ajustes de modelagem e ampliando a robustez da solução para aplicação em ambiente real.

&emsp; A classificação dos riscos foi realizada a partir da combinação entre probabilidade de ocorrência e impacto esperado no projeto ou no negócio, com base em uma escala qualitativa convertida em valores numéricos de 1 a 5. Na probabilidade, o valor 1 representa eventos muito improváveis e o valor 5 representa eventos muito prováveis; no impacto, o valor 1 indica efeito mínimo sobre a solução e o valor 5 indica efeito severo, com potencial para comprometer a aplicabilidade do modelo ou gerar consequências relevantes para o negócio. A classificação final foi definida pelo produto entre probabilidade e impacto, organizado nas seguintes faixas: baixo para resultados entre 1 e 6, médio para resultados entre 7 e 12, alto para resultados entre 13 e 20, e crítico para resultados entre 21 e 25.

### 2.1. Representação visual da matriz

<div align="center">
  <sub>Figura X - Representação Visual da Matriz de Risco</sub>
  <img src="../assets/entendimento_negocio/matriz.png" alt="Matriz de Risco">
  <sub>Fonte - Elaborado pelos autores (2026)</sub>
</div>

### 2.2. Identificação dos riscos

<div align="center">
<sub>Tabela X - Identificação dos Riscos</sub>
</div>

| **#** | **Risco** | **Causa** | **Impacto** | **P** | **I** | **Classificação** | **Justificativa** |
| :---: | :-------- | :-------- | :---------- | :---: | :---: | :---------------: | :---------------- |
| 1 | Formulação incorreta da rentabilidade | Simplificação da receita, como o uso isolado da receita transacional | Decisões financeiras distorcidas | 4 | 4 | Crítico | Nem todas as fontes de receita são consideradas no modelo |
| 2 | Representação inadequada da perda esperada | Uso direto da probabilidade padrão | Subestimação do risco | 3 | 5 | Alto | A PD isolada não captura completamente o comportamento de perda |
| 3 | Incompatibilidade com políticas do banco | Restrições incompletas ou mal formalizadas | Solução inviável | 5 | 5 | Crítico | Regras reais de concessão podem não estar totalmente modeladas |
| 4 | Má modelagem da relação entre limite e risco | Aproximação linear de uma relação complexa | Decisões incorretas | 5 | 3 | Alto | A relação real entre limite concedido e risco é não linear |
| 5 | Uso incorreto da capacidade de pagamento | Indicador imperfeito do comportamento financeiro | Alavancagem incorreta | 4 | 5 | Alto | A variável utilizada pode não refletir a realidade do cliente |
| 6 | Modelo não considera dinâmica temporal | Formulação estática do problema | Decisões desatualizadas | 5 | 2 | Médio | O crédito é dinâmico e o comportamento da carteira muda no tempo |
| 7 | Viés na distribuição de limites | Otimização favorece determinados perfis | Distorção da carteira | 3 | 3 | Médio | Pode gerar concentração excessiva em grupos específicos |
| 8 | Problema de escalabilidade | Complexidade computacional elevada | Não aplicável em produção | 2 | 3 | Baixo | A solução pode ter dificuldade para operar em larga escala |
| 9 | Dificuldade de integração técnica | Dependência de sistemas legados, APIs internas e requisitos de arquitetura | Atraso ou inviabilização da implantação | 5 | 4 | Alto | A solução pode exigir adaptações técnicas complexas para se conectar ao ambiente operacional do banco |
| 10 | Desalinhamento com métricas do banco | Uso de métricas diferentes das praticadas internamente | Avaliação incorreta | 2 | 5 | Médio | O banco pode operar com múltiplos indicadores e critérios próprios |
| 11 | Baixa explicabilidade da solução | Critérios matemáticos pouco transparentes para áreas de negócio | Resistência à adoção | 4 | 2 | Médio | Uma solução pouco explicável tende a gerar baixa confiança e dificuldade de validação interna |
| 12 | Problemas de governança e qualidade de dados | Bases incompletas, inconsistentes ou mal documentadas | Decisões enviesadas ou instáveis | 4 | 3 | Médio | A solução depende diretamente da qualidade dos dados para produzir recomendações confiáveis |

### 2.3. Análise dos principais riscos

&emsp; Os riscos mais críticos identificados estão relacionados à aderência ao negócio, à viabilidade de implantação e à confiabilidade dos dados utilizados pela solução. Mesmo uma formulação matematicamente consistente pode se tornar inviável caso não incorpore adequadamente as políticas internas do banco, as regras operacionais da concessão e os critérios efetivamente usados no processo decisório. Nesse sentido, destacam-se a incompatibilidade com políticas do banco, que compromete a aderência da solução às regras reais de crédito, a dificuldade de integração técnica com sistemas internos, que pode atrasar ou impedir a implantação, e os problemas de governança e qualidade de dados, que afetam diretamente a confiabilidade do modelo. Além disso, a baixa explicabilidade da solução pode dificultar sua aceitação pelas áreas de negócio, risco e compliance, reduzindo a probabilidade de implementação mesmo diante de resultados tecnicamente promissores.

### 2.4. Oportunidades

&emsp; Apesar dos riscos identificados, a solução também apresenta oportunidades relevantes para o parceiro, tanto do ponto de vista operacional quanto estratégico. A adoção de um modelo de otimização voltado à definição de limites de crédito pode contribuir para decisões mais consistentes, maior padronização e melhor equilíbrio entre risco e retorno.

<div align="center">
<sub>Tabela X - Oportunidades da Solução</sub>
</div>

| **#** | **Oportunidade** | **Benefício esperado** | **P** | **I** | **Classificação** | **Justificativa** |
| :---: | :--------------- | :--------------------- | :---: | :---: | :---------------: | :---------------- |
| 1 | Melhoria na precisão da concessão de crédito | Definições de limite mais aderentes ao perfil do cliente | 4 | 4 | Crítico | O uso de critérios quantitativos tende a tornar a decisão mais consistente e gerar benefício relevante para a qualidade da concessão |
| 2 | Aumento da rentabilidade ajustada ao risco | Melhor equilíbrio entre retorno financeiro e exposição à inadimplência | 5 | 5 | Crítico | A otimização permite incorporar simultaneamente objetivos de retorno e controle de risco, com alto potencial de impacto econômico |
| 3 | Padronização da tomada de decisão | Redução de variações excessivas entre análises semelhantes | 4 | 5 | Alto | A aplicação de um modelo estruturado reduz dispersões de critério e fortalece a consistência operacional |
| 4 | Maior transparência e auditabilidade das decisões de crédito | Facilidade para justificar, revisar e acompanhar os critérios utilizados | 3 | 4 | Médio | Regras explícitas e critérios formais tornam o processo mais rastreável, auditável e alinhado à governança |
| 5 | Maior escalabilidade do processo de aprovação | Capacidade de operar em maior volume com eficiência | 5 | 3 | Alto | Soluções automatizadas e analíticas favorecem decisões rápidas e replicáveis em larga escala |

## 3. Canvas da Proposta de Valor
... ESCREVER AQUI...

## 4. Análise Financeira do Projeto

&emsp; Esta seção apresenta a análise financeira preliminar da solução proposta, com o objetivo de demonstrar sua viabilidade econômica em um horizonte de 1 (um) ano. A análise está estruturada em três blocos principais: os custos associados à implementação e operação da solução, os benefícios econômicos estimados — expressos como ganhos incrementais de receita e redução de perdas por inadimplência — e o cálculo do ROI (Return on Investment), que sintetiza a relação entre retorno gerado e capital investido.

&emsp; Como o TAPI não apresenta orçamento fechado para esta iniciativa, todos os valores monetários utilizados são premissas justificadas, explicitamente declaradas ao longo do texto. Os números adotados foram construídos a partir da lógica do negócio definida pelo parceiro, de referências de mercado para projetos similares e de dados públicos do setor bancário brasileiro, garantindo coerência e rastreabilidade às estimativas apresentadas.

### 4.1 Premissas da Análise

&emsp; A modelagem considera exclusivamente os **efeitos incrementais** da solução, isto é, o impacto adicional gerado pela otimização da concessão de limites de crédito sobre a carteira existente — e não a receita total do banco.

&emsp; A função objetivo do projeto, conforme definido pelo parceiro, consiste na maximização da receita associada ao uso do cartão, dada pelos seguintes parâmetros:

- **Taxa média de utilização do limite:** 75% (faixa entre 70% e 80%)
- **Taxa de interchange:** 1,75%

&emsp; Assim, a receita esperada por cliente é proporcional a: `Limite concedido × 75% × 1,75%`

&emsp; Além disso, a solução incorpora explicitamente o risco de crédito, modelado a partir da probabilidade de inadimplência (PD) derivada do `score_interno`, bem como métricas observáveis como `over30mob3`, que permitem estimar a inadimplência física (proporção de clientes inadimplentes) e a inadimplência financeira (perda ponderada pelo valor concedido).

&emsp; Outras restrições operacionais relevantes incorporadas ao modelo:

- Limite máximo de crédito: R$ 25.000 (definido pelo parceiro)
- Limite dinâmico em função da variável `delta_capacidade_pagamento`
- Concessão condicionada à propensão de contratação (`score_propensao_contrato`)
- Clientes com `flag_filtro` ativo são excluídos da análise

&emsp; Desse modo, a solução impacta economicamente o parceiro por meio de: (i) maior eficiência na alocação de limites; (ii) aumento da conversão e ativação de crédito; e (iii) redução de perdas por inadimplência.

---

### 4.2 Investimento Inicial

&emsp; O investimento inicial corresponde aos custos de desenvolvimento e implementação da solução no ambiente do banco. Os valores abaixo são **premissas estimadas** com base em referências de mercado para projetos de ciência de dados em instituições financeiras de médio porte.

<div align="center">
<sub>Tabela X – Investimento Inicial da Solução</sub>
</div>

| **Componente**                   | **Valor (R$)** |
| :------------------------------- | -------------: |
| Desenvolvimento do modelo        |      150.000   |
| Integração com sistemas          |       60.000   |
| Testes e validação               |       30.000   |
| Governança e segurança de dados  |       20.000   |
| Implantação assistida            |       20.000   |
| **Total investimento inicial**   |  **280.000**   |

<div align="center">
<sub>Fonte: Elaborado pelos autores (2026)</sub>
</div>

---

### 4.3 Custos Operacionais Anuais

&emsp; Os custos operacionais correspondem às despesas recorrentes para manter a solução em funcionamento ao longo do primeiro ano. Os valores são **premissas estimadas** com base em referências de mercado para manutenção de modelos analíticos em ambiente bancário.

<div align="center">
<sub>Tabela X – Custos Operacionais Anuais</sub>
</div>

| **Componente**                   | **Valor (R$)** |
| :------------------------------- | -------------: |
| Monitoramento do modelo          |       60.000   |
| Infraestrutura computacional     |       40.000   |
| Ajustes periódicos               |       30.000   |
| Suporte analítico                |       20.000   |
| **Total custos anuais**          |  **150.000**   |

<div align="center">
<sub>Fonte: Elaborado pelos autores (2026)</sub>
</div>

---

### 4.4 Benefícios Econômicos Estimados

&emsp; A geração de valor da solução ocorre pela otimização conjunta de três dimensões: (i) **volume concedido com maior eficiência**, com alocação de limites mais aderente à capacidade de pagamento; (ii) **aumento da taxa de utilização e conversão**, com uso do cartão condicionado ao limite ofertado e à propensão de contratação; e (iii) **controle de risco**, com redução de perdas via seleção e ajuste de limites baseados na PD.

&emsp; Para quantificar os benefícios, são adotadas as seguintes **premissas de base**. Importante: o ganho de receita é estimado sobre a **carteira total** (todos os clientes beneficiados pela melhor alocação de limites), enquanto a redução de perdas incide sobre o **segmento de maior risco** (decil de clientes com maior PD, foco prioritário do controle de inadimplência). Essa distinção de escopo é intencional e reflete o mecanismo de ação da solução.

- **Receita base estimada da carteira analisada: R$ 24.000.000** — premissa derivada da aplicação da fórmula de receita por cliente sobre uma carteira hipotética de **1.000.000 de clientes** com limite médio de R$ 1.800, compatível com a escala de operações do Banco Pan no segmento de crédito massificado para pessoa física. Verificação: 1.000.000 × R$ 1.800 × 75% × 1,75% = **R$ 23.625.000 ≈ R$ 24.000.000**.
- **Base de perdas por inadimplência: R$ 10.000.000** — premissa estimada considerando que o modelo atua prioritariamente sobre o **decil de maior risco da carteira** (~100.000 clientes), segmento com exposição total concedida de R$ 180.000.000 (100.000 × R$ 1.800). Aplicando taxa de inadimplência financeira de 5,6% sobre esse segmento — taxa compatível com os dados do BCB (2023), que reportam inadimplência acima de 30 dias entre 5% e 8% para cartão de crédito em segmentos massificados de pessoa física —, obtém-se: 100.000 × R$ 1.800 × 5,6% = **R$ 10.080.000 ≈ R$ 10.000.000**.

---

### 4.5 Análise de Cenários

&emsp; Para garantir robustez à análise, foram considerados dois cenários com premissas distintas:

#### 4.5.1 Cenário Base (ganho moderado)

**Premissas:**

- **Ganho incremental de 3% sobre a receita base da carteira** (R$ 24.000.000), decorrente de melhor adequação entre limite ofertado e capacidade de pagamento do cliente em toda a carteira. Esse ganho reflete maior utilização efetiva do crédito concedido pela melhoria na alocação de limites, e é aplicado sobre a receita total dos 1.000.000 clientes.
- **Redução de 2% sobre o volume atual de perdas por inadimplência do segmento-alvo** (R$ 10.000.000), decorrente da filtragem mais eficiente de clientes com alta PD e do ajuste dos limites concedidos no decil de maior risco da carteira.

**Cálculo:**

**Receita incremental:**
> 3% × R$ 24.000.000 = **R$ 720.000**

**Redução de perdas:**
> 2% × R$ 10.000.000 = **R$ 200.000**

**Benefício total bruto:**
> R$ 720.000 + R$ 200.000 = **R$ 920.000**

**Benefício líquido (descontados os custos anuais):**
> R$ 920.000 − R$ 150.000 = **R$ 770.000**

**Cálculo do ROI:**
> ROI = (Benefício líquido / Investimento inicial) × 100
> ROI = (R$ 770.000 / R$ 280.000) × 100 = **275%**

---

#### 4.5.2 Cenário Conservador (ganho restrito)

**Premissas:**

- **Ganho incremental de 2% sobre a receita base da carteira** (R$ 24.000.000), representando menor ganho de eficiência do modelo na melhoria da utilização efetiva do crédito.
- **Redução de 1% sobre o volume atual de perdas por inadimplência do segmento-alvo** (R$ 10.000.000), representando impacto menor na filtragem e controle de risco do decil de maior risco.

**Cálculo:**

**Receita incremental:**
> 2% × R$ 24.000.000 = **R$ 480.000**

**Redução de perdas:**
> 1% × R$ 10.000.000 = **R$ 100.000**

**Benefício total bruto:**
> R$ 480.000 + R$ 100.000 = **R$ 580.000**

**Benefício líquido (descontados os custos anuais):**
> R$ 580.000 − R$ 150.000 = **R$ 430.000**

**Cálculo do ROI:**
> ROI = (Benefício líquido / Investimento inicial) × 100
> ROI = (R$ 430.000 / R$ 280.000) × 100 ≈ **154%**

---

### 4.6 Resumo Comparativo dos Cenários

<div align="center">
<sub>Tabela X – Comparativo de Cenários</sub>
</div>

| **Item**                    | **Cenário Base** | **Cenário Conservador** |
| :-------------------------- | ---------------: | ----------------------: |
| Receita incremental         |      R$ 720.000  |            R$ 480.000   |
| Redução de perdas           |      R$ 200.000  |            R$ 100.000   |
| Benefício total bruto       |      R$ 920.000  |            R$ 580.000   |
| Custos operacionais anuais  |     (R$ 150.000) |           (R$ 150.000)  |
| Benefício líquido           |      R$ 770.000  |            R$ 430.000   |
| Investimento inicial        |      R$ 280.000  |            R$ 280.000   |
| **ROI (1 ano)**             |        **275%**  |              **≈ 154%** |

<div align="center">
<sub>Fonte: Elaborado pelos autores (2026)</sub>
</div>

---

### 4.7 Interpretação dos Resultados

&emsp; Os resultados indicam que o projeto apresenta **viabilidade econômica consistente**, mesmo sob diferentes níveis de desempenho do modelo.

&emsp; No **cenário base**, o ROI de aproximadamente 275% reflete o alto potencial de geração de valor associado à otimização da concessão de crédito: cada real investido inicialmente gera, em 1 ano, aproximadamente R$ 2,75 em retorno líquido. Esse resultado é sustentado pela relação direta entre limite otimizado, utilização do cartão e receita de interchange — mecanismo central da função objetivo definida pelo parceiro.

&emsp; No **cenário conservador**, mesmo com ganhos reduzidos, o projeto mantém ROI superior a 100%, o que significa recuperação integral do investimento inicial com geração adicional de valor líquido de R$ 430.000. Esse resultado indica que a viabilidade do projeto **não depende de hipóteses otimistas**, mas sim de melhorias operacionais plausíveis e diretamente alinhadas à lógica do modelo.

&emsp; Adicionalmente, destacam-se como fatores que reforçam a solidez da análise:

- O modelo incorpora restrições reais do negócio (capacidade de pagamento, PD, limites máximos), tornando as premissas de ganho mais conservadoras e realistas.
- Os benefícios são recorrentes, ou seja, em anos futuros o retorno se mantém sem o custo de investimento inicial, elevando o ROI acumulado.
- A análise não considera benefícios secundários como ganhos de imagem, redução de provisões contábeis e melhora em indicadores regulatórios, que agregariam valor adicional.

&emsp; **Nota metodológica:** esta análise trata o investimento inicial como integralmente amortizado no primeiro ano, o que é uma simplificação aceitável para fins de avaliação prévia de viabilidade. Em uma análise financeira completa, recomenda-se complementar com VPL (Valor Presente Líquido) e TIR (Taxa Interna de Retorno) ao longo de um horizonte multi-anual.

---

### 4.8 Conclusão

&emsp; A análise financeira demonstra que a solução proposta apresenta retorno positivo já no primeiro ano de operação, com ROI entre 154% e 275% dependendo do cenário considerado. A robustez do resultado frente à variação das premissas, aliada ao alinhamento direto com a função objetivo definida pelo parceiro — maximização da receita ajustada ao risco —, confirma que o projeto é **economicamente viável e operacionalmente consistente**, com potencial relevante de geração de valor para o Banco Pan.

## 5. Referências

&emsp; BANCO CENTRAL DO BRASIL. **Relatório de Economia Bancária**. Brasília: BCB, 2023. Disponível em: https://www.bcb.gov.br. Acesso em: abr. 2026.

&emsp; BANCO CENTRAL DO BRASIL. **Relatório de Estabilidade Financeira**. Brasília: BCB, 2023. Disponível em: https://www.bcb.gov.br. Acesso em: abr. 2026.

&emsp; ASSOCIAÇÃO BRASILEIRA DAS EMPRESAS DE CARTÕES DE CRÉDITO E SERVIÇOS (ABECS). **Indicadores de mercado de cartões**. São Paulo: ABECS, 2023. Disponível em: https://www.abecs.org.br. Acesso em: abr. 2026.
