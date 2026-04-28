# Entendimento da experiência do usuário
&emsp; Este projeto tem como objetivo desenvolver uma solução de otimização para definição de limites pré-aprovados de crédito no Banco Pan, equilibrando retorno financeiro e risco de inadimplência.

&emsp; Nesse contexto, as personas representam os principais atores envolvidos na utilização e impacto da solução, com destaque para o time de políticas de crédito, responsável por definir estratégias de concessão e aplicar as decisões no dia a dia do banco.

&emsp; A seguir, são apresentadas as personas construídas para o projeto, detalhando seus objetivos, comportamentos, dores e necessidades, com o intuito de orientar o desenvolvimento de uma solução aderente às demandas reais do negócio.
## 1. Personas

### Persona: Laura Alencar


### Persona: Ricardo Almeida

<div style="text-align: center;">
  <img src="../assets/entendimento_ux/template_persona2.png" alt="Descrição da Persona - Carla Silva" >
  <p><em>Figura 02: Visualização da Persona de Política de Crédito (Ricardo Almeida).</em></p>
</div>


### Persona: Antonio Santanna


---

## 2. User Stories

&emsp; As user stories a seguir conectam o problema identificado, a solução proposta e as personas envolvidas no sistema. O problema central está na necessidade de definir limites de crédito de forma mais individualizada, explicável e alinhada ao risco de cada cliente. A solução atua como apoio à tomada de decisão, transformando dados e regras de crédito em recomendações estruturadas de limite. Nesse fluxo, Ricardo Almeida representa a persona usuária do sistema, pois será quem interage diretamente com o frontend para gerar, validar e comparar resultados; Laura Alencar, por sua vez, está relacionada à lógica técnica do modelo e aos impactos analíticos da solução.


#### **Persona: Laura Alencar**
**Função:** 
**Meta:** .

***
OBSERVACAO: COLOCAR DUAS USERS STORIES AQUI E LEMBRAR DE DEIXAR CLARO QUE ELA NAO É A PERSONA ALVO, VAI SER AFETADA PELA LOGICA DO MODELO
***

#### **Persona: Ricardo Almeida**
**Função:** Gestor de Políticas de Crédito  
**Meta:** Utilizar o frontend do sistema para interagir com a solução de otimização de crédito, gerar limites recomendados, aplicar regras de política, validar restrições de capacidade de pagamento e comparar os resultados com a estratégia atual antes da tomada de decisão.


| ID | Descrição da História (User Story) | Critérios de Aceite | Indicador de Sucesso (KPI) |
| :--- | :--- | :--- | :--- |
| **US03** | **Como** gestor de políticas de crédito, **quero** gerar um limite de crédito base para cada cliente, **para** iniciar a definição de oferta individualizada. | • Gerar um valor de limite por cliente.<br>• Utilizar variáveis como PD, renda e capacidade de pagamento.<br>• Output estruturado (ex: tabela com cliente e limite). | **Cobertura de Geração:** % de clientes com limite calculado com sucesso. |
| **US04** | **Como** gestor de políticas de crédito, **quero** aplicar regras de limite mínimo e múltiplos de valor, **para** garantir padronização das ofertas. | • Garantir limite mínimo (ex: ≥ R$200).<br>• Ajustar limites para múltiplos (ex: R$50).<br>• Nenhum valor fora do padrão permitido. | **Aderência de Formato:** % de limites respeitando padrões definidos. |
| **US05** | **Como** gestor de políticas de crédito, **quero** validar os limites com base na capacidade de pagamento do cliente, **para** evitar superendividamento. | • Limite não pode exceder múltiplo da capacidade de pagamento.<br>• Ajustar automaticamente casos fora da regra.<br>• Garantir consistência para todos os registros. | **Controle de Alavancagem:** % de clientes dentro da capacidade permitida. |
| **US06** | **Como** gestor de políticas de crédito, **quero** comparar os resultados da nova estratégia com a política atual, **para** validar ganhos antes da implementação. | • Comparar limites atuais vs. novos.<br>• Calcular diferença de risco e retorno.<br>• Gerar visão consolidada da comparação. | **Ganho Incremental:** % de melhoria de retorno mantendo risco controlado. |
