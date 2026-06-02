# Análise de Complexidade do Algoritmo Simplex

> Escopo deste documento: **análise de complexidade** do algoritmo de otimização
> (método Simplex tabular) implementado em
> [`apps/algoritmo_simplex/algoritmo_simplex.py`](../apps/algoritmo_simplex/algoritmo_simplex.py).
> Cobre o mapeamento do algoritmo e do laço principal, a justificativa de melhor e
> pior caso, a análise matemática assintótica ($O$, $\Omega$, $\Theta$) e a medição
> empírica. A análise de corretude (invariante do laço e demonstração por indução)
> é tratada à parte.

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
