# Análise de Complexidade do Algoritmo Simplex

> Escopo deste documento: **análise de complexidade e corretude** do algoritmo de otimização
> (método Simplex tabular) implementado em
> [`apps/algoritmo_simplex/algoritmo_simplex.py`](../apps/algoritmo_simplex/algoritmo_simplex.py).
> Cobre o mapeamento do algoritmo e do laço principal, a justificativa de melhor e
> pior caso, a análise matemática assintótica ($O$, $\Omega$, $\Theta$) e a medição
> empírica. A análise de corretude (invariante do laço e demonstração por indução)
> é tratada nas §5 e §6.

> **Qual algoritmo é analisado (Simplex, não Dantzig-Wolfe).** O algoritmo proposto na
> entrega é o **Simplex tabular** de
> [`apps/algoritmo_simplex/algoritmo_simplex.py`](../apps/algoritmo_simplex/algoritmo_simplex.py),
> e é dele que tratam o laço principal, o invariante e a indução abaixo. Cuidado com a
> nomenclatura: a **regra de Dantzig** (escolha do coeficiente mais negativo como coluna
> pivô) usada aqui **não** é a **decomposição de Dantzig-Wolfe**. O DW existe no produto
> ([`apps/backend/.../dantzig_wolfe.py`](../apps/backend/app/modules/otimizador/dantzig_wolfe.py))
> como otimizador *de escala* (carteiras de até ~1M clientes via geração de colunas), mas
> resolve seu **PL mestre com este mesmo Simplex**. Portanto a análise a seguir cobre o
> núcleo computacional também do DW; uma análise do laço externo de geração de colunas
> ficaria fora do escopo desta entrega.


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
    if iteracoes >= max_iteracoes:             # cap atingido -> NÃO retorna
        raise RuntimeError("nao convergiu")    #     (falha controlada)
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
coeficiente da linha objetivo é negativo**, condição de otimalidade do Simplex.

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


## 2. Melhor caso e pior caso

A entrada não muda o custo de um pivô, muda **quantos pivôs** o laço faz até
atingir a otimalidade. Logo, melhor e pior caso são definidos por $I$.

### 2.1 Melhor caso — laço não itera ($I = 0$)

O laço principal executa **zero pivôs** quando
[`encontrar_coluna_pivo`](../apps/algoritmo_simplex/algoritmo_simplex.py#L398-L408)
devolve `None` já na primeira verificação, isto é, quando **nenhum coeficiente da
linha objetivo $-c$ é negativo**. Isso ocorre quando $c_i \le 0$ para todo $i$: o
ponto inicial do Simplex (a origem $x = 0$, com as folgas na base) **já é ótimo**.

No domínio do problema isso é exatamente o cenário em que **nenhum cliente é
economicamente rentável**: todo coeficiente objetivo
$P\_contrato_i\,(T\,u\,r_{ic} - PD_i\,LGD) \le 0$, o que ocorre por dois caminhos: ou
$PD_i \ge PD^* \approx 0{,}361$ (anulando o retorno líquido), ou $P\_contrato_i = 0$ (cliente
no mínimo da escala de score). Nesse caso `encontrar_coluna_pivo` devolve `None` já 
na primeira verificação e o laço executa $I = 0$ pivôs.

> **Atenção — `baseline_zero` não é este caso.** O cenário `baseline_zero` (carteira com
> `InadFin_base = 0`) mantém coeficientes
> objetivos **positivos** ($c_i > 0$) e, ainda assim, tem a origem como ótimo — por
> **degenerescência**, não porque $c \le 0$. Com
> `InadFin_base = 0`, a restrição de risco fica $\rho\,PD_i - 0 > 0$ e qualquer $L_i > 0$
> a violaria; o ótimo é a origem **por causa da restrição de risco**, não porque
> $c \le 0$. O Simplex executa ao menos um **pivô degenerado** (pivota na linha de risco, que tem
> $b = 0$, com valor objetivo $0 \to 0$) e só então detecta a otimalidade. Logo
> `baseline_zero` ilustra **degenerescência** ($I \ge 1$ — o valor exato depende da
> instância: $1$ no fixture canônico, $2$ medido numa carteira real M1 com
> `InadFin_base = 0`), e não o melhor caso $I = 0$.

Com $I = 0$, sobram apenas a montagem e a extração:

$$
T_{\text{melhor}}(n) = \Theta\big(m(n+m)\big) = \Theta(n^2).
$$

Como o algoritmo **sempre** monta o tableau inteiro antes de qualquer teste, esse é
também o piso de custo de **qualquer** entrada:

$$
\boxed{\,T(n) = \Omega(n^2)\, \text{ para toda entrada.}}
$$

### 2.2 Pior caso — número máximo de pivôs

O pior caso é a entrada que **maximiza o número de pivôs** $I$. É fundamental
distinguir dois domínios distintos ao fazer essa análise.

#### 2.2.1 Pior caso do método Simplex+Dantzig sobre LPs gerais

Para o método Simplex com a regra de Dantzig aplicado a **LPs arbitrários** (não
necessariamente com a estrutura deste modelo), Klee e Minty (1972) construíram uma
família de instâncias, os "cubos deformados de Klee-Minty", com $n$ variáveis e
$m_{\text{KM}}$ restrições ($m_{\text{KM}} = \Theta(n)$ nessa família) em que a regra
do coeficiente mais negativo visita **todos** os $2^n$ vértices antes de chegar ao
ótimo, exigindo $2^n - 1$ pivôs (um por aresta percorrida). Isso estabelece uma cota
inferior sobre o número de pivôs para o método em geral:

$$
I_{\text{pior, geral}} \ge 2^n - 1 = \Theta(2^n).
$$

Note que o fator $n^2$ no custo total decorre de $m_{\text{KM}}(n + m_{\text{KM}}) = \Theta(n^2)$
porque na família de Klee-Minty também $m_{\text{KM}} = \Theta(n)$, e **não** porque
$m = n+2$ deste modelo. Portanto, para LPs gerais com a regra de Dantzig:

$$
T_{\text{pior, LPs gerais}}(n) = \Omega\!\left(2^n \cdot n^2\right).
$$

Esta é uma cota inferior sobre o **método** (Simplex+Dantzig), válida para o universo
de todos os LPs, não uma afirmação sobre o politopo específico deste modelo.

#### 2.2.2 Pior caso sobre o domínio real do modelo

O **domínio de entradas que o algoritmo de fato recebe** é restrito à família de LPs
com estrutura `caixa + volume + risco` ($m = n+2$, com um teto individual por variável
mais as duas restrições agregadas). Para essa família específica:

- **Não há prova de cota inferior super-polinomial:** não existe demonstração de que
  as restrições deste modelo (caixa + volume + risco) realizem instâncias do tipo
  Klee-Minty ou forcem um número de pivôs super-polinomial.
- **A evidência empírica aponta para $I = O(1)$:** nas medições da §4, o número médio de
  pivôs por célula ficou entre 2 e 5,2 (com máximos individuais de até 11) mesmo com $n$
  variando de 10 a 800 (fator $80\times$) em
  três bases reais independentes. As restrições agregadas (volume e risco) saturam a
  solução em poucos vértices, deixando o comportamento observado muito distante do pior
  caso teórico do método.

Portanto, para o domínio real deste modelo, o pior caso conhecido é o **cap de projeto**
$K = 1000$, que transforma qualquer eventual comportamento super-polinomial em
falha controlada (ver §2.2.3).

#### 2.2.3 Pior caso na implementação real (com `cap` $K$)

Independente do domínio, a presença de `max_iteracoes = K = 1000` (linha
[481](../apps/algoritmo_simplex/algoritmo_simplex.py#L481)) impõe um teto absoluto.
Note o *off-by-one* relevante: a condição de otimalidade (`coluna_pivo is None`) é
verificada no **topo** do laço, antes do pivoteamento. Uma instância que exija exatamente
$K$ pivôs realiza o $K$-ésimo pivô (com `iteracoes` passando de $K-1$ para $K$), sai
do `while` pela guarda `iteracoes < max_iteracoes` e cai no `RuntimeError` **sem nunca
checar a otimalidade**. Portanto:

- O laço executa **no máximo $K$ vezes**, então o algoritmo **sempre termina**.
  O tempo é limitado por $O(K \cdot m(n+m)) = O(m(n+m)) = O(n^2)$ com $K$ constante.
- O limite real para **retornar solução** é $\le K-1$ pivôs. Instâncias que exijam
  $\ge K$ pivôs **não retornam solução**: levantam
  `RuntimeError` (linha [502–503](../apps/algoritmo_simplex/algoritmo_simplex.py#L502-L503)).

O `cap` converte "possível tempo super-polinomial" em "falha controlada após tempo
polinomial", mas apenas para instâncias que precisariam de $\ge K$ pivôs, o que não
foi observado nas instâncias reais.

Casos **degenerados** (várias restrições ativas no mesmo vértice) podem gerar
*ciclagem*: a regra de Dantzig pura, sem desempate anti-ciclagem (Bland, por
exemplo), pode em tese repetir bases indefinidamente. A implementação **não** usa
regra anti-ciclagem; protege-se com o limite explícito `max_iteracoes = 1000`.

### 2.3 Caso típico (não-degenerado)

Como **estimativa clássica**, em LPs não-degenerados o Simplex costuma executar um
número de pivôs da **ordem do número de restrições**, Dantzig observou tipicamente
de $2m$ a $3m$ pivôs, ou seja $I = O(m)$. Nesse regime:

$$
T_{\text{típico}}(n) = O\big(m \cdot m(n+m)\big) = O\big(m^2(n+m)\big)
\;\overset{m=n+2}{=}\; O(n^3).
$$

Isso vale como **teto típico**, não como o comportamento medido: na base real deste
projeto (seção 4) o número de pivôs ficou **quase constante** ($\approx 2$–$5$ em média mesmo
com $n$ até $800$), bem abaixo de $O(m)$, deixando o tempo observado mais próximo de
$\Theta(n^2)$.

### Resumo

| Caso | Domínio | Nº de pivôs $I$ | Tempo total | Notação |
|---|---|---|---|---|
| **Melhor** | qualquer | $0$ (já ótimo na origem, $c \le 0$) | montagem + extração | $\Theta(n^2)$ / $\Omega(n^2)$ |
| **Típico** (não-degenerado) | qualquer | $O(m)$ | $O(m^2(n+m))$ | $O(n^3)$ |
| **Pior do método** (Klee-Minty, Dantzig) | LPs arbitrários | $\ge 2^n-1$ | $\Omega(2^n \cdot m_{\text{KM}}(n+m_{\text{KM}}))$ com $m_{\text{KM}}=\Theta(n)$ | $\Omega(2^n n^2)$ |
| **Pior do domínio real** (caixa+volume+risco) | este modelo | sem cota inferior super-polinomial conhecida; empiricamente $I = O(1)$ | empiricamente $\Theta(n^2)$ | — |
| **Pior na implementação** (com `cap` $K$) | qualquer | $\le K-1$ retorna; $\ge K$ aborta | $O(K\, m(n+m))$ ou `RuntimeError` | $O(n^2)$ |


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

**Cota inferior do pior caso do método (Klee-Minty, LPs arbitrários).** A regra de
Dantzig admite instâncias com $n$ variáveis e $m_{\text{KM}} = \Theta(n)$ restrições que
forçam $2^n - 1$ pivôs. Isso estabelece que o pior caso do **método** sobre LPs gerais é
**pelo menos** exponencial:

$$
T_{\text{pior, método}}(n) = \Omega\!\left(2^{n} \cdot n^2\right).
$$

Importante: esta cota usa $m_{\text{KM}} = \Theta(n)$ da família de Klee-Minty,
**não** $m = n+2$ deste modelo. Ela não implica comportamento exponencial sobre o
politopo `caixa+volume+risco`, para o qual não há cota inferior super-polinomial
conhecida e a evidência empírica aponta $I = O(1)$ (§4).

**Cota justa ($\Theta$) por regime.** Não existe um $\Theta$ único válido para toda
entrada (a distância entre o piso $\Omega(n^2)$ e a cota inferior exponencial
$\Omega(2^n n^2)$ do método é grande para LPs arbitrários).
O $\Theta$ existe **condicionado ao número de pivôs**:

$$
\Theta\big((I+1)\,m(n+m)\big)
\;=\;
\begin{cases}
\Theta(n^2), & I = 0 \quad(\text{melhor caso}),\\[2pt]
\Theta(n^3), & I = \Theta(m) \quad(\text{típico não-degenerado}),\\[2pt]
\Theta(2^n n^2), & I = \Theta(2^n) \quad(\text{Klee-Minty, LPs gerais}).
\end{cases}
$$

> **Observação sobre tamanho fixo.** No produto entregue, $n = 10$ e $m = 12$ são
> **constantes**. Logo o tempo de execução da aplicação é $O(1)$, independe da
> entrada (todos os CSVs montam um modelo de mesma **dimensão** $10 \times 12$; as
> instâncias $A,b,c$ diferem — ver §4.1). A análise
> assintótica acima só tem significado quando se **relaxa** `QTD_CLIENTES`, tratando
> $n$ como variável, é assim que ela deve ser lida.


## 4. Medição empírica (bases reais M1, M2, M3)

A medição usa as **três bases reais** do parceiro, na raiz do repositório, uma por
safra, `base_ref_M1_v2.parquet`, `base_ref_M2_v2.parquet`, `base_ref_M3_v2.parquet`
, todas com as 17 colunas esperadas pelo algoritmo. Cada base fornece perfis reais
de `pd_produto`, `delta_capacidade_pagamento` e `score_propensao_contrato`, além dos
contratos históricos usados para os baselines de inadimplência.

### 4.1 Caso entregue ($n = 10$) nas três safras

Selecionando 10 clientes reais por estratificação em quantis de `pd_produto`
([`escolher_clientes`](../apps/algoritmo_simplex/algoritmo_simplex.py#L138-L156)) e
resolvendo o LP com os baselines reais de cada safra:

| Safra | Linhas | Elegíveis | Contratos | `InadFis_base` | `InadFin_base` | Pivôs ($I$) | Valor ótimo | Aprovados |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| M1 | 14.569.142 | 1.650.703 | 6.506 | 0,057947 | 0,044980 | 2 | 436,80 | 2/10 |
| M2 | 13.808.309 | 1.615.703 | 6.684 | 0,055655 | 0,043733 | 4 | 130,32 | 3/10 |
| M3 | 13.868.729 | 1.639.207 | 9.930 | 0,055992 | 0,048914 | 2 | 63,13 | 2/10 |

**Mesma dimensão ($n=10$, $m=12$), instâncias diferentes → resultados diferentes.**
O número de pivôs varia (2, 4, 2) e o valor ótimo muda de ordem de grandeza
(436,80 vs 130,32 vs 63,13) só por trocar a safra. Isso evidencia, em dados reais, o
ponto central da §2: **$I$ depende da instância, não do tamanho**, todas convergem em
$\le 4$ pivôs, longe do limite $K = 1000$ e do pior caso Klee-Minty $2^{10}-1 = 1023$
(que, de todo modo, é uma cota para LPs gerais, não para este politopo).

### 4.2 Escalabilidade com $n$ nas três bases

Como o produto entregue é de tamanho fixo, variamos `QTD_CLIENTES` para escalar $n$,
selecionando a cada execução $n$ **clientes reais** (estrutura $m = n+2$, baselines
reais), e medimos pivôs e tempo de
[`simplex`](../apps/algoritmo_simplex/algoritmo_simplex.py#L481-L507):

| $n$ | $m$ | M1 pivôs | M1 ms | M2 pivôs | M2 ms | M3 pivôs | M3 ms |
|----:|----:|----:|----:|----:|----:|----:|----:|
| 10 | 12 | 2,9 | 0,070 | 2,5 | 0,062 | 2,9 | 0,071 |
| 50 | 52 | 4,0 | 1,052 | 3,1 | 0,818 | 3,8 | 1,051 |
| 100 | 102 | 5,2 | 5,180 | 4,7 | 4,612 | 3,0 | 3,018 |
| 200 | 202 | 4,0 | 15,010 | 3,9 | 14,759 | 3,1 | 12,336 |
| 400 | 402 | 3,2 | 52,402 | 3,0 | 50,021 | 4,4 | 66,208 |
| 800 | 802 | 2,0 | 142,707 | 4,0 | 252,136 | 3,0 | 193,262 |

(médias de 4–15 execuções por célula)

**Leitura dos dados (consistente nas 3 safras):**

- **Nº de pivôs não cresce com $n$:** a média por célula fica entre **2 e 5,2** em todas
  as bases (máximo individual observado: **11** pivôs — M1 com $n=100$ e M3 com $n=50$),
  mesmo com $n$ indo de 10 a 800 ($80\times$), sempre ordens de grandeza abaixo do cap
  $K=1000$. Empiricamente $I = O(1)$ nas instâncias
  reais, o regime exponencial do pior caso do método (Klee-Minty) **não** aparece, e
  é coerente com a ausência de cota inferior super-polinomial conhecida para esta
  família de politopos (`caixa+volume+risco`). As restrições agregadas saturam a
  solução em poucos vértices.
- **Tempo dominado pelo custo por pivô $\Theta(n^2)$:** com $I$ praticamente constante,
  o tempo segue o tamanho do tableau. Ex.: em M1, de $n=200$ para $n=400$ (dobro), o
  tempo vai de 15,0 → 52,4 ms ($\approx \times 3{,}5$, perto do $\times 4$ teórico de
  $n^2$); onde o fator foge de 4 é justamente onde os pivôs oscilam (ex.: M1 cai de
  3,2 para 2,0 pivôs de 400→800, puxando o tempo para baixo). Tudo coerente com
  $T = \Theta\big((I+1)\,n^2\big)$.

As 3 bases reais independentes dão o mesmo veredito: **custo por iteração quadrático
em $n$ e número de iterações pequeno e estável**, longe do pior caso teórico do método.

> Reprodução: [`_escala_real.py`](../apps/algoritmo_simplex/_escala_real.py) percorre
> as 3 bases da raiz, reaproveita as funções do módulo e varia `QTD_CLIENTES`.


## 5. Invariante do Laço Principal
 
O laço principal do algoritmo realiza iterações de pivoteamento entre vértices adjacentes do poliedro de soluções viáveis, navegando pelas arestas da região factível até atingir a solução ótima. A correção de cada transição entre vértices é garantida por um invariante rigoroso, cuja validade pode ser provada formalmente por indução matemática.
 
### 5.1 Definição do Laço
 
```python
while iteracoes < max_iteracoes:
    coluna_pivo = encontrar_coluna_pivo(tableau)
    if coluna_pivo is None: break
    linha_pivo = encontrar_linha_pivo(tableau, coluna_pivo)
    if linha_pivo is None: raise ValueError("LP ilimitado")
    tableau = pivotear(tableau, linha_pivo, coluna_pivo)
    iteracoes += 1
```
 
### 5.2 Enunciado do Invariante

O invariante do laço tem **duas cláusulas**, ambas necessárias para estabelecer que a
solução extraída ao final é viável no problema original:

> **Invariante $\mathcal{I}$:** Ao início de cada iteração $i \ge 0$, o `tableau` corrente
> satisfaz simultaneamente:
>
> **(C1) Equivalência de linha:** o **bloco de restrições** do `tableau` (as $m$ primeiras
> linhas, `tableau[:-1]`) é linha-equivalente a $[A \mid I \mid b]$, isto é, representa o
> mesmo sistema linear que o tableau inicial, obtido apenas por operações elementares de
> linha (escalonamento e eliminação de Gauss-Jordan). A linha objetivo (a $(m+1)$-ésima)
> também é transformada pelo pivoteamento, mas sua evolução é tratada à parte na §6.4.
>
> **(C2) Viabilidade primal:** para todo índice de restrição $j$, o valor do termo
> independente satisfaz $b_j \ge 0$.
 
A cláusula (C1) é a ponte entre as duas representações: garante que a solução básica
viável (SBV) lida do `tableau` corrente (pela identificação de colunas unitárias) é
também viável no problema original $Ax \le b$. Sem (C1), $b_j \ge 0$ no tableau seria
apenas uma propriedade algébrica local, sem correspondência com a factibilidade original.
A cláusula (C2) assegura que a SBV lida do tableau tem RHS não-negativo, o que
garante a não-negatividade das variáveis básicas. Juntas, (C1) e (C2) asseguram que
cada SBV visitada pelo algoritmo é viável para $\{x \mid Ax \le b,\ x \ge 0\}$.

> **Nota de implementação:** a função `extrair_solucao` lê a BFV do tableau final
> por identificação das colunas unitárias, usando `math.isclose` para tolerância
> numérica. A validade desta leitura decorre diretamente de (C1): como o tableau é
> linha-equivalente ao sistema original, as colunas unitárias identificam corretamente
> as variáveis básicas e seus valores. A prova de (C2) a seguir é conduzida em
> **aritmética exata**; em ponto flutuante, $b_j$ pode surgir como um pequeno negativo da
> ordem do erro de arredondamento ($\sim 10^{-15}$), coberto pela mesma tolerância
> `math.isclose` (`abs_tol=1e-9`) usada na leitura.

### 5.3 Justificativa Detalhada
 
#### 5.3.1 Inicialização ($i = 0$)
 
Antes da primeira execução do corpo do laço, o `tableau` é construído pela função
`montar_tableau`. Nessa fase, as variáveis de decisão $x_j$ assumem valor zero e as
**variáveis de folga** $s_i$ formam a base inicial, de modo que:
 
$$s_i = b_i \quad \forall\, i$$
 
**Verificação de (C1):** o tableau inicial **é** $[A \mid I \mid b]$ por construção
(as colunas de folga formam a matriz identidade e as colunas de decisão reproduzem $A$).
Portanto (C1) vale trivialmente para $i = 0$.

**Verificação de (C2):** como o modelo matemático impõe que os limites e capacidades
sejam **não-negativos** ($b_i \ge 0$ para toda restrição $i$, com vários $b_i = 0$,
a saber, a restrição de risco e os tetos dos clientes inelegíveis), a solução $x = 0$
com $s = b$ satisfaz (C2). O ponto de partida corresponde à **origem do espaço de
variáveis de decisão**, que é sempre um vértice viável quando $b \ge 0$, vértice
**degenerado** sempre que há $b_i = 0$.

Portanto $\mathcal{I}(0)$ é verdadeiro.
 
#### 5.3.2 Manutenção
 
Suponha que, ao início de uma iteração arbitrária $i$, o invariante $\mathcal{I}(i)$
seja válido, isto é, (C1) e (C2) valem para o tableau corrente. Precisamos mostrar
que ambas as cláusulas continuam válidas após a execução do corpo do laço.
 
O corpo só produz um tableau na iteração $i+1$ quando **há pivoteamento** — isto é,
quando `coluna_pivo is not None` (caso contrário o laço sai por otimalidade) e
`linha_pivo is not None` (caso contrário levanta `ValueError`, LP ilimitado, que não
ocorre aqui — §6.4). A manutenção abaixo trata exatamente esse ramo; os demais encerram
o laço sem gerar novo tableau.
 
A iteração realiza três operações encadeadas:
 
1. **Seleção da coluna pivô** $k$: identificada pelo menor (mais negativo) coeficiente na linha da função objetivo, segundo a **Regra de Dantzig**. Essa escolha corresponde à variável com maior **melhoria marginal imediata** (maior taxa de crescimento do objetivo por unidade da variável entrante), não necessariamente ao maior ganho total, que dependeria também do passo $b_r / a_{rk}$. A melhoria efetiva é **não-decrescente**, e **estrita apenas quando $b_r > 0$**; sob degenerescência ($b_r = 0$, presente neste modelo: a restrição de risco tem $b = 0$ em toda instância, e clientes inelegíveis, quando há, acrescentam tetos $b = 0$), o pivô pode ser **degenerado** e manter o valor objetivo inalterado.
2. **Seleção da linha pivô** $r$: determinada pelo **teste da razão mínima**:
$$r = \arg\min_{\substack{i \\ a_{ik} > 0}} \frac{b_i}{a_{ik}}$$
Apenas linhas com $a_{ik} > 0$ participam do teste, pois essas são as únicas que impõem restrição ao crescimento de $x_k$. A linha $r$ corresponde à variável básica que se tornaria nula (e portanto deixaria a base) primeiro conforme $x_k$ cresce.

3. **Pivoteamento** (eliminação de Gauss-Jordan): o `tableau` é atualizado por operações elementares de linha de modo que a coluna $k$ se torne um vetor unitário com entrada $1$ na linha $r$.

**Manutenção de (C1):** as operações elementares de linha (escalonamento de uma linha e
adição de múltiplo de uma linha a outra) preservam a equivalência de linha por definição, são precisamente as transformações que geram sistemas equivalentes. Logo, se o tableau
antes do pivoteamento é linha-equivalente a $[A \mid I \mid b]$, o tableau depois do
pivoteamento também o é. (C1) é mantida. 

**Manutenção de (C2):** após o pivoteamento, os novos valores do RHS são dados por:
 
*Para a linha pivô $r$:*
$$b'_r = \frac{b_r}{a_{rk}}$$
Como $b_r \ge 0$ (por (C2) de $\mathcal{I}(i)$) e $a_{rk} > 0$ (critério de seleção), temos imediatamente $b'_r \ge 0$. 
 
*Para toda linha $j \neq r$:*
$$b'_j = b_j - a_{jk} \cdot \frac{b_r}{a_{rk}}$$
 
Analisamos dois subcasos:
 
- **Se $a_{jk} \le 0$:** O termo subtraído $a_{jk} \cdot (b_r / a_{rk})$ é não-positivo, logo $b'_j \ge b_j \ge 0$.

- **Se $a_{jk} > 0$:** A linha $j$ participou do teste da razão mínima. Como $r$ foi escolhido como o minimizante, temos:
$$\frac{b_r}{a_{rk}} \le \frac{b_j}{a_{jk}} \implies b_j \cdot a_{rk} \ge b_r \cdot a_{jk} \implies b'_j = b_j - a_{jk} \cdot \frac{b_r}{a_{rk}} \ge 0 \quad $$

Em ambos os casos, $b'_j \ge 0$. (C2) é mantida. 

Portanto, **ambas as cláusulas do invariante $\mathcal{I}$ são preservadas** após o pivoteamento.
 
#### 5.3.3 Terminação
 
O laço encerra em uma de três condições:
 
- **Condição de otimalidade:** `coluna_pivo is None`, indicando ausência de coeficientes negativos na linha da função objetivo (todos os custos reduzidos $\bar{c}_j \ge 0$). É a **única** saída que entrega uma solução (viável e ótima).
- **Condição de ilimitado:** `linha_pivo is None` $\to$ `ValueError`. Não ocorre neste modelo, pois o poliedro é limitado (§6.4).
- **Condição de segurança:** `iteracoes == max_iteracoes` $\to$ `RuntimeError` (linhas [502–503](../apps/algoritmo_simplex/algoritmo_simplex.py#L502-L503)). Atingido o cap, o código **levanta exceção e não retorna nenhuma solução**.

O invariante $\mathcal{I}$ permanece válido sobre o `tableau` em todas as situações
(ambas as cláusulas foram mantidas em toda iteração), mas **apenas a saída por
otimalidade entrega uma solução**; nas demais o algoritmo aborta por exceção.
 
 
## 6. Prova de Corretude por Indução Matemática
 
Estabelecemos formalmente que o invariante $\mathcal{I}$, com suas duas cláusulas, é uma propriedade permanente do algoritmo.
 
### 6.1 Base da Indução ($i = 0$)
 
**Afirmação:** $\mathcal{I}(0)$ é verdadeiro antes da primeira iteração.
 
Após a execução de `montar_tableau`:

- **(C1):** o tableau inicial é $[A \mid I \mid b]$ por construção, as colunas de folga
  formam a identidade e as de decisão reproduzem $A$. (C1) vale trivialmente.
- **(C2):** a base inicial é formada pelas variáveis de folga com $b_i = \text{RHS}_i$.
  Por hipótese do modelo, todas as constantes são não-negativas ($b_i \ge 0$ para todo $i$).

Logo $\mathcal{I}(0)$ é verdadeiro. 
 
### 6.2 Passo Indutivo ($i \to i+1$)
 
**Hipótese de indução $\mathcal{H}(i)$:** Assumimos que, no início da iteração $i$,
$\mathcal{I}(i)$ é válido: (C1) o tableau é linha-equivalente a $[A \mid I \mid b]$,
e (C2) $b_j^{(i)} \ge 0$ para todo índice $j$.
 
**Transição:** A iteração $i$ executa o seguinte:
 
1. Identifica $k$ como a coluna pivô (custo reduzido $\bar{c}_k < 0$).
2. Resolve $r = \arg\min_{a_{jk} > 0} b_j^{(i)} / a_{jk}^{(i)}$.
3. Aplica a transformação de Gauss-Jordan, produzindo o tableau da iteração $i+1$.

**Prova de $\mathcal{I}(i+1)$:**
 
- **(C1) no passo $i+1$:** as operações elementares de linha da eliminação de Gauss-Jordan
  preservam equivalência de linha por definição. Logo, se (C1) vale para o tableau em $i$,
  vale para o tableau em $i+1$. 

- **(C2) no passo $i+1$:** a demonstração foi estabelecida na §5.3.2: a escolha de $r$
  pelo teste da razão mínima é a condição necessária e suficiente para garantir
  $b_j^{(i+1)} \ge 0$ para toda linha $j$. Não há linha para a qual a atualização
  possa produzir um valor negativo, dado que $\mathcal{H}(i)$ é satisfeita. 
 
**Conclusão:** $\mathcal{I}(i+1)$ é verdadeiro. 
 
### 6.3 Corretude Global
 
Pelo princípio da **indução matemática simples** (usamos apenas $\mathcal{H}(i)$ para
provar $\mathcal{I}(i+1)$, não toda a história $\mathcal{H}(0),\dots,\mathcal{H}(i)$),
$\mathcal{I}(i)$ é verdadeiro para todo $i \ge 0$. As duas cláusulas juntas implicam:
 
> **Toda solução básica visitada pelo algoritmo ao longo de sua execução é primal viável
> para o problema original $\{x \mid Ax \le b,\ x \ge 0\}$.**

A passagem de (C2),  "$b_j \ge 0$ no tableau", para "viabilidade no original" é
mediada por (C1): como o tableau é linha-equivalente a $[A \mid I \mid b]$, as colunas
unitárias identificam corretamente as variáveis básicas e seus valores, e a SBV lida do
tableau satisfaz o sistema original. Sem (C1) essa ponte não existiria.
 
### 6.4 Otimalidade na Terminação
 
Quando o laço termina pela condição principal (`coluna_pivo is None`), a solução corrente satisfaz simultaneamente:
 
- **Viabilidade primal:** $b_j \ge 0$ para todo $j$, garantida por (C2) do invariante $\mathcal{I}$.
- **Correspondência com o original:** a SBV lida é viável para $Ax \le b$, garantida por (C1) do invariante $\mathcal{I}$.
- **Viabilidade dual:** $\bar{c}_j \ge 0$ para toda variável não-básica $j$, verificada pela condição de parada.

Viabilidade primal e dual, **isoladamente**, garantem apenas a **dualidade fraca**
$c^\top x \le b^\top y$ — ainda não a otimalidade. O que fecha a otimalidade é a **folga
complementar**, certificada pela estrutura do `tableau` final.

A solução dual $y^* \in \mathbb{R}^m$ é lida das entradas da linha objetivo nas
**colunas de folga** do tableau final. A convenção de sinal é determinada pela forma
como `montar_tableau` inicializa a linha objetivo: conforme a linha
[392](../apps/algoritmo_simplex/algoritmo_simplex.py#L392), a linha objetivo é
armazenada como $[-c \mid \mathbf{0} \mid 0]$ (os coeficientes do objetivo entram com
sinal negado). Nessa convenção, ao término do Simplex, a entrada da linha objetivo na
coluna da folga $s_i$ é **não-negativa** e vale **diretamente** $y^*_i \ge 0$, não o
negativo. Isso decorre por construção, sem necessidade de teste numérico. A linha
objetivo só é alterada pela eliminação de Gauss-Jordan, que soma múltiplos das linhas de
restrição a ela. Como ela parte de $[-c \mid \mathbf{0} \mid 0]$, em qualquer iteração ela
é da forma

$$
[-c \mid \mathbf{0} \mid 0] + y^\top\,[A \mid I \mid b]
= [\, y^\top A - c \ \mid\ y^\top \ \mid\ y^\top b \,],
$$

onde $y \in \mathbb{R}^m$ é o vetor de múltiplos acumulados pela eliminação ao longo dos
pivôs. O bloco das colunas de folga partiu da identidade, então a entrada da linha objetivo
na coluna $s_i$ é **exatamente** a $i$-ésima componente de $y^\top I$, isto é, $y_i$. Logo
o vetor lido das colunas de folga é o próprio $y$, e a condição de parada
($\bar{c}_j \ge 0$ para toda coluna) aplicada às colunas de folga dá $y_i \ge 0$ para todo
$i$: a viabilidade dual e o sinal saem direto da convenção de armazenamento, sem inversão.

Com essa leitura, as duas condições de folga complementar são satisfeitas pela estrutura
do tableau simplex:

1. **Folga primal — dual complementar:** para cada restrição $i$, $(b_i - A_i x^*)\, y^*_i = 0$, i.e., se a restrição não está ativa ($s_i > 0$, variável básica) então $y^*_i = 0$ (custo reduzido nulo por construção da eliminação de Gauss-Jordan).
2. **Folga dual — primal complementar:** para cada variável $j$, $\bar{c}_j\, x^*_j = 0$, i.e., se $x^*_j > 0$ (variável básica) então $\bar{c}_j = 0$; e se $\bar{c}_j > 0$ (não-básica com custo reduzido não-negativo) então $x^*_j = 0$ na BFV.

Ambas as condições decorrem diretamente da estrutura do tableau: toda variável básica
tem custo reduzido nulo por construção, e toda variável não-básica vale zero na BFV.
Isso força a igualdade entre os valores primal e dual. Se $x^*$ é a solução retornada
e $y^*$ é lido conforme acima, então:

$$c^\top x^* = b^\top y^*.$$

Pelo **certificado de otimalidade**, que é **corolário da dualidade fraca** (um par
primal/dual viável com mesmo valor objetivo é ótimo), e não do Teorema Forte da Dualidade,
$x^*$ resolve $\max\{c^\top x \mid Ax \le b,\ x \ge 0\}$ com valor objetivo ótimo.

> **Existência do ótimo (poliedro limitado).** Neste modelo toda variável $L_i$ tem cota
> superior finita ($L_i \le \text{limite\_superior}_i$), logo o poliedro $\mathcal{P}$ é
> **limitado**. Um LP viável sobre poliedro limitado é sempre **limitado** e admite vértice
> ótimo — isto é, o ótimo sempre existe. Em consequência, o ramo `ValueError("LP ilimitado")`
> (`linha_pivo is None`) é, na prática, **código morto** para este modelo, e a existência da
> solução ótima na terminação por otimalidade fica garantida.
 
### 6.5 Progressão do Objetivo e Limites da Garantia de Terminação
 
A cada iteração com `coluna_pivo` $\neq$ `None`, o valor objetivo evolui por
 
$$z^{(i+1)} = z^{(i)} + |\bar{c}_k| \cdot \frac{b_r}{a_{rk}} \ge z^{(i)},$$
 
com **desigualdade estrita quando $b_r > 0$**. Em instâncias **não-degeneradas** ($b_r > 0$ para todo $r$ candidato), o objetivo cresce estritamente a cada pivô; como o número de bases distintas é finito ($\binom{n+m}{m}$), nenhuma base se repete e o algoritmo termina em tempo finito pela condição de otimalidade.

**Este modelo, porém, é degenerado.** A restrição de risco tem RHS nulo ([`algoritmo_simplex.py:268`](../apps/algoritmo_simplex/algoritmo_simplex.py#L268)) em **toda** instância, e clientes inelegíveis — quando presentes na carteira — acrescentam tetos nulos $b_i = 0$ ([`:250`](../apps/algoritmo_simplex/algoritmo_simplex.py#L250), [`:258`](../apps/algoritmo_simplex/algoritmo_simplex.py#L258)). Nas instâncias entregues e medidas (§4) a seleção pega sempre 10 elegíveis, então a única linha nula é a de risco — mas já basta: a BFV inicial tem $b_r = 0$, e sob degenerescência pivôs de valor constante ($z^{(i+1)} = z^{(i)}$) são possíveis e, em tese, podem ciclar.

A literatura resolve isso com **Regra de Bland** ou perturbação lexicográfica — mas **nenhuma das duas está implementada** neste código (verificável em [`simplex`](../apps/algoritmo_simplex/algoritmo_simplex.py#L481-L507): o único mecanismo de parada extra é `max_iteracoes`). Portanto, para este modelo degenerado, a terminação pela condição de otimalidade **não é garantida pela teoria**; o que assegura a parada é o **cap** $K$ — e estourá-lo levanta `RuntimeError`, que **não é uma resposta correta** (ver §6.6 e §7).
 
### 6.6 Casos Especiais
 
| Condição de Parada | Significado | Garantia |
|---|---|---|
| `coluna_pivo is None` | Ótimo global encontrado | Solução ótima certificada por folga complementar (corolário da dualidade fraca) |
| `linha_pivo is None` | Problema ilimitado (não ocorre: $\mathcal{P}$ é limitado) | Ramo de código morto neste modelo; em geral indicaria objetivo crescendo sem cota na direção $k$ |
| `iteracoes == max_iteracoes` | Cap $K$ atingido sem otimalidade | Levanta `RuntimeError`: nenhuma solução é retornada. Limite efetivo para retornar solução: $\le K-1$ pivôs; instâncias com $\ge K$ pivôs necessários abortam (o invariante vale sobre o tableau, mas não há entrega) |
 
 
## 7. Conclusão
 
A análise conduzida estabelece três propriedades fundamentais do algoritmo:
 
1. **Factibilidade permanente:** O invariante $\mathcal{I}$, com suas duas cláusulas,
   é provado por indução simples. A cláusula (C1), equivalência de linha do tableau
   com $[A \mid I \mid b]$, garante que a SBV lida do tableau corresponde a uma
   solução do sistema original; a cláusula (C2), $b_j \ge 0$, garante que essa SBV
   é não-negativa. Juntas, implicam que nenhuma iteração viola as restrições do problema
   original: o algoritmo permanece dentro da região factível $\mathcal{P}$ em toda sua
   execução.

2. **Progresso garantido (instâncias não-degeneradas):** A Regra de Dantzig seleciona a variável com maior **melhoria marginal imediata** (maior custo reduzido em módulo), assegurando que cada pivoteamento não-degenerado ($b_r > 0$) aumenta estritamente o valor da função objetivo. Este modelo é degenerado: a restrição de risco tem RHS nulo em toda instância (e tetos de clientes inelegíveis, quando há, somam outras linhas nulas), de modo que pivôs degenerados são possíveis e a terminação pela condição de otimalidade **não está garantida pela teoria**; a parada de pior caso vem do cap $K$.

3. **Certificado de otimalidade:** A terminação por `coluna_pivo is None` fornece um
   **certificado de folga complementar**: as duas condições de CS (folga primal–dual e
   folga dual–primal) são satisfeitas pela estrutura do tableau final, forçando
   $c^\top x^* = b^\top y^*$ com $y^*$ lido das colunas de folga (com o sinal correto
   determinado pela convenção de armazenamento da linha objetivo como $[-c \mid \mathbf{0}]$).
   Isso certifica otimalidade via corolário da dualidade fraca, sem necessidade de
   invocar o Teorema Forte da Dualidade como hipótese independente nem enumerar todas as
   soluções básicas.

**Alcance da prova — corretude parcial.** O que se demonstra é uma **corretude parcial**: *se* o laço sai pela condição `coluna_pivo is None`, *então* a solução entregue é viável (no problema original, pela cláusula (C1) do invariante) e ótima. A **corretude total** (terminar sempre, e sempre com a resposta certa) **não** está estabelecida para esta implementação: o modelo é degenerado e o código não usa anti-ciclagem (Bland/lexicográfica), de modo que a terminação pela condição de otimalidade não é garantida pela teoria; a parada de pior caso vem do cap $K$, que levanta `RuntimeError`, uma falha controlada, não uma resposta. Na prática, a medição empírica (§4) mostra convergência em poucos pivôs nas instâncias reais (média de 2 a 5 por célula, máximo individual 11), muito antes do cap, e o poliedro limitado garante que o ótimo sempre existe, mas isso é evidência empírica e de existência, não uma prova de terminação para toda entrada. Vale ressaltar que o pior caso exponencial $\Omega(2^n)$ é uma propriedade do **método Simplex+Dantzig sobre LPs gerais** (família de Klee-Minty); não há demonstração de que este politopo específico (`caixa+volume+risco`) o realize, e a evidência empírica com $I = O(1)$ sugere o contrário.