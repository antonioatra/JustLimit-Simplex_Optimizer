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

&emsp; Esta seção apresenta a análise financeira preliminar da solução proposta, com o objetivo de demonstrar sua viabilidade econômica em um horizonte de 1 (um) ano. A análise cobre o investimento inicial necessário para implementar a solução, os custos operacionais recorrentes, os benefícios econômicos estimados — expressos como ganhos incrementais de receita e redução de perdas por inadimplência — e o cálculo do ROI (Return on Investment), que sintetiza a relação entre retorno gerado e capital investido.

&emsp; Como o TAPI não apresenta orçamento fechado para esta iniciativa, todos os valores monetários utilizados são premissas justificadas, explicitamente declaradas ao longo do texto. Os números adotados foram construídos a partir da lógica do negócio definida pelo parceiro, de referências de mercado para projetos similares e de dados públicos do setor bancário brasileiro, garantindo coerência e rastreabilidade às estimativas apresentadas.

### 4.1 Premissas da Análise

&emsp; A modelagem considera exclusivamente os **efeitos incrementais** da solução, isto é, o impacto adicional gerado pela otimização da concessão de limites de crédito sobre a carteira existente — e não a receita total do banco.

&emsp; A função objetivo do projeto, informada pelo Banco Pan no kick-off<sup>4</sup>, consiste na maximização da receita associada ao uso do cartão, dada pelos seguintes parâmetros:

- **Taxa média de utilização do limite:** 75% (faixa entre 70% e 80%)<sup>1</sup>
- **Taxa de interchange:** 1,75%<sup>2</sup>

&emsp; Assim, a receita esperada por cliente é proporcional a: `Limite concedido × 75% × 1,75%`<sup>1,2</sup>

&emsp; Além disso, a solução incorpora explicitamente o risco de crédito, modelado a partir da probabilidade de inadimplência (PD) derivada do `score_interno`, bem como métricas observáveis como `over30mob3`<sup>4</sup>, que permitem estimar a inadimplência física (proporção de clientes inadimplentes) e a inadimplência financeira (perda ponderada pelo valor concedido).

&emsp; Outras restrições operacionais relevantes, igualmente informadas pelo Banco Pan no kick-off<sup>4</sup>:

- Limite máximo de crédito: R$ 25.000<sup>3</sup>
- Limite dinâmico em função da variável `delta_capacidade_pagamento`
- Concessão condicionada à propensão de contratação (`score_propensao_contrato`)
- Clientes com `flag_filtro` ativo são excluídos da análise

&emsp; Desse modo, a solução impacta economicamente o parceiro por meio de: (i) maior eficiência na alocação de limites; (ii) aumento da conversão e ativação de crédito; e (iii) redução de perdas por inadimplência.

---

### 4.2 Investimento Inicial

&emsp; O investimento inicial corresponde aos custos de desenvolvimento e implementação da solução no ambiente do banco. Os valores abaixo são **premissas estimadas**<sup>5</sup> com base em referências de mercado para projetos de ciência de dados em instituições financeiras de médio porte.

<div align="center">
<sub>Tabela X – Investimento Inicial da Solução</sub>
</div>

| **Componente**                   | **Valor (R$)** | **Fonte**                            |
| :------------------------------- | -------------: | :----------------------------------- |
| Desenvolvimento do modelo        |      150.000   | Robert Half (2025)                   |
| Integração com sistemas          |       60.000   | FEBRABAN Tec. Bancária (2024)        |
| Testes e validação               |       30.000   | Robert Half (2025)                   |
| Governança e segurança de dados  |       20.000   | FEBRABAN LGPD / SARB 025 (2021)      |
| Implantação assistida            |       20.000   | FEBRABAN Tec. Bancária (2024)        |
| **Total investimento inicial**   |  **280.000**   | —                                    |

<div align="center">
<sub>Fonte: Elaborado pelos autores (2026)</sub>
</div>

---

### 4.3 Custos Operacionais Anuais

&emsp; Os custos operacionais correspondem às despesas recorrentes para manter a solução em funcionamento ao longo do primeiro ano. Os valores são **premissas estimadas**<sup>5</sup> com base em referências de mercado para manutenção de modelos analíticos em ambiente bancário.

<div align="center">
<sub>Tabela X – Custos Operacionais Anuais</sub>
</div>

| **Componente**                   | **Valor (R$)** | **Fonte**                            |
| :------------------------------- | -------------: | :----------------------------------- |
| Monitoramento do modelo          |       60.000   | Robert Half (2025)                   |
| Infraestrutura computacional     |       40.000   | Azure Calculadora de Preços (2025)   |
| Ajustes periódicos               |       30.000   | Robert Half (2025)                   |
| Suporte analítico                |       20.000   | Robert Half (2025)                   |
| **Total custos anuais**          |  **150.000**   | —                                    |

<div align="center">
<sub>Fonte: Elaborado pelos autores (2026)</sub>
</div>

---

### 4.4 Benefícios Econômicos Estimados

&emsp; A geração de valor da solução ocorre por duas dimensões: **(i) receita incremental de interchange**, pela melhora na alocação de limites para clientes com capacidade de pagamento subutilizada; e **(ii) redução de perdas por inadimplência**, pelo ajuste de limites de clientes sobre-limitados no segmento de maior risco. Ambos os benefícios são calculados a partir de premissas concretas sobre o número de clientes impactados e o valor médio de ajuste de limite<sup>9</sup>, aplicadas diretamente à fórmula de receita informada pelo Banco Pan no kick-off<sup>1,2,4</sup>.

**Benefício 1 — Receita incremental de interchange**

&emsp; **Premissa:** o modelo identifica **10% da carteira** (100.000 clientes<sup>6,9</sup>) com limites abaixo do valor ótimo calculado a partir da `delta_capacidade_pagamento`<sup>4</sup>, e eleva o limite desses clientes em **R$ 250 em média**<sup>9</sup>.

> 100.000 × R$ 250 × 75%<sup>1</sup> × 1,75%<sup>2</sup> = **R$ 328.125 ≈ R$ 328.000/ano**

**Benefício 2 — Redução de perdas por inadimplência**

&emsp; **Premissa:** o modelo identifica **3% do decil de maior risco** (3.000 clientes de um total estimado de 100.000<sup>6,9</sup>) com exposição acima da capacidade real de pagamento, e reduz o limite desses clientes em **R$ 900 em média**<sup>9</sup> (de R$ 1.800<sup>7</sup> para R$ 900). A taxa de inadimplência aplicada é de 5,6%<sup>8</sup>.

> 3.000 × R$ 900 × 5,6%<sup>8</sup> = **R$ 151.200 ≈ R$ 151.000/ano** em perdas evitadas

---

### 4.5 Cálculo do ROI

**Benefício total bruto:**
> R$ 328.000 + R$ 151.000 = **R$ 479.000**

**Benefício líquido (descontados os custos operacionais anuais):**
> R$ 479.000 − R$ 150.000<sup>5</sup> = **R$ 329.000**

**Cálculo do ROI:**
> ROI = (Benefício líquido / Investimento inicial) × 100
> ROI = (R$ 329.000 / R$ 280.000<sup>5</sup>) × 100 = **≈ 118%**

---

### 4.6 Interpretação dos Resultados

&emsp; O ROI de aproximadamente 118% indica que o projeto é **economicamente viável**: o benefício líquido gerado no primeiro ano (R$ 329.000) supera o valor do investimento inicial (R$ 280.000), o que significa que a solução paga seu custo de implementação ainda no primeiro ano de operação, com geração adicional de valor de R$ 49.000.

&emsp; Esse resultado é conservador por construção: o benefício de receita considera apenas **10% dos clientes** como sub-limitados — parcela plausível para uma carteira nunca submetida a otimização algorítmica de limites —, e a redução de perdas incide sobre apenas **3% do decil de maior risco**<sup>9</sup>. Ambas as premissas representam o impacto mínimo esperado de um modelo que utiliza diretamente a PD e a `delta_capacidade_pagamento`<sup>4</sup> como critérios de ajuste.

&emsp; Adicionalmente, os benefícios são recorrentes: nos anos seguintes, o retorno de R$ 329.000 se mantém sem o custo do investimento inicial, elevando significativamente o ROI acumulado. A análise também não considera benefícios secundários como redução de provisões contábeis e melhora em indicadores regulatórios, que agregariam valor adicional.

&emsp; **Nota metodológica:** esta análise trata o investimento inicial como integralmente amortizado no primeiro ano, simplificação aceitável para fins de avaliação prévia de viabilidade. Em uma análise financeira completa, recomenda-se complementar com VPL (Valor Presente Líquido) e TIR (Taxa Interna de Retorno) ao longo de um horizonte multi-anual.

---

### 4.7 Conclusão

&emsp; A análise financeira demonstra que a solução proposta apresenta retorno positivo já no primeiro ano de operação, com ROI de aproximadamente 118%. O benefício líquido de R$ 329.000 supera o investimento inicial de R$ 280.000, confirmando que o projeto cobre seu custo de implementação dentro do próprio primeiro ano. A viabilidade do resultado decorre de premissas conservadoras e rastreáveis — impacto restrito a 10% da carteira na dimensão de receita e a 3% do decil de maior risco na dimensão de perdas —, o que torna a estimativa robusta mesmo sob desempenho moderado do modelo. O alinhamento direto com a função objetivo definida pelo parceiro no kick-off<sup>4</sup> — maximização da receita de interchange ajustada ao risco — confirma que o projeto é **economicamente viável e operacionalmente consistente**, com potencial de geração de valor crescente nos anos subsequentes.

---

### 4.8 Notas

**[1]** Taxa média de utilização do limite de crédito (faixa de 70% a 80%, valor central de 75% adotado na modelagem). Informado pelo Banco Pan no kick-off do projeto.

**[2]** Taxa de interchange de 1,75% sobre o volume transacionado no cartão de crédito. Informada pelo Banco Pan no kick-off do projeto. Compatível com as taxas de intercâmbio para cartões de crédito em operações de crédito massificado divulgadas pela ABECS (2023).

**[3]** Limite máximo de crédito de R$ 25.000 por cliente. Definido e informado pelo Banco Pan no kick-off do projeto.

**[4]** Variáveis operacionais (`score_interno`, `over30mob3`, `delta_capacidade_pagamento`, `score_propensao_contrato` e `flag_filtro`) e função objetivo de maximização da receita de interchange. Informados pelo Banco Pan no kick-off do projeto.

**[5]** Custos de mão de obra (desenvolvimento, testes, monitoramento, ajustes e suporte analítico) derivados das faixas salariais para profissionais de dados publicadas por Robert Half (2025). Custos de integração de sistemas e implantação assistida referenciados na FEBRABAN Pesquisa de Tecnologia Bancária (2024). Governança e segurança de dados balizados pela FEBRABAN LGPD / Norma SARB 025/21. Infraestrutura computacional estimada com base na Calculadora de Preços Microsoft Azure (2025).

**[6]** Carteira hipotética de 1.000.000 de clientes e decil de maior risco de 100.000 clientes. Estimativa dos autores, compatível com a escala de operações do Banco Pan no segmento de crédito massificado para pessoa física.

**[7]** Limite médio de R$ 1.800 por cliente. Estimativa dos autores, compatível com os dados de concessão de cartão de crédito para pessoa física no segmento de bancos de crédito massificado divulgados pelo Banco Central do Brasil (BCB, Nota de Crédito — Pessoas Físicas, 2023).

**[8]** Taxa de inadimplência financeira de 5,6%, estimativa pontual dentro da faixa de 5% a 8% reportada para cartão de crédito em segmentos massificados de pessoa física (acima de 30 dias de atraso). Banco Central do Brasil, Relatório de Economia Bancária, 2023.

**[9]** Premissas dos autores para dimensionamento do impacto do modelo, declaradas como hipóteses de viabilidade na ausência de dados sobre a política vigente de concessão do banco: **(a) 10% da carteira** como proporção de clientes sub-limitados — parcela plausível para uma carteira nunca submetida a otimização algorítmica de limites; **(b) +R$ 250** como ajuste médio de limite para esses clientes — equivalente a aproximadamente 14% do limite médio de R$ 1.800<sup>7</sup>, incremento modesto e compatível com revisão baseada em capacidade de pagamento; **(c) 3% do decil de maior risco** como proporção de clientes sobre-limitados — parcela mínima do segmento mais crítico; **(d) −R$ 900** como redução média de limite — equivalente a 50% do limite médio<sup>7</sup>, aplicável a clientes com PD elevada identificados pelo `score_interno`<sup>4</sup>.

---

## 5. Referências

&emsp; ROBERT HALF. **Guia Salarial 2025**. São Paulo: Robert Half, 2025. Faixas salariais para profissionais de tecnologia e dados no Brasil, incluindo cientistas de dados e engenheiros de machine learning. Disponível em: https://www.roberthalf.com/br/pt/insights/guia-salarial. Acesso em: abr. 2026.

&emsp; FEBRABAN — FEDERAÇÃO BRASILEIRA DE BANCOS. **Pesquisa FEBRABAN de Tecnologia Bancária 2024**. São Paulo: FEBRABAN, 2024. Inclui dados de investimento em TI, projetos de integração e implantação de soluções analíticas no setor bancário brasileiro. Disponível em: https://cmsarquivos.febraban.org.br/Arquivos/documentos/PDF/Pesquisa%20Febraban%20de%20Tecnologia%20Banc%C3%A1ria%202024.pdf. Acesso em: abr. 2026.

&emsp; FEBRABAN — FEDERAÇÃO BRASILEIRA DE BANCOS. **Guia Prático LGPD para o Setor Bancário / Norma SARB 025/21**. São Paulo: FEBRABAN, 2021. Orienta requisitos de governança de dados e segurança da informação para instituições financeiras no contexto da Lei Geral de Proteção de Dados. Disponível em: https://portal.febraban.org.br/noticia/3384/pt-br. Acesso em: abr. 2026.

&emsp; MICROSOFT AZURE. **Calculadora de Preços Azure**. 2025. Ferramenta de estimativa de custos de infraestrutura em nuvem para cargas de trabalho de machine learning e analytics. Disponível em: https://azure.microsoft.com/pt-br/pricing/calculator/. Acesso em: abr. 2026.

&emsp; BANCO CENTRAL DO BRASIL. **Nota de Crédito — Pessoas Físicas**. Brasília: BCB, 2023. Publicação mensal com dados de concessão, estoque e taxas de crédito para pessoas físicas. Disponível em: https://www.bcb.gov.br/estatisticas/notacredito. Acesso em: abr. 2026.

&emsp; BANCO CENTRAL DO BRASIL. **Relatório de Economia Bancária**. Brasília: BCB, 2023. Inclui dados de inadimplência por modalidade de crédito, segmento e prazo de atraso. Disponível em: https://www.bcb.gov.br/publicacoes/relatorioeconomiabancaria. Acesso em: abr. 2026.

&emsp; BANCO CENTRAL DO BRASIL. **Relatório de Estabilidade Financeira**. Brasília: BCB, 2023. Disponível em: https://www.bcb.gov.br/publicacoes/ref. Acesso em: abr. 2026.

&emsp; ASSOCIAÇÃO BRASILEIRA DAS EMPRESAS DE CARTÕES DE CRÉDITO E SERVIÇOS (ABECS). **Indicadores de mercado de cartões**. São Paulo: ABECS, 2023. Inclui dados sobre volume transacionado, taxas de intercâmbio e comportamento do mercado de cartões de crédito no Brasil. Disponível em: https://www.abecs.org.br. Acesso em: abr. 2026.
