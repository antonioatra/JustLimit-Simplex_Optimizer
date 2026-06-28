# Relatório de Sensibilidade — the financial partner / Otimização de Limite

Documento de números brutos. Cada tabela está no estilo Solver/Excel: a coluna "O que está sendo alterado" identifica a célula/parâmetro modificado em cada linha.

Fonte: `apps/algoritmo_simplex/analise_modelo/analise_sensibilidade.py` (scipy.optimize.linprog/HiGHS) sobre `apps/algoritmo_simplex/analise_modelo/csv_teste.csv`.

---

## Tabela 0 — Parâmetros fixos da execução

| Parâmetro | Símbolo | Valor |
|---|---|---|
| Volume total máximo | VOLUME_TOTAL_MAXIMO | 10.000,00 |
| Tempo médio de permanência (meses) | T | 22 |
| Taxa de utilização do limite | u | 0,7500 |
| Taxa de interchange | r_ic | 0,01750 |
| Loss Given Default | LGD | 0,8000 |
| Receita unitária (T·u·r_ic) | — | 0,288750 |
| Fator de conversão de PD | RHO | 0,2500 |
| Baseline inadimplência financeira | InadFinBase | 0,300000 |
| Baseline inadimplência física | InadFisBase | 0,300000 |
| Nº de clientes | n | 10 |
| **Z\* (ótimo primal)** | Z* | **2.521,4531** |

---

## Tabela 1 — Células Variáveis (relatório do dual)

Estilo Excel Solver — Relatório de Sensibilidade, seção "Células Variáveis". A coluna **Permitido Aumentar / Diminuir** define o intervalo em que o coeficiente c_i pode oscilar **sem que a base ótima mude** (mesma carteira aprovada). `1E+30` representa "infinito" (mesma convenção do Excel).

| Célula | Cliente | Valor Final L_i* | Custo Reduzido | Coef. Objetivo c_i | Permitido Aumentar | Permitido Diminuir | Status |
|---|---|---|---|---|---|---|---|
| L_1  | 9001 | 9.000,00 | 0,000000  | +0,256750 | 1E+30     | 0,046047  | Básica (teto individual ativo) |
| L_2  | 9002 | 0,00     | -0,030141 | +0,180563 | 0,030141  | 1E+30     | Não-básica |
| L_3  | 9003 | 1.000,00 | 0,000000  | +0,210703 | 0,046047  | 0,030141  | Básica |
| L_4  | 9004 | 0,00     | -0,067188 | +0,143516 | 0,067187  | 1E+30     | Não-básica |
| L_5  | 9005 | 0,00     | -0,042047 | +0,168656 | 0,042047  | 1E+30     | Não-básica |
| L_6  | 9006 | 0,00     | -0,130234 | +0,080469 | 0,130234  | 1E+30     | Não-básica |
| L_7  | 9007 | 0,00     | -0,158094 | +0,052609 | 0,158094  | 1E+30     | Não-básica |
| L_8  | 9008 | 0,00     | -0,226328 | -0,015625 | 0,226328  | 1E+30     | Não-básica (c_i < 0) |
| L_9  | 9009 | 0,00     | -0,248516 | -0,037813 | 0,248516  | 1E+30     | Não-básica (c_i < 0) |
| L_10 | 9010 | 0,00     | -0,210703 | 0,000000  | 0,210703  | 1E+30     | Não-básica (P_contrato=0) |

**Leitura (custo reduzido):** indica quanto c_i precisaria aumentar para a variável entrar na carteira. Ex.: L_2 precisaria de +0,0301; L_8 precisaria de +0,2263.

**Leitura (faixa de validade):**
- **Não-básicas** (L_2, L_4–L_10): `Permitido Aumentar` = |custo reduzido| (ponto exato em que entram); `Permitido Diminuir` = ∞ (já estão fora; piorar o coeficiente não muda nada).
- **L_1 (básica e cravada no teto)**: pode receber c_i tão alto quanto se queira (`Aumentar = ∞`) — já está no cap individual; mas se c_i cair mais de **0,046**, sai da base.
- **L_3 (variável de "ajuste" do volume total)**: faixa estreita dos dois lados — se c_3 cair 0,0301 chega ao patamar de L_2 (cliente 9002 entra no lugar); se c_3 subir 0,046 chega ao patamar de L_1 e disputa o cap individual.

---

## Tabela 2 — Restrições (relatório do dual)

Estilo Excel Solver — Relatório de Sensibilidade, seção "Restrições". As colunas **Permitido Aumentar / Diminuir** delimitam a faixa em que o **preço-sombra permanece válido** — fora dela, a base ótima muda e o preço-sombra precisa ser recalculado.

| Célula | Nome da Restrição | LHS no ótimo | RHS | Folga | Preço-sombra | Permitido Aumentar | Permitido Diminuir | Status |
|---|---|---|---|---|---|---|---|---|
| C_1  | Teto individual cliente 9001 | 9.000,00 | 9.000,00 | 0,00 | **+0,046047** | 1.000,00 | 5.000,00 | ATIVA |
| C_2  | Teto individual cliente 9002 | 0,00 | 7.500,00 | 7.500,00 | 0 | 1E+30 | 7.500,00 | folga |
| C_3  | Teto individual cliente 9003 | 1.000,00 | 6.000,00 | 5.000,00 | 0 | 1E+30 | 5.000,00 | folga |
| C_4  | Teto individual cliente 9004 | 0,00 | 4.500,00 | 4.500,00 | 0 | 1E+30 | 4.500,00 | folga |
| C_5  | Teto individual cliente 9005 | 0,00 | 5.400,00 | 5.400,00 | 0 | 1E+30 | 5.400,00 | folga |
| C_6  | Teto individual cliente 9006 | 0,00 | 4.800,00 | 4.800,00 | 0 | 1E+30 | 4.800,00 | folga |
| C_7  | Teto individual cliente 9007 | 0,00 | 4.200,00 | 4.200,00 | 0 | 1E+30 | 4.200,00 | folga |
| C_8  | Teto individual cliente 9008 | 0,00 | 2.400,00 | 2.400,00 | 0 | 1E+30 | 2.400,00 | folga |
| C_9  | Teto individual cliente 9009 | 0,00 | 1.000,00 | 1.000,00 | 0 | 1E+30 | 1.000,00 | folga |
| C_10 | Teto individual cliente 9010 | 0,00 | 1.000,00 | 1.000,00 | 0 | 1E+30 | 1.000,00 | folga |
| C_11 | Volume total da carteira (Σ L_i) | 10.000,00 | 10.000,00 | 0,00 | **+0,210703** | 5.000,00 | 1.000,00 | ATIVA |
| C_12 | Risco financeiro Σ(ρ·PD_i − InadFinBase)·L_i | -2.890,00 | 0,00 | 2.890,00 | 0 | 1E+30 | 2.890,00 | folga |

**Leitura (preço-sombra):** aumento marginal de Z\* por +1 unidade na RHS. Só restrições ativas têm preço-sombra ≠ 0.

**Leitura (faixa de validade — o que mais importa para decisão):**
- **C_11 (volume total) — RHS válida em [9.000; 15.000]**: cada R$ 1 adicional rende R$ 0,2107 enquanto o budget estiver nessa janela. Acima de R$ 15.000 a base muda (outro cliente ativa seu teto individual e o ganho marginal cai). Abaixo de R$ 9.000 também muda (L_1 deixa de bater no cap).
- **C_1 (teto individual do 9001) — RHS válida em [4.000; 10.000]**: o preço-sombra 0,0460 vale nessa faixa. Ou seja, dá para subir o cap deste cliente em até R$ 1.000 (de 9k para 10k) ganhando R$ 46/k adicional; acima disso o ganho marginal muda.
- **Restrições com folga (C_2–C_10, C_12)**: `Permitido Diminuir` = folga atual; significa que o gestor pode "apertar" essas RHS até o valor consumido pela carteira sem perda nenhuma de Z\*. Útil para sustentar limites mais conservadores sem custo de receita.

---

## Tabela 3 — Sensibilidade: perturbação do LGD (cláusula da função objetivo)

Cada linha modifica **apenas o LGD** e re-resolve o LP. Tomada de decisão em ambiente realve o LP. Os demais parâmetros permanecem fixos.

| Cenário | O que está sendo alterado | Valor original | Valor novo | Δ% | Z resultante | ΔZ | ΔZ % | Aprovados |
|---|---|---|---|---|---|---|---|---|
| 1 | LGD | 0,80 | 0,7200 | -10% | 2.556,2531 | +34,8000 | +1,38% | 2/10 |
| 2 | LGD | 0,80 | 0,7600 | -5%  | 2.538,8531 | +17,4000 | +0,69% | 2/10 |
| 3 | LGD | 0,80 | 0,8000 | 0%   | 2.521,4531 | 0,0000   | 0,00%  | 2/10 |
| 4 | LGD | 0,80 | 0,8400 | +5%  | 2.504,0531 | -17,4000 | -0,69% | 2/10 |
| 5 | LGD | 0,80 | 0,8800 | +10% | 2.486,6531 | -34,8000 | -1,38% | 2/10 |

---

## Tabela 4 — Sensibilidade: perturbação da taxa de interchange (FO)

Cada linha modifica **apenas o r_ic** e re-resolve o LP. Os demais parâmetros permanecem fixos.

| Cenário | O que está sendo alterado | Valor original | Valor novo | Δ% | Z resultante | ΔZ | ΔZ % |
|---|---|---|---|---|---|---|---|
| 1 | taxa_interchange (r_ic) | 0,01750 | 0,01575 | -10% | 2.234,5078 | -286,9453 | -11,38% |
| 2 | taxa_interchange (r_ic) | 0,01750 | 0,01663 | -5%  | 2.377,9805 | -143,4727 | -5,69%  |
| 3 | taxa_interchange (r_ic) | 0,01750 | 0,01750 | 0%   | 2.521,4531 | 0,0000    | 0,00%   |
| 4 | taxa_interchange (r_ic) | 0,01750 | 0,01838 | +5%  | 2.664,9258 | +143,4727 | +5,69%  |
| 5 | taxa_interchange (r_ic) | 0,01750 | 0,01925 | +10% | 2.808,3984 | +286,9453 | +11,38% |

---

## Tabela 5 — Sensibilidade: perturbação do RHS (validação dos preços-sombra)

Cada linha modifica **apenas a RHS de uma restrição** e re-resolve o LP. O ΔZ observado deve bater com o preço-sombra correspondente.

| Cenário | O que está sendo alterado | RHS original | RHS novo | Δ RHS | Z resultante | ΔZ observado | Preço-sombra · Δ RHS | Confere? |
|---|---|---|---|---|---|---|---|---|
| 1 | RHS de C_1 (teto cliente 9001) | 9.000 | 9.001 | +1 | 2.521,4992 | +0,046047 | +0,046047 | ✓ |
| 2 | RHS de C_2 (teto cliente 9002) | 7.500 | 7.501 | +1 | 2.521,4531 | 0,000000  | 0,000000  | ✓ (folga) |
| 3 | RHS de C_3 (teto cliente 9003) | 6.000 | 6.001 | +1 | 2.521,4531 | 0,000000  | 0,000000  | ✓ (folga) |
| 4 | RHS de C_12 (risco financeiro) | 0       | +1e-4   | +1e-4 | 2.521,4531 | 0,000000  | 0,000000  | ✓ (folga) |
| 5 | RHS de C_12 (risco financeiro) | 0       | -1e-4   | -1e-4 | 2.521,4531 | 0,000000  | — | ✓ (folga absorve) |

---

## Tabela 6 — Resumo executivo

| # | Indicador | Valor | Implicação |
|---|---|---|---|
| 1 | Preço-sombra do volume total | **R$ 0,2107 / R$** | Cada R$ 1.000 a mais de budget gera ≈ R$ 210,70 |
| 2 | Faixa de validade do preço-sombra do volume | **RHS ∈ [9.000; 15.000]** | A regra "+R$ 210,70 por R$ 1.000" vale só dentro desse intervalo; fora, a base ótima muda |
| 3 | Preço-sombra do teto do cliente 9001 | **R$ 0,0460 / R$** | Único teto individual que limita a carteira |
| 4 | Faixa de validade do preço-sombra do 9001 | **RHS ∈ [4.000; 10.000]** | Dá para subir o cap em até +R$ 1.000 mantendo a regra; acima disso, recalcular |
| 5 | Preço-sombra do risco financeiro | 0 (folga 2.890) | Restrição não está custando retorno; pode-se apertar a RHS em até -2.890 sem perda |
| 6 | Elasticidade Z em relação a LGD | ±1,38% para ±10% | Receita pouco sensível ao parâmetro de perda |
| 7 | Elasticidade Z em relação a r_ic | ±11,38% para ±10% | Receita altamente sensível à taxa de interchange |
| 8 | Estabilidade da base ótima (±10% nos parâmetros da FO) | Mantida | Mesmos 2 clientes aprovados em todas as perturbações |
| 9 | Maior custo reduzido (gap p/ entrar) | L_2 = 0,0301 | Cliente 9002 é o próximo "candidato a entrar" — bastam +R$ 0,03 no coeficiente |

---

## Observações sobre o uso destes números

1. **Os números acima vêm exclusivamente do solver de referência (scipy/HiGHS)** — esta branch é dedicada a obter os valores duais; o Simplex manual do projeto não calcula explicitamente o dual.
2. **A amostra é um conjunto sintético de 10 clientes** (`csv_teste.csv`), escolhido para ilustração. Em produção a magnitude dos preços-sombra muda, mas a interpretação econômica de cada um permanece a mesma.
3. **Preços-sombra são válidos enquanto a base ótima não muda** — para variações grandes na RHS, é necessário re-resolver e comparar Z\*.
