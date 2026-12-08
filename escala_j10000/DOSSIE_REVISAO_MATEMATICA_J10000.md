# Dossiê de Revisão Matemática e Auditoria de Consistência: Lotofácil MODO 4 em J = 10.000

- **Escopo autorizado:** exclusivamente em `scratch/escala_j10000/`, sem geração de carteira, sem execução de piloto, sem escrita no repositório e sem alteração de estado de Git ou API.
- **Repositório congelado (somente leitura na conferência da Etapa 2):** `feat/lotofacil-modo4-catalogo-j5000-rev5` (`d1babf16e6bea3aa31fdf5e2d8f9e5be20f5d039`).
- **Scripts verificados via AST (`0` instruções `assert`) e executados sob `python` e `python -O`:**
  - [revisao_matematica_j10000.py](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/revisao_matematica_j10000.py)
  - [auditoria_consistencia_j10000.py](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/auditoria_consistencia_j10000.py)
- **Relatórios JSON persistidos:**
  - [resultado_revisao_matematica_j10000.json](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/resultado_revisao_matematica_j10000.json)
  - [relatorio_auditoria_consistencia_j10000.json](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/relatorio_auditoria_consistencia_j10000.json)
- **Referência empírica homologada (`J = 5.000`, `B32 / seed 2029`):** [resumo_ensaio.json](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j5000_ciclo2/bateria_10_ensaios/B32_seed2029/resumo_ensaio.json)
- **Código congelado auditado (somente leitura):** [etapa2_funcao_objetivo.py](file:///C:/Users/Luis%20Brun/Desktop/GitHub/B2B%20LOTERIAS/lotofacil_modo4/etapa2_funcao_objetivo.py) (`VERSAO_MODELO_OBJETIVO_ETAPA2 = "2.1.0-etapa2-ressalvas"`).

---

## 1. Derivação exata entre `cv300`, `cov_p2` e `S_prob` (conferida contra a Etapa 2 congelada)

### 1.1. Identidades exatas de Fubini (ordens 1 e 2)

Considere uma carteira $\mathcal{C} = \{B_1, \dots, B_J\} \subset \binom{\{1,\dots,25\}}{15}$ com $J$ bilhetes simples distintos e $N_{\mathrm{pares}} = \binom{J}{2} = \frac{J(J-1)}{2}$ pares não ordenados. Defina $u_d$ como a frequência marginal da dezena $d \in \{1,\dots,25\}$ (média ideal $\mu_1 = \frac{3}{5}J$), $\mathrm{SS}_1 = \sum_{d=1}^{25}(u_d - \mu_1)^2$, $u_{ab}$ como a frequência do par $\{a,b\}$ (média ideal $\mu_{ab} = \frac{7}{20}J$ sobre os 300 pares), e $\mathrm{cv}_{300} = \frac{1}{\mu_{ab}}\sqrt{\frac{1}{300}\sum_{a<b}(u_{ab}-\mu_{ab})^2}$. Seja $I_{ij} = |B_i \cap B_j| \in \{5,\dots,14\}$ a interseção do par $(i,j)$ para $i < j$.

Por contagem dupla de Fubini:

$$\sum_{1 \le i < j \le J} I_{ij} = \sum_{d=1}^{25} \binom{u_d}{2} = \frac{9J^2 - 15J + \mathrm{SS}_1}{2} \implies \bar{I}(\mathcal{C}) = I_{\min}(J) + \frac{\mathrm{SS}_1}{J(J-1)}, \qquad I_{\min}(J) = \frac{9J - 15}{J - 1} = 9 - \frac{6}{J - 1}.$$

Para o segundo momento das interseções, sob equilíbrio marginal exato $\mathrm{SS}_1 = 0$ (exigido pela Fase 2A e pelo portão `M04`), vale em aritmética racional exata (`Fraction`):

$$\operatorname{Var}(I) = \operatorname{Var}_{\mathrm{BIBD}}(J) + K(J)\,\mathrm{cv}_{300}^2, \qquad \operatorname{Var}_{\mathrm{BIBD}}(J) = \frac{3}{2} - \frac{69J + 3}{2(J - 1)^2}, \qquad K(J) = \frac{147J}{2(J - 1)}.$$

Como $\operatorname{Var}(H(25,15,15)) = \frac{3}{2} = 1{,}50$, o limiar de 2o momento no qual $\operatorname{Var}(I)$ iguala $1{,}50$ é:

$$\mathrm{cv}_{300}^*(J) = \sqrt{\frac{69J + 3}{147\,J(J - 1)}}.$$

Em $J = 10.000$, obtém-se $\operatorname{Var}_{\mathrm{BIBD}}(10.000) = \frac{16.625.000}{11.108.889} \approx 1{,}4965493$, folga abaixo de $1{,}50$ igual a $0{,}0034507$ e $\mathrm{cv}_{300}^*(10.000) = 0{,}685155\%$.

### 1.2. Bijeção afim exata entre `cov_p2`, `Var_dep` e `S_prob`, e teto físico absoluto

Na função congelada `avaliar_probabilidade_conjunta_carteira` em [etapa2_funcao_objetivo.py](file:///C:/Users/Luis%20Brun/Desktop/GitHub/B2B%20LOTERIAS/lotofacil_modo4/etapa2_funcao_objetivo.py#L895-L957), para $J \ge 2$ apostas simples de 15 dezenas em pool $P = 25$ sem fixas ($f = 0$), definem-se:

- $p_1 = \frac{15.733}{148.580} \approx 0{,}1058890833$ e $p_2(c) = \mathbb{P}(|B_i \cap S| \ge 11,\; |B_k \cap S| \ge 11 \mid |B_i \cap B_k| = c)$, com $p_2(15) = p_1$;
- $\mathrm{soma\_p2\_pares} = \sum_{1 \le i < k \le J} p_2(I_{ik}) = N_{\mathrm{pares}}\,p_1^2 + \mathrm{cov}_{p2}(\mathcal{C})$, onde $\mathrm{cov}_{p2}(\mathcal{C}) = \sum_{i<k}\bigl(p_2(I_{ik}) - p_1^2\bigr)$;
- $c_{\mathrm{low}} = \lfloor I_{\min}(J) \rfloor = 8$, $c_{\mathrm{high}} = \lceil I_{\min}(J) \rceil = 9$, $p_2^{\mathrm{ref}}(J) = p_2(8) + (I_{\min}(J) - 8)\bigl(p_2(9) - p_2(8)\bigr)$;
- $\mathrm{soma\_p2\_max} = N_{\mathrm{pares}}\,p_1$ e $\mathrm{soma\_p2\_ref\_min} = N_{\mathrm{pares}}\,p_2^{\mathrm{ref}}(J)$.

A fórmula oficial da Etapa 2 congelada (linhas 951 a 956) reduz-se algebricamente a:

$$S_{\mathrm{prob}}(\mathcal{C}) = \operatorname{clip}_{[0, 1]}\!\left(S_{\mathrm{prob}}^{(0)}(J) - \alpha(J)\,\mathrm{cov}_{p2}(\mathcal{C})\right), \qquad S_{\mathrm{prob}}^{(0)}(J) = \frac{p_1(1 - p_1)}{p_1 - p_2^{\mathrm{ref}}(J)}, \qquad \alpha(J) = \frac{1}{N_{\mathrm{pares}}\bigl(p_1 - p_2^{\mathrm{ref}}(J)\bigr)} > 0.$$

A variância exata do número de bilhetes premiados $N_{\mathrm{prem}} = \sum_{i=1}^J X_i$ (linha 898) é $\operatorname{Var}_{\mathrm{dep}}(N_{\mathrm{prem}}) = J p_1(1 - p_1) + 2\,\mathrm{cov}_{p2}(\mathcal{C}) \ge 0$. Essa não negatividade impõe um **piso físico absoluto** sobre $\mathrm{cov}_{p2}$ e um **teto físico absoluto** sobre $S_{\mathrm{prob}}$:

$$\mathrm{cov}_{p2}(\mathcal{C}) \ge -\frac{J\,p_1(1 - p_1)}{2} \iff S_{\mathrm{prob}}(\mathcal{C}) \le S_{\mathrm{prob}}^{\max}(J) = S_{\mathrm{prob}}^{(0)}(J) + \alpha(J)\,\frac{J\,p_1(1 - p_1)}{2}.$$

Em $J = 10.000$, verifica-se $0 < S_{\mathrm{prob}}^{(0)}(10.000) = 0{,}98673331 < S_{\mathrm{prob}}^{\max}(10.000) = 0{,}98683199 < 1$. Portanto, o corte $\operatorname{clip}_{[0, 1]}$ permanece **estritamente inativo** em todo o domínio de carteiras válidas, confirmando equivalência exata:

$$\mathrm{cov}_{p2} < 0 \iff \operatorname{Var}_{\mathrm{dep}} < 946{,}7659 \iff S_{\mathrm{prob}}(\mathcal{C}) > 0{,}98673331.$$

| Escala $J$ | $I_{\min}(J)$ | $\operatorname{Var}_{\mathrm{BIBD}}(J)$ | $\mathrm{cv}_{300}^*$ ($\operatorname{Var}=1{,}50$) | $\mathrm{cv}_{300}^{\mathrm{Hahn}}$ ($\mathrm{cov}_2=0$) | $S_{\mathrm{prob}}^{(0)}(J)$ ($\mathrm{cov}_{p2}=0$) | $\alpha(J)$ | Piso físico $\mathrm{cov}_{p2}$ | Teto físico $S_{\mathrm{prob}}$ |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.000 | 8,993994 | 1,465429 | 2,1677% | 3,2003% | 0,9864515 | $2{,}0859 \times 10^{-5}$ | -47,3383 | 0,9874389 |
| 2.000 | 8,996998 | 1,482732 | 1,5324% | 2,2629% | 0,9866081 | $5{,}2130 \times 10^{-6}$ | -94,6766 | 0,9871016 |
| 5.000 | 8,998800 | 1,493097 | 0,9690% | 1,4312% | 0,9867020 | $8{,}3391 \times 10^{-7}$ | -236,6915 | 0,9868994 |
| 10.000 | 8,999400 | 1,496549 | 0,6852% | 1,0120% | 0,9867333 | $2{,}0846 \times 10^{-7}$ | -473,3829 | 0,9868320 |

### 1.3. Decomposição ortogonal de Hahn e demonstração de não suficiência (Krein-Markov)

Definindo $\gamma(c) = p_2(c) - p_1^2$, tem-se $\mathbb{E}_H[\gamma(H)] = 0$. Projetando $\gamma$ sobre a base ortogonal discreta de Hahn de grau $\le 2$ ponderada por $H(25,15,15)$, resulta exatamente:

$$\gamma(c) = a_1(c - 9) + a_2\left((c - 9)^2 - \frac{3}{2}\right) + r(c),$$

com $a_1 \approx 0{,}00591744$, $a_2 \approx 0{,}00087070$, $R^2 = 0{,}999877$ sob $H(25,15,15)$ e resíduo positivo crescente na cauda superior ($r(12) = +0{,}000125$, $r(13) = +0{,}001422$, $r(14) = +0{,}006043$, $r(15) = +0{,}029133$). Resolvendo exatamente em `Fraction` o problema de momentos de Krein-Markov em $J = 10.000$ com $(\bar{I}, \operatorname{Var}(I))$ fixados, demonstra-se que controlar apenas `cv300` não garante $\mathrm{cov}_{p2} < 0$, mesmo com `cv300 = 0%` e `p14 = 0`:

| Cenário em $J = 10.000$ | $\operatorname{Var}(I)$ exata | Hahn grau $\le 2$ (`cov_p2`) | Máx. Krein-Markov (`c` em `5..14`) | Máx. Krein-Markov (`c` em `5..13`, `p14 = 0`) | Contraexemplo extremo (`p14 = 0`) | Garante `cov_p2 < 0`? |
|---|---:|---:|---:|---:|---|---:|
| `cv300 = 0,00%` (BIBD) | 1,496549 | -327,72 | +16.154,56 | +6.304,62 | $q_8=0{,}2998,\; q_9=0{,}6254,\; q_{13}=0{,}0748$ | Não |
| `cv300 = 0,10%` (excelência) | 1,496623 | -324,52 | +16.158,48 | +6.308,06 | $q_8=0{,}2998,\; q_9=0{,}6254,\; q_{13}=0{,}0748$ | Não |
| `cv300 = 0,50%` (portão) | 1,498387 | -247,72 | +16.252,59 | +6.390,54 | $q_8=0{,}3002,\; q_9=0{,}6250,\; q_{13}=0{,}0749$ | Não |
| `cv300 = 0,6852%` ($\operatorname{Var}=1{,}50$) | 1,500000 | -177,51 | +16.338,65 | +6.465,98 | $q_8=0{,}3005,\; q_9=0{,}6245,\; q_{13}=0{,}0750$ | Não |

Na calibração empírica sobre o histograma exato da carteira homologada `J = 5.000` (`B32 / seed 2029`), a decomposição reproduz exatamente $\mathrm{cov}_{p2} = -171{,}604579$: o bloco de grau $\le 2$ responde por `-163,636759` (`95,3569%`, sendo `-88,761552` de 1a ordem, `-75,098107` da base BIBD e `+0,222900` da penalidade de `cv300 = 0,052786%`), enquanto o resíduo de ordem $\ge 3$ adiciona `-7,967819` (`4,6431%`, dominado em `76,8%` pela eliminação de `c = 14` e compressão de `c = 13`). Ainda assim, `M06` (`cv300 < 0,50%`) e `M07` (`cov_p2 < 0`) devem permanecer como dois portões bloqueantes independentes.

---

## 2. Subespaço $V_6$, cota determinística por grau máximo e 25 classes de Graham-Sloane

### 2.1. Prova formal da cota determinística pelo grau máximo (separada do grau médio)

Seja $V_6 = \{B \in \binom{\{1,\dots,25\}}{15} : \text{max\_seq}(B) \le 6\}$. Tanto a programação dinâmica exata quanto a enumeração exaustiva de todas as 3.268.760 combinações de $\binom{25}{15}$ convergiram exatamente para $|V_6| = 2.788.027$ (`85,293108%` do universo).

1. **Grau regular do grafo de Johnson $J(25, 15)$:** para todo bilhete $B \in \binom{\{1,\dots,25\}}{15}$, um vizinho com interseção 14 é formado removendo um dos 15 elementos de $B$ e inserindo um dos 10 elementos externos. Logo, $\deg_{J(25,15)}(B) = 15 \times 10 = 150$.
2. **Cota superior do grau induzido em $V_6$ (condição suficiente para a cota determinística):** como $G_{14}[V_6]$ é subgrafo induzido de $J(25, 15)$, nenhum vértice pode ganhar vizinhos na restrição a $V_6$, portanto $\deg_{V_6}(B) \le 150$ para todo $B \in V_6$, ou seja, $\Delta(G_{14}[V_6]) \le 150$.
3. **Vizinhança fechada e desigualdade da união:** cada bilhete escolhido $B_i \in V_6$ bloqueia no máximo $|N_{V_6}[B_i]| = 1 + \deg_{V_6}(B_i) \le 151$ vértices (o próprio bilhete e seus até 150 vizinhos de interseção 14). Para qualquer sequência arbitrária de $m$ escolhas $B_1, \dots, B_m \in V_6$:

$$\left|V_6 \setminus \bigcup_{i=1}^{m} N_{V_6}[B_i]\right| \ge |V_6| - \sum_{i=1}^{m} |N_{V_6}[B_i]| \ge 2.788.027 - 151\,m.$$

4. **Verificação adicional de igualdade exata $\Delta(G_{14}[V_6]) = 150$ (não necessária para a validade da cota inferior):** o bilhete testemunha explícito $B^* = (1, 2, 4, 5, 7, 8, 10, 11, 13, 14, 16, 17, 19, 20, 22)$ pertence a $V_6$ (`max_seq = 2`), e a verificação exaustiva dos seus 150 vizinhos em $J(25, 15)$ confirma que todos os 150 pertencem a $V_6$ (maior sequência consecutiva entre os 150 vizinhos igual a `5 <= 6`), comprovando $\deg_{V_6}(B^*) = 150$ e, portanto, $\Delta(G_{14}[V_6]) = 150$.
5. **Separação estrita do grau médio `139,8227`:** o grafo $G_{14}[V_6]$ possui exatamente `194.914.740` arestas (por DP exata), o que resulta em grau médio $\bar{d}_{V_6} = \frac{389.829.480}{2.788.027} \approx 139{,}822706$. Esse grau médio **não entra em nenhuma cota determinística** (multiplicá-lo por $m$ seria inválido, pois uma seleção pode concentrar vértices de grau acima da média); ele figura exclusivamente na coluna heurística de Poisson.

| Grandeza em $G_{14}[V_6]$ | Valor exato | Fórmula / origem | Estatuto lógico |
|---|---:|---|---|
| Cardinalidade $|V_6|$ | **2.788.027** (`85,293108%`) | DP exata = enumeração exaustiva | Teorema exato |
| Grau máximo $\Delta(G_{14}[V_6])$ | **150** (bloqueio máximo 151) | $\Delta \le 15 \times 10 = 150$; igualdade por testemunha $B^*$ | Teorema exato |
| Livres garantidos antes da 10.000a escolha ($m = 9.999$) | **1.278.178** (`45,8453%`) | $2.788.027 - 151 \times 9.999$ | Cota determinística incondicional |
| Livres garantidos após 10.000 escolhas ($m = 10.000$) | **1.278.027** (`45,8398%`) | $2.788.027 - 151 \times 10.000$ | Cota determinística incondicional |
| Grau médio induzido $\bar{d}_{V_6}$ | **139,822706** | $2 \times 194.914.740 / 2.788.027$ | Estatística do grafo (não usada na cota determinística) |
| Sobrevivência de Poisson (grau 150 / grau médio 139,82) | `58,3938%` / `60,5645%` | $\exp(-9.999\,d / 2.788.027)$ | Heurística de independência (não é garantia) |
| Viés intrínseco dos 300 pares em $V_6$ (`cv300` de $V_6$) | **2,2766%** | DP exata sobre os 300 pares em $V_6$ | Propriedade estrutural de $V_6$ |

### 2.2. Prova formal de independência e tabela completa das 25 classes de Graham-Sloane em $V_6$

Identificando as dezenas $d \in \{1,\dots,25\}$ pelos índices $z = d - 1 \in \{0,\dots,24\}$, define-se a coloração de Graham-Sloane $r(B) = \left(\sum_{z \in B} z\right) \bmod 25$. Se dois bilhetes $B_1, B_2 \in V_6$ satisfazem $|B_1 \cap B_2| = 14$, então existem únicos $u \in B_1 \setminus B_2$ e $v \in B_2 \setminus B_1$ com $u \ne v \in \{0,\dots,24\}$, implicando:

$$\sum_{z \in B_1} z - \sum_{z \in B_2} z = u - v \in \{-24, \dots, -1, 1, \dots, 24\} \implies u - v \not\equiv 0 \pmod{25}.$$

Portanto, $r(B_1) \ne r(B_2)$ para todo par com interseção 14. Essa propriedade foi verificada algebricamente sobre todos os $\binom{25}{2} = 300$ pares $(u < v)$ com zero colisões módulo 25 e confirmada empiricamente em 124.750 pares de uma amostra de 500 bilhetes da classe $r = 5$ (zero pares com interseção $\ge 14$). Cada uma das 25 classes é um conjunto independente exato em $G_{14}[V_6]$, com concordância absoluta entre duas DPs independentes e a enumeração exaustiva de Gosper (soma `2.788.027`, mínimo `111.512` em $r \in \{16, 17, 18, 19\}$, máximo `111.531` em $r = 5$, cota do princípio da casa dos pombos $\lceil 2.788.027 / 25 \rceil = 111.522$):

| Classe $r$ | Tamanho em $V_6$ | Fração de $V_6$ | Múltiplo de $J=10.000$ | Classe $r$ | Tamanho em $V_6$ | Fração de $V_6$ | Múltiplo de $J=10.000$ |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 111.526 | 4,000176% | 11,1526x | 13 | 111.517 | 3,999854% | 11,1517x |
| 1 | 111.526 | 4,000176% | 11,1526x | 14 | 111.515 | 3,999782% | 11,1515x |
| 2 | 111.527 | 4,000212% | 11,1527x | 15 | 111.514 | 3,999746% | 11,1514x |
| 3 | 111.530 | 4,000320% | 11,1530x | 16 | 111.512 | 3,999674% | 11,1512x |
| 4 | 111.530 | 4,000320% | 11,1530x | 17 | 111.512 | 3,999674% | 11,1512x |
| **5 (máx.)** | **111.531** | **4,000356%** | **11,1531x** | 18 | 111.512 | 3,999674% | 11,1512x |
| 6 | 111.530 | 4,000320% | 11,1530x | 19 | 111.512 | 3,999674% | 11,1512x |
| 7 | 111.530 | 4,000320% | 11,1530x | 20 | 111.514 | 3,999746% | 11,1514x |
| 8 | 111.527 | 4,000212% | 11,1527x | 21 | 111.515 | 3,999782% | 11,1515x |
| 9 | 111.526 | 4,000176% | 11,1526x | 22 | 111.517 | 3,999854% | 11,1517x |
| 10 | 111.526 | 4,000176% | 11,1526x | 23 | 111.518 | 3,999890% | 11,1518x |
| 11 | 111.521 | 3,999997% | 11,1521x | 24 | 111.521 | 3,999997% | 11,1521x |
| 12 | 111.518 | 3,999890% | 11,1518x | **Soma** | **2.788.027** | **100,000000%** | **278,8027x** |

**Separação entre existência e alcançabilidade pelo motor Ciclo 2:** a existência de conjuntos independentes de tamanho 111.531 em $V_6$ e a cota determinística de 1.278.178 bilhetes livres em $m = 9.999$ provam viabilidade combinatória para `pares_14 = 0` com `max_seq <= 6`. Porém, devido ao viés intrínseco dos pares em $V_6$ (`cv300 = 2,2766%`), nenhuma dessas provas demonstra que o motor Ciclo 2 alcançará simultaneamente todos os 11 portões (`M01` a `M11`) dentro do orçamento computacional; essa capacidade permanece uma hipótese empírica aberta para piloto futuro autorizado.

---

## 3. Definições matemáticas exatas de `S_div`, `S_div_est` e `F_MODO4`, e alinhamento do guarda-corpo

A inspeção somente leitura de [etapa2_funcao_objetivo.py](file:///C:/Users/Luis%20Brun/Desktop/GitHub/B2B%20LOTERIAS/lotofacil_modo4/etapa2_funcao_objetivo.py) (linhas 175 a 184, 895 a 957, 1095 a 1193, 1315 a 1362 e 1487 a 1491) fixa a função objetivo congelada como:

$$F_{\mathrm{MODO4}}(\mathcal{C}) = 0{,}30\,S_{\mathrm{cov}} + 0{,}25\,S_{\mathrm{prob}} + 0{,}20\,S_{\mathrm{div}} + 0{,}10\,S_{\mathrm{dist}} + 0{,}10\,S_{\mathrm{cb}} + 0{,}05\,S_{\mathrm{div\_est}},$$

onde `S_div` e `S_div_est` medem grandezas distintas e não intercambiáveis:

### 3.1. `S_div` (`diversificacao_sobreposicao`, peso `0,20`, linhas 1095 a 1193)

Métrica **pareada** sobre os $N_{\mathrm{pares}} = \binom{J}{2}$ pares de bilhetes simples de 15 dezenas em pool $P = 25$ ($f = 0$), baseada na cota inferior exata de Cauchy-Schwarz/Schur $S_{I,\min} = \frac{9J^2 - 15J}{2}$, $I_{\min}(J) = \frac{9J - 15}{J - 1}$ e $S_{I,\max} = 15\,N_{\mathrm{pares}}$:

$$E_{\mathrm{medio}} = \max\!\left(0,\; \frac{S_I - S_{I,\min}}{S_{I,\max} - S_{I,\min}}\right), \qquad E_{\mathrm{pico}} = \frac{1}{N_{\mathrm{pares}}} \sum_{1 \le i < k \le J} \left(\frac{\max(0,\; I_{ik} - I_{\min}(J))}{\max(1,\; 15 - I_{\min}(J))}\right)^2,$$

$$S_{\mathrm{div}}(\mathcal{C}) = \operatorname{clip}_{[0, 1]}\!\Bigl(1 - \bigl(0{,}50\,E_{\mathrm{medio}} + 0{,}50\,E_{\mathrm{pico}}\bigr)\Bigr).$$

Sob $\mathrm{SS}_1 = 0$, tem-se $E_{\mathrm{medio}} = 0$ e $S_{\mathrm{div}}$ depende apenas da cauda $I_{ik} > I_{\min}(J)$ ($c \in \{9,\dots,15\}$). Sob a distribuição hipergeométrica $H(25,15,15)$ com $\mathrm{SS}_1 = 0$, o benchmark exato é `S_div(H) = 0,98947619` em `J = 5.000` e `S_div(H) = 0,989481808237` em `J = 10.000`.

#### 3.1.1. Origem exata de `0,989481808237`, fundamento do limite `0,9895` e regra de precisão sem arredondamento

1. **Derivação termo a termo em aritmética racional exata (`Fraction`, `J = 10.000`):** com $I_{\min}(10.000) = \frac{29.995}{3.333} \approx 8{,}99939994$ e $15 - I_{\min}(10.000) = \frac{20.000}{3.333}$, os níveis $c \in \{5, 6, 7, 8\}$ satisfazem $c < I_{\min}$ e contribuem com `0`. Somando os sete níveis ativos $c \in \{9,\dots,15\}$ com peso quadrático $w_c = \left(\frac{c - I_{\min}}{15 - I_{\min}}\right)^2$, obtém-se exatamente:

| Nível $c$ | $h_c = \mathbb{P}(H=c)$ (fração exata) | $h_c$ (`float64`) | Peso $w_c$ | Contribuição em $E_{\mathrm{pico}}(H)$ | Penalidade em $1 - S_{\mathrm{div}}(H)$ (`0,50 * h_c * w_c`) |
|---:|---|---:|---:|---:|---:|
| 5 a 8 | soma `34,105532%` | 0,34105532 | 0,00000000 | 0,000000000000 | 0,000000000000 |
| 9 | `9555/29716` | 0,32154395 | 0,00000001 | 0,000000003215 | 0,000000001608 |
| 10 | `17199/74290` | 0,23151164 | 0,02780556 | 0,006437311474 | 0,003218655737 |
| 11 | `28665/326876` | 0,08769380 | 0,11115556 | 0,009747653934 | 0,004873826967 |
| 12 | `1365/81719` | 0,01670358 | 0,25005000 | 0,004176730667 | 0,002088365334 |
| 13 | `945/653752` | 0,00144550 | 0,44448889 | 0,000642509699 | 0,000321254850 |
| 14 | `15/326876` | 0,00004589 | 0,69447222 | 0,000031868609 | 0,000015934304 |
| 15 | `1/3268760` | 0,00000031 | 1,00000000 | 0,000000305926 | 0,000000152963 |
| **Total** | **1** | **1,00000000** | | **`0,021036383526`** | **`0,010518191763`** |

   Em fração irredutível: $E_{\mathrm{pico}}(H) = \frac{50.009.373.829}{2.377.280.000.000}$ e $S_{\mathrm{div}}(H) = 1 - \frac{1}{2}E_{\mathrm{pico}}(H) = \frac{4.704.550.626.171}{4.754.560.000.000} = 0{,}9894818082369347$ (com erro absoluto `0,0` entre `Fraction` e `float64`).

2. **Por que o limite `0,9895` foi escolhido acima de `0,989481808237` (decisão de engenharia e governança, com ressalva epistemológica explícita):** o hiato intencional de $\frac{1979}{2000} - S_{\mathrm{div}}(H) = 0{,}000018191763$ (redução relativa de apenas `0,172955%` sobre $E_{\mathrm{pico}}(H)$) repousa em três justificativas de política de homologação:
   - **Efeito direto da exclusão da cauda proibida (`M01` e `M05`):** a soma das penalidades de $c = 14$ (`0,000015934304`) e $c = 15$ (`0,000000152963`) totaliza `0,000016087268`. Ao eliminar $c \in \{14, 15\}$ e realocar sua massa para $c = 9$ (ou $c = 10$), recuperam-se **`88,4316%`** (ou `84,9012%`) do hiato, elevando $S_{\mathrm{div}}$ para `0,989497895504` (ou `0,989497253267`), restando `0,000002104496` de ganho adicional sobre $c \in \{10,\dots,13\}$.
   - **Superioridade estrita sobre sorteio aleatório:** o benchmark hipergeométrico representa ausência de otimização; a política de homologação exige que a carteira otimizada supere estritamente a referência aleatória, não apenas a empate.
   - **Continuidade homologatória:** `S_div >= 0,9895` é o piso já homologado em `J = 1.000`, `J = 2.000` e `J = 5.000` (em que `B32 / seed 2029` registrou `0,989602152222`, margem `+0,000102152222` acima de `0,9895`).
   - **Ressalva epistemológica obrigatória:** a validade do cálculo `S_div(H) = 0,9894818082369347` é demonstrada por aritmética exata, mas a escolha do limite `0,9895` é uma **decisão de engenharia e governança**, não um teorema decorrente do benchmark. Demonstrar que excluir $c \ge 14$ recupera `88,43%` do hiato não demonstra que uma carteira `J = 10.000` consiga recuperar o resíduo de `0,000002104496` satisfazendo simultaneamente `M01` a `M11`; essa compatibilidade com `M06` e `M09` é uma **hipótese de projeto** a ser verificada apenas em execução real futura, não uma consequência matemática provada.

3. **Precisão numérica na comparação e proibição de arredondamento prematuro:** em [etapa2_funcao_objetivo.py](file:///C:/Users/Luis%20Brun/Desktop/GitHub/B2B%20LOTERIAS/lotofacil_modo4/etapa2_funcao_objetivo.py#L1147-L1192), `S_div` é calculado em IEEE 754 `float64` (53 bits de mantissa, ~15 a 17 dígitos decimais) sem nenhum arredondamento intermediário. O portão `M09` exige comparação direta `s_div_float64 >= 0.9895` (com conferência exata `s_div_exact >= Fraction(1979, 2000)` no validador independente, onde a tolerância `1e-12` de `M10` é `18.191.763` vezes menor que o hiato `0,000018191763`). Qualquer arredondamento prévio à comparação booleana é **proibido**, pois arredondar a 4 casas converteria tanto `0,989481808237` quanto `0,989497895504` em `0,9895`, aprovando indevidamente distribuições abaixo do limite.

4. **Exemplos de avaliação do portão `S_div >= 0,9895` sem arredondamento intermediário:**

| Caso avaliado | Natureza | `S_div` (`float64` integral, 12 casas) | Margem vs `0,9895` | Resultado real (`float64` e `Fraction`) | Valor arred. 4 casas | Passaria por erro com arred. 4 casas? |
|---|---|---:|---:|---|---:|---|
| Caso A: $H(25,15,15)$ em `J=10.000` | Referência teórica (não é carteira gerada) | `0,989481808237` | `-0,000018191763` | **Reprovado** | `0,9895` | **Sim (armadilha)** |
| Caso B: $H$ truncada $c \le 13$ (massa em $c=9$) | Referência teórica (não é carteira gerada) | `0,989497895504` | `-0,000002104496` | **Reprovado** | `0,9895` | **Sim (armadilha)** |
| Caso C: `B32 / seed 2029` (`J=5.000`) | Carteira real homologada | `0,989602152222` | `+0,000102152222` | **Aprovado** | `0,9896` | Não |
| Caso D: Proporções $q_c$ de `B32/2029` em `J=10.000` | Exercício aritmético (não é carteira gerada) | `0,989607778976` | `+0,000107778976` | **Aprovado** | `0,9896` | Não |

### 3.2. `S_div_est` (`diversidade_estrutural`, peso `0,05`, linhas 1315 a 1362)

Métrica **individual e espacial** sobre os $J$ bilhetes, combinando a variedade de assinaturas estruturais $\mathcal{A}(\mathcal{C}) = \{(p(B_i), m(B_i), \lfloor s(B_i)/15 \rfloor) : B_i \in \mathcal{C}\}$ (pares, moldura $5 \times 5$ e faixa de soma) com o equilíbrio agregado de linhas $L_r$ e colunas $C_s$ na matriz $5 \times 5$ ($M = 15J$, alvo $\mu_5 = 3J$):

$$E_{5\times 5} = \operatorname{clip}_{[0, 1]}\!\left(1 - \frac{\sum_{r=1}^{5}|L_r - 3J| + \sum_{s=1}^{5}|C_s - 3J|}{2 \cdot \max(1,\; 1{,}6\,M)}\right), \qquad S_{\mathrm{div\_est}}(\mathcal{C}) = \operatorname{clip}_{[0, 1]}\!\left(0{,}60\,\frac{|\mathcal{A}(\mathcal{C})|}{J} + 0{,}40\,E_{5\times 5}\right).$$

Quando $\mathrm{SS}_1 = 0$, cada dezena ocorre exatamente $\frac{3}{5}J$ vezes, forçando $L_r = C_s = 3J$ para todas as linhas e colunas e, portanto, $E_{5\times 5} = 1{,}0$ exato. Como a enumeração exaustiva demonstrou que existem exatamente $|\mathcal{A}_{\max}(V_6)| = 520$ assinaturas distintas em $V_6$ (de 563 em $\binom{25}{15}$), `S_div_est` sofre compressão mecânica $O(1/J)$ ao dobrar a escala: seu teto absoluto cai de `0,462400` em `J = 5.000` para **`0,431200`** em `J = 10.000`.

### 3.3. Conferência numérica contra `B32 / seed 2029` e alinhamento do guarda-corpo em `J = 10.000`

Aplicando as fórmulas transcritas acima ao histograma e indicadores de `B32 / seed 2029` (`J = 5.000`), os erros absolutos frente à saída oficial congelada foram `0,0` em `S_prob` (`0,9868451167363178`), `0,0` em `S_div` (`0,9896021522224828`), `0,0` em `S_div_est` (`0,43432000000000004`) e `1,11e-16` em `F_MODO4` (`0,966347709628576` vs `0,9663477096285761`), todas muito abaixo da tolerância `1e-12`.

Em `J = 10.000`, combinando o teto físico `S_prob <= 0,9868320` e o teto estrutural `S_div_est <= 0,431200` (com $S_{\mathrm{cov}} = S_{\mathrm{dist}} = S_{\mathrm{cb}} = 1{,}0$):

| Cenário analítico em $J = 10.000$ | `cov_p2` | `Var_dep` | `S_prob` | `S_div` | Assinaturas | `S_div_est` | `F_MODO4` | Margem vs `0,9650` | Margem vs `0,9655` (legado) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Fronteira (`cov_p2 = 0`, 286 sigs) | 0,0 | 946,77 | 0,9867333 | 0,98950 | 286 | 0,417160 | **0,965441** | +0,000441 | **-0,000059** |
| Conservador (`cv300` 0,50%, 286 sigs) | -270,0 | 406,77 | 0,9867896 | 0,98958 | 286 | 0,417160 | **0,965471** | +0,000471 | **-0,000029** |
| Esperado Ciclo 2 (`cv300` 0,05%, 300 sigs) | -350,0 | 246,77 | 0,9868063 | 0,98960 | 300 | 0,418000 | **0,965522** | +0,000522 | +0,000022 |
| Típico Ciclo 2 (`cv300` 0,05%, 350 sigs) | -355,0 | 236,77 | 0,9868073 | 0,98960 | 350 | 0,421000 | **0,965672** | +0,000672 | +0,000172 |
| Teto físico absoluto em $V_6$ | -473,38 | 0,00 | 0,9868320 | 0,98962 | 520 | 0,431200 | **0,966192** | +0,001192 | +0,000692 |

O guarda-corpo legado `piso_F_guardrail = 0,9655` (com `break` tardio após 50 trocas na Fase 2C de `motor_ciclo2_j5000.py`) colide com carteiras plenamente válidas em `J = 10.000` (como `0,965471`). Para o futuro motor `J = 10.000`, o guarda-corpo da Fase 2C deve ser alinhado ao piso homologatório oficial **`0,9650`** com verificação preventiva ou rollback atômico do bloco de trocas, mantendo a Etapa 2 congelada intocada.

---

## 4. Arquitetura de portões em duas camadas para `J = 10.000` e conformidade AST

### Camada 1: Portões obrigatórios bloqueantes (aprovação exige 11 de 11)

| ID | Métrica | Critério obrigatório bloqueante |
|---|---|---|
| `M01` | Quantidade e unicidade | $J = 10.000$, duplicatas $= 0$ (100% únicos), 15 dezenas ordenadas em `1..25` |
| `M02` | Consecutivos | `max_seq <= 6` (`jogos_seq_ge_7 = 0`) |
| `M03` | Cobertura combinatória | `t = 1, 2, 3, 4` iguais a `100,0%` (`12.650 / 12.650` quadras) |
| `M04` | Equilíbrio marginal | `SS_obs = 0,0` exato ($u_d = 6.000$ para todas as 25 dezenas) |
| `M05` | Interseção extrema | `k_max <= 13` (`pares_14 = 0`, `pares_15 = 0`) |
| `M06` | Uniformidade dos 300 pares | `cv300 < 0,50%` (controle independente de 2o momento) |
| `M07` | Descorrelação direta | `cov_p2 < 0` (independente de `M06`; equivalente exato a $\operatorname{Var}_{\mathrm{dep}} < 946{,}77$ e $S_{\mathrm{prob}} > 0{,}9867333$) |
| `M08` | Função objetivo oficial | `F_MODO4 >= 0,9650` (calculada na Etapa 2 congelada) |
| `M09` | Diversificação pareada e cauda `c = 13` | `S_div >= 0,9895` (comparação direta em `float64` integral e `Fraction >= 1979/2000`, sem arredondamento intermediário, acima de `S_div(H) = 0,989481808237`) e `pct_pares_ge_13 < 0,14917%` (abaixo de $\mathbb{P}(H \ge 13) = 4.876 / 3.268.760$) |
| `M10` | Tripla validação | Divergência máxima $\le 10^{-12}$ entre motor Ciclo 2, `etapa2_funcao_objetivo.py` congelada e validador independente |
| `M11` | Determinismo e telemetria | Reprodução bit a bit por semente; memória via Windows `GetProcessMemoryInfo` sem `tracemalloc` nos laços quentes |

### Camada 2: Faixas de excelência não bloqueantes e Regra A

| ID | Métrica | Faixa de excelência (não reprova) |
|---|---|---|
| `E01` | Uniformidade fina de pares | `cv300 < 0,10%` |
| `E02` | Compressão da cauda `c = 13` | `pct_pares_ge_13 <= 0,135%` |
| `E03` | Descorrelação acentuada | `cov_p2 <= -320,0` (equivalente exato a `S_prob >= 0,986800` e `Var_dep <= 306,8`, frente ao teto físico `0,9868320`) |
| `E04` | Diversidade estrutural | `assinaturas_distintas >= 300` ($S_{\mathrm{div\_est}} \ge 0{,}4180$) |

**Regra A (seleção entre aprovados):** dentre ensaios com 11 de 11 na Camada 1, vence o maior `F_MODO4` oficial (Etapa 2 congelada), com desempate lexicográfico na ordem: 1) menor `pares_13`; 2) menor `cv300`; 3) menor `cov_p2`.

### Registro de conformidade AST, execução dual e cláusula de governança

Confirmado e persistido em [relatorio_auditoria_consistencia_j10000.json](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/relatorio_auditoria_consistencia_j10000.json):
- `revisao_matematica_j10000.py`: `0` instruções `assert` (`SHA-256: 7a47fbb7...`).
- `auditoria_consistencia_j10000.py`: `0` instruções `assert` (`SHA-256: e043da56...`).
- Execuções validadas com código de saída `0` e resultados idênticos sob `python` (`Python 3.12.10`, `__debug__ = True`) e `python -O` (`Python 3.12.10`, `__debug__ = False`).
- **Cláusula obrigatória de congelamento formal:** **a aprovação e o congelamento formal desta especificação e da matriz de portões `M01` a `M11` / `E01` a `E04` não representam aprovação matemática ou operacional de uma carteira `J = 10.000`.** A homologação de qualquer carteira `J = 10.000` somente poderá ocorrer após execução real formalmente autorizada, com demonstração individual de todos os 11 critérios obrigatórios bloqueantes (`M01` a `M11`). `E01` a `E04` permanecem critérios de excelência não bloqueantes e não constituem garantia de resultado. Permanecem fora de escopo qualquer piloto, geração de carteira, alteração no repositório (`d1babf1`), commit, push, ativação do MODO 4 ou alteração na API da porta 8000.
- **Manifesto de especificação congelada:** [ESPECIFICACAO_CONGELADA_PORTOES_J10000.json](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/ESPECIFICACAO_CONGELADA_PORTOES_J10000.json) e selagem [ESPECIFICACAO_CONGELADA_PORTOES_J10000.sha256](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/ESPECIFICACAO_CONGELADA_PORTOES_J10000.sha256).
