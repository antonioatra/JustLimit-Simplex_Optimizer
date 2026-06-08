# Análise de Complexidade do Algoritmo Simplex

> Escopo deste documento: **análise de complexidade** do algoritmo de otimização
> (método Simplex tabular) implementado em
> [`apps/algoritmo_simplex/algoritmo_simplex.py`](../apps/algoritmo_simplex/algoritmo_simplex.py).
> Cobre o mapeamento do algoritmo e do laço principal, a justificativa de melhor e
> pior caso, a análise matemática assintótica ($O$, $\Omega$, $\Theta$) e a medição
> empírica. A análise de corretude (invariante do laço e demonstração por indução)
> é tratada à parte.

---

## 1. Mapeamento do algoritmo e identificação do laço principal

O algoritmo resolve um Programa Linear na forma padrão de maximização

$$\max\ c^\top x \quad \text{s.a.} \quad A x \le b,\ x \ge 0$$

pelo **método Simplex tabular com regra de Dantzig**. A função que orquestra o
método é [`simplex`](../apps/algoritmo_simplex/algoritmo_simplex.py#L481-L507):

```python
def simplex(A, b, c, max_iteracoes=1000):
    tableau = montar_tableau(A, b, c)          # (1) montagem
    iteracoes = 0
    while iteracoes < max_iteracoes:           # (2) LAÇO PRINCIPAL
        coluna_pivo = encontrar_coluna_pivo(tableau)   # escolha de Dantzig
        if coluna_pivo is None:                # otimalidade -> sai
            break
        linha_pivo = encontrar_linha_pivo(tableau, coluna_pivo)  # razão mínima
        if linha_pivo is None:
            raise ValueError("LP ilimitado")
        tableau = pivotear(tableau, linha_pivo, coluna_pivo)     # Gauss-Jordan
        iteracoes += 1
    solucao = extrair_solucao(tableau, len(c)) # (3) extração
    valor_otimo = tableau[-1][-1]
    return solucao, valor_otimo, iteracoes
```

**O laço principal é o `while` das linhas
[490–501](../apps/algoritmo_simplex/algoritmo_simplex.py#L490-L501).** Cada iteração
do laço é um **pivô** do Simplex: escolhe a coluna que entra na base (variável que
mais melhora a função objetivo), escolhe a linha que sai da base (teste da razão
mínima, que mantém a viabilidade) e executa o pivoteamento de Gauss-Jordan. O laço
termina quando `encontrar_coluna_pivo` devolve `None`, ou seja, quando **nenhum
coeficiente da linha objetivo é negativo** — condição de otimalidade do Simplex.

### Parâmetros de tamanho da entrada

| Símbolo | Significado | Valor no modelo entregue |
|---|---|---|
| $n$ | nº de variáveis de decisão $L_i$ (clientes) | `QTD_CLIENTES = 10` |
| $m$ | nº de restrições $A x \le b$ | $n+2 = 12$ |

As $m = n + 2$ restrições são: $n$ tetos individuais $L_i \le \text{limite\_superior}_i$,
$1$ de volume total ($\sum L_i \le 10000$) e $1$ de risco financeiro
(linhas [255–268](../apps/algoritmo_simplex/algoritmo_simplex.py#L255-L268)).

O **tableau** montado por
[`montar_tableau`](../apps/algoritmo_simplex/algoritmo_simplex.py#L374-L395) tem,
acrescentando $m$ variáveis de folga e a coluna do RHS:

$$
\underbrace{(m+1)}_{R\ \text{linhas}} \times \underbrace{(n + m + 1)}_{C\ \text{colunas}}
$$

Como $m = n+2$, vale $R = n+3 = \Theta(n)$ e $C = 2n+3 = \Theta(n)$, ou seja, o
tableau tem $\Theta(n^2)$ células.

### Custo de cada parte de uma iteração

| Função | Trabalho | Custo |
|---|---|---|
| [`encontrar_coluna_pivo`](../apps/algoritmo_simplex/algoritmo_simplex.py#L398-L408) | varre a linha objetivo ($C-1$ colunas) | $\Theta(C) = \Theta(n+m)$ |
| [`encontrar_linha_pivo`](../apps/algoritmo_simplex/algoritmo_simplex.py#L411-L428) | varre as $R-1$ linhas de restrição | $\Theta(R) = \Theta(m)$ |
| [`pivotear`](../apps/algoritmo_simplex/algoritmo_simplex.py#L431-L448) | Gauss-Jordan em todo o tableau | $\Theta(R\cdot C) = \Theta\big(m(n+m)\big)$ |

O **pivoteamento domina**: cada iteração do laço principal custa

$$
\boxed{\;T_{\text{pivô}} = \Theta\big(R \cdot C\big) = \Theta\big(m\,(n+m)\big) \;\overset{m=n+2}{=}\; \Theta(n^2)\;}
$$

As etapas fora do laço são
[`montar_tableau`](../apps/algoritmo_simplex/algoritmo_simplex.py#L374-L395) com
$\Theta(R\cdot C)=\Theta(n^2)$ e
[`extrair_solucao`](../apps/algoritmo_simplex/algoritmo_simplex.py#L451-L478) com
$\Theta(n\cdot R)=\Theta(n\,m)=\Theta(n^2)$.

Chamando de $I$ o **número de pivôs** (iterações efetivas do laço), o custo total é

$$
T(n) = \underbrace{\Theta(m(n+m))}_{\text{montagem}}
      + \underbrace{I \cdot \Theta(m(n+m))}_{\text{laço}}
      + \underbrace{\Theta(nm)}_{\text{extração}}
      = \Theta\big((I+1)\,m\,(n+m)\big).
$$

> **Laço externo.** A função
> [`resolver_com_controle_inadimplencia_fisica`](../apps/algoritmo_simplex/algoritmo_simplex.py#L694-L737)
> reexecuta todo o Simplex enquanto a inadimplência física estourar o baseline,
> reduzindo `inad_fin_base` em passos de `min(0.01, base)`. Como `base` $\in [0,1]$,
> são no máximo $\lceil \text{base}/0{,}01 \rceil \le 100$ reexecuções — um **fator
> constante** que não altera a ordem assintótica. Por isso o laço principal para a
> análise é o `while` do Simplex.

Portanto, **toda a complexidade do algoritmo é governada por $I$ (número de pivôs)**:
o custo por pivô é fixo em $\Theta(m(n+m))$; o que distingue melhor e pior caso é
quantas vezes o laço principal executa.

---

## 3. Análise matemática da complexidade ($O$, $\Omega$, $\Theta$)

Reunindo os custos da seção 1 com a contagem de pivôs da seção 2.

**Custo por iteração (exato, qualquer entrada).** Dominado pelo pivoteamento:

$$
T_{\text{pivô}}(n,m) = \Theta\big((m+1)(n+m+1)\big) = \Theta\big(m(n+m)\big).
$$

**Custo total** em função do número de pivôs $I$:

$$
T(n,m,I) = \Theta\big((I+1)\,m\,(n+m)\big).
$$

**Limite inferior (melhor caso e cota universal).** Como a montagem do tableau é
obrigatória e custa $\Theta(m(n+m))$:

$$
T(n) = \Omega\big(m(n+m)\big) \overset{m=n+2}{=} \Omega(n^2).
$$

**Limite superior (pior caso teórico).** Com a regra de Dantzig, $I = O(2^n)$:

$$
T(n) = O\big(2^{n}\, m(n+m)\big) \overset{m=n+2}{=} O(2^{n} n^2).
$$

**Cota justa ($\Theta$) por regime.** Não existe um $\Theta$ único válido para toda
entrada (o intervalo entre $\Omega(n^2)$ e $O(2^n n^2)$ é grande). O $\Theta$ existe
**condicionado ao número de pivôs**:

$$
\Theta\big((I+1)\,m(n+m)\big)
\;=\;
\begin{cases}
\Theta(n^2), & I = 0 \quad(\text{melhor caso}),\\[2pt]
\Theta(n^3), & I = \Theta(m) \quad(\text{típico não-degenerado}),\\[2pt]
\Theta(2^n n^2), & I = \Theta(2^n) \quad(\text{Klee-Minty}).
\end{cases}
$$

> **Observação sobre tamanho fixo.** No produto entregue, $n = 10$ e $m = 12$ são
> **constantes**. Logo o tempo de execução da aplicação é $O(1)$ — independe da
> entrada (todos os CSVs montam o mesmo modelo $10 \times 12$). A análise
> assintótica acima só tem significado quando se **relaxa** `QTD_CLIENTES`, tratando
> $n$ como variável — é assim que ela deve ser lida.

---
