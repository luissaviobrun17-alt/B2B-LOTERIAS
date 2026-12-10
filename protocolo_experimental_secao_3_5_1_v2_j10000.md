# Protocolo Experimental Documental Controlado: Seção 3.5.1 da Especificação V2 (`V4`, `J = 10.000`, Revisão 2 Conciliada)

> [!IMPORTANT]
> **STATUS DO DOCUMENTO: PROTOCOLO DOCUMENTAL FECHADO (REVISÃO 2 CONCILIADA), NÃO EXECUTADO E NÃO AUTORIZADO PARA EXECUÇÃO COMPUTACIONAL.**
> Este documento cumpre exclusivamente a elaboração documental autorizada em `10/12/2026`. Ele **não** autoriza execução de motores ou auditores, criação de código de busca ou otimização, geração ou recálculo de carteiras, alteração na Especificação V2 Revisão 14 (`890f641`), alteração na custódia `P1-V4`/`P2-V4` (`2f07591`), publicação no GitHub ou início da Trilha Comparativa Multi-Escala. Qualquer execução computacional futura exigirá revisão técnica integral deste protocolo e autorização expressa independente.

## 0. Vínculos de Custódia e Estado de Referência Preservado

| Referência vinculada | Localização / Commit / Âncora | Estado preservado |
|---|---|---|
| Especificação V2 Revisão 14 (imutável) | Branch `docs/especificacao-v2-v4-selada`, commit `890f6419f7ff9f9d6df4f01eaa951f738016642e`, âncora `c1396fdab736e0a06913813b6253c4d20001d198ee97eeeb593cd99d96299a25` | Selada documentalmente; nenhum portão flexibilizado |
| Custódia `P1-V4` e `P2-V4` (imutável) | Branch `docs/custodia-pilotos-p1-p2-v4`, commit `2f07591b108288d3de6152d402064ae77c86b2f9` (`22/22` arquivos) | Engenharia aprovada; `J = 500` reprovada (`M08`); `J = 10.000` reprovada (`M09_composto`) |
| Diagnóstico Causal `M09` (somente leitura) | [diagnostico_causal_m09_p2_v4_j10000.md](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/17337c61-9372-41ee-a0c3-edc2b5bd752f/diagnostico_causal_m09_p2_v4_j10000.md) | Evidência de entrada para desenho experimental |
| Juiz oficial congelado (`IMPL_2`) | [etapa2_funcao_objetivo.py](file:///C:/Users/Luis%20Brun/Desktop/GitHub/B2B%20LOTERIAS/lotofacil_modo4/etapa2_funcao_objetivo.py) (`VERSAO 2.1.0-etapa2-ressalvas`, `SHA-256: bbdab3bc7efb25602cc118c6998e37eab1cc4e4d03d62210926ae2a908db484e`) | Intocado |
| Produção e branches de aplicativo | `Rev5` (`d1babf1`), `Rev6` (`25aa17b`), `main` (`4d3f959`), site público `loterias-caixa` (`fe391f8`, rollback `5b72a45`), API porta `8000` fechada | Intocados |

---

## 1. Separação Formal entre Requisitos Normativos e Hipóteses Experimentais

Para impedir qualquer confusão entre critério de homologação e conjectura de pesquisa, o protocolo separa estritamente três camadas epistemológicas:

| Camada | Natureza | Itens vinculados neste protocolo | Regra de governança |
|---|---|---|---|
| **Requisitos Normativos Imutáveis** | Obrigatórios e bloqueantes (Especificação V2 Rev 14) | Portões `M01` a `M11` de `J = 10.000`, fórmula exata de $D_{\mathrm{comb}}$ em `Fraction`, partição de $\Delta_{\mathrm{orc}}$, exigência de alcançabilidade isolada, platô individual em `100%` dos pares e trade-off bidirecional em `100%` das configurações e `>= 2/3` das sementes | **Zero flexibilização**; nenhuma execução pode redefinir limiares para facilitar aprovação |
| **Fatos Empíricos de Entrada** | Observados em `P2-V4` (`2f07591`) | Carteira `J = 10.000` saiu da Fase 1 com `110.907` pares $k = 13$ (`0,22184%`); as `32` trocas da Fase 2 removeram `235` pares (`12` na 2A: `-198`; `0` na 2B; `20` na 2C: `-37`); `cv300` atingiu `0,0209%` (contra `< 0,50%`); `c = 12` e `c = 13` pesam quase igualmente no déficit de `S_div` (`-0,000174` e `-0,000171` frente a $\Omega_{15}$) | Base factual do desenho; não provam sucesso futuro nem impossibilidade |
| **Hipóteses Experimentais Falsificáveis** | Conjecturas a testar, nunca conclusões antecipadas | **`H1`**: utilizar controladamente a folga de `M06` (`cv300` acima de `0,02%` e abaixo de `0,50%`) reduz o deslocamento para jogos com `>= 9` pares adjacentes em $V_4$ e diminui a cauda `{12, 13}` sem quebrar `M06`, `M07` ou `M08`. **`H2`**: incorporar compressão conjunta explícita de `c = 12` e `c = 13` na Fase 1 (com pool ampliado) e na Fase 2C reduz simultaneamente `d_M09a` e `d_M09b`. **`H3`**: relaxar controladamente `teto_delta_ss_ab_2c` sob guardrail ativo de `M06` eleva a taxa útil de aceitação da Fase 2C sem degradar `M06` ou `M07`. **`H4`**: comparar domínios estruturalmente distintos (`ESTR_ESPECTRAL`, `ESTR_GS_PURO`, `ESTR_GS_HIBRIDA`) revela se eventual déficit residual é artefato do núcleo espectral ou persistente entre arquiteturas | Podem ser refutadas integralmente pelos dados; nenhuma hipótese é assumida como verdadeira |

---

## 2. Ponto 1: Variáveis Liberadas para Alteração e Separação de Blocos

A Especificação V2 Revisão 14 vincula a constante normativa `NORM_1E_V2_V4_REV1` (`SHA-256: d892cfecd3eec19179d907bebda7d273cfbbb7547c3176d1d47da723a9bf458f`, `1.395` B) ao motor base, determinando expressamente (Seção 3.3.2, item 3, Etapa 1E) que qualquer alteração normativa da regra de seleção exige novo identificador de versão e aprovação formal. Para preservar integralmente essa rastreabilidade sem perder capacidade investigativa, o protocolo organiza as variáveis liberadas em **dois blocos estritamente separados**:

- **Bloco I (Protocolo Estrito sob `NORM_1E_V2_V4_REV1` Inalterada):** cumpre estritamente a Seção 3.5.1 sem modificar nenhuma fórmula de seleção, peso ou limiar interno da Seção 3.3.2; varia exclusivamente a **configuração estrutural** (`ESTR_ESPECTRAL`, `ESTR_GS_PURO`, `ESTR_GS_HIBRIDA`), as **sementes determinísticas** e o **orçamento pareado (`B`, `2B`, `4B`)**.
- **Bloco II (Variantes Experimentais Paramétricas Controladas sobre `cv300` e `k = 12 / k = 13`):** mantém intactos `M01` a `M11`, `IMPL_2`, `AUDITOR_3` e a fórmula de $D_{\mathrm{comb}}$, porém varia de forma pré-registrada e versionada parâmetros de busca da Fase 1 e da Fase 2C (identificando explicitamente a regra de seleção experimental como `NORM_1E_EXP_K12_K13_V1` com seu próprio JSON canônico e `SHA-256`, **nunca** sobrescrevendo `NORM_1E_V2_V4_REV1`). Caso alguma carteira do Bloco II atinja `11/11` ($D_{\mathrm{comb}} = 0$), sua eventual promoção futura como motor oficial exigirá revisão documental dedicada de governança (`NORM_1E_V2_V4_REV2`), mantendo `890f641` inalterada.

### 2.1 Tabela fechada de variáveis liberadas

| Variável | Bloco I (V2 Rev 14 estrita) | Bloco II (Variantes controladas) | Faixa pré-registrada permitida |
|---|---|---|---|
| Configuração estrutural (`D_estr`) | Liberada | Liberada | `{ESTR_ESPECTRAL, ESTR_GS_PURO (r=17), ESTR_GS_HIBRIDA (r=17)}` |
| Semente determinística (`semente`) | Liberada | Liberada | `{2029, 2039, 2053}` (fixas em ambos os blocos) |
| Orçamento da Fase 2C (`max_tentativas_2c`, `max_verif_exatas_2c`) | Liberada em pares `B -> 2B` (e `4B`) | Liberada em pares `B -> 2B` (e `4B`) | Calibrado na Seção 7.3 (idêntico por par `(config, semente)`) |
| Tamanho do pool da Fase 1 (`b_cand_total`) | Fixo em `32` (`B32`) | Liberada | `{32, 64, 96}` (fixo entre `B` e `2B` de cada configuração) |
| Proporção Etapa 1A par-balanceada (`ratio_1a`) | Fixo em `0,65` | Liberada | `{0,65, 0,35, 0,15}` (reduz pressão excessiva sobre pares adjacentes) |
| Alvo de ativação da Fase 2B (`cv300_alvo_2b_pct`) | Fixo em `0,25%` | Liberada | `{0,15%, 0,30%, 0,40%}` (sempre `< 0,50%`) |
| Teto pré-filtro `delta_ss_ab` na Fase 2C (`teto_delta_ss_ab_2c`) | Fixo em `12` (`<= 10` em $2\mathbb{Z}$) | Liberada | `{12, 64, 160, 256}` (sempre acoplado a guardrail ativo `cv300_quadrado < 1/40000`) |
| Tamanho da janela de candidatos na 2C (`top_p13_size`) e amostra de parceiros (`n_parceiros_j_2c`) | Fixos em `160` e `16` | Liberada | `top_p13_size in {160, 1000}` (ou estratificado); `n_parceiros_j_2c in {16, 48}` |
| Regra de seleção da Etapa 1E e critério de ganho da 2C | Fixos (`NORM_1E_V2_V4_REV1` e `0.55*d_sp + 0.45*d_sd`) | Liberada via variantes fechadas `S1` e `S2` (Seção 5) | Exclusivamente `S0` (Bloco I), `S1` e `S2` (Bloco II), sem ajuste ad hoc pós-execução |

### 2.2 Elementos terminantemente proibidos de alterar
- Qualquer limiar ou fórmula dos `11` portões da Camada A (`M01` a `M11`), de `E01` a `E04` ou da função $D_{\mathrm{comb}}$ da Seção 3.5.1.
- A definição normativa integral de $V_4 = \{B \in \binom{\{1..25\}}{15} : \operatorname{max\_seq}(B) \le 4\}$ (`1.401.444` vértices) e o certificado do núcleo $V_4^{(\le 128)}$ (`f3e75783...`).
- O juiz congelado `lotofacil_modo4/etapa2_funcao_objetivo.py` (`bbdab3bc...`), o leitor oficial `leitor.py` e os catálogos `J = 1.000`, `2.000` e `5.000`.
- Qualquer arquivo existente em `escala_j10000/` (`890f641`), `piloto_p1_v4/`, `piloto_p2_v4_j10000/` (`2f07591`), `B2B LOTERIAS` (`Rev5`, `Rev6`, `main`) ou `loterias-caixa`.

---

## 3. Ponto 2: Limites Normativos Inegociáveis (`J = 10.000`, Camada A)

Todos os `11` portões bloqueantes abaixo são reproduzidos integralmente da Seção 5.1 da Especificação V2 Revisão 14 e da Seção 3.3.3 dos Contratos Revisão 14, sob o contrato de precisão em três categorias (Cat. 1: inteiros exatos, incluindo `SS_obs` pois $5 \mid 10.000$; Cat. 2: `Fraction` exata com numerador/denominador + `float64` + `float.hex()`; Cat. 3: `float64` integral + `float.hex()`):

| ID | Critério obrigatório (`J = 10.000`) | Condição normativa exata | Categoria de precisão |
|---|---|---|---|
| `M01` | Quantidade e unicidade | `jogos_unicos == 10.000`, `duplicatas == 0` | Cat. 1 (`int`) |
| `M02` | Sequências consecutivas (regime `V4`) | `max_seq <= 4`, `jogos_seq_ge_5 == 0` | Cat. 1 (`int`) |
| `M03` | Cobertura combinatória `t = 1..4` | `cov_4 == 12.650` (implicando `25/25`, `300/300`, `2.300/2.300`, `12.650/12.650`); inviolável após atingida na Fase 1 | Cat. 1 (`int`) |
| `M04` | Equilíbrio marginal | `SS_obs == 0` (`u_d == 6.000` para todas as `25` dezenas) | Cat. 1 (`int`) |
| `M05` | Interseção extrema | `k_max <= 13`, `pares_14 == 0`, `pares_15 == 0` | Cat. 1 (`int`) |
| `M06` | Uniformidade dos `300` pares | $\mathrm{cv}_{300}^2 < \frac{1}{40.000}$ (estrito; equivale exatamente a `cv300 < 0,50%`) | Cat. 2 (`Fraction`) |
| `M07` | Descorrelação direta | $\operatorname{cov}_{p2} < 0$ (estrito; equivale exatamente a $\operatorname{Var}_{\mathrm{dep}} < \frac{52.252.046.275}{55.190.041} \approx 946{,}76585355318$) | Cat. 2 (`Fraction`) |
| `M08` | Função objetivo oficial | $F_{\mathrm{exato}} = \operatorname{Fraction.from\_float}(F_{\mathrm{MODO4}}) \ge \frac{193}{200}$ (`0,9650`), onde `F_exato` é a representação racional exata do `float64` retornado por `IMPL_2` | Cat. 3 (`float64` -> `Fraction.from_float`) |
| `M09` | Portão composto obrigatório (`M09a` **e** `M09b`) | **`M09a`**: $S_{\mathrm{div}} \ge \frac{1.979}{2.000}$ (`0,98950`); **e** **`M09b`**: $\operatorname{prop\_pares\_ge\_13} < \frac{14.917}{10.000.000}$ (estrito; equivale exatamente a `pares_ge_13 <= 74.577` em `49.995.000` pares, apresentação `< 0,14917%`). Falha em qualquer subcritério reprova `M09`. `S_div_est` não integra `M09` | Cat. 2 (`Fraction`) e Cat. 1 (`pares_ge_13`) |
| `M10` | Tripla validação matemática e independência verificável | `IMPL_1`, `IMPL_2` (`etapa2_funcao_objetivo.py`) e `AUDITOR_3` (arquivo separado em subprocesso `python -I -S -B`, sem `site` nem `site-packages`, AST `stdlib`-only com `commonpath` em `stdlib`/`platstdlib`/`DLLs`, reconstruindo `V_dom` e o objeto normativo da Etapa 1E): divergência `0` em Cat. 1 e Cat. 2, e `<= 1e-12` em Cat. 3 | Estrito (`0` / `<= 1e-12`) |
| `M11` | Determinismo, ambiente, AST e memória Win32 | `EXEC_A == EXEC_B == EXEC_C` bit a bit (`PYTHONHASHSEED=1`, `PYTHONHASHSEED=42`, `python -O` com `PYTHONHASHSEED=1`), ambiente fechado (`CPython 3.12.10`, `executable_sha256`), manifesto AST fechado com `0` `ast.Assert` no código próprio e telemetria Win32 separada (`PeakWorkingSetSize`, `WorkingSetSize`, `PrivateUsage`) | Bit a bit (`0` divergência) |

**Indicadores de Excelência (`E01` a `E04`, estritamente informativos e não bloqueantes):** `E01` (`cv300 < 0,10%`, `cv_sq < 1/1000000`), `E02` (`prop_pares_ge_13 <= 27/20000`, `<= 67.493` pares), `E03` (`cov_p2 <= -320`, equivalência $\operatorname{Var}_{\mathrm{dep}} \le \frac{16.930.420.035}{55.190.041}$) e `E04` (`assinaturas_distintas >= 300`). A Camada B é **`N/A`** em `J = 10.000`.

---

## 4. Ponto 3: Faixas Controladas de `cv300` a Investigar Dentro de `M06 < 0,50%`

O Diagnóstico Causal `M09` mostrou que o piloto `P2-V4` comprimiu `cv300` para `0,0209%` (`24x` menor que o limite `M06 < 0,50%`), elevando a média de pares adjacentes por jogo de `7,7180` (natural em $V_4$) para `8,3284` e concentrando `43,66%` da carteira na zona `adj >= 9` de alta densidade em $G_{13}$. Para testar a **Hipótese `H1`** sem violar `M06` nem perder `M07` (`cov_p2 < 0`, cujo ponto neutro de Fubini para $\operatorname{Var}(I) = 1{,}50$ em `J = 10.000` é `cv_var150 = 0,6852%`), definem-se **quatro regimes calibrados de `cv300`**:

| Regime `cv300` | Faixa-alvo operacional de `cv300` | Parâmetros de controle na Fase 1 e Fase 2 | Trava fail-closed obrigatória | Objetivo analítico |
|---|---|---|---|---|
| `CV_L0` *(referência `P2-V4`)* | `<= 0,05%` (observado `0,0209%`) | `ratio_1a = 0,65`, `cv300_alvo_2b_pct = 0,25%`, `teto_delta_ss_ab_2c = 12` | `cv300_quadrado < 1/40000` | Controle de linha de base (Bloco I) |
| `CV_L1` *(folga conservadora)* | `0,10%` a `0,22%` (`cv_sq` em `[1e-6, 4.84e-6]`) | `ratio_1a = 0,35`, `cv300_alvo_2b_pct = 0,15%`, `teto_delta_ss_ab_2c = 64` | `cv300_quadrado < 1/40000` (`cv300 < 0,50%`) em toda troca da 2C | Avaliar sensibilidade inicial perto da fronteira `E01` mantendo ampla folga para `M06` e `M07` |
| `CV_L2` *(folga intermediária)* | `0,25%` a `0,36%` (`cv_sq` em `[6.25e-6, 1.30e-5]`) | `ratio_1a = 0,15`, `cv300_alvo_2b_pct = 0,30%`, `teto_delta_ss_ab_2c = 160` | `cv300_quadrado < 1/40000` (`cv300 < 0,50%`) em toda troca da 2C | Avaliar alívio mais forte sobre pares adjacentes (`adj`) com `~28%..50%` de margem abaixo de `M06` |
| `CV_L3` *(folga máxima segura)* | `0,38%` a `0,45%` (`cv_sq` em `[1.44e-5, 2.025e-5]`) | `ratio_1a = 0,15`, `cv300_alvo_2b_pct = 0,40%`, `teto_delta_ss_ab_2c = 256` | `cv300_quadrado < 1/40000` (`cv300 < 0,50%`) em toda troca da 2C, com margem de `>= 0,05` ponto percentual para `M06` | Sondar o limite superior utilizável da folga `M06` e medir diretamente eventual deterioração em `M07` (`cov_p2`) |

**Nota matemática de controle sobre `CV_L1` a `CV_L3`:** elevar `cv300` aumenta $\operatorname{Var}(I)$ pela identidade de Fubini de ordem 2 ($\Delta \operatorname{Var}(I) \propto \mathrm{cv}_{300}^2$), o que pode elevar `cov_p2` e ameaçar `M07`. Por isso, `CV_L3` jamais pode ultrapassar `0,45%` durante a busca e toda troca aceita na Fase 2C fica sujeita ao guardrail de `M06` e ao monitoramento explícito de `cov_p2` (Seção 8).

---

## 5. Ponto 4: Estratégias de Seleção Conjunta para `k = 12` e `k = 13`

Como demonstrado no Diagnóstico Causal `M09`, a simples eliminação de `36.095` pares de `c = 13` deslocando massa para `c = 12` (ou `c = 11`) satisfaz `M09b`, mas **reprova `M09a`**, pois o déficit em $S_{\mathrm{div}}$ (`-0,00015272`) decorre quase igualmente do excesso em `c = 12` e em `c = 13`. O protocolo pré-registra exatamente **três estratégias determinísticas fechadas** (`S0`, `S1` e `S2`):

### 5.1 Estratégia `S0` (Linha de Base Normativa V2 Rev 14, Bloco I)
- Fase 1 idêntica à Seção 3.3.2 (`b_cand_total = 32`, `ratio_1a = 0,65`, `NORM_1E_V2_V4_REV1`, `d892cfec...`).
- Fases 2A/2B/2C (e 2A-GS/2B-GS/2C-GS em `ESTR_GS_PURO`) exatamente conforme a Seção 3.3.2 (`teto_delta_ss_ab_2c = 12`, `top_p13 = 160`, `16` parceiros `cj`).

### 5.2 Estratégia `S1` (Construção Consciente da Cauda `{12, 13}` na Fase 1, Bloco II)
Para atacar o problema na origem (antes que `110.907` pares $k = 13$ sejam cristalizados na Fase 1), `S1` introduz exclusivamente três mudanças determinísticas pré-registradas, identificadas formalmente como **`NORM_1E_EXP_K12_K13_V1`** (com objeto JSON canônico próprio e `SHA-256` verificável pelo auditor):
1. **Ampliação do pool de escolha na Fase 1:** `b_cand_total` ampliado para `64` (ou `96` na variante de alta seletividade) combinado com redução de `ratio_1a` conforme o regime de `cv300` (`0,35` em `CV_L1`, `0,15` em `CV_L2`/`CV_L3`), aumentando o número médio de candidatos livres em `aval_livres` após o filtro `pares_14 = 0` (que era de apenas `~15,7` em `P2-V4`).
2. **Termo explícito de penalização conjunta da cauda `{12, 13}`:** para cada candidato livre em `aval_livres`, define-se exatamente em inteiros a carga ponderada de cauda tomando como referência proporcional inicial os pesos quadráticos de $E_{\mathrm{pico}}$ ($9 : 16$ para $c = 12$ versus $c = 13$) e aplicando um reforço experimental deliberado de `1,5x` sobre $c = 13$ (`16 -> 24`, razão efetiva `9 : 24`) para pressionar simultaneamente `M09b`:
   $$
   \tau_{12,13}(B) = 9\, h_c[12] + 24\, h_c[13] \in \mathbb{Z}_{\ge 0}.
   $$
   No ramo normalizado (`cov_saturado == True`, `len(aval_livres) >= 2`, `k_new >= 2`), adiciona-se o escore normalizado min-max $n_{\tau} = (\max \tau - \tau) / \operatorname{span}_{\tau}$ (com degenerescência `1.0` se $\operatorname{span}_{\tau} == 0$) na ordem fixa estrita em `float64`:
   $$
   j_{\mathrm{aux}}^{\mathrm{S1}} = \bigl(((0{,}30\, n_{S_{\mathrm{prob}}} + 0{,}30\, n_{S_{\mathrm{div}}}) + 0{,}30\, n_{\tau}) + 0{,}05\, n_{u_{ab}}\bigr) + 0{,}05\, n_{SS_1},
   $$
   mantendo a chave estritamente injetiva `(round(j_aux_S1, 12), -tau_12_13, -h_c[13], -suab, tuple(-z for z in cand_z))` e checagem `math.isfinite` fail-closed.
3. **Preservação integral das travas:** mantêm-se inalterados os filtros `M01`, `M02`, `M03`, `M05` (`h_c[14] == 0 and h_c[15] == 0`), a ordem de `vistos_mask` e os Fallbacks `1 -> 2 -> 3` no domínio $D_{\mathrm{estr}}$.

### 5.3 Estratégia `S2` (`S1` + Refinamento 2C Orientado a `M09` Composto e `c = 12 / 13`, Bloco II)
Combina a Fase 1 de `S1` com uma revisão fechada e determinística do operador de proposta e aceitação da Fase `2C` (e `2C-GS` quando aplicável):
1. **Janela de vítimas ampliada e ponderada pela cauda `{12, 13}`:** substitui `top_p13[:160]` (`2,76%` das incidências) por janela `top_cauda[:1000]` ordenada pela chave injetiva `(-(24 * pares13_jogo[i] + 9 * pares12_jogo[i]), -r_i, i)` (exigindo rastreamento incremental exato de `pares12_jogo[i]` auditado no estado interno), ampliando o alcance para os jogos com maior contribuição conjunta a `M09a` e `M09b`.
2. **Proposta de `zv` e `cj` desacoplada da supercompressão de `u_mat`:** em vez de escolher `zv` apenas pelo saldo em `u_mat` e rejeitar `62,6%` dos parceiros `cj` por `delta_ss_ab < 12`, avalia `amostra_zv` de tamanho `8` e até `48` parceiros `cj`, exigindo: (a) **`cv300_quadrado_previsto < Fraction(1, 40000)`** (`M06` fail-closed exato por movimento!) em vez do corte rígido `delta_ss_ab < 12` (mantendo o teto operacional `teto_delta_ss_ab_2c` do regime `CV_L1`/`CV_L2`/`CV_L3`); e (b) priorização determinística por menor `delta_ss_ab` apenas quando `cv300_quadrado` estiver acima de `75%` do teto `M06`.
3. **Critério de aceitação pós-verificação voltado a `M09` composto sem degradar `M03` a `M08`:** uma troca válida em `_prever_troca_acoplada_O1_sem_trava` (`M01`, `M02`, `M03`, `M05` preservados, `SS_obs == 0`, `M06` preservado, `M08` preservado via `F_exato >= 193/200 + 1e-12`, e `cov_p2_previsto < 0` obrigatório sempre que o estado corrente já cumprir `M07`) é aceita se, e somente se, satisfizer estritamente:
   - `d_D_comb < 0` (redução estrita do déficit racional exato $D_{\mathrm{comb}}$ em `Fraction`), **ou**
   - caso `D_comb == 0` (carteira já `11/11`), melhoria estrita em `F_MODO4` conforme `Regra A` da V2 sem violar nenhum dos `11` portões.

---

## 6. Ponto 5: Critérios Exatos de Aprovação, Reprovação e Reprodução Fiel da Seção 3.5.1

Esta seção reproduz **integralmente e sem flexibilização** os critérios quantitativos da Seção 3.5 e da Seção 3.5.1 de [MINUTA_CONTRATOS_P1_V4_E_P2_V4.md](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/especificacao_v2_v4/MINUTA_CONTRATOS_P1_V4_E_P2_V4.md) (Revisão 14).

### 6.1 Definição racional exata de $D_{\mathrm{comb}}(C)$ (`100% Fraction`, `J = 10.000`)

Sob as travas estruturais absolutas `M01`, `M02` e `M05`, define-se o conjunto dos `7` critérios quantitativos/combinatórios bloqueantes $M_{\mathrm{trade}} = (\text{M03}, \text{M04}, \text{M06}, \text{M07}, \text{M08}, \text{M09a}, \text{M09b})$. Toda aritmética abaixo é executada **100% em `Fraction`** (proibida conversão intermediária para `float`), com $\varepsilon = \operatorname{Fraction}(1, 10^{12})$ somado **fora da fração** nos três critérios estritos `<` (`M06`, `M07`, `M09b`), assegurando que na igualdade exata de fronteira o déficit valha exatamente $10^{-12} > 0$:

| Critério $m$ | Condição de aprovação (`d = 0`) | Escala racional $S_m(10.000)$ | Fórmula exata do déficit $d_m^{\mathrm{norm}}(C) \in \mathbb{Q}_{\ge 0}$ (`Fraction`) |
|---|---|---|---|
| `M03` | $\mathrm{cov}_4 = 12.650$ | `12650/1` | $\dfrac{12.650 - \mathrm{cov}_4}{12.650}$ |
| `M04` | $\mathrm{SS}_{\mathrm{obs}} = 0$ | `600000000/1` ($6 J^2$) | $\dfrac{\mathrm{SS}_{\mathrm{obs}}}{600.000.000}$ |
| `M06` | $\mathrm{cv}_{300}^2 < \frac{1}{40.000}$ (estrito) | `1/40000` | `0/1` se aprovado; senão $\dfrac{\mathrm{cv}_{300}^2 - 1/40.000}{1/40.000} + \dfrac{1}{10^{12}}$ |
| `M07` | $\operatorname{cov}_{p2} < 0$ (estrito) | $\frac{1}{2}\operatorname{Var}_{\mathrm{ind}}(10.000) = \frac{52.252.046.275}{110.380.082}$ | `0/1` se aprovado; senão $\dfrac{\operatorname{cov}_{p2}}{\operatorname{Var}_{\mathrm{ind}}(10.000)/2} + \dfrac{1}{10^{12}}$ |
| `M08` | $F_{\mathrm{exato}} = \operatorname{Fraction.from\_float}(F_{\mathrm{MODO4}}) \ge \frac{193}{200}$ | `7/200` | `0/1` se aprovado; senão $\dfrac{193/200 - F_{\mathrm{exato}}}{7/200}$ |
| `M09a` | $S_{\mathrm{div}} \ge \frac{1.979}{2.000}$ | `21/2000` | `0/1` se aprovado; senão $\dfrac{1.979/2.000 - S_{\mathrm{div}}}{21/2000}$ |
| `M09b` | $\operatorname{prop\_pares\_ge\_13} < \frac{14.917}{10.000.000}$ (estrito) | `14917/10000000` | `0/1` se aprovado; senão $\dfrac{\operatorname{prop} - 14.917/10^{7}}{14.917/10^{7}} + \dfrac{1}{10^{12}}$ |

$$
D_{\mathrm{comb}}(C) = \frac{1}{7}\sum_{m \in M_{\mathrm{trade}}} d_m^{\mathrm{norm}}(C).
$$

Vale rigorosamente $D_{\mathrm{comb}}(C) = 0 \iff$ todos os `7` critérios de $M_{\mathrm{trade}}$ estão simultaneamente satisfeitos. Os pesos `1/7` servem apenas para medir a evolução conjunta em $B \to 2B$, jamais para compensar falhas na Camada A.

### 6.2 Subprotocolo obrigatório de alcançabilidade isolada
Antes de qualquer diagnóstico de conflito ou trade-off sobre um par $(m_1, m_2) \subset M_{\mathrm{trade}}$, exige-se evidência verificável de **otimização isolada** de cada critério $m$ do par sob as travas estruturais obrigatórias (`M01`, `M02`, `M05`), comprovando que $d_m^{\mathrm{norm}}(C) = 0$ é atingido isoladamente (para `J = 10.000`, em especial `M09a` isolado, `M09b` isolado, `M06` isolado, `M07` isolado e `M08` isolado; `M03` e `M04` já obtiveram $d = 0$ em `P2-V4`, mas serão reconfirmados). Se qualquer critério do par falhar mesmo otimizado isoladamente, fica **formalmente proibida** a classificação de trade-off ou incompatibilidade empírica, classificando-se o caso como deficiência ou estagnação de busca (`CANDIDATA_REPROVADA`).

### 6.3 Definição exata de progresso em $m_1$ e deterioração relevante bidirecional em $m_2$
Partindo de uma carteira-base $C_{\mathrm{base}}$ para $C_{\mathrm{novo}}$ ao otimizar $m_1 \in M_{\mathrm{trade}}$:
- **Progresso formal em $m_1$:** se $d_{m_1}^{\mathrm{norm}}(C_{\mathrm{base}}) > 0$, exige-se ou $d_{m_1}^{\mathrm{norm}}(C_{\mathrm{novo}}) = 0$ ou redução relativa racional exata $\dfrac{d_{m_1}^{\mathrm{norm}}(C_{\mathrm{base}}) - d_{m_1}^{\mathrm{norm}}(C_{\mathrm{novo}})}{d_{m_1}^{\mathrm{norm}}(C_{\mathrm{base}})} \ge \dfrac{10}{100}$. Se $d_{m_1}^{\mathrm{norm}}(C_{\mathrm{base}}) = 0$, o teste avalia a direção complementar (otimizar $m_2$ partindo de $d_{m_2}^{\mathrm{norm}}(C_{\mathrm{base}}) > 0$ e verificar se ocorre violação $d_{m_1}^{\mathrm{norm}}(C_{\mathrm{novo}}) > 0$).
- **Deterioração relevante em $m_2$:** caracterizada quando ocorre **(a)** violação de critério antes satisfeito ($d_{m_2}^{\mathrm{norm}}(C_{\mathrm{base}}) = 0$ e $d_{m_2}^{\mathrm{norm}}(C_{\mathrm{novo}}) > 0$), **ou (b)** agravamento relevante de déficit já positivo ($d_{m_2}^{\mathrm{norm}}(C_{\mathrm{base}}) > 0$), exigindo **cumulativamente** (i) aumento relativo do déficit normalizado racional $\ge \frac{5}{100}$ **e** (ii) piora absoluta mínima na **unidade original** segundo a orientação exata do indicador:
  - `M03`: $\mathrm{cov}_4(C_{\mathrm{base}}) - \mathrm{cov}_4(C_{\mathrm{novo}}) \ge 1$ quadra;
  - `M04`: $\mathrm{SS}_{\mathrm{obs}}(C_{\mathrm{novo}}) - \mathrm{SS}_{\mathrm{obs}}(C_{\mathrm{base}}) \ge 1$;
  - `M06`: $\mathrm{cv}_{300}^2(C_{\mathrm{novo}}) - \mathrm{cv}_{300}^2(C_{\mathrm{base}}) \ge \frac{1}{1.000.000}$;
  - `M07`: $\operatorname{cov}_{p2}(C_{\mathrm{novo}}) - \operatorname{cov}_{p2}(C_{\mathrm{base}}) \ge 1$;
  - `M08`: $F_{\mathrm{exato}}(C_{\mathrm{base}}) - F_{\mathrm{exato}}(C_{\mathrm{novo}}) \ge \frac{1}{10.000}$;
  - `M09a`: $S_{\mathrm{div}}(C_{\mathrm{base}}) - S_{\mathrm{div}}(C_{\mathrm{novo}}) \ge \frac{1}{10.000}$;
  - `M09b`: $\operatorname{prop\_pares\_ge\_13}(C_{\mathrm{novo}}) - \operatorname{prop\_pares\_ge\_13}(C_{\mathrm{base}}) \ge \frac{1}{1.000.000}$.
- **Bidirecionalidade obrigatória:** o conflito só é aceito quando demonstrado nas **duas direções** ($m_1 \to m_2$ e $m_2 \to m_1$), em **`100%` das configurações investigadas** e em **pelo menos `2/3` das sementes pareadas de cada configuração** (com `3` sementes por configuração, ao menos `2` de `3` sementes em cada configuração). Conflito unidirecional não basta.

### 6.4 Teste de duplicação de orçamento (`B -> 2B`), precedências e partição de $\Delta_{\mathrm{orc}}$
Cada par `(configuracao, semente)` é executado em orçamento $B$ e em orçamento $2B$ mantendo **estritamente idênticos os seis fatores**: (1) configuração e domínio $D_{\mathrm{estr}}$, (2) semente determinística, (3) pesos, hiperparâmetros e regras de desempate, (4) travas `M01`/`M02`/`M03`/`M05`, (5) `IMPL_2` congelada (`bbdab3bc...`) e (6) ambiente executável de referência (`CPython 3.12.10`, `executable_sha256`, `PYTHONHASHSEED`, modo `python`/`python -O`).

**Regras de precedência obrigatória:**
1. **Precedência 1 (`D_comb(B) == 0`):** $\Delta_{\mathrm{orc}}$ não é calculada; incompatibilidade descartada; a carteira segue para validação integral `M01` a `M11` (Prioridade `5`: `APROVADO_EXPLORATORIO_V4`).
2. **Precedência 2 (`D_comb(B) > 0` e `D_comb(2B) == 0`, ou `D_comb(4B) == 0`):** os `7` critérios de $M_{\mathrm{trade}}$ foram atingidos; incompatibilidade descartada; a carteira expandida segue para validação integral `M01` a `M11` (Prioridade `5`).
3. **Caso `D_comb(B) > 0` e `D_comb(2B) > 0`:** calcula-se exatamente em `Fraction` $\Delta_{\mathrm{orc}} = \dfrac{D_{\mathrm{comb}}(B) - D_{\mathrm{comb}}(2B)}{D_{\mathrm{comb}}(B)}$ e aplica-se a partição completa:

| Faixa de $\Delta_{\mathrm{orc}}$ | Diagnóstico | Pode emitir Prioridade `3` (`INCOMPATIBILIDADE_EMPIRICA_DOCUMENTADA`)? | Desfecho formal obrigatório |
|---|---|---|---|
| $\Delta_{\mathrm{orc}} < 0$ | Regressão da busca | **Não (proibida)** | Erro de código/invariante -> `REPROVADO_TECNICAMENTE` (`Prioridade 1`); dinâmica heurística sem defeito técnico -> `INVESTIGACAO_INCONCLUSIVA_REGRESSAO_BUSCA` |
| $0 \le \Delta_{\mathrm{orc}} \le 1\%$ | Platô operacional | **Somente se cumulativamente**: `100%` dos pares individuais `(config, semente)` estiverem em `[0, 1%]` (vedada qualquer média), alcançabilidade isolada comprovada, **e** trade-off bidirecional em `100%` das configurações e `>= 2/3` das sementes | Se cumprir os três requisitos cumulativos -> `INCOMPATIBILIDADE_EMPIRICA_DOCUMENTADA` (restrita ao protocolo investigado, nunca prova matemática universal). Caso contrário -> estagnação de busca local (`CANDIDATA_REPROVADA`, `Prioridade 4`) |
| $1\% < \Delta_{\mathrm{orc}} \le 5\%$ | Convergência lenta | **Não (proibida)** | Exige uma duplicação adicional (`2B -> 4B`) dentro do teto autorizado; se persistir em `(1%, 5%]` com $D_{\mathrm{comb}}(4B) > 0$ -> `INVESTIGACAO_INCONCLUSIVA_NAO_ESTABILIZADA` |
| $5\% < \Delta_{\mathrm{orc}} < 100\%$ | Convergência ativa | **Não (proibida)** | Encerra como `INVESTIGACAO_INCONCLUSIVA_CONVERGENCIA_ATIVA` (busca ainda em progresso; vedada alegação de incompatibilidade) |

### 6.5 Precedência estrita de veredictos (`Prioridades 1 a 5`)
1. **Prioridade `1` (`REPROVADO_TECNICAMENTE`):** qualquer erro de código, quebra de paridade, falha de `M10` ou independência de `AUDITOR_3`, falha de `M11` (`EXEC_A != EXEC_B` ou `EXEC_C`), presença de `assert`, valor `NaN`/`Inf`, violação de custódia, escape de trava ativa (`M01`, `M02`, `M05`, regressão de `M03`) ou $\Delta_{\mathrm{orc}} < 0$ por defeito técnico. Invalida todas as métricas.
2. **Prioridade `2` (`EXECUCAO_INCONCLUSIVA_POR_TEMPO`):** ausência de Prioridade `1`, com estouro do teto operacional de tempo calibrado.
3. **Prioridade `3` (`INCOMPATIBILIDADE_EMPIRICA_DOCUMENTADA`):** ausência de Prioridades `1` e `2` em `100%` das execuções do bloco + cumprimento cumulativo de todos os requisitos da Seção 6.2, 6.3 e 6.4.
4. **Prioridade `4` (`CANDIDATA_REPROVADA`):** execução tecnicamente íntegra sem atingir `11/11` e sem cumprir os critérios de Prioridade `3` (ou desfechos intermediários inconclusivos de $\Delta_{\mathrm{orc}}$).
5. **Prioridade `5` (`APROVADO_EXPLORATORIO_V4`):** carteira atingindo `11/11` na Camada A ($D_{\mathrm{comb}} = 0$) com `M10`, `M11` e validação dupla integrais (sem homologar catálogo em produção nem alterar repositórios).

---

## 7. Ponto 6: Grade Pré-Registrada de Configurações, Sementes e Orçamentos

### 7.1 Sementes determinísticas fixas (pré-registradas antes de qualquer execução)
Todas as configurações utilizam exatamente o mesmo conjunto de **`3` sementes determinísticas**:
- `semente_1 = 2029` (âncora histórica exata de `P2-V4`, garantindo comparabilidade direta com o piloto custodiado `2f07591`);
- `semente_2 = 2039` (primo subsequente independente);
- `semente_3 = 2053` (terceiro primo independente).

A derivação de PRNGs segue rigorosamente a Seção 3.3.2 item 1: `rng_f1.seed(s, version=2)`, `rng_2a.seed(s + 104729, version=2)`, `rng_2bc.seed(s + 209713, version=2)` (execução single-thread, sem uso do estado global `random`).

### 7.2 Matriz fechada de configurações (`Bloco I` e `Bloco II`)

| Bloco | ID da Configuração | Domínio $D_{\mathrm{estr}}$ | Estratégia / Seleção | Regime `cv300` | `b_cand_total` / `ratio_1a` | `teto_delta_ss_ab_2c` / `top_cauda` | Sementes (`3`) |
|---|---|---|---|---|---|---|---:|
| **I (V2 Rev 14 estrita)** | `B1_ESP_S0` | `ESTR_ESPECTRAL` ($V_4^{(\le 128)}$) | `S0` (`NORM_1E_V2_V4_REV1`) | `CV_L0` | `32` / `0,65` | `12` / `160` | `2029, 2039, 2053` |
| **I (V2 Rev 14 estrita)** | `B1_GSP_S0` | `ESTR_GS_PURO` ($C_{17} \cap V_4$, `56.074`) | `S0` (`NORM_1E_V2_V4_REV1` + 2x2 GS) | `CV_L0` | `32` / `0,65` | `12` / `160` | `2029, 2039, 2053` |
| **I (V2 Rev 14 estrita)** | `B1_GSH_S0` | `ESTR_GS_HIBRIDA` (F1 em $C_{17} \cap V_4$, F2 em $V_4$) | `S0` (`NORM_1E_V2_V4_REV1`) | `CV_L0` | `32` / `0,65` | `12` / `160` | `2029, 2039, 2053` |
| **II (Experimental)** | `B2_ESP_CV1_S1` | `ESTR_ESPECTRAL` | `S1` (`NORM_1E_EXP_K12_K13_V1`) | `CV_L1` | `64` / `0,35` | `64` / `160` | `2029, 2039, 2053` |
| **II (Experimental)** | `B2_ESP_CV2_S2` | `ESTR_ESPECTRAL` | `S2` (F1 `S1` + 2C `M09`-guiada) | `CV_L2` | `64` / `0,15` | `160` / `1.000` | `2029, 2039, 2053` |
| **II (Experimental)** | `B2_ESP_CV3_S2` | `ESTR_ESPECTRAL` | `S2` (F1 `S1` + 2C `M09`-guiada) | `CV_L3` | `96` / `0,15` | `256` / `1.000` | `2029, 2039, 2053` |
| **II (Experimental)** | `B2_GSH_CV2_S2` | `ESTR_GS_HIBRIDA` ($r = 17$) | `S2` (F1 `S1` em $C_{17}$ + 2C `M09`-guiada em $V_4$) | `CV_L2` | `64` / `0,15` | `160` / `1.000` | `2029, 2039, 2053` |

*Observação de execução escalonada:* a eventual autorização futura poderá liberar o **Subprotocolo de Alcançabilidade Isolada + Bloco I** isoladamente (`9` pares `B/2B`) ou o **Bloco II** isoladamente (`12` pares `B/2B`, ou um subconjunto mínimo de `2` configurações estruturalmente distintas `B2_ESP_CV2_S2` + `B2_GSH_CV2_S2` = `6` pares `B/2B`), sempre pré-registrando exatamente quais configurações serão executadas antes do disparo.

### 7.3 Calibração dos orçamentos pareados `B`, `2B` e eventual `4B` (ancorada no benchmark de `P2-V4`)
Com base no benchmark medido em `P2-V4` (`24,8 s` na Fase 1 com `b_cand_total = 32`; `2,57 ms` por verificação exata na Fase 2C):

| Nível de orçamento | `max_iter_2a` | `max_tentativas_2b` / `max_verif_exatas_2b` | `max_tentativas_2c` / `max_verif_exatas_2c` | Tempo estimado por passagem (`B1` / `B2`) | Teto fail-closed por passagem |
|---|---:|---:|---:|---:|---:|
| **$B$ (base)** | `1.000` | `80.000` / `4.000` | `160.000` / `8.000` | `~45 s` / `~95 s` | `900 s` (`15 min`) |
| **$2B$ (duplicado)** | `2.000` | `160.000` / `8.000` | `320.000` / `16.000` | `~66 s` / `~140 s` | `1.500 s` (`25 min`) |
| **$4B$ (somente se $\Delta_{\mathrm{orc}} \in (1\%, 5\%]$)** | `4.000` | `320.000` / `16.000` | `640.000` / `32.000` | `~108 s` / `~220 s` | `2.400 s` (`40 min`) |

### 7.4 Ensaios pré-registrados de alcançabilidade isolada (pré-requisito da Seção 6.2)
Executados com `semente = 2029` (e confirmados em `2039` em caso de sucesso limítrofe) sob a delimitação explícita das travas estruturais obrigatórias (`M01 + M02 + M05`) versus restrições adicionais de controle:
1. **`ISO_M09b`:** teste de alcançabilidade isolada de `M09b` (`prop_pares_ge_13 < 14917/10000000`, equivalente a `<= 74.577` pares), exclusivamente sob `M01 + M02 + M05`, com `M03`, `M04`, `M06`, `M07`, `M08` e `M09a` apenas monitorados e registrados.
2. **`ISO_M09a`:** teste de alcançabilidade de `M09a` (`S_div >= 1979/2000`), com `M01 + M02 + M05` como travas estruturais obrigatórias e **`M04` (`SS_obs == 0`) explicitamente registrado como restrição adicional de controle** (fixando $E_{\mathrm{medio}} = 0$), com `M03`, `M06`, `M07`, `M08` e `M09b` apenas monitorados e registrados.
3. **`ISO_M09_COMP`:** teste de alcançabilidade conjunta de `M09a + M09b` (`d_M09a == 0` e `d_M09b == 0`), **exclusivamente sob `M01 + M02 + M05`**, sem exigir previamente `M04`, `M06`, `M07` ou `M08`. O relatório deverá informar obrigatoriamente os valores obtidos para `M03`, `M04`, `M06` (`cv300`), `M07` (`cov_p2`) e `M08` (`F_MODO4`) para identificar qual par `(m1, m2)` entra em conflito real; o eventual sucesso em `ISO_M09_COMP` **não** poderá ser apresentado como aprovação da Camada A (`M01` a `M11`), que depende exclusivamente dos ensaios completos dos Blocos I e II com validação independente `M10` e `M11`.
4. **`ISO_M06_M07_M08`:** já possuem demonstração positiva simultânea em `P2-V4` (`2f07591`: `M03`, `M04`, `M06`, `M07` e `M08` todos aprovados simultaneamente em `J = 10.000`), ficando essa evidência formalmente vinculada ao protocolo como prova de alcançabilidade isolada de `M03`, `M04`, `M06`, `M07` e `M08`.

---

## 8. Ponto 7: Guardrails e Métricas de Controle Contra Regressão (`M01` a `M08`, `M10`, `M11`)

Nenhuma variante do Bloco II pode melhorar `M09` à custa de corromper qualquer outro portão. Os guardrails obrigatórios são:

1. **Invariantes estruturais invioláveis por passo (`M01`, `M02`, `M03`, `M05`):** toda inserção na Fase 1 e toda troca na Fase 2 valida `duplicatas == 0`, `max_seq <= 4`, `pares_14 == 0` e preservação de cobertura `t = 1..4` (`12.650/12.650` após saturação) **antes de qualquer mutação do estado**.
2. **Preservação exata de `M04` nas Fases 2B e 2C:** toda troca em 2B/2C é estritamente acoplada (1-por-1 em `ESTR_ESPECTRAL`/`ESTR_GS_HIBRIDA` e 2-por-2 modular em `ESTR_GS_PURO`), mantendo `u_z[z] == 6.000` (`SS_obs == 0`) invariante por construção.
3. **Novo guardrail ativo obrigatório de `M06` na Fase 2C (`Bloco II`):** sempre que `teto_delta_ss_ab_2c > 12`, a função de previsão exata rejeita fail-closed (`GUARDRAIL_M06_2C`) qualquer troca cujo `cv300_quadrado_previsto >= Fraction(1, 40000)` (impedindo violação de `M06 < 0,50%` por deriva cumulativa).
4. **Guardrail de `M07` (`cov_p2 < 0`):** se no início da Fase 2C a carteira já satisfizer `cov_p2 < 0`, toda troca aceita exige `cov_p2_previsto < 0` (rejeição `GUARDRAIL_M07_2C`); se iniciar com `cov_p2 >= 0`, nenhuma troca pode agravar `cov_p2` sem compensação auditada no acompanhamento de `D_comb`, mantendo `cov_p2 < 0` bloqueante na avaliação final.
5. **Guardrail de `M08` (`F_exato >= 193/200`):** mantido exatamente conforme a Seção 3.3.2 (`F_prev_frac >= Fraction(193, 200) + Fraction(1, 10**12)` quando acima do piso, com snapshot de fronteira em `[193/200, 193/200 + 1/10000)` e auditoria de bloco a cada `50` trocas + rollback atômico `9/9` sob `self._log_lock`).
6. **Validação dupla, `M10` e `M11` obrigatórios em toda carteira candidata aprovada ou limítrofe:**
   - **Tripla validação `M10`** (`IMPL_1`, `IMPL_2` congelada e `AUDITOR_3` em subprocesso `python -I -S -B`) exigindo divergência `0` em Cat. 1 e Cat. 2 e `<= 1e-12` em Cat. 3.
   - **Matriz de determinismo `M11`** (`EXEC_A == EXEC_B == EXEC_C` bit a bit em `python` `PYTHONHASHSEED=1`, `python` `PYTHONHASHSEED=42` e `python -O` `PYTHONHASHSEED=1`), manifesto AST fechado com `0` `ast.Assert` no código próprio e verificação de custódia `54/54` de `lotofacil_modo4` + `10/10` de `P1-V4` + `8/8` de `P2-V4` antes e depois de cada bateria.
   - **Paridade prévia obrigatória com `P1-V4`** (`J = 250` e `J = 500`, `0` divergência bit a bit nos 5 eixos) para o motor do **Bloco I** (`S0` sob `NORM_1E_V2_V4_REV1`). Para o **Bloco II**, exige-se certificação prévia unitária equivalente (rollback `9/9`, `7` testes de `_log_lock`, `M10` em `J = 250`/`500` e `M11` `EXEC_A == EXEC_B == EXEC_C`), registrando explicitamente que o Bloco II usa variante experimental `S1`/`S2` e não reivindica identidade de trajetória com `P1-V4`.

---

## 9. Ponto 8: Condições de Interrupção, Telemetria Obrigatória e Reprodutibilidade

### 9.1 Condições de interrupção segura (fail-closed)
A execução futura de qualquer bateria deste protocolo deve ser interrompida imediatamente sob qualquer uma das cinco condições:
1. **Estouro temporal:** superação do teto por fase (`fase1 <= 520 s`, `fase2a <= 60 s`, `fase2b <= 240 s`, `fase2c <= 600 s` em $B$, escalando proporcionalmente em $2B$/$4B$), do teto por passagem (Seção 7.3) ou do teto global da autorização (ex.: `4 h` por bateria completa), gravando o último checkpoint de auditoria e classificando estritamente como `EXECUCAO_INCONCLUSIVA_POR_TEMPO` (Prioridade `2`; **proibida retomada a partir de checkpoint**).
2. **Estouro de memória Win32:** monitoramento periódico via `GetProcessMemoryInfo` (`PROCESS_MEMORY_COUNTERS_EX`, sem `tracemalloc` nos laços quentes); alerta não bloqueante em `1.536 MiB` e interrupção fail-closed imediata em `2.048 MiB` de `PeakWorkingSetSize` ou `PrivateUsage`.
3. **Falha técnica ou de invariante (Prioridade `1`):** qualquer exceção não prevista, `NaN`/`Inf`, falha de `M10`/`M11`, falha de rollback `9/9`, presença de `ast.Assert` no código próprio, violação de custódia externa ou $\Delta_{\mathrm{orc}} < 0$ atribuível a defeito de código.
4. **Encerramento antecipado por sucesso certificado (Precedência 1/2):** se qualquer configuração atingir `D_comb == 0` com aprovação integral `11/11` (incluindo `M10` e `M11`), fica imediatamente descartada a hipótese de incompatibilidade empírica em `J = 10.000` (o restante da grade só continua se expressamente solicitado na autorização para comparação entre estratégias).
5. **Isolamento físico estrito:** qualquer execução futura deverá gravar exclusivamente em diretório dedicado e novo (ex.: `C:\Users\Luis Brun\.gemini\antigravity\scratch\investigacao_m09_v4_j10000\`), rejeitando fail-closed qualquer escrita em `B2B LOTERIAS`, `loterias-caixa`, `escala_j10000`, `piloto_p1_v4` ou `piloto_p2_v4_j10000`.

### 9.2 Telemetria obrigatória reforçada (fechando as lacunas do Diagnóstico M09)
Todo ensaio executado sob este protocolo deverá registrar obrigatoriamente em JSON canônico:
1. **Resumo completo por estágio (`fim_fase1`, `fim_fase2a`, `fim_fase2b`, `fim_fase2c`):** `hist_global[5..15]`, `pares_12`, `pares_13`, `pares_14`, `prop_pares_ge_13` (`Fraction` + `float` + `hex`), `S_div` (`Fraction` + `float` + `hex`), `cv300_quadrado` (`Fraction`), `cv300_pct`, `cov_p2` (`Fraction`), `Var_dep` (`Fraction`), `F_MODO4` (`float` + `hex`), `assinaturas_distintas`, `d_m_norm` para os `7` critérios e `D_comb` (`Fraction` + `float`).
2. **Desmembramento integral das rejeições pós-verificação em 2B e 2C:** dicionário `rejeitadas_pos_verificacao_por_motivo` discriminando exatamente `VIOLACAO_INVARIANTE_PARES_14`, `VIOLACAO_COBERTURA_T1_A_T4`, `GUARDRAIL_M06_2C`, `GUARDRAIL_M07_2C`, `GUARDRAIL_M08_2C`, `REGRESSAO_F_ABAIXO_PISO`, `GANHO_2C_INSUFICIENTE`, `DUPLICATA`, `CONSECUTIVAS_ACIMA_DE_4`, reconciliado exatamente com `sum(rejeitadas_pos_verificacao_por_motivo.values()) == rejeitadas_pos_verificacao`.
3. **Telemetria estrutural de $V_4$ na carteira:** distribuição de `max_seq` (`2, 3, 4`), distribuição de pares adjacentes `(d, d+1)` (`adj_medio` e histograma `adj = 4..11`), estatísticas do grafo $G_{13}$ (`deg_13` mínimo, mediana, média, p90, máximo, concentração nos `top_cauda`) e contagem das `20` quadras raras no fim da Fase 1 e no fim da Fase 2.
4. **Rastreabilidade de `log_trocas`:** além de `log_trocas_len` e `log_trocas_sha256`, persistência de arquivo auxiliar imutável `log_trocas_<run_id>.json` (ou resumo detalhado por movimento com `d_h13`, `d_h12`, `d_ss_ab`, `d_S_div`, `d_cov_p2`, `d_F`) coberto por manifesto `SHA-256` dedicado.
5. **Reprodutibilidade completa:** cabeçalho de ambiente fechado (`CPython 3.12.10`, `sys.executable`, `executable_sha256`, `sys.flags`, `PYTHONHASHSEED`, `SHA-256` de todos os scripts e da `IMPL_2`), hash `SHA-256` do objeto normativo da Etapa 1E (`NORM_1E_V2_V4_REV1` ou `NORM_1E_EXP_K12_K13_V1`), `sha256_v_dom`, `sha256_jogos_canonicos`, `chave_desempate_sha256` e `hash_estado_integral_30_itens`.

---

## 10. Resumo Decisório para Eventual Autorização Futura

Este protocolo está fechado em nível documental e não executou nenhuma ação computacional. Quando houver deliberação para eventualmente passar da fase documental para a fase experimental, existem três opções escalonadas e independentes de autorização:

1. **Opção 1 (Menor custo e máxima aderência estrita à V2 Rev 14):** autorizar primeiro apenas o **Subprotocolo de Alcançabilidade Isolada (`ISO_M09b`, `ISO_M09a`, `ISO_M09_COMP`)**, validando rapidamente se existe carteira $J = 10.000$ em $V_4$ satisfazendo `M01 + M02 + M05 + M09` mesmo sem exigir `M06`/`M07`/`M08` simultaneamente.
2. **Opção 2 (Linha de base formal da Seção 3.5.1):** autorizar o **Bloco I** (`B1_ESP_S0`, `B1_GSP_S0`, `B1_GSH_S0` × `3` sementes em `B` e `2B` sob `NORM_1E_V2_V4_REV1`), testando se `ESTR_GS_PURO` ou `ESTR_GS_HIBRIDA` ou o dobro de orçamento alteram o resultado do motor atual.
3. **Opção 3 (Teste direto das hipóteses `H1` a `H3` do Diagnóstico M09):** autorizar o **Bloco II** (ou o par mínimo `B2_ESP_CV2_S2` + `B2_GSH_CV2_S2` × `3` sementes em `B` e `2B`), avaliando conjuntamente o aproveitamento controlado da folga `M06` e a seleção explícita sobre `c = 12` e `c = 13`.
