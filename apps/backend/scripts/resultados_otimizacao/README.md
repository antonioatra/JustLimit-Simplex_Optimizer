# Resultados de otimizacao

Este diretorio contem metricas agregadas dos cenarios usados na secao 5 do artigo.

Arquivos:

- `cenarios_base.csv` e `cenarios_base.json`: resultados dos cenarios A_base_M1 e B_base_M2.
- `cenarios_sensibilidade.csv` e `cenarios_sensibilidade.json`: resultados dos cenarios A2_sens_M1 e B2_sens_M2.

Os arquivos registram apenas parametros e indicadores agregados, como safra, LGD, volume aprovado, valor da funcao objetivo, inadimplencia agregada e precos sombra. Eles nao incluem tokens, clientes, CPFs, emails ou dados linha a linha.

Para reproduzir:

```bash
cd apps/backend
python3 scripts/executar_cenarios_base.py --lgd 0.80 --volume-max 10000
python3 scripts/executar_sensibilidade_lgd_volume.py --lgd-alt 0.90 --volume-max-alt 15000
```

Os recortes de dados (`recorte-M1.parquet`, `recorte-M2.parquet` e `recorte-tokens-*.csv`) nao devem ser versionados.
