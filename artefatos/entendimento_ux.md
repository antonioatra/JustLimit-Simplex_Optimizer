# Entendimento da experiência do usuário

&emsp; Este projeto tem como objetivo desenvolver uma solução de otimização para definição de limites pré-aprovados de crédito no Banco Pan, equilibrando retorno financeiro e risco de inadimplência.

&emsp; Nesse contexto, as personas representam os principais atores envolvidos na utilização e impacto da solução, com destaque para o time de políticas de crédito, responsável por definir estratégias de concessão e aplicar as decisões no dia a dia do banco.

&emsp; A seguir, são apresentadas as personas construídas para o projeto, detalhando seus objetivos, comportamentos, dores e necessidades, com o intuito de orientar o desenvolvimento de uma solução aderente às demandas reais do negócio.

## 1. Personas

### Persona: Laura Alencar

<div style="text-align: center;">
  <img src="../assets/entendimento_ux/template_persona1.png" alt="Descrição da Persona - Laura Alencar" >
  <p><em>Figura 01: Visualização da Persona Cientista de Dados de Crédito (Laura Alencar).</em></p>
</div>

### Persona: Ricardo Almeida

<div style="text-align: center;">
  <img src="../assets/entendimento_ux/template_persona2.png" alt="Descrição da Persona - Ricardo Almeida" >
  <p><em>Figura 02: Visualização da Persona de Política de Crédito (Ricardo Almeida).</em></p>
</div>

### Persona: Antonio Santanna

<div style="text-align: center;">
  <img src="../assets/entendimento_ux/template_persona3.png" alt="Descrição da Persona - Antonio Santanna" >
  <p><em>Figura 03: Visualização da Persona Cliente Correntista Elegível ao Cartão de Crédito (Antonio Santanna).</em></p>
</div>

---

## 2. User Stories

&emsp; As user stories a seguir conectam o problema identificado, a solução proposta e as personas envolvidas no sistema. O problema central está na necessidade de definir limites de crédito de forma mais individualizada, explicável e alinhada ao risco de cada cliente. A solução atua como apoio à tomada de decisão, transformando dados e regras de crédito em recomendações estruturadas de limite. Nesse fluxo, Ricardo Almeida representa a persona usuária do sistema, pois será quem interage diretamente com o frontend para gerar, validar e comparar resultados; Laura Alencar, por sua vez, está relacionada à lógica técnica do modelo e aos impactos analíticos da solução.

#### **Persona: Laura Alencar**

**Função:** Cientista de Dados de Crédito.

**Meta:** Garantir que o modelo de otimização entregue decisões matematicamente próximas do ótimo, explicáveis e auditáveis, respeitando as restrições de risco da carteira.

> ⚠️ **Importante:** Laura **não é a persona usuária direta do frontend**. Ela não interage com a interface gerada para o gestor de políticas e sua relação com o sistema acontece de forma indireta, sendo afetada pelos resultados analíticos produzidos. As user stories a seguir representam **necessidades técnicas e analíticas** que a solução precisa atender para que Laura, enquanto responsável pela manutenção e uso do modelo como benchmark, consiga validar a coerência das decisões geradas e justificar tecnicamente os outputs.

| ID       | Descrição da História (User Story)                                                                                                                                                                                                                                | Critérios de Aceite                                                                                                                                                                                                | Indicador de Sucesso (KPI)                                                                           |
| :------- | :---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :--------------------------------------------------------------------------------------------------- |
| **US01** | **Como** cientista de dados de crédito, **quero** que o modelo respeite os benchmarks atuais de inadimplência física e financeira da carteira, **para** garantir que clientes mais arriscados não recebam limites desproporcionais à sua capacidade de pagamento. | • Inadimplência física da carteira otimizada ≤ baseline atual. <br> • Inadimplência financeira otimizada ≤ baseline atual.<br>• Restrições explícitas na formulação matemática.                                    | **Aderência de Risco:** % de cenários em que ambas as inadimplências respeitam o baseline.           |
| **US02** | **Como** cientista de dados de crédito, **quero** que o modelo aplique multiplicadores dinâmicos de alavancagem por faixa de score **para** garantir padronização das ofertas.                                                                                    | • Multiplicador variável por faixa de score_interno. <br> • Limite ≤ multiplicador × delta_capacidade_pagamento.<br> • Faixas de score documentadas e parametrizáveis.<br> • Linearidade preservada na formulação. | **Coerência de Alavancagem:** correlação positiva entre score e multiplicador efetivamente aplicado. |

---

#### **Persona: Ricardo Almeida**

**Função:** Gestor de Políticas de Crédito.

**Meta:** Utilizar o frontend do sistema para interagir com a solução de otimização de crédito, gerar limites recomendados, aplicar regras de política, validar restrições de capacidade de pagamento e comparar os resultados com a estratégia atual antes da tomada de decisão.

| ID       | Descrição da História (User Story)                                                                                                                                 | Critérios de Aceite                                                                                                                                                  | Indicador de Sucesso (KPI)                                                 |
| :------- | :----------------------------------------------------------------------------------------------------------------------------------------------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :------------------------------------------------------------------------- |
| **US03** | **Como** gestor de políticas de crédito, **quero** gerar um limite de crédito base para cada cliente, **para** iniciar a definição de oferta individualizada.      | • Gerar um valor de limite por cliente.<br>• Utilizar variáveis como PD, renda e capacidade de pagamento.<br>• Output estruturado (ex: tabela com cliente e limite). | **Cobertura de Geração:** % de clientes com limite calculado com sucesso.  |
| **US04** | **Como** gestor de políticas de crédito, **quero** aplicar regras de limite mínimo e múltiplos de valor, **para** garantir padronização das ofertas.               | • Garantir limite mínimo (ex: ≥ R$200).<br>• Ajustar limites para múltiplos (ex: R$50).<br>• Nenhum valor fora do padrão permitido.                                  | **Aderência de Formato:** % de limites respeitando padrões definidos.      |
| **US05** | **Como** gestor de políticas de crédito, **quero** validar os limites com base na capacidade de pagamento do cliente, **para** evitar superendividamento.          | • Limite não pode exceder múltiplo da capacidade de pagamento.<br>• Ajustar automaticamente casos fora da regra.<br>• Garantir consistência para todos os registros. | **Controle de Alavancagem:** % de clientes dentro da capacidade permitida. |
| **US06** | **Como** gestor de políticas de crédito, **quero** comparar os resultados da nova estratégia com a política atual, **para** validar ganhos antes da implementação. | • Comparar limites atuais vs. novos.<br>• Calcular diferença de risco e retorno.<br>• Gerar visão consolidada da comparação.                                         | **Ganho Incremental:** % de melhoria de retorno mantendo risco controlado. |

---

#### **Persona: Antonio Santanna**

**Função:** Cliente Correntista Elegível ao Cartão de Crédito.

**Meta:** Receber uma oferta de cartão de crédito pré-aprovado com limite compatível com sua renda, perfil de risco e capacidade de pagamento real. De forma que o produto não subestime seu perfil de bom pagador, nem o exponha a alavancagem excessiva.

> ⚠️ **Importante:** Antonio **não é a persona usuária da solução**. Ele não interage com o frontend nem com qualquer parte do sistema desenvolvido, sua relação com a solução é **totalmente indireta**, sendo o destinatário final das ofertas de crédito geradas pelo modelo de otimização. As user stories a seguir representam **necessidades do cliente final** que a lógica do modelo precisa atender para que as ofertas resultantes sejam coerentes. Embora Antonio nunca veja a interface, o sucesso da solução depende diretamente de quão bem o modelo captura e respeita suas necessidades reais.

| ID       | Descrição da História (User Story)                                                                                                                                                                                                    | Critérios de Aceite                                                                                                                                                                                                                                                                         | Indicador de Sucesso (KPI)                                                                                                       |
| :------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | :------------------------------------------------------------------------------------------------------------------------------- |
| **US07** | **Como** cliente correntista elegível, **quero** receber uma oferta de limite proporcional à minha renda e capacidade de pagamento, **para** que o cartão agregue valor ao meu planejamento financeiro sem comprometer meu orçamento. | • Limite ofertado proporcional ao `delta_capacidade_pagamento`.<br>• Multiplicador de alavancagem coerente com o perfil de risco do cliente.<br>• Limite dentro do intervalo permitido (≥ R$200, ≤ R$25.000, múltiplos de R$50).<br>• Oferta utilizando até 70%-80% da capacidade estimada. | **Adequação da Oferta:** % de ofertas dentro da faixa esperada de utilização (70%-80%) sobre a capacidade de pagamento.          |
| **US08** | **Como** cliente correntista elegível com bom histórico, **quero** que minha oferta reconheça meu perfil de menor risco, **para** que eu receba condições compatíveis com clientes de bom pagamento e não ofertas genéricas.          | • Multiplicador de alavancagem maior para clientes com `score_interno` mais alto.<br>• Diferenciação efetiva entre faixas de score na oferta final.<br>                                                                                                                                     | **Reconhecimento de Perfil:** correlação positiva entre `score_interno` e limite ofertado, com taxa de aceite acima do baseline. |


## 3. Jornada do Usuário

&emsp; Um mapa da jornada do usuário é uma representação estruturada que descreve as etapas, experiências, emoções e interações que um indivíduo percorre ao utilizar um sistema ou tomar decisões dentro de um determinado contexto. Essa ferramenta permite compreender a perspectiva do usuário ao longo do processo, evidenciando suas necessidades, dificuldades e oportunidades de melhoria. Dessa forma, a jornada do usuário contribui para o desenvolvimento de soluções mais eficientes, centradas no usuário e alinhadas aos objetivos do negócio.

&emsp; No contexto deste projeto, foi elaborada a jornada do usuário com base na persona Ricardo Almeida, gestor de políticas de crédito do Banco PAN, cuja principal responsabilidade é definir e ajustar estratégias de concessão de crédito, equilibrando risco e retorno. A jornada representa sua rotina de análise, decisão e acompanhamento da carteira de crédito, permitindo identificar pontos de ineficiência e oportunidades de melhoria que podem ser resolvidas por meio da solução proposta.

<div align="center"> 

<sub>Figura X - Jornada do Usuário Ricardo Almeida</sub>

<img src="../assets/entendimento_ux/jornada-usuario.png">

<sup>Fonte: Material produzido pelos autores (2026)</sup>

</div>

&emsp; Considerando a utilização da solução proposta, a jornada de Ricardo passa por uma transformação significativa, especialmente nos pontos relacionados à análise e à tomada de decisão. Em vez de depender de múltiplas fontes de dados e análises manuais, o gestor passa a contar com um sistema integrado, capaz de centralizar informações, identificar automaticamente padrões relevantes e fornecer insights acionáveis em tempo real. Dessa forma, a identificação de problemas deixa de ser reativa e passa a ocorrer de maneira proativa, permitindo antecipar riscos e agir com maior agilidade.

&emsp; A análise da jornada evidencia que, no cenário atual, o processo de tomada de decisão no contexto de crédito ainda apresenta limitações estruturais, como a fragmentação de dados, a baixa capacidade preditiva e a dependência de análises manuais. Esses fatores comprometem a eficiência operacional e dificultam respostas rápidas às mudanças no comportamento da carteira, especialmente em um contexto de concessão de crédito, no qual o tempo é um fator crítico. Nesse sentido, a solução proposta se mostra relevante ao atuar diretamente sobre essas limitações, promovendo uma abordagem mais estruturada, orientada a dados e alinhada às demandas do negócio.
