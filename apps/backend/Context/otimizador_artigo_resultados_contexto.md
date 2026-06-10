# Contexto para continuidade - Experimentos da seção 5

Este arquivo registra o contexto atual dos experimentos usados na seção
`## 5. Resultados` do artigo, para que outro agente consiga continuar o trabalho
sem depender da conversa anterior.

## Localização dos arquivos principais

- Backend: `/home/inteli/Documents/g02/apps/backend`
- Artigo: `/home/inteli/Documents/g02/artefatos/artigo.md`
- Parquets originais:
  - `/home/inteli/Documents/g02/base_ref_M1_v2.parquet`
  - `/home/inteli/Documents/g02/base_ref_M2_v2.parquet`
- Recortes gerados:
  - `/home/inteli/Documents/g02/recorte-M1.parquet`
  - `/home/inteli/Documents/g02/recorte-M2.parquet`
  - `/home/inteli/Documents/g02/recorte-tokens-150000.csv`
- Scripts do experimento:
  - `/home/inteli/Documents/g02/apps/backend/scripts/criar_recortes_parquet.py`
  - `/home/inteli/Documents/g02/apps/backend/scripts/executar_cenarios_base.py`
  - `/home/inteli/Documents/g02/apps/backend/scripts/executar_sensibilidade_lgd_volume.py`
  - `/home/inteli/Documents/g02/apps/backend/scripts/otimizacao_experimentos.py`
- Resultados salvos:
  - `/home/inteli/Documents/g02/apps/backend/scripts/resultados_otimizacao/cenarios_base.csv`
  - `/home/inteli/Documents/g02/apps/backend/scripts/resultados_otimizacao/cenarios_base.json`
  - `/home/inteli/Documents/g02/apps/backend/scripts/resultados_otimizacao/cenarios_sensibilidade.csv`
  - `/home/inteli/Documents/g02/apps/backend/scripts/resultados_otimizacao/cenarios_sensibilidade.json`

## Estado validado dos dados

Os dois Parquets originais possuem o mesmo esquema:

- `base_ref_M1_v2.parquet`: 500.000 linhas, 17 colunas, safra `M1`
- `base_ref_M2_v2.parquet`: 500.000 linhas, 17 colunas, safra `M2`
- Cada arquivo possui 500.000 tokens únicos.
- A interseção de tokens entre M1 e M2 é de 500.000 tokens.

Interpretação adotada: M1 e M2 representam os mesmos clientes observados em duas
safras diferentes. Portanto, para evitar duplicidade de token em métricas do fluxo
REST, M1 e M2 devem ser executadas separadamente, não empilhadas no mesmo run.

## Desenho experimental adotado

Foi feita amostragem pareada:

1. Sortearam-se 150.000 tokens comuns entre M1 e M2.
2. O recorte A corresponde aos 150.000 registros desses tokens na safra M1:
   `/home/inteli/Documents/g02/recorte-M1.parquet`.
3. O recorte B corresponde aos mesmos 150.000 tokens na safra M2:
   `/home/inteli/Documents/g02/recorte-M2.parquet`.

Isso permite comparar as safras controlando a composição da amostra, pois os
clientes são os mesmos nos dois recortes.

## Comandos executados

Criação dos recortes:

```bash
python3 scripts/criar_recortes_parquet.py --n-tokens 150000 --seed 42
```

Execução dos cenários base:

```bash
python3 scripts/executar_cenarios_base.py --lgd 0.80 --volume-max 10000
```

Execução dos cenários de sensibilidade:

```bash
python3 scripts/executar_sensibilidade_lgd_volume.py --lgd-alt 0.90 --volume-max-alt 15000
```

Validação de sintaxe dos scripts:

```bash
python3 -m py_compile \
  scripts/otimizacao_experimentos.py \
  scripts/criar_recortes_parquet.py \
  scripts/executar_cenarios_base.py \
  scripts/executar_sensibilidade_lgd_volume.py
```

## Parâmetros dos cenários

Cenários base:

- A: M1, LGD = 0,80, `volume_max` = R$10.000
- B: M2, LGD = 0,80, `volume_max` = R$10.000
- Taxa de uso = 0,75
- Taxa de interchange = 0,0175
- Tempo médio = 22 meses
- Limite máximo individual = R$25.000

Cenários de sensibilidade:

- A2: M1, LGD = 0,90, `volume_max` = R$15.000
- B2: M2, LGD = 0,90, `volume_max` = R$15.000
- Demais parâmetros iguais ao cenário base.

Justificativa da mudança:

- A análise dos preços sombra dos cenários base mostrou que a restrição de
  volume total estava ativa nos dois recortes.
- O preço sombra de `volume_max` foi positivo:
  - A_base_M1: 0,1329917178
  - B_base_M2: 0,1604963100
- A restrição de inadimplência financeira teve preço sombra zero nos dois casos.
- Logo, o principal gargalo observado foi o orçamento global de crédito, e não a
  restrição financeira de risco.
- Por isso, o cenário alternativo aumentou `volume_max` em 50%, de R$10.000 para
  R$15.000, combinado com estresse conservador de LGD de 0,80 para 0,90.

Essa justificativa já foi incorporada ao `artigo.md`, na seção `## 5. Resultados`.

## Resultados coletados

### Cenários base

| Cenário | Safra | Elegíveis | Aprovados | Volume final | Valor final | Inad. física | Preço sombra volume | Preço sombra risco financeiro |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A_base_M1 | M1 | 34.382 | 2 | R$9.950 | R$1.354,45 | 0,022375 | 0,132992 | 0 |
| B_base_M2 | M2 | 41.816 | 2 | R$9.950 | R$1.633,97 | 0,020375 | 0,160496 | 0 |

### Cenários de sensibilidade

| Cenário | Safra | Elegíveis | Aprovados | Volume final | Valor final | Inad. física | Preço sombra volume | Preço sombra risco financeiro |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A2_sens_M1 | M1 | 34.382 | 2 | R$14.950 | R$1.938,18 | 0,022375 | 0,127871 | 0 |
| B2_sens_M2 | M2 | 41.816 | 2 | R$14.950 | R$2.350,87 | 0,020375 | 0,153832 | 0 |

Observação: o número de aprovados permaneceu igual a 2 mesmo após aumento de
`volume_max`, indicando que o orçamento global ainda é bastante restritivo para
amostras de 150.000 clientes.

## Comparações planejadas no artigo

- A vs B: efeito temporal entre safras com os mesmos clientes e os mesmos parâmetros.
- A vs A2: sensibilidade dos parâmetros na safra M1.
- B vs B2: sensibilidade dos parâmetros na safra M2.
- `(A2 - A) vs (B2 - B)`: consistência do efeito dos parâmetros entre safras.

## Observações técnicas importantes

1. `volume_max` é o teto global da carteira, isto é, o máximo de crédito total que
   pode ser concedido na execução.
2. `limite_maximo` é o teto individual por cliente.
3. O valor R$10.000 de `volume_max` é muito restritivo para 150.000 linhas. Isso
   explica o baixo número de aprovados.
4. O fluxo REST atual pode distorcer métricas agregadas quando há tokens repetidos,
   porque algumas funções indexam resultados apenas por `token`. Como M1 e M2 têm
   os mesmos tokens, executar as duas safras empilhadas no mesmo run pode sobrescrever
   resultados por token.
5. Os scripts criados rodam os Parquets separadamente, evitando esse problema.
6. Os scripts usam uma implementação auxiliar de Dantzig-Wolfe que expõe os preços
   duais finais do mestre para análise de preço sombra.

## Arquivos alterados/criados

Criados no backend:

- `Context/otimizador_artigo_resultados_contexto.md`
- `scripts/otimizacao_experimentos.py`
- `scripts/criar_recortes_parquet.py`
- `scripts/executar_cenarios_base.py`
- `scripts/executar_sensibilidade_lgd_volume.py`
- `scripts/resultados_otimizacao/cenarios_base.csv`
- `scripts/resultados_otimizacao/cenarios_base.json`
- `scripts/resultados_otimizacao/cenarios_sensibilidade.csv`
- `scripts/resultados_otimizacao/cenarios_sensibilidade.json`

Criados fora do backend, na raiz do projeto `g02`:

- `recorte-M1.parquet`
- `recorte-M2.parquet`
- `recorte-tokens-150000.csv`

Alterado:

- `/home/inteli/Documents/g02/artefatos/artigo.md`, seção `## 5. Resultados`.

## Próximos passos recomendados

1. Avaliar se `volume_max = R$10.000` deve permanecer no artigo como cenário
   propositalmente restritivo ou se convém rodar outro cenário com orçamento maior.
2. Caso o artigo precise de resultados mais expressivos em número de aprovados,
   rodar nova sensibilidade com `volume_max` substancialmente maior, por exemplo
   R$1.000.000 ou R$5.000.000, mantendo LGD fixo em 0,80 para isolar o efeito do
   orçamento.
3. Se for usar o fluxo REST com dados empilhados no futuro, ajustar as métricas para
   indexarem por chave composta `(token, safra_ref_uso)` ou criar `token_safra`.
