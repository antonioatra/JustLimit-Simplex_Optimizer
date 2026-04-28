# Modelagem Matemática e Representação do Problema

## Sumário

[1. Contexto do problema de otimização](#1-contexto-do-problema-de-otimização)  
[2. Dados relevantes para a modelagem](#2-dados-relevantes-para-a-modelagem)  
[3. Definição das variáveis de decisão](#3-definição-das-variáveis-de-decisão)  
[4. Formulação matemática da tomada de decisão](#4-formulação-matemática-da-tomada-de-decisão)  
[5. Objetivo do modelo](#5-objetivo-do-modelo)  
[6. Restrições que impactam a solução ótima](#6-restrições-que-impactam-a-solução-ótima)  


## 1) Contexto do problema de otimização

O Banco Pan é uma instituição financeira brasileira voltada ao crédito massificado para pessoas físicas, com forte presença em financiamento de veículos, crédito consignado e cartões de crédito. Parte central de sua operação consiste na concessão de cartões de crédito para clientes correntistas de diferentes perfis socioeconômicos, produto estratégico tanto para a geração de receita quanto para a inclusão financeira de públicos historicamente subatendidos pelo sistema bancário tradicional.

No processo de concessão de cartões, o banco precisa determinar, para cada cliente elegível, qual será o limite de crédito pré-aprovado. Tal decisão deve equilibrar simultaneamente os interesses do banco, que busca maximizar retorno financeiro, com a capacidade real de pagamento do cliente e com o risco de inadimplência associado a cada perfil.

O problema central reside no fato de que a relação entre limite concedido e resultado financeiro não é linear. Um limite muito baixo pode frustrar o cliente, reduzir o uso do produto e diminuir a receita gerada pelo cartão, especialmente a receita de interchange, que depende diretamente do volume transacionado. Por outro lado, um limite muito alto pode incentivar um endividamento incompatível com a capacidade financeira do cliente, elevando a probabilidade de inadimplência e, consequentemente, aumentando as perdas da instituição. Encontrar o ponto ótimo entre esses dois extremos, de forma individualizada para milhares de clientes simultaneamente, é um desafio que ultrapassa a capacidade de análise manual.

Além da calibração individual do limite, o banco precisa decidir quais clientes devem ou não receber oferta de crédito. Nem todo cliente elegível é, de fato, rentável para a instituição; clientes com probabilidade de inadimplência muito elevada podem apresentar retorno esperado negativo, independentemente do limite concedido. A decisão de ofertar ou não crédito é, portanto, tão importante quanto a decisão de quanto ofertar.

Atualmente, esse processo é conduzido de forma empírica, com base em regras de negócio estabelecidas pelo time de políticas de crédito a partir de análises históricas e julgamento especializado. Embora funcional, essa abordagem não garante a otimização global da carteira, pode ser inconsistente entre diferentes analistas e não incorpora de forma sistemática as múltiplas variáveis disponíveis sobre cada cliente. A ausência de uma metodologia formal de otimização implica, na prática, que o banco pode estar perdendo receita ao ser conservador demais com clientes de bom perfil, ou assumindo risco desnecessário ao ser liberal com clientes de perfil mais arriscado.

O desafio, portanto, é formular esse problema de decisão como um problema de otimização matemática que, dado um conjunto de clientes elegíveis com seus respectivos perfis de risco, propensão ao produto e capacidade de pagamento, determine simultaneamente quem deve receber oferta e qual limite deve ser concedido a cada um, de forma a maximizar o retorno esperado ajustado ao risco de toda a carteira, respeitando as restrições operacionais e de política de crédito da instituição.

