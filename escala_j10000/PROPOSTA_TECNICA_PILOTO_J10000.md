# Proposta Técnica Preparatória (Revisão 3): Piloto Exploratório Isolado de J = 10.000 (Lotofácil MODO 4)

- **Natureza deste documento:** estritamente preparatório (desenho técnico e consistência matemática pré-implementação). Não implementa motor, não executa piloto, não gera carteira e não altera o repositório (`d1babf1`), a API de produção (`127.0.0.1:8000`) nem os 7 artefatos selados da especificação congelada.
- **Princípio de governança matemática:** desempenho computacional, determinismo, rollback e aprovação operacional do motor são condições necessárias, mas **não representam por si só ganho de assertividade nem melhora combinatória**. Qualquer ganho qualitativo ou probabilístico somente será reconhecido se a carteira efetivamente produzida demonstrar cumprimento integral dos portões congelados `M01` a `M11` na Etapa 2 oficial.
- **Contrato de referência congelado (intocado):** [ESPECIFICACAO_CONGELADA_PORTOES_J10000.json](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/ESPECIFICACAO_CONGELADA_PORTOES_J10000.json) (`SHA-256: 5325b8d2...`), verificado pelo instrumento [ESPECIFICACAO_CONGELADA_PORTOES_J10000.sha256](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/ESPECIFICACAO_CONGELADA_PORTOES_J10000.sha256).
- **Base empírica de escalonamento (somente leitura):** [motor_ciclo2_j5000.py](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j5000_ciclo2/motor_ciclo2_j5000.py), [resultado_bateria_10_ensaios_ciclo2.json](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j5000_ciclo2/bateria_10_ensaios/resultado_bateria_10_ensaios_ciclo2.json) e [resumo_ensaio.json](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j5000_ciclo2/bateria_10_ensaios/B32_seed2029/resumo_ensaio.json).
- **Juiz oficial congelado (somente leitura):** [etapa2_funcao_objetivo.py](file:///C:/Users/Luis%20Brun/Desktop/GitHub/B2B%20LOTERIAS/lotofacil_modo4/etapa2_funcao_objetivo.py) (`VERSAO_MODELO_OBJETIVO_ETAPA2 = "2.1.0-etapa2-ressalvas"`).

---

## 1. Arquitetura do motor Ciclo 2 adaptado para `J = 10.000`

O motor experimental será desenvolvido exclusivamente em `scratch/escala_j10000/piloto_j10000/` (sem escrita fora desse diretório), partindo da arquitetura do Ciclo 2 de `J = 5.000` com seis definições obrigatórias para a escala $J = 10.000$ ($N_{\mathrm{pares}} = 49.995.000$):

1. **Estruturas exatas em memória:**
   - Máscaras inteiras de 25 bits (`masks: List[int]`), tuplas ordenadas `jogos_z` (`0..24`) e conjunto `jogos_set` para unicidade $O(1)$.
   - Filtro duro `consecutivos <= 6` em $O(1)$ (`_tem_consecutivas_acima_de_6`) antes de qualquer avaliação pareada.
   - Contadores de cobertura `cov1` (25), `cov2` (300), `cov3` (2.300) e `cov4` (12.650) em `array('I')` (`uint32`, `61 KB` totais), evitando estouro de inteiro.
   - Matriz simétrica `u_mat[25][25]` e acumulador `soma_u_ab_sq` exatos atualizados em $O(105)$ na Fase 1 e $O(14)$ por troca na Fase 2, combatendo o viés intrínseco de pares de $V_6$ (`cv300 = 2,2766%`).
   - Histograma exato `hist_global[16]`, `soma_inter`, `soma_np2`, dicionário `sig_dict` e totais da matriz $5 \times 5$ sincronizados de forma exata.
2. **Remoção total de `assert` (conformidade `M11`):**
   - Todas as 4 instruções `assert` herdadas de `motor_ciclo2_j5000.py` (linhas 401, 671, 865 e 1113) serão substituídas por checagens explícitas (`if ...: raise RuntimeError(...)`), assegurando `0` nós `ast.Assert` e equivalência sob `python` e `python -O`.
3. **Invariante estrito `pares_14 == 0` em todo o ciclo de vida (sem tolerância operacional de conflitos):**
   - **Eliminação de qualquer limite intermediário de conflitos:** não há tolerância para `pares_14 > 0` em nenhum passo da Fase 1 nem dependência de reparabilidade na Fase 2A. O critério `M05` (`k_max <= 13`, `pares_14 == 0`) é imposto como **invariante absoluto desde o 1o até o 10.000o bilhete**, regido por quatro regras explícitas:
     1. Cada candidato avaliado na Fase 1 é validado contra **toda a carteira atual** (`masks[0..k-1]`);
     2. Somente candidatos com `n14 == 0` podem ser aceitos (zero exceção);
     3. O invariante `pares_14 == 0` é conferido explicitamente após **cada inclusão** (Fase 1) e após **cada troca** (Fases 2A, 2B e 2C);
     4. Falha em encontrar candidato `n14 == 0` dentro do orçamento de amostragem significa **abortamento imediato** (`ABORTADO_SEM_CANDIDATO_N14_ZERO`), nunca relaxamento do critério `M05`.
   - **Mecanismo construtivo na Fase 1 (`B32`, 1 semente inicial `seed = 2029`):** se o lote principal `B32` não contiver nenhum candidato com `n14 == 0`, executa uma rodada de reamostragem balanceada (até `128` candidatos em $V_6$) e, se ainda necessário, uma rodada de fallback com amostragem uniforme em $V_6$ (até `128` candidatos em $V_6$, onde a cota determinística provada garante que ao menos `1.278.178` bilhetes, ou `45,8453%` de $V_6$, estão livres de interseção 14 em todo passo $k \le 10.000$). A reamostragem finita **não é tratada como garantia determinística** de encontrar um candidato livre; esgotado o orçamento sem `n14 == 0`, aplica-se o abortamento imediato acima.
   - Checkpoints diagnósticos gravados a cada `1.000` jogos em `scratch/escala_j10000/piloto_j10000/checkpoints/`, registrando métricas, confirmação `pares_14 == 0` e tempos por operação e por bloco.
4. **Fase 2 (estágios 2A, 2B e 2C sob invariante `pares_14 == 0`):**
   - **2A:** dedicada exclusivamente a conduzir `SS_obs` exatamente a `0,0` ($u_d = 6.000$ em todas as 25 dezenas), mantendo rigorosamente `d_h14 == 0` (`pares_14 == 0`) em toda troca. Se ao término da Fase 2A restar `SS_obs != 0` (ou ocorrer qualquer quebra de `pares_14 == 0`), o piloto interrompe imediatamente como **`REPROVADO_M04_POS_2A`** (ou `REPROVADO_M05_INTEGRIDADE`).
   - **2B:** trocas acopladas preservando `SS_obs = 0` e `pares_14 = 0`, acionadas somente se `cv300_pos_2a > 0,20%` (orçamento máximo: `140.000` tentativas $O(10)$, `6.500` verificações exatas).
   - **2C:** polimento fino da cauda superior (`pares_13`, `S_prob`, `S_div`) sob guarda-corpo preditivo exato $O(1)$, validação de fronteira e rollback atômico integral garantindo `F_MODO4 >= 0,9650` (orçamento máximo: `100.000` tentativas $O(10)$, `7.500` verificações exatas).
5. **Imutabilidade do juiz oficial:**
   - [etapa2_funcao_objetivo.py](file:///C:/Users/Luis%20Brun/Desktop/GitHub/B2B%20LOTERIAS/lotofacil_modo4/etapa2_funcao_objetivo.py) permanece congelada, importada exclusivamente em modo somente leitura.

---

## 2. Estimativa de tempo, memória e custo computacional (hipóteses iniciais)

Os valores abaixo constituem **hipóteses iniciais de dimensionamento** (não compromissos de desempenho), escalonadas a partir das medições reais de `J = 5.000` (`B32`, 5 sementes em processo limpo, `Python 3.12.10` no Windows):

| Etapa (`B32`, 1 semente, processo limpo) | Medido em `J = 5.000` | Fator | Hipótese inicial `J = 10.000` | Limite rígido (kill-switch) |
|---|---:|---:|---:|---:|
| Pré-cálculo `prefix_meta` ($k = 1..J$) | `~0,08 s` | `2x` | `~0,20 s` | |
| Fase 1 construtiva (`B32`, $32 \cdot \binom{J}{2}$ popcounts) | `35,55 s` (`34,0` a `40,9 s`) | `4x` | `142 s` a `175 s` (`~2,4` a `2,9 min`) | **`480 s` (`8 min`)** |
| Varredura inicial `pares13` da Fase 2 | `~1,1 s` | `4x` | `~4,5 s` | |
| Fase 2A + 2B (2B inativa se `cv300 <= 0,20%`) | `~0,2 s` (até `~6 s` ativa) | `2x` | `~0,5 s` (até `~25 s` ativa) | `120 s` |
| Fase 2C (`7.500` verif. exatas $O(J)$ + `~200` trocas) | `12,35 s` (`9,98` a `15,37 s`) | `2x` | `25 s` a `35 s` | `180 s` |
| Tripla validação (`etapa2` + validador `Fraction`) | `6,30 s` (`4,65 s` + `1,64 s`) | `4x` | `25 s` a `36 s` | `120 s` |
| **Total 1 passagem completa (`B32`, 1 semente)** | **`55,9 s`** | | **`~198 s` a `275 s`** (`3,3` a `4,6 min`) | **`900 s` (`15 min`)** |
| **2a passagem limpa (teste de determinismo)** | **`~56 s`** | | **`~3,3` a `4,6 min`** (total 2 passagens `~7` a `9 min`) | `1.800 s` (`30 min`) |

### Instrumentação obrigatória de tempo por operação e por checkpoint

O relatório do piloto registrará explicitamente:
- Tempo acumulado e delta por checkpoint de `1.000` jogos na Fase 1 (`tempo_bloco_k1000_s` para `k = 1.000..10.000`) e contagem de eventos de reamostragem focada / fallback uniforme `n14 = 0`;
- Custo médio por operação: `tempo_medio_por_avaliacao_fase1_us`, `tempo_medio_por_verif_exata_2b_ms`, `tempo_medio_por_verif_exata_2c_ms`, `tempo_medio_por_troca_aplicada_ms` e `tempo_medio_hash_snapshot_ms`.

### Estimativa de memória residente e classificação dos limiares

- **Faixa esperada (hipótese inicial):** `65 MB` a `85 MB` de Working Set (`25,5 MB` baseline Python 3.12 + `~10,5 MB` `prefix_meta` + `~11,5 MB` carteira/índices + `~20 MB` temporários na `etapa2_funcao_objetivo.py`, sem matriz densa $J \times J$, + `< 2,5 MB` de snapshot de rollback).
- **Limiar de alerta diagnóstico:** `WorkingSetSize > 150 MB` registra alerta no relatório para análise posterior.
- **Kill-switch de emergência (não previsão de consumo aceitável):** `WorkingSetSize > 512 MB` interrompe imediatamente o processo com `ABORTADO_POR_MEMORIA`.

---

## 3. Guarda-corpo preditivo $O(1)$, bateria ampliada de equivalência e selagem integral de rollback

### 3.1. Demonstração algébrica de equivalência com `etapa2_funcao_objetivo.py`

Considere uma carteira $\mathcal{C}$ de $J = 10.000$ bilhetes simples distintos em pool $P = 25$ ($f = 0$) no início da Fase 2C, satisfazendo `SS_obs = 0` ($u_d = 6.000$ para todo $d$), `duplicatas = 0`, `pares_14 = 0` e `cov_unicos == (25, 300, 2300, 12650)`. Sob uma troca acoplada válida (`idx_i`: $z_u \to z_v$ e `idx_j`: $z_v \to z_u$, com $z_u \ne z_v$, $B_i^{\mathrm{novo}} \ne B_j^{\mathrm{novo}}$ e ambos ausentes de `jogos_set`), os seis componentes de [etapa2_funcao_objetivo.py](file:///C:/Users/Luis%20Brun/Desktop/GitHub/B2B%20LOTERIAS/lotofacil_modo4/etapa2_funcao_objetivo.py) comportam-se como segue:

1. **`S_dist` (peso `0,10`):** $u_d^{\mathrm{novo}} = u_d^{\mathrm{atual}} = 6.000$ para todo $d$, logo $\mathrm{SS}_{\mathrm{obs}}^{\mathrm{novo}} = 0$ e $\Delta S_{\mathrm{dist}} \equiv 0$.
2. **`S_cov` (peso `0,30`) e `S_cb` (peso `0,10`):** `taxa_unic = 1,0` permanece invariante. A condição verificada em $O(1)$ $\min \mathrm{cov}_4 \ge 3$ garante algebricamente que remover dois bilhetes não zera nenhum $t$-subconjunto ($t = 1..4$), provando $\Delta S_{\mathrm{cov}} \equiv 0$ e $\Delta S_{\mathrm{cb}} \equiv 0$. Caso $\min \mathrm{cov}_4 \le 2$, o atalho $O(1)$ é desativado e executa-se cálculo exato do delta de `cov1..cov4` (ou rejeição da troca).
3. **`S_prob` (peso `0,25`):** em $J = 10.000$, $0 < S_{\mathrm{prob}} \le 0{,}9868320 < 1$, logo o $\operatorname{clip}_{[0, 1]}$ é inativo e $\Delta S_{\mathrm{prob}} = -(\Delta N_{p2} / 3.268.760) / D(10.000)$ é exato.
4. **`S_div` (peso `0,20`):** $u_d = 6.000$ invariante impõe $\Delta S_I \equiv 0$ e $E_{\mathrm{medio}} \equiv 0$; como $E_{\mathrm{pico}} \in [0, 1]$, tem-se $S_{\mathrm{div}} \in [0{,}50,\; 1{,}0]$ ($\operatorname{clip}_{[0, 1]}$ inativo) e $\Delta S_{\mathrm{div}} = -0{,}50\,\Delta(\sum n_c w_c) / N_{\mathrm{pares}}$ é exato.
5. **`S_div_est` (peso `0,05`):** $u_d = 6.000$ invariante impõe $L_r = C_s = 30.000 = 3J$, logo $E_{5\times 5} \equiv 1{,}0$ e $\Delta E_{5\times 5} \equiv 0$; como $|\mathcal{A}| \le 520 < 10.000$, o $\operatorname{clip}_{[0, 1]}$ é inativo e $\Delta S_{\mathrm{div\_est}} = 0{,}60\,\Delta |\mathcal{A}| / 10.000$ é exato, com $\Delta |\mathcal{A}| \in \{-2,-1,0,+1,+2\}$ obtido por micro-mapa líquido `delta_cnt` das até 4 assinaturas envolvidas (tratando exatamente colisões e cancelamentos).

Portanto, sob `SS_obs == 0` e `min_cov4 >= 3`:

$$F_{\mathrm{previsto}} = F_{\mathrm{atual}} + 0{,}25\,\Delta S_{\mathrm{prob}} + 0{,}20\,\Delta S_{\mathrm{div}} + 0{,}05\,\Delta S_{\mathrm{div\_est}}.$$

### 3.2. Bateria ampliada obrigatória pré-uso e guarda operacional de fronteira

A demonstração operacional pré-uso (exigida antes de habilitar qualquer piloto `J = 10.000`) constitui **verificação operacional abrangente** (não prova universal de equivalência) e compara **em cada caso**: (i) o valor incremental $F_{\mathrm{previsto}}$ e os seis deltas por componente; (ii) a reavaliação integral antes e depois da troca pela função congelada `avaliar_carteira_etapa2`; e (iii) **cada estrutura incremental individual** antes e depois da troca contra recomputação independente do zero a partir de `masks`:

- **Parte A (Casos-limite dirigidos cobrindo todas as 6 componentes):**
  - `S_div_est`: colisão de saída (`sig_i_old == sig_j_old` contagem `2 -> 0`), colisão de entrada (`sig_i_new == sig_j_new` `0 -> 2`) e cancelamento cruzado (`sig_i_new == sig_j_old` contagem `1`);
  - `S_cov` e `S_cb`: caso-limite `min_cov4 == 2` (desativação automática do atalho $O(1)$ e avaliação exata de `cov1..cov4`) e rejeição de duplicata (`B_i_novo in jogos_set` ou `B_i_novo == B_j_novo`);
  - `S_dist`: rejeição explícita pelo guarda-corpo $O(1)$ caso `SS_obs != 0`;
  - `S_prob` e `S_div`: fronteira `S_div = 0,9895 ± 1e-12`, fronteira `cov_p2 = 0` e tentativa com `d_h14 > 0` rejeitada;
  - `F_MODO4` e ciclo de vida da troca: testes dedicados cobrindo **trocas aceitas** (`F_previsto >= 0,9650 + 1e-12`), **trocas rejeitadas** (`F_previsto < 0,9650` ou divergência `> 1e-12`) e **trocas revertidas via rollback atômico** (conferindo restauração integral pelo hash completo pós-rollback).
- **Parte B (Varredura sistemática multi-semente de 600 trocas acopladas):** repetição em **3 sementes distintas** de `200` trocas acopladas consecutivas cada (`600` trocas no total, entre aceitas, rejeitadas e blocos submetidos a rollback simulado) sobre carteiras realistas de escala intermediária (`J = 250` e `J = 500`, `SS_obs = 0`, `pares_14 = 0`), exigindo divergência `<= 1e-12` em **cada uma das 600 trocas** (no `F_MODO4` e em cada um dos 6 componentes) e igualdade exata de cada estrutura incremental frente à recomputação do zero.
- **Regra de rejeição e guarda de fronteira em tempo de execução (`J = 10.000`):** qualquer discrepância `> 1e-12` na bateria pré-uso bloqueia o início do piloto (`BLOQUEADO_PRE_USO_GUARDRAIL`). Durante a Fase 2C de `J = 10.000`, toda troca cuja previsão caia na **zona de fronteira** (`0,9650 <= F_previsto < 0,9651`) dispara reavaliação integral imediata antes da confirmação definitiva, rejeitando a troca se `|F_previsto - F_oficial| > 1e-12` ou `F_oficial < 0,9650`. Essa validação de fronteira atua como **proteção operacional adicional e não substitui** a bateria pré-uso acima.

### 3.3. Snapshots de rollback: inventário fechado de 26 itens e `SHA-256` integral

Antes da primeira troca da Fase 2C e a cada bloco de `K = 50` trocas aceitas, o motor grava em memória um snapshot completo e fechado contendo exatamente **26 itens (25 estruturas mutáveis individuais + `F_snapshot`)**, todos copiados profundamente e incluídos na função `sha256_estado_completo()` com serialização binária canônica determinística:

| # | Estrutura / item | Tipo e cardinalidade | Serialização canônica no `SHA-256` integral |
|---:|---|---|---|
| 1 | `masks` | `List[int]` (`10.000`) | `10.000` inteiros `uint32` little-endian em ordem de índice |
| 2 | `jogos` | `List[Tuple[int,...]]` (`10.000`) | `10.000 x 15` inteiros `uint8` em ordem de índice |
| 3 | `jogos_z` | `List[Tuple[int,...]]` (`10.000`) | `10.000 x 15` inteiros `uint8` em ordem de índice |
| 4 | `jogos_set` | `set[int]` (`10.000`) | `sorted(jogos_set)` em `uint32` little-endian |
| 5 | `u_z` | `List[int]` (`25`) | `25` inteiros `uint32` little-endian |
| 6 | `u_mat` | `List[List[int]]` (`25 x 25`) | `625` inteiros `uint32` little-endian linha por linha |
| 7 | `soma_u_ab_sq` | `int` | inteiro `uint64` little-endian |
| 8 | `hist_global` | `List[int]` (`16`) | `16` inteiros `uint64` little-endian |
| 9 | `soma_inter` | `int` | inteiro `uint64` little-endian |
| 10 | `soma_np2` | `int` | comprimento + `to_bytes(..., 'little')` exato |
| 11 | `sig_dict` | `Dict[Tuple[int,int,int], int]` | itens ordenados por `(pares, moldura, faixa)` em `4 x uint32` |
| 12 | `perfis_sig` | `List[Tuple[int,int,int]]` (`10.000`) | `10.000 x 3` inteiros `uint16` em ordem de índice |
| 13 | `perfis_lin` | `List[List[int]]` (`10.000 x 5`) | `50.000` inteiros `uint8` em ordem de índice |
| 14 | `perfis_col` | `List[List[int]]` (`10.000 x 5`) | `50.000` inteiros `uint8` em ordem de índice |
| 15 | `linhas_tot` | `List[int]` (`5`) | `5` inteiros `uint32` little-endian |
| 16 | `colunas_tot` | `List[int]` (`5`) | `5` inteiros `uint32` little-endian |
| 17 | `cov1` | `array('I')` (`25`) | `cov1.tobytes()` (normalizado little-endian) |
| 18 | `cov2` | `array('I')` (`300`) | `cov2.tobytes()` (normalizado little-endian) |
| 19 | `cov3` | `array('I')` (`2.300`) | `cov3.tobytes()` (normalizado little-endian) |
| 20 | `cov4` | `array('I')` (`12.650`) | `cov4.tobytes()` (normalizado little-endian) |
| 21 | `cov_unicos` | `List[int]` (`5`) | `5` inteiros `uint32` little-endian |
| 22 | `pares14_jogo` | `List[int]` (`10.000`) | `10.000` inteiros `uint32` little-endian |
| 23 | `pares13_jogo` | `List[int]` (`10.000`) | `10.000` inteiros `uint32` little-endian |
| 24 | `tickets_por_z` | `List[set[int]]` (`25`) | para `z = 0..24`, tamanho + `sorted(tickets_por_z[z])` em `uint32` |
| 25 | `listas_por_z` | `List[List[int]]` (`25`) | para `z = 0..24`, tamanho + elementos em `uint32` |
| 26 | `F_snapshot` | `float` (`float64`) | `struct.pack('<d', F_snapshot)` |

Se a auditoria de bloco detectar `F_oficial < 0,9650` (em regime `F_pos_2b >= 0,9650`), `|F_previsto - F_oficial| > 1e-12`, `pares_14 > 0`, `SS_obs > 0`, `cv300 >= 0,50%` ou `cov_p2 >= 0`, executa-se rollback atômico de todos os 26 itens e encerra-se a Fase 2C imediatamente (sem continuação de sorteios de PRNG pós-rollback). A recuperação **somente é aprovada** se forem satisfeitas simultaneamente:
1. Igualdade exata `sha256_estado_completo() == hash_estado_snapshot` cobrindo todos os 26 itens;
2. `sum(hist_global) == 49.995.000` e `len(jogos_set) == 10.000`;
3. `SS_obs == 0` e `pares_14 == 0`;
4. `F_oficial` recomputado idêntico a `F_snapshot` (`<= 1e-12`) e `>= 0,9650`;
5. Registro completo do evento de rollback e de ambos os hashes no relatório do piloto.

Falha em qualquer uma dessas verificações pós-rollback encerra o piloto imediatamente como **`REPROVADO_INTEGRIDADE_ROLLBACK`**.

---

## 4. Telemetria de memória pelo Windows `GetProcessMemoryInfo`

- `tracemalloc` permanentemente desligado em toda a execução (sem impacto nos laços quentes).
- Medição nativa 64-bit safe via `psapi.GetProcessMemoryInfo` (`PROCESS_MEMORY_COUNTERS_EX`), coletando `WorkingSetSize`, `PeakWorkingSetSize`, `PrivateUsage` e `PagefileUsage` em MB.
- Amostragem obrigatória em 6 marcos (`baseline`, `pos_fase1`, `pos_2a`, `pos_2b`, `pos_2c`, `pos_tripla_validacao`) e em cada checkpoint de `1.000` jogos da Fase 1, com alerta diagnóstico acima de `150 MB` e kill-switch de emergência em `512 MB`.

---

## 5. Validação tripla, precisão sem arredondamento e testes de determinismo entre processos

1. **Tripla validação (`M10`, tolerância `<= 1e-12`):** comparação entre o avaliador incremental do motor Ciclo 2, `avaliar_carteira_etapa2` congelada (somente leitura) e validador independente em `Fraction` sobre os `49.995.000` pares.
2. **Avaliação de `S_div >= 0,9895` sem arredondamento intermediário (`M09`):** comparação booleana direta em `float64` integral (`s_div >= 0.9895`) e `Fraction` exata (`s_div_exact >= Fraction(1979, 2000)`), registrando valor e margem com pelo menos 12 casas decimais.
3. **Conformidade AST e execução dual (`M11`):** verificação via `ast.walk` de `0` instruções `assert` em todos os scripts do piloto e do validador, com testes validados sob `python` e `python -O`.
4. **Protocolo completo de determinismo entre processos independentes (`M11`):**
   - Uso obrigatório de `sorted(tickets_por_z[z])` para `listas_por_z` e ordem canônica em toda coleção iterada antes de sorteios.
   - Execução da mesma semente (`seed = 2029`) em **dois processos Python limpos e independentes** com `PYTHONHASHSEED` distintos (`PYTHONHASHSEED=1` vs `PYTHONHASHSEED=42`, mais checagem sob `python -O`), exigindo igualdade integral nos cinco itens:
     1. Mesma carteira canônica de `10.000` jogos ordenados;
     2. Mesmo `SHA-256` canônico da carteira;
     3. Mesmas métricas completas (`F_MODO4`, 6 componentes, `cov_p2`, `Var_dep`, `cv300`, `pares_13`, `assinaturas_distintas`);
     4. Mesma sequência exata de trocas aceitas em 2A, 2B e 2C (`SHA-256` do log ordenado de tuplas `(estagio, passo, idx_i, idx_j, zu, zv)`);
     5. Mesmo resultado e mesma chave determinística de desempate (`chave_desempate`).

---

## 6. Critérios de aprovação, reprovação, abortamento, não invasão e encerramento

### 6.1. Aprovação exploratória

Classificação **`APROVADO_EXPLORATORIO`** se e somente se cumprir **11 de 11 portões obrigatórios bloqueantes (`M01` a `M11`)** da especificação congelada, `100%` de aprovação na bateria ampliada pré-uso de equivalência do guarda-corpo $O(1)$ (`Parte A + 600 trocas multi-semente da Parte B`) e `5/5` eixos do teste de determinismo inter-processos. `E01` a `E04` permanecem critérios de excelência não bloqueantes.

### 6.2. Reprovação e abortamento antecipado (kill-switches)

| Condição | Status emitido e ação obrigatória |
|---|---|
| Falha na bateria ampliada pré-uso $O(1)$ vs `etapa2` (`> 1e-12` ou estado divergente) | **`BLOQUEADO_PRE_USO_GUARDRAIL`**: impede o início do piloto |
| Nenhum candidato `n14 == 0` encontrado após lote `B32` + reamostragem (`128 + 128`) em qualquer passo da Fase 1 | **`ABORTADO_SEM_CANDIDATO_N14_ZERO`**: encerra imediatamente sem violar `pares_14 == 0` |
| `SS_obs != 0` ou qualquer violação de `pares_14 == 0` ao fim da Fase 2A | **`REPROVADO_M04_POS_2A`** / **`REPROVADO_M05_INTEGRIDADE`**: encerra sem avançar para 2B/2C |
| Tempo exceder `480 s` (Fase 1), `120 s` (2A/2B), `180 s` (2C) ou `900 s` (total passagem) | **`ABORTADO_POR_TEMPO`**: salva telemetria e encerra limpo |
| `WorkingSetSize > 512 MB` (kill-switch de emergência) | **`ABORTADO_POR_MEMORIA`**: salva contadores e encerra limpo |
| Divergência `> 1e-12` na tripla validação, quebra de determinismo inter-processos ou falha no hash integral pós-rollback | **`REPROVADO_INTEGRIDADE`**: bloqueio total até correção de causa raiz |
| Falha em qualquer 1 dos 11 critérios `M01` a `M11` ao término | **`REPROVADO`**: diagnóstico por portão; proíbe avanço para bateria multi-semente |

### 6.3. Confirmação expressa de não invasão e encerramento

A primeira execução exploratória (quando e se formalmente autorizada em portão futuro):
- Escreverá exclusivamente em `scratch/escala_j10000/piloto_j10000/`;
- Não modificará nenhum arquivo do repositório `C:\Users\Luis Brun\Desktop\GitHub\B2B LOTERIAS` (mantido congelado em `d1babf1`, com conferência somente leitura do `SHA-256` de `etapa2_funcao_objetivo.py` antes e depois do piloto) nem nenhum dos 7 artefatos selados da especificação congelada em `scratch/escala_j10000/`;
- Não executará comandos Git, não tocará na API de produção `127.0.0.1:8000` e não ativará o MODO 4;
- Encerrará com relatório consolidado em `scratch/escala_j10000/piloto_j10000/relatorio_piloto_exploratorio_j10000_seed2029.json`. Mesmo em caso de `APROVADO_EXPLORATORIO`, um piloto de 1 semente **não homologa `J = 10.000` para o catálogo**, servindo apenas como evidência técnica para decisão futura sobre eventual bateria confirmatória multi-semente com seleção pela Regra A.
