# Validacao de cenarios essenciais contra benchmark

O backend expõe uma validacao automatizada para os cenarios essenciais do
otimizador. A rotina executa o mesmo dataset no solver principal
(`dantzig_wolfe`) e no solver de referencia (`highs`), compara a FO contra o
benchmark versionado e valida a viabilidade final da solucao.

## Cenarios versionados

Os cenarios padrao ficam em `app/modules/otimizador/benchmarks/`:

| id | dataset | benchmark |
| --- | --- | --- |
| `modelagem_csv_teste` | `csv_teste.csv` | `Z* = 2521.4531` documentado na analise de sensibilidade |
| `base_ref_M1_v2_amostra` | `base_ref_M1_v2_amostra.csv` | baseline HiGHS versionado para a amostra M1 |

As bases Parquet completas M1/M2/M3 tem cerca de 14 milhoes de linhas cada e nao
sao executadas por padrao. Para novos cenarios essenciais do parceiro, gere uma
amostra/manifesto com benchmark numerico e rode o script abaixo.

## Como rodar

Via API:

```bash
curl -sS -X POST http://localhost:8000/otimizacoes/benchmark/validar \
  -H 'Content-Type: application/json' \
  -d '{}'
```

Recuperar o ultimo relatorio:

```bash
curl -sS http://localhost:8000/otimizacoes/benchmark/validacoes/latest
```

Via CLI:

```bash
uv run python scripts/validate_partner_benchmarks.py
```

Com manifesto externo:

```bash
uv run python scripts/validate_partner_benchmarks.py --manifest benchmarks.json
```

## Criterios

Um cenario passa quando:

- a FO do `dantzig_wolfe` e maior ou igual ao benchmark, dentro da tolerancia;
- a FO do `dantzig_wolfe` e maior ou igual a FO do `highs`, dentro da tolerancia;
- `dantzig_wolfe` e `highs` retornam `feasible=true`;
- quando ha benchmark numerico versionado, o `highs` tambem bate esse benchmark.

O relatorio salvo em `storage/benchmark_validations/` registra, por cenario:
FOs, tempos, viabilidade detalhada, checks que falharam e ajustes de modelagem
necessarios. Em caso de sucesso, o ajuste registrado e
`Nenhum ajuste de modelagem necessario.`.
