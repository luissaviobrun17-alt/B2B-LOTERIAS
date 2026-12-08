# Dossiê do Estudo Matemático de Impacto V4 (`max_seq <= 4`) para Lotofácil MODO 4 (Revisão 4)

## 0. Identificação, Paridade de Execução, Escopo da Revisão 4 e Custódia

Este documento apresenta a **Revisão 4** do estudo matemático de impacto da transição do limite de dezenas consecutivas de `max_seq <= 6` ($V_6$, Especificação V1 selada) para `max_seq <= 4` ($V_4$, invariante global proposto para todas as escalas `J = 500`, `1.000`, `2.000`, `5.000` e `10.000` do B2B Loterias com zero jogos repetidos). A Revisão 4 preserva integralmente, byte a byte, o código [estudo_impacto_v4_j10000.py](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/estudo_v4/estudo_impacto_v4_j10000.py) e a evidência computacional [resultado_estudo_impacto_v4.json](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/estudo_v4/resultado_estudo_impacto_v4.json), consolidando integralmente todos os ajustes das revisões técnicas:

1. Separação em três níveis (**Nível 1**: universo, grafo e politopo contínuo; **Nível 2**: carteira finita isolada; **Nível 3**: carteira finita conjunta `M01` a `M11`), com formalização da cota da união sem reposição para `M01 + M02 + M03` isolados e distinção explícita entre propriedades matemáticas da carteira (`M01` a `M09`) e propriedades de processo de validação e engenharia operacional (`M10` e `M11`).
2. Demonstração completa da fórmula de grau $w(L, R) = 8 - (L + R)$ para $L + R \ge 4$ em $G_{14}[V_4]$ (Seção 2), explicitando a exclusão obrigatória da posição inserida $i_v = L + 1 \notin B$ no intervalo $[L + R - 3,\; 5]$.
3. Reclassificação dos resultados numéricos de Frank-Wolfe (`M04`, `M06`, `E01`) como **`EVIDÊNCIA NUMÉRICA DE VIABILIDADE NO POLITOPO CONTÍNUO`** no Nível 1 e **`VIABILIDADE INCONCLUSIVA NA CARTEIRA FINITA`** nos Níveis 2 e 3, sem reivindicar **`VIABILIDADE EXATA CERTIFICADA NO POLITOPO CONTÍNUO`**, mantendo os hashes `SHA-256` completos (`64` caracteres) dos dois vetores de pesos.
4. Correção da redação da cota de pombal de Graham-Sloane (`1.401.444 / 25 = 56.057,76` garante pelo menos uma classe com `>= 56.058` bilhetes; a enumeração exaustiva mostra que todas as `25` classes têm pelo menos `56.034` bilhetes) e qualificação de `M05` como garantia estrutural matemática isolada que não implica existência de carteira completa conjunta.
5. Demonstração rastreável das identidades estruturais de `M08` nas linhas da função congelada `etapa2_funcao_objetivo.py`, definição unificada de $\operatorname{Var}_{\mathrm{dep}} = J\,p_1(1 - p_1) + 2\,\operatorname{cov}_{p2}$ ($p_1 = 15.733 / 148.580$, critério único `cov_p2 <= -320` em `E03`), terminologia rigorosa de `F_ref_pratica`, `F_cota_algebrica_Sdiv1`, `A_min_suf` e `A_min_nec_ref`, além de substituição de pipes `|` de cardinalidade em tabelas Markdown por `\lvert ... \rvert`.

A `parte7` registrada historicamente no JSON original permanece inalterada por rastreabilidade, prevalecendo formalmente a taxonomia revisada da Seção 6 deste dossiê. Toda a atividade ocorreu exclusivamente em `scratch/escala_j10000/`, sem selagem formal da V2, sem código de motor V4 ou P2, sem geração de carteiras, preservando intactos os `7/7` artefatos selados da V1, os `3/3` artefatos históricos do Portão P1, os catálogos homologados, o repositório congelado em `d1babf1` e a API local.

| Parâmetro de verificação computacional | Passagem `python` | Passagem `python -O` | Situação |
|---|---:|---:|---|
| Script executado (inalterado) | [estudo_impacto_v4_j10000.py](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/estudo_v4/estudo_impacto_v4_j10000.py) | [estudo_impacto_v4_j10000.py](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/estudo_v4/estudo_impacto_v4_j10000.py) | Aprovado |
| Saída estruturada (inalterada) | [resultado_estudo_impacto_v4.json](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/estudo_v4/resultado_estudo_impacto_v4.json) | [resultado_estudo_impacto_v4.json](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/estudo_v4/resultado_estudo_impacto_v4.json) | Aprovado |
| Instruções `assert` (AST do script) | `0` | `0` | Aprovado |
| Tempo total de execução | `35,804 s` | `35,536 s` | Concluído |
| `SHA-256` canônico matemático | `f6e0ad5393759a6dc5c72b131d43c3f135fa0c5657ba735b17253221f82e8d32` | `f6e0ad5393759a6dc5c72b131d43c3f135fa0c5657ba735b17253221f82e8d32` | Paridade exata |

---

## 1. Redução do Universo Elegível ($V_6 \to V_4$) e Partição de Graham-Sloane

A programação dinâmica exata sobre $\{0, 1\}^{25}$ de peso `15` e a enumeração exaustiva independente de todas as `3.268.760` combinações de $\binom{25}{15}$ pelo algoritmo de Gosper concordaram integralmente em todos os números.

| Métrica do universo | Especificação V1 ($V_6$) | Novo padrão ($V_4$) | Diferença exata |
|---|---:|---:|---:|
| Universo completo $\binom{25}{15}$ | `3.268.760` | `3.268.760` | `0` |
| Bilhetes elegíveis | `2.788.027` (`85,293108%`) | `1.401.444` (`42,873873%`) | `-1.386.583` (`-49,733485%` vs $V_6$; `-57,126127%` vs $\binom{25}{15}$) |
| Fração racional exata | `253.457 / 297.160` | `31.851 / 74.290` | redução de quase metade frente a $V_6$ |
| Composição por `max_seq` | `2..6` (`9.042 + 402.292 + 990.110 + 866.888 + 519.695`) | `2..4` (`9.042 + 402.292 + 990.110`) | exclui `seq = 5` e `seq = 6` |
| Razão espaço elegível / `J = 10.000` | `278,80x` | `140,14x` | `0,5027x` |
| Menor classe de Graham-Sloane enumerada (`pares_14 = 0`) | `111.512` | `56.034` (`r = 5`) | `-55.478` |
| Maior classe de Graham-Sloane enumerada (`pares_14 = 0`) | `111.531` (`r = 5`) | `56.074` (`r = 17` e `r = 18`) | `-55.457` |
| Cota de pombal (ao menos uma classe) | `>= 111.522` (`11,15x J`) | `>= 56.058` (`5,61x J`) | média `56.057,76` em $V_4$ |

Cada classe modular $C_r = \{B \in V_4 : \sum_{z \in B} z \equiv r \pmod{25}\}$ ($z \in \{0, \dots, 24\}$) forma um conjunto independente no grafo de interseção `14`, pois trocar uma única dezena $u \to v$ altera a soma em $v - u \not\equiv 0 \pmod{25}$. Como $1.401.444 / 25 = 56.057{,}76$, a cota de pombal garante a existência de **pelo menos uma classe com `56.058` ou mais bilhetes** (e não que todas as classes atinjam esse patamar). Complementarmente, a enumeração exaustiva das `25` classes confirma que **todas as `25` classes têm pelo menos `56.034` bilhetes** (e no máximo `56.074`), oferecendo garantia matemática estrutural isolada de seleção sem pares de interseção `14` dentro de qualquer uma delas.

---

## 2. Grafo de Interseção 14 Induzido ($G_{14}[V_4]$): Graus Exatos de Todos os `1.401.444` Vértices

Seja $B \in V_4$ e seja $v \notin B$ uma dezena ausente ladeada por corridas contíguas em $B$ de comprimentos $L(v), R(v) \in \{0, 1, 2, 3, 4\}$. Um vizinho de $B$ em $G_{14}[V_4]$ tem a forma $B' = (B \setminus \{u\}) \cup \{v\}$ com **$u \in B$** (portanto $u \neq v$). Ao inserir $v$, forma-se um bloco consecutivo de $n = L + R + 1$ posições numeradas de $1$ a $n$, no qual o novo elemento $v$ ocupa exatamente a posição $i_v = L + 1$.

Se $L + R \le 3$, o bloco unido tem comprimento $n \le 4$ e qualquer uma das `15` remoções $u \in B$ preserva $\text{max\_seq} \le 4$, dando $w(L, R) = 15$. Se $L + R \ge 4$, a remoção precisa ocorrer dentro do bloco unido de modo que ambos os sub-blocos resultantes tenham comprimento no máximo `4`, o que exige $i - 1 \le 4$ e $n - i \le 4$, isto é, $L + R - 3 \le i \le 5$ (intervalo de $9 - (L + R)$ posições). Como $B \in V_4$ impõe $L \le 4$ e $R \le 4$, valem sempre $L + R - 3 \le L + 1$ e $L + 1 \le 5$; logo, a posição $i_v = L + 1$ pertence necessariamente ao intervalo $[L + R - 3,\; 5]$. Entretanto, como $v \notin B$, a posição $i_v$ não representa uma remoção admissível (removê-la devolveria o próprio bilhete $B$, não um vizinho em $G_{14}[V_4]$). Subtraindo essa única posição proibida obtém-se a fórmula fechada exata:

$$
w(L, R) = \begin{cases}
15 & \text{se } L + R \le 3, \\
\bigl(9 - (L + R)\bigr) - 1 = 8 - (L + R) & \text{se } L + R \ge 4.
\end{cases}
$$

Exemplos diretos confirmam a contagem: para $(L, R) = (4, 1)$ ($n = 6$, bloco `1, 2, 3, 4, [v=5], 6`), o intervalo $[2, 5]$ tem `4` posições, mas excluir `v = 5` deixa exatamente `3` remoções válidas em $B$ (`2`, `3` e `4`, ou $8 - 5 = 3$); para $(L, R) = (4, 4)$ ($n = 9$), o intervalo $[5, 5]$ contém apenas `v = 5`, resultando em `0` remoções admissíveis ($8 - 8 = 0$). Na testemunha de grau mínimo `(02,03,04,05, 07,08,09, 11,12,13,14, 17,18,19,20)`, as `10` dezenas ausentes contribuem com $4 + 1 + 1 + 4 + 4 + 4 + 4 \times 15 = 78$.

A soma $\deg_{G_{14}[V_4]}(B) = \sum_{v \notin B} w(L(v), R(v))$ foi avaliada para todos os `1.401.444` vértices de $V_4$ e passou por tripla conferência exata:

1. A soma de todos os graus igualou `156.036.120`, coincidindo exatamente com $2 \cdot \lvert E(G_{14}[V_4]) \rvert = 2 \times 78.018.060$ obtido independentemente pela DP de `300` pares $(u, v)$ e pela DP global de $V_4 \times V_4$.
2. A verificação direta por força bruta (`150` vizinhos explícitos por bilhete em `grau_forca_bruta_v4`) sobre as testemunhas extremas e sobre `792` bilhetes estratificados cobrindo todos os `53` graus distintos presentes em $V_4$ registrou `0` divergências.

### 2.1 Estatísticas exatas e hiatos espectrais

| Propriedade de $G_{14}[V_4]$ | Valor exato | Observação estrutural |
|---|---:|---|
| Arestas exatas $\lvert E(G_{14}[V_4]) \rvert$ | `78.018.060` | Redução de `59,97%` frente a `194.914.740` em $V_6$ |
| Grau mínimo $\delta(G_{14}[V_4])$ | `78` (`70` vértices) | Testemunha: `(02,03,04,05,07,08,09,11,12,13,14,17,18,19,20)` |
| Percentis `p05 / p25 / p50 / p75 / p95 / p99` | `92 / 103 / 113 / 116 / 128 / 138` | Mediana `113`; desvio padrão `11,0827` |
| Grau médio exato $\bar{d}_{V_4}$ | `111,339533` | Muito abaixo de `139,8227` em $V_6$ |
| Grau máximo $\Delta(G_{14}[V_4])$ | `150` (`1.176` vértices) | Testemunha: `(01,02,03,06,07,08,11,12,13,16,17,18,21,22,23)` |
| Cota de Caro-Wei $\sum_{v} (1 + d_v)^{-1}$ | `12.599,1553` (teto `12.600`) | Cota inferior independente sem uso de coloração |
| Cota ingênua ($\Delta = 150$) no passo `10.000` | `-108.405` (negativa) | $1.401.444 - 151 \times 9.999 < 0$ |
| Cota adversarial exata (top `9.999` graus) | `-11.352` (negativa) | $J_{\max}^{\text{det, adv}} = 9.918$ (faltam `82` jogos) |

Como cada bit `0` que une corridas com $L + R \ge 4$ reduz o grau em pelo menos `11` unidades (`15` para `<= 4`), o espectro de graus de $G_{14}[V_4]$ possui **hiatos exatos com zero vértices** em `[118..120]`, `[129..135]` e `[140..149]`:

| Faixa de grau em $G_{14}[V_4]$ | Zeros bloqueantes ($L + R \ge 4$) | Quantidade de vértices | Participação em $V_4$ |
|---|---:|---:|---:|
| `150` | `0` | `1.176` | `0,0839%` |
| `136` a `139` | `1` | `34.992` | `2,4969%` |
| `78` a `128` (núcleo $V_4^{(\le 128)}$) | `>= 2` | `1.365.276` | `97,4192%` |

### 2.2 Escopo exato da garantia estrutural do núcleo $V_4^{(\le 128)}$ e de Graham-Sloane

Embora a extensão gulosa irrestrita sobre todo $V_4$ perca a garantia determinística de pior caso em `J = 9.919`, o grafo $G_{14}[V_4]$ admite duas garantias estruturais matemáticas isoladas de **não adjacência (`pares_14 = 0`) sem backtracking**:

1. **Núcleo espectral $V_4^{(\le 128)}$**: descartando os `36.168` vértices (`2,5808%`) de grau `>= 136`, retêm-se `1.365.276` bilhetes (`97,4192%` de $V_4$) e todas as `432/432` assinaturas estruturais distintas de $V_4$. Quaisquer `9.999` bilhetes selecionados nesse núcleo bloqueiam no máximo $129 \times 9.999 = 1.289.871$ bilhetes, preservando no mínimo **`+75.405` bilhetes livres** no passo `10.000`.
2. **Partição modular de Graham-Sloane ($C_r \cap V_4$)**: cada uma das `25` classes enumeradas oferece entre `56.034` e `56.074` bilhetes (`5,60x` a `5,61x` de `J = 10.000`) sem nenhuma aresta de interseção `14`.

**Ressalva estrutural obrigatória**: tanto o núcleo $V_4^{(\le 128)}$ quanto as classes de Graham-Sloane garantem exclusivamente a propriedade isolada de **não adjacência em $G_{14}[V_4]$** (`M05` combinado com `M01` e `M02`), e o procedimento construtivo concreto ainda precisa ser validado. Eles **não** constituem uma carteira pronta e **não** garantem por si mesmos a cobertura integral de `12.650` quadras (`M03`), o equilíbrio marginal exato `u_d = 6.000` (`M04`), a uniformidade de pares `cv300 < 0,50%` (`M06`), a descorrelação `cov_p2 < 0` (`M07`), o piso `F_MODO4 >= 0,9650` (`M08`) ou o critério `M09`. Para `J = 500`, `1.000`, `2.000` e `5.000`, mesmo a extensão gulosa irrestrita em $V_4$ mantém folga adversarial positiva de `+1.326.095` até `+688.648`.

---

## 3. Cobertura Exaustiva ($t = 1$ a $t = 4$), Cota da União para `M03` Isolado e Viés Intrínseco de $V_4$

### 3.1 Cobertura do universo $V_4$ (Nível 1)

A DP de segmentos (`PREF + MID + END_AT_D`) avaliou todos os `25` elementos, `300` pares, `2.300` trincas e `12.650` quadras em $V_4$, conferida pelas somas combinatórias (`15 * |V_4|`, `105 * |V_4|`, `455 * |V_4|`, `1.365 * |V_4|`) e por varredura direta das `1.401.444` máscaras sobre as `10` quadras mais raras e as `10` mais frequentes (`0` divergências).

| Ordem $t$ | Cobertos no universo $V_4$ | Frequência ideal uniforme | Mínimo exato em $V_4$ | Máximo exato em $V_4$ | Subconjunto mais raro |
|---|---:|---:|---:|---:|---|
| `t = 1` (dezenas) | `25 / 25` (`100%`) | `60,0000%` | `56,6700%` (`794.198`) | `66,1996%` (`927.750`) | `05` e `21` |
| `t = 2` (pares) | `300 / 300` (`100%`) | `35,0000%` | `28,9019%` (`405.044`) | `42,5844%` (`596.796`) | `(04, 05)` e `(21, 22)` |
| `t = 3` (trincas) | `2.300 / 2.300` (`100%`) | `19,7826%` | `12,2894%` (`172.229`) | `25,1477%` (`352.431`) | `(03, 04, 05)` e `(21, 22, 23)` |
| `t = 4` (quadras) | `12.650 / 12.650` (`100%`) | `10,7905%` | `3,4878%` (`48.879`) | `14,5682%` (`204.165`) | `(02, 03, 04, 05)` e `(21, 22, 23, 24)` |

### 3.2 Prova probabilística não construtiva de existência para `M01 + M02 + M03` isolados (Nível 2)

A ocorrência das `12.650` quadras no universo $V_4$ (Nível 1) não implica automaticamente cobertura por uma carteira de tamanho $J$. Para estabelecer a existência de carteira finita cobrindo todas as `12.650` quadras no **Nível 2 (considerando isoladamente `M01`, `M02` e `M03`)**, considere uma seleção aleatória uniforme **sem reposição** de um subconjunto $C \subset V_4$ de $J$ bilhetes distintos, com $N = \lvert V_4 \rvert = 1.401.444$, $Q = 12.650$ quadras e multiplicidade exata $m_q \ge m_{\min} = 48.879$ para toda quadra $q \in \binom{[25]}{4}$.

Para cada quadra $q$, a probabilidade exata de ausência em $C$ é $\binom{N - m_q}{J} / \binom{N}{J}$. Como $m_q \ge m_{\min}$ e $(N - m_{\min} - k)/(N - k) \le 1 - m_{\min}/N$ para todo $k \in \{0, \dots, J - 1\}$, a desigualdade da união estabelece rigorosamente:

$$
P(\text{alguma quadra ausente em } C)
\le \sum_{q=1}^{12.650} \frac{\binom{N - m_q}{J}}{\binom{N}{J}}
\le 12.650\,\frac{\binom{N - 48.879}{J}}{\binom{N}{J}}
\le 12.650\left(1 - \frac{48.879}{1.401.444}\right)^J.
$$

Avaliada com aritmética decimal de `80` dígitos de precisão sobre todas as cinco escalas padronizadas:

| Escala $J$ | Cota hipergeométrica sem reposição $Q\,\binom{N-m_{\min}}{J}/\binom{N}{J}$ | Cota superior fechada $Q\,(1 - m_{\min}/N)^J$ | Estritamente `< 1`? |
|---:|---:|---:|---|
| `J = 500` | `2,465423 × 10⁻⁴` | `2,473368 × 10⁻⁴` | Sim |
| `J = 1.000` | `4,774089 × 10⁻¹²` | `4,836009 × 10⁻¹²` | Sim |
| `J = 2.000` | `1,755802 × 10⁻²⁷` | `1,848773 × 10⁻²⁷` | Sim |
| `J = 5.000` | `7,477837 × 10⁻⁷⁴` | `1,032936 × 10⁻⁷³` | Sim |
| `J = 10.000` | `2,309107 × 10⁻¹⁵¹` | `8,434433 × 10⁻¹⁵¹` | Sim |

Como a probabilidade de deixar alguma quadra descoberta é estritamente menor que `1` em todas as cinco escalas, existe pelo menos uma carteira de $J$ bilhetes distintos em $V_4$ cobrindo todas as `12.650/12.650` quadras (e, por inclusão, todas as trincas, pares e dezenas). **Escopo exato da prova**: trata-se de demonstração probabilística **não construtiva** válida **apenas para `M01 + M02 + M03` isolados**; a construção efetiva ainda não foi realizada e a satisfação conjunta com `M04` a `M09` permanece inconclusiva.

### 3.3 Viés intrínseco de $V_4$ e compressão de quadras raras

- **Viés marginal (`u_d`)**: a amplitude entre a dezena menos frequente (`05` e `21`: `56,6700%`) e as bordas (`01` e `25`: `66,1996%`) alcança `9,5296` pontos percentuais, mais que o triplo de $V_6$ (`2,7566` p.p.).
- **Viés de pares (`cv300` intrínseco)**: sob distribuição uniforme em $V_4$, `cv300` sobe para **`6,6449%`** (`2,9188x` o valor de $V_6$, `2,2766%`). Os pares adjacentes (distância `1`) caem para média `32,1585%` (contra `35,00%` ideal), com mínimo em `(04, 05)` e `(21, 22)` (`28,9019%`) e máximo em `(01, 25)` (`42,5844%`).
- **Compressão de quadras consecutivas**: nenhuma quadra cai abaixo de `3%` de $V_4$, mas exatamente `20` quadras consecutivas ficam abaixo de `5%`, lideradas por `(02, 03, 04, 05)` e `(21, 22, 23, 24)` (`3,48776%`, compressão de `3,094x` frente à média uniforme `10,7905%`). Em `J = 500`, a multiplicidade esperada da quadra mais rara sob $V_4$ uniforme cai de `53,95` para `17,44`, exigindo guarda-corpo ativo de cobertura `t = 4` durante toda a otimização para impedir perda de cobertura em prol de qualquer métrica isolada.

---

## 4. Interseções Exatas em $V_4 \times V_4$ e Evidência Numérica no Politopo de Momentos

### 4.1 Por que amostragem uniforme em $V_4$ falha sem otimização de momentos

A DP exata sobre todos os `1.964.045.285.136` pares ordenados de $V_4 \times V_4$ (conferida pelas `5` identidades exatas de Fubini de ordens `1` e `2`, diagonal `N(15) = 1.401.444` e arestas `N(14) = 156.036.120`) demonstra o efeito do viés intrínseco quando não há balanceamento ativo:

| Distribuição de referência (projetada em `J = 10.000`) | Média $\bar{I}$ | Variância $\operatorname{Var}(I)$ | `cov_p2` projetada | `pct_pares_ge_13` | `S_div` (com exc. médio) | `S_div` (termo pico sob M04) |
|---|---:|---:|---:|---:|---:|---:|
| $V_4$ uniforme (pares distintos) | `9,015083` | `1,567801` | `+7.446,94` | `0,207045%` | `0,98744117` | `0,98874796` |
| $V_4$ uniforme condicionado a `c <= 13` (`pares_14 = 0`) | `9,014687` | `1,565951` | `+7.224,73` | `0,199116%` | `0,98750086` | `0,98877465` |
| $H(25, 15, 15)$ referência V1 | `9,000000` | `1,500000` | `0,00` | `0,149170%` | `0,98943181` | `0,98948181` |
| $H(25, 15, 15)$ condicionada a `c <= 13` | `8,999769` | `1,498911` | `-130,14` | `0,144557%` | `0,98946668` | `0,98949741` |

Sem correção ativa de `u_d` e `u_ab`, mesmo impondo `pares_14 = 0`, o universo $V_4$ produz `Var(I) = 1,5660 > 1,50`, `cov_p2` fortemente positiva (`+7.224,73`), `pct_c13 = 0,1991%` e `S_div = 0,9875`.

### 4.2 Evidência numérica no politopo convexo contínuo (`M04`, `M06`, `E01`) e fronteira de prova

A otimização por Frank-Wolfe em pares sobre o politopo contínuo de momentos produziu duas soluções numéricas verificadas do zero em `float64` sobre cada bilhete do suporte:

| Solução numérica verificada do zero (`float64`) | $\operatorname{conv}(V_4)$ completo | Classe única $\operatorname{conv}(C_{17} \cap V_4)$ (`pares_14 = 0`) |
|---|---:|---:|
| Tamanho do suporte (`n_efetivo = 1 / sum(w_i^2)`) | `1.942` bilhetes (`167,16`) | `1.048` bilhetes (`203,81`) |
| `SHA-256` canônico completo do vetor de pesos | `f3557810652f35cfea73e84a76f308361f762776cf3ef6ffbcd3adcf6c28e2b5` | `57e9b13c1f3b5baa2ea0ca2cf4f4aad168a4dd57e3f69cc85c6bedbe15eca055` |
| Faixa marginal `p_d` (`d = 1..25`) | `[59,999905%, 60,000088%]` | `[59,999541%, 60,000414%]` |
| Resíduo máximo absoluto em `p_d` | `9,51 × 10⁻⁷` | `4,59 × 10⁻⁶` |
| `SS_obs` equivalente contínuo em `J = 10.000` | `0,000744` | `0,011898` |
| Faixa de pares `p_ab` (`300` pares) | `[34,992690%, 35,005386%]` | `[34,975784%, 35,018534%]` |
| `cv300` numérico verificado | `0,004345%` | `0,016994%` |
| `pct_pares_14` fora da diagonal | `0,037118%` | `0,000000%` |

**Qualificação metodológica estrita**:

1. Como essas combinações convexas foram obtidas numericamente em `float64` com resíduos não nulos em `p_d` (`9,51 × 10⁻⁷` e `4,59 × 10⁻⁶`), elas constituem **`EVIDÊNCIA NUMÉRICA DE VIABILIDADE NO POLITOPO CONTÍNUO`**, e **não** `VIABILIDADE EXATA CERTIFICADA NO POLITOPO CONTÍNUO` (que exigiria coeficientes racionais exatos `Fraction` com `p_d == 3/5` sem resíduo e certificados auditáveis de erro).
2. A aproximação no politopo contínuo (com suporte efetivo de `167` a `204` átomos ponderados) **não** prova a existência de uma carteira inteira finita de `10.000` jogos distintos que realize simultaneamente os alvos inteiros `u_d = 6.000`, `cv300 < 0,50%`, `M03` cobertura total e demais critérios. Por isso, `M04`, `M06` e `E01` são classificados nos Níveis 2 e 3 como **`VIABILIDADE INCONCLUSIVA NA CARTEIRA FINITA`**.
3. Para `M07` (`cov_p2 < 0`) e `M09` (`S_div >= 0,9895` e `pct_pares_ge_13 < 0,14917%`), o suporte finito concentra massa diagonal muito superior a $1 / 10.000$ (impedindo extrapolar `E_gamma_fora_diagonal < 0` para `J = 10.000`), e o teorema de Krein-Markov da V1 prova que controlar `1º` e `2º` momentos não garante a cauda de ordem `>= 3` (`c = 13`). Assim, `M07`, `M09` e o conjunto simultâneo `M04 + M06 + M07 + M09` permanecem rigorosamente **`INCONCLUSIVO`**.

---

## 5. Diversidade Estrutural $\lvert \mathcal{A}_{\max}(V_4) \rvert$, Demonstração Rastreável de `M08` e Matriz Multi-Escala

Em $V_4$ existem exatamente **`432`** assinaturas estruturais distintas `(pares, moldura, soma // 15)`, contra `520` em $V_6$ (`-88`) e `563` em $\binom{25}{15}$, todas preservadas no núcleo $V_4^{(\le 128)}$ (`432/432`).

### 5.1 Demonstração rastreável da redução algébrica de `M08` na função congelada

Todas as identidades abaixo decorrem diretamente de [etapa2_funcao_objetivo.py](file:///C:/Users/Luis%20Brun/Desktop/GitHub/B2B%20LOTERIAS/lotofacil_modo4/etapa2_funcao_objetivo.py) (`VERSAO 2.1.0-etapa2-ressalvas`, `SHA-256: bbdab3bc7efb25602cc118c6998e37eab1cc4e4d03d62210926ae2a908db484e`), sob as hipóteses explícitas: pool completo $p = 25$, fixas $f = 0$, bloqueadas $e = 0$, jogos simples ($m_i = 15$), escala $J \in \{500, 1.000, 2.000, 5.000, 10.000\}$ ($5 \mid J$ e $J \ge 500 > 432 = \lvert \mathcal{A}_{\max}(V_4) \rvert$), com cumprimento de `M01` (`duplicatas = 0`), `M03` (`100%` em $t = 1..4$) e `M04` ($u_d = 3J / 5$ para todo $d \in \{1..25\}$):

1. **`S_cov = 1,0`** (`avaliar_cobertura_subconjuntos_exata`, linhas 783 a 816): para $t \in \{1, 2, 3, 4\}$, `total_pool_t = comb(25, t)` e `soma_capacidade_nova = J * comb(15, t) >= total_pool_t` (mínimo `682.500 >= 12.650` em $t = 4$), logo `teto_alcancavel = total_pool_t` (linha 798). Sob `M03`, `eficiencia_teto = 1.0` nas `4` ordens (linha 802) e `s_cov_composto = 0,15 + 0,35 + 0,35 + 0,15 = 1,0` (linhas 783 e 811).
2. **`S_dist = 1,0`** (`_cota_minima_variancia_uso_exata`, linhas 668 a 690, e `avaliar_distribuicao_dezenas`, linhas 1211 a 1262): como $5 \mid J$, $15J / 25 = 3J/5$ tem resto $r = 0$, resultando em $\mu_{\mathrm{livre}} = 3J / 5$ (linha 679), `ss_min = 0.0` (linha 681) e `ss_max = 6J^2 > ss_min + 1e-12` (linhas 685 a 690). Sob `M04`, `ss_obs = 0.0` (linha 1244), `raz = 0.0` (linha 1248) e `s_dist = 1.0` (linha 1249).
3. **`S_cb = 1,0`** (`avaliar_custo_beneficio`, linhas 1265 a 1312): para $m_i = 15$, `total_comb_pagas = J` (linha 1283); sob `M01`, `taxa_unicidade = 1.0` (linha 1295); sob `M03` em $t = 2$, `cov2["eficiencia_sobre_teto"] = 1.0`, produzindo `s_cb = 0,65 * 1,0 + 0,35 * 1,0 = 1,0` (linha 1300).
4. **`S_div_est = 0,40 + 0,60 * (A / J)`** (`avaliar_estrutura_e_descritivo`, linhas 1315 a 1344): cada linha e coluna da matriz $5 \times 5$ contém `5` dezenas; sob `M04`, `linhas_tot[r] = colunas_tot[c] = 5 * (3J/5) = 3J = alvo_linha` (linhas 1333 a 1336), zerando `desvio_l` e `desvio_c` (linhas 1337 e 1338) e fixando `equilibrio_5x5 = 1.0` (linha 1341). Como $0 \le A \le 432 < 500 \le J$, `taxa_perfis_unicos = A / J` $\in [0, 1]$ (linha 1330) e `s_div_est = 0,60 * (A / J) + 0,40 * 1,0` (linha 1343).
5. **Soma ponderada oficial** (`PERFIS_PESOS_ETAPA2["padrao_modo4"]`, linhas 175 a 184, e `avaliar_carteira_etapa2`, linha 1490): substituindo os pesos `0,30`, `0,25`, `0,20`, `0,10`, `0,10` e `0,05`:

$$
F_{\mathrm{MODO4}} = 0{,}52 + 0{,}25\,S_{\mathrm{prob}}(\operatorname{cov}_{p2}, J) + 0{,}20\,S_{\mathrm{div}} + \frac{0{,}03}{J}\,A.
$$

### 5.2 Referências condicionais reproduzíveis por escala (`F_ref_pratica`, `A_min_suf` e `A_min_nec_ref`)

Para `M07` e `E03`, definindo $X_i \in \{0, 1\}$ como o indicador de que o bilhete $i$ atinge pelo menos `11` acertos ($p_1 = 15.733 / 148.580$), $W = \sum_{i=1}^{J} X_i$ e $\operatorname{cov}_{p2} = \sum_{1 \le i < j \le J} \operatorname{Cov}(X_i, X_j)$, vale a identidade exata $\operatorname{Var}(W) = \operatorname{Var}_{\mathrm{dep}} = J\,p_1(1 - p_1) + 2\,\operatorname{cov}_{p2}$, donde o piso físico ($\operatorname{Var}_{\mathrm{dep}} \ge 0$) ocorre em $\operatorname{cov}_{p2} = -\frac{1}{2}\,J\,p_1(1 - p_1)$. A partir da redução algébrica de `M08`, definem-se rigorosamente quatro grandezas distintas:

- **`F_base(J)`**: valor na fronteira exata de `M07` ($\operatorname{cov}_{p2} = 0$, $S_{\mathrm{prob},0}(J)$) e `M09` ($S_{\mathrm{div},\min}(J)$): $F_{\mathrm{base}}(J) = 0{,}52 + 0{,}25\,S_{\mathrm{prob},0}(J) + 0{,}20\,S_{\mathrm{div},\min}(J)$.
- **`A_min_suf(J)` (condição suficiente condicional)**: $A_{\min}^{\mathrm{suf}}(J) = \lceil (J / 0{,}03)\,\max(0,\; F_{\min}(J) - F_{\mathrm{base}}(J)) \rceil$. Cumprir `M01 + M03 + M04 + M07 + M09` e possuir $A \ge A_{\min}^{\mathrm{suf}}(J)$ implica necessariamente $F_{\mathrm{MODO4}} \ge F_{\min}(J)$.
- **`F_ref_pratica(J)` (referência prática condicional, não máximo matemático absoluto)**: avaliada sob as hipóteses declaradas `M01 + M03 + M04`, $A = 432$, $S_{\mathrm{prob}} = S_{\mathrm{prob}}^{\max}(J)$ ($\operatorname{Var}_{\mathrm{dep}} = 0$) e a **convenção de engenharia não demonstrada como teto universal** $S_{\mathrm{div}}^{\mathrm{ref}}(J) = S_{\mathrm{div}}(H, J) + 0{,}0002$. Como contraste, **`F_cota_algebrica_Sdiv1(J)`** substitui $S_{\mathrm{div}}$ pelo limite algébrico trivial $1{,}0$.
- **`A_min_nec_ref(J)` (condição necessária condicional sob hipótese convencional)**: $A_{\min}^{\mathrm{nec,ref}}(J) = \lceil (J / 0{,}03)\,\max(0,\; F_{\min}(J) - 0{,}52 - 0{,}25\,S_{\mathrm{prob}}^{\max}(J) - 0{,}20\,S_{\mathrm{div}}^{\mathrm{ref}}(J)) \rceil$, válida **somente** sob a hipótese convencional $S_{\mathrm{div}} \le S_{\mathrm{div}}(H, J) + 0{,}0002$.

| Métrica exata ou condicional sob $V_4$ (`max_seq <= 4`) | `J = 500` | `J = 1.000` | `J = 2.000` | `J = 5.000` | `J = 10.000` |
|---|---:|---:|---:|---:|---:|
| Alvos inteiros exatos (`u_d` / `u_ab`) | `300 / 175` | `600 / 350` | `1.200 / 700` | `3.000 / 1.750` | `6.000 / 3.500` |
| Cota adversarial exata em $G_{14}[V_4]$ (passo `J`) | `+1.326.095` | `+1.250.595` | `+1.108.648` | `+688.648` | `-11.352` (`+75.405` em $V_4^{(\le 128)}$) |
| Razão maior classe Graham-Sloane / `J` | `112,15x` | `56,07x` | `28,04x` | `11,21x` | `5,61x` |
| Cota da união `M01+M02+M03` isolados ($Q(1-m_{\min}/N)^J$) | `2,4734 × 10⁻⁴` | `4,8360 × 10⁻¹²` | `1,8488 × 10⁻²⁷` | `1,0329 × 10⁻⁷³` | `8,4344 × 10⁻¹⁵¹` |
| Multiplicidade esperada da quadra mais rara (`V_4` unif.) | `17,44` | `34,88` | `69,76` | `174,39` | `348,78` |
| `cv300` breakeven $\operatorname{Var}(I) = 1{,}50$ | `3,0671%` | `2,1677%` | `1,5324%` | `0,9690%` | `0,6852%` |
| `cv300` breakeven Hahn grau 2 (`cov_p2 = 0`) | `4,5259%` | `3,2003%` | `2,2629%` | `1,4312%` | `1,0120%` |
| Piso físico `cov_p2` ($\operatorname{Var}_{\mathrm{dep}} \ge 0$) | `-23,67` | `-47,34` | `-94,68` | `-236,69` | `-473,38` |
| $S_{\mathrm{prob},0}(J)$ / $S_{\mathrm{prob}}^{\max}(J)$ | `0,9861379 / 0,9881142` | `0,9864515 / 0,9874389` | `0,9866081 / 0,9871016` | `0,9867020 / 0,9868994` | `0,9867333 / 0,9868320` |
| $S_{\mathrm{div}}(H, J)$ / piso proposto `M09` | `0,98937408 / 0,98940` | `0,98943102 / 0,98945` | `0,98945929 / 0,98948` | `0,98947619 / 0,98950` | `0,98948181 / 0,98950` |
| Teto mecânico `S_div_est` em $V_4$ (`432` assinaturas) | `0,918400` | `0,659200` | `0,529600` | `0,451840` | `0,425920` |
| $F_{\mathrm{base}}(J)$ / piso proposto `M08` | `0,9644145 / 0,9780` | `0,9645029 / 0,9720` | `0,9645480 / 0,9685` | `0,9645755 / 0,9660` | `0,9645833 / 0,9650` |
| `A_min_suf` (suficiente na fronteira `M07/M09`) | `227` | `250` | `264` | `238` | `139` |
| `A_min_nec_ref` (necessária sob `S_div <= S_div(H)+2e-4`) | `218` | `241` | `253` | `224` | `119` |
| `F_ref_pratica(J)` (`A = 432`, referência prática condicional) | `0,990863` | `0,977746` | `0,971187` | `0,967252` | `0,965940` |
| `F_cota_algebrica_Sdiv1(J)` (`A = 432`, $S_{\mathrm{div}} = 1$) | `0,992949` | `0,979820` | `0,973255` | `0,969317` | `0,968004` |

Em `J = 500`, como $\lvert \mathcal{A}_{\max}(V_4) \rvert = 432 < 500$, torna-se matematicamente impossível atingir `taxa_perfis_unicos = 1,0` (ao contrário de $V_6$, onde `520 >= 500`), limitando `S_div_est <= 0,9184`.

---

## 6. Classificação Rigorosa em Três Níveis (`J = 10.000` sob $V_4$)

Esta seção substitui formalmente a tabela consolidada da Revisão 1 e a `parte7` do JSON histórico. Nenhum critério teve sua exigência flexibilizada silenciosamente, nenhuma aproximação numérica ou propriedade isolada foi promovida a garantia de carteira finita conjunta e os requisitos de processo de validação e engenharia (`M10` e `M11`) ficam expressamente separados das propriedades matemáticas do universo e da carteira (`M01` a `M09`).

**Legenda dos rótulos oficiais adotados**:

- `GARANTIDO`: provado por teorema exato, contagem exaustiva ou propriedade estrutural isolada naquele nível específico.
- `DEMONSTRADO VIAVEL`: existência demonstrada por desigualdade matemática exata no nível especificado (com escopo e hipóteses explicitados).
- `EVIDÊNCIA NUMÉRICA DE VIABILIDADE NO POLITOPO CONTÍNUO`: solução numérica em `float64` com resíduo pequeno no politopo convexo, sem certificado racional exato.
- `VIABILIDADE EXATA CERTIFICADA NO POLITOPO CONTÍNUO`: reservado a certificado racional exato com resíduos certificados (não reivindicado nesta revisão).
- `VIABILIDADE INCONCLUSIVA NA CARTEIRA FINITA` / `INCONCLUSIVO`: não demonstrado matematicamente para carteira inteira finita; depende de prova construtiva em portões futuros (`P1-V4` / `P2-V4`).
- `GARANTIDO CONDICIONALMENTE À EXISTÊNCIA DE UMA CARTEIRA CONSTRUÍDA E VALIDADA`: invariante assegurado sobre qualquer carteira construída e validada, sem implicar existência de carteira satisfazendo simultaneamente todos os demais critérios.
- `INVIAVEL`: provado matematicamente incompatível com $V_4$ (`0` critérios identificados até o momento).

### 6.1 Propriedades matemáticas e combinatórias da carteira (`M01` a `M09` e `E01` a `E04`)

| Critério | Nível 1: Universo / Grafo / Politopo Contínuo | Nível 2: Carteira Finita Isolada (`J = 10.000` em $V_4$) | Nível 3: Carteira Finita Conjunta (`M01` a `M11` simultâneos) |
|---|---|---|---|
| `M01` (`J = 10.000`, `0` duplicatas) | `GARANTIDO` ($\lvert V_4 \rvert = 1.401.444$) | `GARANTIDO` (seleção de `10.000` distintos) | `GARANTIDO CONDICIONALMENTE À EXISTÊNCIA DE UMA CARTEIRA CONSTRUÍDA E VALIDADA` |
| `M02 (V4)` (`max_seq <= 4`) | `GARANTIDO` (definição de $V_4$) | `GARANTIDO` (predicado $O(1)$) | `GARANTIDO CONDICIONALMENTE À EXISTÊNCIA DE UMA CARTEIRA CONSTRUÍDA E VALIDADA` |
| `M03` (`12.650/12.650` quadras) | `GARANTIDO` (`12.650/12.650` ocorrem em $V_4$, $m_{\min} = 48.879$) | `DEMONSTRADO VIAVEL` (existência isolada para `M01+M02+M03` demonstrada probabilisticamente via cota da união sem reposição: `8,4344 × 10⁻¹⁵¹ < 1`; construção efetiva não realizada) | **Existência isolada demonstrada probabilisticamente; construção efetiva não realizada; satisfação conjunta com `M04` a `M09`: `INCONCLUSIVO`** |
| `M04` (`SS_obs = 0`, `u_d = 6.000`) | `EVIDÊNCIA NUMÉRICA DE VIABILIDADE NO POLITOPO CONTÍNUO` (erro `9,51 × 10⁻⁷` em $\operatorname{conv}(V_4)$) | `VIABILIDADE INCONCLUSIVA NA CARTEIRA FINITA` | `VIABILIDADE INCONCLUSIVA NA CARTEIRA FINITA` |
| `M05` (`pares_14 = 0`) | `GARANTIDO` (garantia matemática estrutural isolada via classes de Graham-Sloane e núcleo $V_4^{(\le 128)}$) | `GARANTIDO` (garantia estrutural isolada para `M01+M02+M05`; não constitui carteira completa) | `GARANTIDO CONDICIONALMENTE À EXISTÊNCIA DE UMA CARTEIRA CONSTRUÍDA E VALIDADA` (garantia estrutural isolada não implica satisfação conjunta de `M01` a `M11`) |
| `M06` (`cv300 < 0,50%`) | `EVIDÊNCIA NUMÉRICA DE VIABILIDADE NO POLITOPO CONTÍNUO` (`0,004345%` em $\operatorname{conv}(V_4)$ e `0,016994%` em $C_{17} \cap V_4$) | `VIABILIDADE INCONCLUSIVA NA CARTEIRA FINITA` | `VIABILIDADE INCONCLUSIVA NA CARTEIRA FINITA` |
| `M07` (`cov_p2 < 0`, $\operatorname{Var}_{\mathrm{dep}} < 52.252.046.275 / 55.190.041$) | `INCONCLUSIVO` (Hahn grau 2 favorável após balancear; Krein-Markov não garante) | `INCONCLUSIVO` | `INCONCLUSIVO` |
| `M08` (`F_MODO4 >= 0,9650`) | `INCONCLUSIVO` (`F_ref_pratica = 0,965940`, `432` assinaturas não bloqueiam) | `INCONCLUSIVO` | `INCONCLUSIVO` |
| `M09` (`S_div >= 0,9895` e `c >= 13 < 0,14917%`) | `INCONCLUSIVO` (ressalva epistemológica preservada) | `INCONCLUSIVO` | `INCONCLUSIVO` |
| `E01` (`cv300 < 0,10%`, não bloqueante) | `EVIDÊNCIA NUMÉRICA DE VIABILIDADE NO POLITOPO CONTÍNUO` (`0,004345%`) | `VIABILIDADE INCONCLUSIVA NA CARTEIRA FINITA` | `VIABILIDADE INCONCLUSIVA NA CARTEIRA FINITA` |
| `E02` (`pct_pares_ge_13 <= 0,135%`, não bloqueante) | `INCONCLUSIVO` | `INCONCLUSIVO` | `INCONCLUSIVO` |
| `E03` (`cov_p2 <= -320`, equivalência $\operatorname{Var}_{\mathrm{dep}} \le 16.930.420.035 / 55.190.041$, não bloqueante) | `INCONCLUSIVO` | `INCONCLUSIVO` | `INCONCLUSIVO` |
| `E04` (`assinaturas >= 300`, não bloqueante) | `INCONCLUSIVO` (`432 >= 300` não bloqueia) | `INCONCLUSIVO` | `INCONCLUSIVO` |
| **Conjunto `M04 + M06 + M07 + M09`** | `M04 + M06` com evidência numérica contínua; `M07 + M09` inconclusivos | `VIABILIDADE INCONCLUSIVA NA CARTEIRA FINITA` | **`INCONCLUSIVO`** (exige prova construtiva futura em `P2-V4`) |

### 6.2 Requisitos de validação matemática e engenharia operacional (`M10` e `M11`, não intrínsecos a $V_4$)

| Requisito | Natureza da propriedade | Escopo rigoroso (sem caracterizar evidência de viabilidade matemática de $V_4$ ou da carteira finita) |
|---|---|---|
| `M10` (tripla validação `<= 1e-12`) | Processo de validação matemática | Propriedade do juiz congelado (`etapa2_funcao_objetivo.py`, independente de `max_seq`) e do protocolo de auditoria independente, aplicável apenas após existência de carteira construída. |
| `M11` (determinismo, AST `0 assert`, Win32 mem) | Implementação e ambiente operacional | Propriedade de engenharia de software, reprodutibilidade interprocessos (`A == B == C`) e telemetria operacional no ambiente de execução; não constitui evidência de viabilidade matemática do universo nem da carteira finita. |

---

## 7. Encaminhamento Documental para a Minuta V2 e Portões Futuros

Este dossiê subsidia as minutas **não seladas** em `scratch/escala_j10000/especificacao_v2_v4/`:

- [MINUTA_ESPECIFICACAO_V2_V4_MULTIESCALA.md](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/especificacao_v2_v4/MINUTA_ESPECIFICACAO_V2_V4_MULTIESCALA.md) (Revisão 3): especifica o invariante global (`max_seq <= 4`, `0` duplicatas e cobertura integral `t = 1..4`), a matriz quantitativa fechada em Camada A (absoluta), Camada B (comparativa frente a [referencia_historica_d1babf1.json](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/especificacao_v2_v4/referencia_historica_d1babf1.json), produzido sem alterações no repositório `B2B LOTERIAS`, nos catálogos oficiais ou na API e com gravação restrita ao arquivo de evidência autorizado em `scratch/escala_j10000/`) e os Indicadores de Excelência (`E01` a `E04`, Não Bloqueantes).
- [MINUTA_CONTRATOS_P1_V4_E_P2_V4.md](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/especificacao_v2_v4/MINUTA_CONTRATOS_P1_V4_E_P2_V4.md) (Revisão 3): define as exigências construtivas, os testes negativos, a taxonomia revisada com precedência fechada de desfechos, o contrato completo da trilha comparativa multi-escala e os critérios dos portões futuros `P1-V4` e `P2-V4`, ainda não autorizados e não executados.
