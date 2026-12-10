# Diagnóstico Causal `M09_composto`: Portão `P2-V4` (`J = 10.000`, Somente Leitura)

> [!IMPORTANT]
> **Delimitação de governança e custódia:** Este diagnóstico foi produzido exclusivamente em modo somente leitura sobre os artefatos já custodiados em `docs/custodia-pilotos-p1-p2-v4` (`2f07591b108288d3de6152d402064ae77c86b2f9`) e `docs/especificacao-v2-v4-selada` (`890f6419f7ff9f9d6df4f01eaa951f738016642e`). Nenhum motor foi executado, nenhuma troca adicional foi aplicada, nenhuma carteira foi recalculada e nenhuma branch ou arquivo custodiado foi alterado. A carteira `J = 10.000` de `P2-V4` permanece **`CANDIDATA_REPROVADA`** (`10/11` portões da Camada A, reprovada em `M09_composto`).

---

## 1. Síntese Executiva do Diagnóstico

O exame quantitativo integral dos artefatos de `P2-V4` (`J = 10.000`) demonstra que a reprovação em `M09_composto` **não é explicada isoladamente pela parada da Fase 2 (Hipótese A) nem isoladamente por uma suposta impossibilidade geométrica absoluta de $V_4$ (Hipótese B)**. Os dados provam uma **interação acoplada entre três mecanismos causais**:

1. **Origem construtiva já na Fase 1 (`+36.330` pares acima do teto antes da Fase 2 começar):** a carteira saiu do `fim_fase1` com `110.907` pares com sobreposição $k = 13$ (`0,22184%`, fator `1,487x` sobre o teto `M09b` de `74.577` pares). A distribuição dos `110.672` pares finais no grafo $G_{13}$ é difusa em toda a carteira (`0/10.000` jogos com grau zero; mediana `22`, média `22,134`, mínimo `4`, máximo `47`), e o conjunto `top-160` monitorado pela Fase 2C concentra apenas `2,76%` das incidências.
2. **Efeito geométrico amplificado por supercompressão de `cv300` em $V_4$:** o corte `max_seq <= 4` reduz o espaço para `1.401.444` jogos (`42,87%` de $\Omega_{15}$) e derruba a média intrínseca de pares adjacentes `(d, d+1)` de `8,4000` para `7,7180` por bilhete (`cv300` intrínseco de `6,6449%`). Ao exigir simultaneamente `cv300 = 0,0209%` (`24x` mais apertado que o teto normativo `M06 < 0,50%`), a Fase 1 empurrou a carteira para a sub-região comprimida de $V_4$ com muitos pares adjacentes (média `8,3284`; jogos com `>= 9` pares adjacentes saltaram de `22,54%` em $V_4$ uniforme para `43,66%` em `P2-V4`; jogos com `max_seq = 4` saltaram de `70,65%` para `86,54%`). Nessa sub-região, a densidade média de colisões $k = 13$ cresce monotonicamente de `14,20` (`adj = 5`) para `28,67` (`adj = 11`).
3. **Parada precoce e baixa taxa de conversão da Fase 2C atual:** das `32` trocas da Fase 2, `12` ocorreram na Fase 2A (`-198` pares $k = 13$), `0` na Fase 2B e apenas `20` na Fase 2C (`-37` pares $k = 13$, ou `-1,85` pares por troca aceita). A Fase 2C encerrou em `10,28 s` (`5,3%` do teto de `195 s`) ao atingir o corte fixo `max_verif_exatas_2c = 4.000`, após descartar `62,6%` das tentativas antes da verificação exata (filtro `delta_ss_ab < 12`) e rejeitar `99,50%` das verificações exatas (`3.980/4.000`). Portanto, mesmo sem parar em `4.000`, o operador atual da Fase 2C possui eficiência insuficiente em duas ordens de grandeza para eliminar um déficit global de `+36.095` pares e comprimir também $c = 12$.

---

## 2. Exame Integral do Log das 32 Trocas e Evolução por Subfase

### 2.1 Limite de observabilidade documental do log
Nos arquivos custodiados ([carteira_piloto_p2_v4_j10000.json](file:///C:/Users/Luis%20Brun/.gemini/antigravity/scratch/piloto_p2_v4_j10000/carteira_piloto_p2_v4_j10000.json) e [relatorio_portao_p2_v4.json](file:///C:/Users/Luis%20Brun/.gemini/antigravity/scratch/piloto_p2_v4_j10000/relatorio_portao_p2_v4.json)), o vetor individual das `32` entradas de `log_trocas` não foi persistido em texto claro; constam o comprimento (`log_trocas_len = 32`), a assinatura criptográfica canônica (`log_trocas_sha256 = c7887541665b3e6ca4160b9b5142978f16d2ed5d9a2f254aef15b3f5f9c0fef3`), os marcos de comprimento por estágio (`L_0 = 0`, `L_2a_fim = 12`, `L_2b_fim = 12`, `L_2c_ini = 12`, `L_snap = 12`, `L_final = 32`), os contadores de tentativas/descartes/verificações e os checkpoints diagnósticos completos de `EXEC_A`, `EXEC_B` e `EXEC_C` (idênticos bit a bit nos 5 eixos).

### 2.2 Linha do tempo exata de `pares_13`, `cv300` e `F_MODO4` (`EXEC_A`)

| Marco | `J` | Trocas no estágio | `pares_13` | `prop_pares_ge_13` | Taxa marginal no bloco | `cv300_pct` | `F_MODO4` | Duração (`s`) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `fase1 / jogo_1000` | `1.000` | `0` | `804` | `0,16096%` | `0,16096%` | `0,025661%` | `0,97000382` | `2,49` |
| `fase1 / jogo_2000` | `2.000` | `0` | `3.721` | `0,18614%` | `0,19453%` | `0,016863%` | `0,96795334` | `4,71` |
| `fase1 / jogo_3000` | `3.000` | `0` | `8.966` | `0,19931%` | `0,20984%` | `0,012730%` | `0,96702036` | `7,00` |
| `fase1 / jogo_4000` | `4.000` | `0` | `16.618` | `0,20778%` | `0,21866%` | `0,010796%` | `0,96652935` | `9,20` |
| `fase1 / jogo_5000` | `5.000` | `0` | `26.555` | `0,21248%` | `0,22085%` | `0,009941%` | `0,96618627` | `11,68` |
| `fase1 / jogo_6000` | `6.000` | `0` | `38.998` | `0,21669%` | `0,22626%` | `0,009920%` | `0,96593711` | `14,18` |
| `fase1 / jogo_7000` | `7.000` | `0` | `53.906` | `0,22006%` | `0,22937%` | `0,010459%` | `0,96576775` | `16,91` |
| `fase1 / jogo_8000` | `8.000` | `0` | `70.879` | `0,22152%` | `0,22632%` | `0,012976%` | `0,96565179` | `19,64` |
| `fase1 / jogo_9000` | `9.000` | `0` | `89.881` | `0,22195%` | `0,22357%` | `0,016494%` | `0,96554831` | `22,21` |
| **`fim_fase1`** | `10.000` | `0` | **`110.907`** | **`0,22184%`** | `0,22134%` | `0,020617%` | `0,965456529843` | `24,83` |
| **`fim_fase2a`** | `10.000` | **`12`** | **`110.709`**\* | `0,22144%` | `-198` pares (`-16,50`/troca) | `0,021004%` | `0,965457550220` | `0,40` |
| **`fim_fase2b`** | `10.000` | **`0`** | **`110.709`** | `0,22144%` | `0` pares | `0,021004%` | `0,965457550220` | `0,00` |
| **`fim_fase2c`** | `10.000` | **`20`** | **`110.672`** | **`0,22137%`** | `-37` pares (`-1,85`/troca) | `0,020920%` | `0,965457634754` | `10,28` |

\* Como `estagio_2b` executou `0` tentativas e `0` trocas (`L_2a_fim = L_2b_fim = 12`), o valor `pares_13 = 110.709` registrado no checkpoint `fim_fase2b` coincide exatamente com o estado de saída da Fase 2A.

**Conclusão quantitativa sobre a contribuição das `32` trocas:**

- As `12` trocas da **Fase 2A** zeraram `SS_obs` (`44 -> 0`), elevaram `F_MODO4` em `+1,020377e-6` e reduziram `pares_13` em **`-198` pares**.
- A **Fase 2B** fez `0` trocas e contribuiu `0`.
- As `20` trocas da **Fase 2C** elevaram `F_MODO4` em apenas **`+8,453467e-8`** e reduziram `pares_13` em apenas **`-37` pares**.
- No total acumulado, as `32` trocas da Fase 2 eliminaram **`235` pares** (`110.907 -> 110.672`), equivalentes a **`0,65%`** do excesso inicial de `36.330` pares que a Fase 1 entregou acima do teto máximo inteiro permitido por `M09b` (`74.577` pares). Mesmo considerando que o ganho de `+8,453e-8` em `F` na Fase 2C incluiu os pesos `0,25 * d_S_prob + 0,20 * d_S_div` (`d_sigs = 0`, pois `assinaturas_distintas` manteve-se em `298`), o impacto líquido das 20 trocas da 2C sobre `S_div` é da ordem de $10^{-7}$, frente a um déficit de `+1,5272e-4` exigido por `M09a` (três ordens de grandeza abaixo).

---

## 3. Critérios Efetivos de Aceitação, Rejeição e Parada no Código de `P2-V4`

A auditoria direta de [motor_v4_p2_j10000.py](file:///C:/Users/Luis%20Brun/.gemini/antigravity/scratch/piloto_p2_v4_j10000/motor_v4_p2_j10000.py) explica por que a Fase 1 produziu `110.907` pares e por que a Fase 2C operou com apenas `0,50%` de aceitação:

### 3.1 Fase 1 (`L1115-1171`, `L2597-2880`)
- **Geração de candidatos (`b_cand_total = 32`):** a Etapa 1A (`65%`, `21` candidatos) chama `_gerar_candidato_par_balanceado_sem_trava` (`L2597-2646`), iniciando o bilhete a partir dos `36` pares `(a, b)` de menor frequência `u_mat[a][b]` e completando as 13 dezenas restantes minimizando `peso_u1 * u_z[x] + peso_u2 * soma_ab[x]` sob `max_seq <= 4`. A Etapa 1B preenche até `32` candidatos por amostragem ponderada por `u_z`.
- **Rejeição na Etapa 1C:** de `319.984` candidatos avaliados na Fase 1, `162.554` (`50,8%`) foram eliminados por `intersecao_14` (além de `182.241` descartados antes por `max_seq_ge_5`, `6.302` duplicatas e `1.993` fora do núcleo espectral `d <= 128`). Com isso, o conjunto de escolha efetivo `aval_livres` ficou restrito a uma média de `~15,7` candidatos por inserção (`0` acionamentos de fallbacks `fb1`, `fb2` e `fb3`).
- **Critério de seleção da Etapa 1E (`selecionar_candidato_etapa_1e`, `L1129-1158`):** após a saturação de cobertura (`cov4 = 12.650`, atingida já no jogo `47`), o candidato vencedor maximiza:
  $$j_{\mathrm{aux}} = 0{,}45\, n_{S_{\mathrm{prob}}} + 0{,}35\, n_{S_{\mathrm{div}}} + 0{,}15\, n_{u_{ab}} + 0{,}05\, n_{SS_1}$$
  onde **`-h_c[13]` aparece apenas como critério de desempate** depois de `round(j_aux, 12)` (`L1154`). Como `65%` dos candidatos já são pré-enviesados para corrigir pares deficitários (`cv300 -> 0`) e o pool livre médio é pequeno (`~15,7` após o filtro `pares_14 = 0`), a pressão efetiva sobre `h_c[13]` é fraca durante a construção.

### 3.2 Fase 2A (`L2881-2942`, `L4167-4210`)
- **Critério de parada:** `ss_obs <= ss_min + 1e-12` (`motivo = SS_OBS_ZERO`), alcançado após `12` trocas simples (`0,40 s` de um orçamento de `max_iter_2a = 1.000` e `50 s`).
- **Critério de escolha:** escolhe vítimas dentre os `100` jogos elegíveis com maior `pares13_jogo[i]` e maximiza `(-d_ss_ab, -d_np2, -d_h13, ...)`. Esse mecanismo explica por que as `12` trocas da 2A obtiveram `-16,50` pares $k = 13$ por troca (quase `9x` mais eficazes por troca do que a 2C), pois realizaram trocas simples não acopladas em jogos com alta concentração de `pares_13` enquanto ainda havia folga de `u_z`.

### 3.3 Fase 2B (`L4212-4296`)
- **Critério de entrada/parada:** `cv300_pct > cv300_alvo_2b_pct (0,25%)`. Como `cv300_pos_2a` já era `0,021004%`, a Fase 2B realizou `0` tentativas e `0` trocas (`0,00 s`).

### 3.4 Fase 2C (`L3227-3428`, `L4298-4460`)
- **Orçamento e critério efetivo de parada (`L4329-4334`):** o laço interrompe ao atingir `tent_2c_local == max_tentativas_2c (80.000)` ou `verif_2c_local == max_verif_exatas_2c (4.000)` ou rollback. Em `P2-V4`, o encerramento ocorreu com `motivo_encerramento_2c = "ORCAMENTO_CONCLUIDO"` exatamente em **`verif_exatas_2c = 4.000`** (`tent_2c = 10.696`, `10,28 s` de `195 s`, `0` rollbacks).
- **Filtro pré-verificação (responsável por `62,6%` das tentativas perdidas):**
  - Escolhe `idx_i` aleatoriamente nos `top_p13` (`160` jogos, atualizados a cada `120` tentativas), sorteia `1` dezena `zu` e `5` candidatas `zv` maximizando o saldo em `u_mat` (`L3263-3275`, novamente orientado a `cv300`, não a `pares_13`).
  - Para preservar `SS_obs = 0` via troca acoplada `(idx_i, cj, zu, zv)`, sorteia apenas `16` parceiros `cj` e **exige `delta_ss_ab < 12` (`L3287-3318`)**. Como `cv300` já está ultra-comprimido em `0,021%`, encontrar um parceiro aleatório com `delta_ss_ab < 12` falhou em **`6.694` de `10.696` tentativas (`62,58%`)** (`SEM_PARCEIRO_J_VALIDO_2C`; mais `2` descartes por `SEM_ZV_VALIDO_2C`).
- **Critérios pós-verificação exata (responsáveis por `3.980/4.000 = 99,50%` de rejeição):**
  1. Validade em `_prever_troca_acoplada_O1_sem_trava` (`L2411-2444`): `pares_14 == 0`, `max_seq <= 4`, unicidade e preservação integral de cobertura `t = 1..4` (atalho `O(1)` ativo pois `qtd_cov4_le_2 == 0`).
  2. Guardrail `M08` (`L3408-3409`): `F_prev >= 193/200 + 1e-12`.
  3. Critério de ganho (`L3413-3417`): exige `ganho_core = 0.55 * d_S_prob + 0.45 * d_S_div > 1e-10`, ou `(d_h13 < 0 e ganho_core >= -1e-11)`.

---

## 4. Decomposição Matemática Exata de `M09_composto` (em `Fraction`)

Em [auditor_independente_v4_p2.py](file:///C:/Users/Luis%20Brun/.gemini/antigravity/scratch/piloto_p2_v4_j10000/auditor_independente_v4_p2.py) (`L843-871`), para $J = 10.000$ ($P = \binom{10000}{2} = 49.995.000$ pares):

$$i_{\min} = \frac{25\binom{6000}{2}}{\binom{10000}{2}} = \frac{29995}{3333} \approx 8{,}99939994, \qquad 15 - i_{\min} = \frac{20000}{3333} \approx 6{,}00060006$$

Como `M04` está satisfeito (`SS_obs = 0`), a identidade de Fubini de ordem 1 fixa $\sum c\, h_c = 449.925.000 = S_{I,\min}$, anulando identicamente $E_{\mathrm{medio}} = 0$. Logo:

$$S_{\mathrm{div}} = 1 - \frac{1}{2}\, E_{\mathrm{pico}}, \qquad E_{\mathrm{pico}} = \frac{1}{(15 - i_{\min})^2}\sum_{c=9}^{15} \frac{h_c}{P}(c - i_{\min})^2 = \frac{\text{semivariância superior}(c \ge 9)}{(6{,}00060006)^2}$$

### 4.1 Contribuição exata por faixa de sobreposição $c$

| Faixa $c$ | Peso $w_c$ em $E_{\mathrm{pico}}$ | `P2-V4` ($h_c$) | `P2-V4` (`%`) | $0{,}5 \cdot \text{contrib.}$ (`P2-V4`) | $\Omega_{15}$ unif. (`%`) | $V_4$ unif. (`%`) | Razão `P2 / Ω₁₅` | Razão `P2 / V₄` | $\Delta S_{\mathrm{div}}$ (`P2 - Ω₁₅`) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `5` | `0` | `39.535` | `0,0791%` | `0,00000000` | `0,0919%` | `0,1039%` | `0,8608x` | `0,7614x` | `0` |
| `6` | `0` | `707.931` | `1,4160%` | `0,00000000` | `1,5312%` | `1,6346%` | `0,9248x` | `0,8663x` | `0` |
| `7` | `0` | `4.381.183` | `8,7632%` | `0,00000000` | `8,8589%` | `9,0293%` | `0,9892x` | `0,9705x` | `0` |
| `8` | `0` | `12.013.604` | `24,0296%` | `0,00000000` | `23,6236%` | `23,3396%` | `1,0172x` | `1,0296x` | `0` |
| `9` | `1,00e-8` | `16.237.181` | `32,4776%` | `0,00000000` | `32,1544%` | `31,4415%` | `1,0101x` | `1,0330x` | `-0,00000000` |
| `10` | `0,02780556` | `11.329.257` | `22,6608%` | `0,00315048` | `23,1512%` | `23,0527%` | `0,9788x` | `0,9830x` | `+0,00006818` |
| `11` | `0,11115556` | `4.270.953` | `8,5428%` | `0,00474788` | `8,7694%` | `9,2373%` | `0,9742x` | `0,9248x` | `+0,00012595` |
| `12` | `0,25005000` | `904.684` | `1,8095%` | `0,00226239` | `1,6704%` | `1,9541%` | **`1,0833x`** | `0,9260x` | **`-0,00017402`** |
| `13` | `0,44448889` | `110.672` | `0,2214%` | `0,00049197` | `0,1446%` | `0,1991%` | **`1,5314x`** | **`1,1118x`** | **`-0,00017072`** |
| `14` | `0,69447222` | `0` | `0,0000%` | `0,00000000` | `0,0046%` | `0,0079%` | `0,0000x` | `0,0000x` | `+0,00001593` |
| **Total** | | **`49.995.000`** | **`100%`** | **`0,01065272`** | **$S_{\mathrm{div}} = 0{,}989482$** | **$S_{\mathrm{div}} = 0{,}988748$**\* | | | **$-0{,}00013468$** |

\* Plug-in sob $E_{\mathrm{medio}} = 0$; incluindo $E_{\mathrm{medio}}$ intrínseco de $V_4$ uniforme, $S_{\mathrm{div}}(V_4) = 0{,}987441$.

### 4.2 Três consequências matemáticas críticas da decomposição

1. **Acoplamento por Fubini de ordem 2 (assimetria direita da distribuição):** com `SS_obs = 0` e `cv300 = 0,0209%`, a variância total observada é $\mathrm{Var}(c) = 1{,}497514$, praticamente no piso teórico BIBD (`1,496549`). Contudo, a distribuição ficou assimétrica para a direita: a semivariância superior ($c \ge 9$) carrega `0,767149` (`51,23%` da variância), contra `0,730365` (`48,77%`) na cauda inferior ($c \le 8$). Para atingir `M09a` ($S_{\mathrm{div}} \ge 0{,}9895 \iff E_{\mathrm{pico}} \le 0{,}0210$), a semivariância superior precisa cair para **`<= 0,756151`** (`-0,010998`, ou `50,49%` da variância atual).
2. **Apenas resolver `M09b` (`pares_13 <= 74.577`) transferindo pares para $c = 12$ ou $c = 11$ NÃO resolve `M09a`:**
   - Reduzir os `36.095` pares excedentes de `c = 13 -> 12` eleva $S_{\mathrm{div}}$ em apenas `+0,00007019`, chegando a `0,989417 < 0,9895` (`M09a` ainda reprovado).
   - Mesmo transferindo todos os `36.095` pares de `c = 13 -> 11`, $S_{\mathrm{div}}$ chegaria a `0,989468 < 0,9895` (`M09a` ainda reprovado).
   - Isso ocorre porque **`c = 12` (`-0,00017402`) e `c = 13` (`-0,00017072`) pesam quase igualmente** no desvio de $S_{\mathrm{div}}$ frente à hipergeométrica de $\Omega_{15}$ (a própria hipergeométrica uniforme de $\Omega_{15}$ já produz $S_{\mathrm{div}} = 0{,}989482 < 0{,}9895$, exigindo compressão efetiva da cauda $\{12, 13\}$ em relação ao sorteio aleatório).
3. **Referência histórica em escalas menores (para contraste):** em `d1babf1` (`max_seq <= 6`), a carteira homologada `J = 5.000` atingiu `S_div = 0,989602` (`> 0,9895`) e `prop_pares_ge_13 = 0,12963%` (`16.201` pares, `< 0,14917%`) com `Var(c) = 1,4931` e `pares_14 = 0`. Em `P1-V4` (`max_seq <= 4`, `J = 500`), a carteira piloto atingiu `M09` (`prop_pares_ge_13 = 0,10581%`, `132` pares, `S_div >= 4947/5000`), porém reprovou em `M08` (`F < 489/500`).

---

## 5. Geometria de $V_4$ e Estrutura do Grafo de Colisões $G_{13}$ na Carteira `J = 10.000`

### 5.1 O efeito geométrico de forçar `cv300 -> 0` dentro de $V_4$ (`max_seq <= 4`)
Por programação dinâmica exata em 25 passos sobre todos os `1.401.444` jogos de $V_4$, demonstrou-se que a restrição `max_seq <= 4` reduz a quantidade média de pares adjacentes `(d, d+1)` por bilhete de `8,4000` (ideal uniforme em $\Omega_{15}$, `24 * 35%`) para **`7,7180`**. Quando a Fase 1 força todos os `300` pares a convergirem para `35,0%` (`cv300 = 0,0209%`), a média de pares adjacentes da carteira sobe para **`8,3284`**, deslocando fortemente a amostragem para a cauda densa de $V_4$:

| Pares adjacentes `(d, d+1)` no jogo | Fração em $V_4$ uniforme (`1.401.444`) | Fração na carteira `P2-V4` (`10.000`) | Razão `P2 / V₄` | Grau médio `deg_13` em `P2-V4` |
|---:|---:|---:|---:|---:|
| `4` | `0,07%` (`990`) | `0,00%` (`0`) | `0,000x` | `N/A` |
| `5` | `1,49%` (`20.922`) | `0,20%` (`20`) | `0,134x` | `14,200` |
| `6` | `10,20%` (`142.890`) | `2,59%` (`259`) | `0,254x` | `16,514` |
| `7` | `29,10%` (`407.880`) | `15,39%` (`1.539`) | `0,529x` | `18,546` |
| `8` | `36,59%` (`512.820`) | `38,16%` (`3.816`) | `1,043x` | `21,308` |
| `9` | `19,12%` (`267.960`) | `33,77%` (`3.377`) | **`1,766x`** | **`23,915`** |
| `10` | `3,33%` (`46.662`) | `9,43%` (`943`) | **`2,832x`** | **`26,354`** |
| `11` | `0,09%` (`1.320`) | `0,46%` (`46`) | **`4,884x`** | **`28,674`** |

O mesmo deslocamento aparece nos demais recortes estruturais da carteira `P2-V4`:
- **Por `max_seq`:** jogos com `max_seq = 4` passam de `70,65%` em $V_4$ uniforme para **`86,54%`** em `P2-V4` (`mean_deg_13 = 22,674`), enquanto `max_seq = 3` cai de `28,71%` para `13,38%` (`mean_deg_13 = 18,692`) e `max_seq = 2` cai de `0,65%` para `0,08%` (`mean_deg_13 = 14,500`).
- **Por quadras consecutivas raras (`02-03-04-05` a `21-22-23-24`):** `mean_deg_13` cresce monotonicamente com a presença de quadras raras no jogo (`0` quadras: `18,821`, `n = 1.774`; `1` quadra: `21,786`, `n = 4.565`; `2` quadras: `23,951`, `n = 3.216`; `3` quadras: `25,793`, `n = 445`).
- **Consistência com o Estudo V4 (Parte 5):** nos certificados contínuos de Frank-Wolfe em `conv(V_4)` (`cv300 = 0,0043%`) e `conv(GS r=17)` (`cv300 = 0,0170%`), que balancearam apenas `M04 + M06` sem comprimir `c = 13`, a fração de pares fora da diagonal com $c \ge 13$ atingiu `0,2793%` e `0,2470%`, respectivamente, ambas ainda superiores aos `0,2070%` de $V_4$ uniforme e aos `0,2214%` de `P2-V4`.

### 5.2 Topologia do grafo $G_{13}$ (`110.672` arestas verificadas exatamente)
- **Difusão homogênea:** todos os `10.000` jogos possuem `deg_13 >= 4` (`0` jogos isolados); quartis: `min = 4`, `p10 = 15`, `p25 = 18`, `mediana = 22`, `média = 22,134`, `p75 = 26`, `p90 = 30`, `p95 = 32`, `p99 = 37`, `max = 47`.
- **Cliques em 13-subconjuntos:** `98.930` pares isolados, `3.842` trios (`3` jogos compartilhando as mesmas 13 dezenas) e `36` quartetos (`4` jogos compartilhando as mesmas 13 dezenas).
- **Baixa concentração nos extremos:** os `160` jogos de maior grau (`top_p13`, foco exclusivo da Fase 2C) concentram apenas `2,76%` de todas as incidências (`6.106 / 221.344`), e os `1.000` piores jogos (`10%` da carteira) concentram `14,88%`.
- **Assinaturas estruturais oficiais (`298` distintas):** a variação de `mean_deg_13` entre assinaturas frequentes (`n >= 50`) é estreita (`19,95` a `25,58`), mostrando que o gargalo decorre muito mais da estrutura de adjacências lineares (`adj` / `max_seq = 4`) do que de concentração em poucas assinaturas `(pares, moldura, soma // 15)`.

---

## 6. Separação Rigorosa: Fatos Demonstrados, Hipóteses e Questões Não Respondidas

### 6.1 Fatos demonstrados pelos dados custodiados
1. A carteira `P2-V4` já saiu da Fase 1 com `110.907` pares $k = 13$ (`0,22184%`, excedendo `M09b` desde `J = 1.000`).
2. As `32` trocas da Fase 2 se distribuíram em `12` (Fase 2A, `-198` pares), `0` (Fase 2B) e `20` (Fase 2C, `-37` pares), totalizando `-235` pares (`0,65%` do excesso de `36.330` pares).
3. A Fase 2C parou em `10,28 s` (`5,3%` do teto temporal) por atingir `max_verif_exatas_2c = 4.000`, com `62,6%` de pré-descarte (`SEM_PARCEIRO_J_VALIDO_2C = 6.694`, filtro `delta_ss_ab < 12`) e `99,50%` de rejeição pós-verificação (`3.980/4.000`).
4. Sob `SS_obs = 0`, $E_{\mathrm{medio}} = 0$ e o déficit de `M09a` (`-0,00015272`) é carregado quase igualmente pelo excesso em `c = 12` (`-0,00017402` vs $\Omega_{15}$) e em `c = 13` (`-0,00017072` vs $\Omega_{15}$); reduzir `36.095` pares de `c = 13` para `c = 12` ou `c = 11` fecha `M09b`, mas ainda reprova `M09a`.
5. Em $V_4$, a supercompressão de `cv300` para `0,0209%` (`24x` abaixo do limite normativo `M06 < 0,50%`) deslocou a média de pares adjacentes de `7,7180` para `8,3284` e concentrou `43,66%` da carteira em jogos com `>= 9` pares adjacentes (`22,54%` do universo $V_4$), onde o grau médio no grafo $G_{13}$ é de `23,9` a `28,7`.
6. O grafo $G_{13}$ é global e difuso (`0` jogos com grau zero, mediana `22`, `top-160` = `2,76%` das incidências).

### 6.2 Avaliação objetiva das duas hipóteses
- **Hipótese A (parada da Fase 2):** **parcialmente confirmada como fator agravante, porém refutada como causa única.** A Fase 2C realmente parou cedo em tempo (`10,28 s / 195 s`), mas com o operador atual (`-1,85` pares/troca, `0,50%` de aceitação, `delta_ss_ab < 12`), apenas aumentar `max_verif_exatas_2c` dificilmente escalaria para remover `> 36.000` pares `k = 13` mais o excesso de `c = 12` dentro do orçamento operacional.
- **Hipótese B (limitação geométrica de $V_4$):** **confirmada como mecanismo de compressão real sob `cv300 ~ 0,02%`, porém NÃO demonstrada como impossibilidade matemática sob `M06 < 0,50%`.** O viés de pares adjacentes em $V_4$ torna o alvo `M09` substancialmente mais difícil do que em $\Omega_{15}$ ou $V_6$, mas os dados de um único piloto com `cv300 = 0,0209%` e semente única (`2029`) não provam incompatibilidade conjunta sob a folga completa de `M06 < 0,50%` (Prioridade 3 permanece inalcançável em piloto único, conforme Seção 3.5.1 da V2).

### 6.3 Questões ainda não respondidas (exigem protocolo experimental futuro autorizado)
1. **Decomposição interna das `3.980` rejeições da Fase 2C:** os registros custodiados não discriminam quantas das `3.980` verificações exatas falharam por `VIOLACAO_INVARIANTE_PARES_14`, por `GUARDRAIL_M08_2C` ou por `GANHO_2C_INSUFICIENTE`.
2. **Margem de alívio usando a folga normativa de `M06` (`0,02% -> 0,30%..0,45% < 0,50%`):** não está medido quanto `pares_13` e `pares_12` recuam se a Fase 1 e a Fase 2C deixarem de forçar `cv300 ~ 0,02%` (relaxando `delta_ss_ab` e reduzindo o peso de `pares_deficit` na Etapa 1A), mantendo `M06 < 0,50%` e `M07: cov_p2 < 0`.
3. **Efeito de ampliação do pool e penalização explícita de `c = 12` e `c = 13` na Fase 1 (`b_cand_total > 32`) e/ou classes Graham-Sloane (`ESTR_GS_PURO`):** permanece em aberto se um protocolo multi-configuração e multi-semente sob a Seção 3.5.1 da V2 consegue atingir `11/11` em `J = 10.000` ou se confirmará `INCOMPATIBILIDADE_EMPIRICA_DOCUMENTADA`.
4. **Comportamento de `V4` nas escalas intermediárias (`J = 1.000`, `2.000` e `5.000`):** o checkpoint `jogo_1000` (`0,16096%`) sugere que a tensão em `M09b` sob o motor atual já surge em `J = 1.000`, mas ainda não há execução isolada da Trilha Comparativa Multi-Escala com `Fase 2` completa nessas escalas.

---

## 7. Conferência de Preservação das Travas

Conferido ao término do diagnóstico:
- [MANIFEST_P1_V4.sha256](file:///C:/Users/Luis%20Brun/.gemini/antigravity/scratch/piloto_p1_v4/MANIFEST_P1_V4.sha256): `10/10` íntegros.
- [MANIFEST_P2_V4.sha256](file:///C:/Users/Luis%20Brun/.gemini/antigravity/scratch/piloto_p2_v4_j10000/MANIFEST_P2_V4.sha256): `8/8` íntegros.
- `B2B-LOTERIAS`: árvore limpa (`git status --short` vazio), `HEAD` em `25aa17b48cf5ab10cb403d477c9ba9b4519eabe9`, `docs/custodia-pilotos-p1-p2-v4` em `2f07591b108288d3de6152d402064ae77c86b2f9`, `docs/especificacao-v2-v4-selada` em `890f6419f7ff9f9d6df4f01eaa951f738016642e`.
- Site público `loterias-caixa`, `Rev5`, `Rev6` e `main`: intocados.
