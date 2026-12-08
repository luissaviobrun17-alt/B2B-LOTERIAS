# Minuta da Especificação Controlada V2 (`V4`, `max_seq <= 4`) Multi-Escala para Lotofácil MODO 4 (Revisão 8)

> **STATUS DO DOCUMENTO: MINUTA NÃO SELADA (REVISÃO 8).**
> Este documento **não** está selado, **não** possui manifesto criptográfico definitivo e **não** autoriza implementação de motor `V4`, execução de portões `P1-V4` ou `P2-V4`, execução da trilha comparativa multi-escala, geração de carteiras nem qualquer modificação no repositório `d1babf1` ou na API local. Sua selagem formal dependerá de revisão técnica integral e autorização expressa do responsável pelo projeto.

> **CLÁUSULA OBRIGATÓRIA DE NÃO HOMOLOGAÇÃO DE CARTEIRAS.**
> Nem esta minuta nem uma eventual selagem futura da Especificação V2 representam homologação matemática ou operacional de qualquer carteira em qualquer escala (`J = 500`, `1.000`, `2.000`, `5.000` ou `10.000`). A homologação de qualquer carteira somente poderá ocorrer após execução construtiva formalmente autorizada, demonstração individual e conjunta de todos os critérios obrigatórios bloqueantes sobre a carteira efetivamente validada e auditoria independente integral.

---

## 1. Propósito, Escopo Multi-Escala e Custódia Histórica

Esta minuta define a segunda versão controlada da especificação matemática e de governança das carteiras Lotofácil MODO 4 do B2B Loterias, consolidando como **invariantes gerais do projeto** para todas as escalas padronizadas (`J = 500`, `1.000`, `2.000`, `5.000` e `10.000`) e futuras expansões:

1. **Zero jogos repetidos**: todos os $J$ bilhetes da carteira devem ser estritamente distintos entre si (`duplicatas = 0`).
2. **Limite rígido de quatro dezenas consecutivas (`max_seq <= 4`)**: nenhum bilhete pode conter cinco ou mais números consecutivos (`jogos_seq_ge_5 = 0`). Exemplos permitidos: `03-04-05`, `08-09-10-11`; exemplos proibidos: `12-13-14-15-16`, `20-21-22-23-24`.
3. **Prioridade inegociável da cobertura combinatória (`M03`)**: buscar a melhor distribuição matemática possível dentro dessas restrições sem sacrificar a cobertura integral (`t = 1` a `t = 4`, `12.650/12.650` quadras) apenas para melhorar um indicador isolado. **Regra de estado**: na Fase 1 construtiva (exclusivamente por inserção sequencial, sem substituições), a cobertura evolui monotonicamente ($u_q(C \cup \{B\}) \ge u_q(C)$ para todo $q \in \mathcal{Q}_4$); uma vez atingida a cobertura integral (`12.650/12.650`), ela torna-se estritamente inviolável em todas as fases de refinamento por substituição (`Fase 2A`, `Fase 2B` e `Fase 2C`, bem como variantes `GS`), exigindo $\forall q \in \mathcal{Q}_4,\; u_q(C') \ge 1$, sendo obrigatória no estado final de toda carteira aprovada.

### 1.1 Preservação integral das evidências anteriores e inventário de custódia

A adoção futura da Especificação V2 (`V4`) não altera, não sobrescreve e não invalida retroativamente nenhum artefato histórico da Especificação V1, do Portão P1 original, do Estudo V4 computacional ou do repositório `d1babf1`:

| Artefato preservado / referência oficial | Localização | `SHA-256` completo (`64` caracteres) | Situação obrigatória |
|---|---|---|---|
| Especificação V1 selada (`max_seq <= 6`, `7/7`) | [ESPECIFICACAO_CONGELADA_PORTOES_J10000.json](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/ESPECIFICACAO_CONGELADA_PORTOES_J10000.json) | `5325b8d2299faeed19a7e936823249d9b5054b39e0a31187a726c1b99d5bafcb` | Imutável (custódia V1) |
| Manifesto da Especificação V1 selada | [ESPECIFICACAO_CONGELADA_PORTOES_J10000.sha256](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/ESPECIFICACAO_CONGELADA_PORTOES_J10000.sha256) | `90fb292bed72e13ef91317b67a0e18e5bf3476ca3789b595d7b24bcfe7f5038a` | Imutável (custódia V1) |
| Relatório do Portão P1 original (`J <= 500`, `3/3`) | [relatorio_portao_p1_j10000.json](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/piloto_j10000/relatorio_portao_p1_j10000.json) | `dc319c33a492ff0058ac24e4db36b0c0215581416e8c3e3c6cec26b3bc0ff518` | Imutável (encerrado sob V1) |
| Contrato P1/P2 original sob V1 | [CONTRATO_ENCERRAMENTO_P1_E_PORTAO_P2.md](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/CONTRATO_ENCERRAMENTO_P1_E_PORTAO_P2.md) | `8af0528e61dbb314a6ceef599910c3834d9569c180f599b970cc74fbb088bdc7` | Imutável (P2 sob V1 suspenso) |
| Script original do Estudo Matemático V4 | [estudo_impacto_v4_j10000.py](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/estudo_v4/estudo_impacto_v4_j10000.py) | `18df96f673ce66ca6dc806f6272db03de9e47da85eaac0be37028efeb12f3cb6` | Imutável (base computacional) |
| JSON original do Estudo Matemático V4 | [resultado_estudo_impacto_v4.json](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/estudo_v4/resultado_estudo_impacto_v4.json) | `f98623acfd18a6e4ba70562a8be6b30bb2c3de0441491c12bbcac2b2961556ae` | Imutável (base computacional) |
| Dossiê do Estudo Matemático V4 (Revisão 4) | [DOSSIE_ESTUDO_IMPACTO_V4.md](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/estudo_v4/DOSSIE_ESTUDO_IMPACTO_V4.md) | `112ccf571d0e16fb7a45201b07ca7bc4160a7f72d2fb278a5de83d0fce35f41e` | Base analítica oficial desta minuta (preservada sem alteração) |
| Extrator histórico de referência (`d1babf1`; leitura no repositório/API, gravação restrita em `scratch/`) | [extrair_referencia_historica_d1babf1.py](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/especificacao_v2_v4/extrair_referencia_historica_d1babf1.py) | `b0940636e51193594009e47de0cbe863c4043cab763795afbe3382ff1ee97b36` | Validado em `python` e `python -O` (`0 assert` no AST do próprio script) |
| Referência histórica extraída (`d1babf1`) | [referencia_historica_d1babf1.json](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/especificacao_v2_v4/referencia_historica_d1babf1.json) | `ea5d105c590dbc60bd9c16706da95ede581a2c31c910f49bd24d43701aa27032` | Hash canônico de resultados: `5685df59fbe956c29c7d719b545570b4cd7e9c8415c39b5191105105f9346790` |
| Juiz oficial congelado (`VERSAO 2.1.0-etapa2-ressalvas`) | [etapa2_funcao_objetivo.py](file:///C:/Users/Luis%20Brun/Desktop/GitHub/B2B%20LOTERIAS/lotofacil_modo4/etapa2_funcao_objetivo.py) | `bbdab3bc7efb25602cc118c6998e37eab1cc4e4d03d62210926ae2a908db484e` | Intocado no commit `d1babf1` |
| Leitor oficial de catálogos (`d1babf1`) | [leitor.py](file:///C:/Users/Luis%20Brun/Desktop/GitHub/B2B%20LOTERIAS/catalogo_lotofacil_10000/leitor.py) | `cab0a7ed70896e6e31cd08c4cffcc06134fd4869c302aef3a1f618c14713975f` | Intocado no commit `d1babf1` |
| Catálogo oficial `J = 1.000` (`d1babf1`) | [lotofacil_carteira_1000.json](file:///C:/Users/Luis%20Brun/Desktop/GitHub/B2B%20LOTERIAS/catalogo_lotofacil_10000/lotofacil_carteira_1000.json) | `9a835a98a2f5a56d806b07683b12dd1ed393d54d6d0ba291ed2084443b2ee595` | Intocado (jogos: `891c598a23399d0efad1d8f84e44e89559603f1f15a5481206e9be417b86d153`) |
| Catálogo oficial `J = 2.000` (`d1babf1`) | [lotofacil_carteira_2000.json](file:///C:/Users/Luis%20Brun/Desktop/GitHub/B2B%20LOTERIAS/catalogo_lotofacil_10000/lotofacil_carteira_2000.json) | `42946f9e8915e55d22fb7c83e7b78ebac5e8241e84dadb610403292051ebdfb1` | Intocado (jogos: `baf528336b7d935d91262705560c9d7410c8c76987f8a0eddbde82bf5aa93048`) |
| Catálogo oficial `J = 5.000` (`d1babf1`, `rev5`) | [lotofacil_carteira_5000.json](file:///C:/Users/Luis%20Brun/Desktop/GitHub/B2B%20LOTERIAS/catalogo_lotofacil_10000/lotofacil_carteira_5000.json) | `da09c96a7a74b6e30160b7f70e6ec1401c13bf93972f1d18afb55256aa826dd4` | Intocado (jogos: `99852abc12e044b6a36353c5c62b66cf2d1e2a9a9d6c3954e1fdc5ab3c9dee7d`) |
| API local (`127.0.0.1:8000`) e `LOTOFACIL_MODO4_ATIVO` | Ambiente de produção/homologação | N/A | Intocados |

---

## 2. Princípio Matemático de Assertividade Conjunta e Definição Formal da Variância Dependente

Em um sorteio equiprovável sobre todas as $\binom{25}{15} = 3.268.760$ combinações da Lotofácil, nenhuma estratégia combinatória prevê sorteios futuros nem altera a probabilidade individual de premiação de um bilhete simples isolado. A probabilidade exata de um único bilhete atingir pelo menos `11` acertos é:

$$
p_1 = \frac{\displaystyle\sum_{k=11}^{15}\binom{15}{k}\binom{10}{15-k}}{\binom{25}{15}} = \frac{15.733}{148.580} \approx 0{,}10588908332211604.
$$

Para uma carteira com $J$ bilhetes distintos, defina $X_i \in \{0, 1\}$ como o indicador aleatório de que o bilhete $i$ alcança pelo menos `11` acertos no sorteio e $W = \sum_{i=1}^{J} X_i$ como o número total de bilhetes premiados na carteira. Definindo expressamente a covariância agregada sobre todos os $\binom{J}{2}$ pares não ordenados distintos (e não a covariância média entre pares):

$$
\operatorname{cov}_{p2} = \sum_{1 \le i < j \le J} \operatorname{Cov}(X_i, X_j),
$$

a variância dependente exata de $W$ (que fundamenta os critérios `M07` e `E03`) satisfaz a identidade:

$$
\operatorname{Var}(W) = \operatorname{Var}_{\mathrm{dep}} = \operatorname{Var}_{\mathrm{ind}}(J) + 2\,\operatorname{cov}_{p2} = J\,p_1(1 - p_1) + 2\,\operatorname{cov}_{p2}.
$$

Essa otimização não altera a probabilidade individual $p_1$ de nenhum bilhete isolado nem o valor esperado $\mathbb{E}[W] = J\,p_1$; ela atua exclusivamente sobre a dependência conjunta entre os resultados dos bilhetes da carteira. O objetivo matemático sob $V_4$ consiste em otimizar conjuntamente a distribuição dos $J$ bilhetes distintos para assegurar cobertura integral de subconjuntos (`t = 1` a `t = 4`), equilíbrio exato das frequências marginais (`u_d = 3J / 5`), uniformidade de pares (`u_ab = 7J / 20`, `cv300` mínimo) e trincas, eliminação de quase-duplicatas (`pares_14 = 0`), covariância agregada negativa ($\operatorname{cov}_{p2} < 0$, reduzindo $\operatorname{Var}(W)$ abaixo de $\operatorname{Var}_{\mathrm{ind}}(J)$) e maximização do indicador oficial `F_MODO4` da Etapa 2 congelada, respeitando integralmente todos os critérios obrigatórios.

---

## 3. Invariantes Gerais Obrigatórios e Protocolo de Validação Dupla

### 3.1 Tabela de invariantes universais do B2B Loterias

| Tamanho da carteira ($J$) | Jogos repetidos | Sequência consecutiva máxima | Alvo exato `u_d` | Alvo exato `u_ab` | Cobertura `t = 1..4` |
|---:|---|---:|---:|---:|---|
| `J = 500` | Zero (`0`) | `4` dezenas (`jogos_seq_ge_5 = 0`) | `300` | `175` | `100%` (`12.650/12.650` quadras) |
| `J = 1.000` | Zero (`0`) | `4` dezenas (`jogos_seq_ge_5 = 0`) | `600` | `350` | `100%` (`12.650/12.650` quadras) |
| `J = 2.000` | Zero (`0`) | `4` dezenas (`jogos_seq_ge_5 = 0`) | `1.200` | `700` | `100%` (`12.650/12.650` quadras) |
| `J = 5.000` | Zero (`0`) | `4` dezenas (`jogos_seq_ge_5 = 0`) | `3.000` | `1.750` | `100%` (`12.650/12.650` quadras) |
| `J = 10.000` | Zero (`0`) | `4` dezenas (`jogos_seq_ge_5 = 0`) | `6.000` | `3.500` | `100%` (`12.650/12.650` quadras) |

### 3.2 Regra operacional de validação dupla e reprovação imediata

Para qualquer carteira candidata em qualquer escala $J$:

1. Cada bilhete deve conter exatamente `15` dezenas inteiras distintas ordenadas em `1..25`.
2. Nenhum bilhete pode satisfazer `(mask & (mask >> 1) & (mask >> 2) & (mask >> 3) & (mask >> 4)) != 0` (detecção exata em $O(1)$ de `5` ou mais dezenas consecutivas, conferida no auditor independente por contagem direta de corrida consecutiva sem reuso da máscara de bits).
3. Todos os $J$ bilhetes devem ser únicos entre si (`len(set(carteira)) == J`), com registro explícito da contagem de jogos únicos igual a $J$.
4. As validações de unicidade e `max_seq <= 4` devem ocorrer **em toda inserção da Fase 1 construtiva e em toda troca das fases de refinamento** (bloqueando antes de qualquer mutação de estado candidato ou troca que viole esses invariantes) e **novamente em auditoria independente (`AUDITOR_3`)** sobre o artefato final persistido. Para a cobertura combinatória `M03` (`t = 1..4`): (a) durante a **Fase 1 construtiva** (exclusivamente inserção sequencial $k = 1 \dots J$, sem substituições), cada inclusão é estritamente monotônica na cobertura ($u_q(C \cup \{B\}) \ge u_q(C)$ para todo $q \in \mathcal{Q}_4$, jamais destruindo cobertura já obtida) e o motor registra `jogo_saturacao_t` no primeiro passo em que `12.650/12.650` quadras são cobertas; (b) **uma vez atingida a cobertura integral** (e em todas as trocas das fases de refinamento por substituição `2A`, `2B`, `2C` e variantes `GS`), toda troca exige inviolavelmente $\forall q \in \mathcal{Q}_4,\; u_q(C') \ge 1$ (e `100%` em `t = 1..3`) antes de mutar o estado; (c) no caso de borda em que a Fase 1 conclua $k = J$ abaixo de `12.650/12.650`, toda substituição em refinamento fica obrigada a preservar cobertura não decrescente ($\forall q: u_q(C) \ge 1 \implies u_q(C') \ge 1$, e análogo para `t = 1..3`), mantendo-se `M03` (`12.650/12.650`) obrigatório no estado final verificado por `AUDITOR_3` para aprovação.
5. Qualquer violação individual em um único bilhete reprova integralmente a carteira (`fail-closed`), proibindo saneamento silencioso pós-geração.
6. Todas as métricas de cobertura combinatória (`t = 1..4`) e todos os indicadores matemáticos (`F_MODO4`, `SS_obs`, `cv300`, `cv300_quadrado`, `pares_14`, `prop_pares_ge_13`, `cov_p2`, `Var_dep`, `S_div`, `S_div_est`) devem ser computados sobre a carteira efetivamente validada seguindo o contrato de precisão em três categorias (Seção 5.4.1) e a unidade canônica de `prop_pares_ge_13` (Seção 5.1.3).

---

## 4. Invariantes Matemáticos Exatos de $V_4$ e Limites Estruturais Documentados

Os valores abaixo foram estabelecidos em [resultado_estudo_impacto_v4.json](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/estudo_v4/resultado_estudo_impacto_v4.json) e consolidados em [DOSSIE_ESTUDO_IMPACTO_V4.md](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/estudo_v4/DOSSIE_ESTUDO_IMPACTO_V4.md) (Revisão 4), complementados pela tabela exata reconciliada das `20` quadras abaixo de `5%` em $V_4$ (Seção 2.2) e pelo certificado verificável local dos `53` graus não nulos do núcleo $V_4^{(\le 128)}$ (`SHA-256: f3e75783e43574c27cc395732a6f7310ef53716bc1609ebfbe0f0a2be5bf4200`, Seção 3.3.1) de [MINUTA_CONTRATOS_P1_V4_E_P2_V4.md](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/especificacao_v2_v4/MINUTA_CONTRATOS_P1_V4_E_P2_V4.md) (Revisão 8):

| Grandeza exata em $V_4$ | Valor verificado | Escopo / Ressalva obrigatória |
|---|---:|---|
| Universo elegível $\lvert V_4 \rvert$ | `1.401.444` (`31.851 / 74.290 = 42,873873%`) | Redução de `49,733485%` frente a $\lvert V_6 \rvert = 2.788.027$ e de `57,126127%` frente a $\binom{25}{15} = 3.268.760$ |
| Grafo $G_{14}[V_4]$: arestas e graus (`delta / média / Delta`) | `78.018.060` arestas; `78 / 111,339533 / 150` | Fórmula exata $w(L, R) = 8 - (L + R)$ para $L + R \ge 4$ (excluindo $i_v = L + 1 \notin B$); triplamente conferida sobre todos os `1.401.444` vértices (`53` graus distintos não nulos) |
| Núcleo espectral $V_4^{(\le 128)}$ | `1.365.276` vértices (`97,4192%` de $V_4$); `+75.405` livres em `J = 10.000` (`1.365.276 - 9.999 * 129`) | Equivalência exata $V_4^{(\le 128)} = \{B \in V_4 : z_{\mathrm{bloq}}(B) \ge 2\}$, certificado `SHA-256: f3e75783e43574c27cc395732a6f7310ef53716bc1609ebfbe0f0a2be5bf4200`; **garantia matemática estrutural isolada apenas de não adjacência (`pares_14 = 0`), não constitui carteira pronta** |
| Classes modulares de Graham-Sloane em $V_4$ | Cota de pombal (`1.401.444 / 25 = 56.057,76`) garante ao menos uma classe com `>= 56.058`; enumeração exaustiva confirma todas as `25` classes entre `56.034` (`r = 5`) e `56.074` (`r = 17, 18`) | **Garantia matemática estrutural isolada de `pares_14 = 0` (`>= 5,60x J = 10.000`), não constitui carteira pronta** |
| Cobertura do universo $V_4$ (`t = 1..4`) | `25/25`, `300/300`, `2.300/2.300`, `12.650/12.650` | Exatamente `20` quadras abaixo de `5%` (todas as `20` consecutivas interiores `(02..05)` a `(21..24)` entre `48.879` e `55.529`, conferidas com `0` erros) |
| Existência não construtiva `M01+M02+M03` isolados | Cota hipergeométrica / fechada `< 1` em todas as escalas (`2,465423 × 10⁻⁴ / 2,473368 × 10⁻⁴` em `J = 500`; `2,309107 × 10⁻¹⁵¹ / 8,434433 × 10⁻¹⁵¹` em `J = 10.000`) | Prova probabilística sem reposição apenas para `M01+M02+M03` isolados; construção efetiva não realizada e satisfação conjunta inconclusiva |
| Viés intrínseco de $V_4$ uniforme | `cv300 = 6,6449%` (`2,92x V_6`); `u_d` em `[56,67%, 66,20%]`; `Var(I) = 1,5678` | Prova que amostragem cega em $V_4$ falha `M04`, `M06`, `M07` e `M09` |
| Solução numérica contínua em $\operatorname{conv}(V_4)$ / $\operatorname{conv}(C_{17} \cap V_4)$ | `max_err_d = 9,51 × 10⁻⁷`, `cv300 = 0,004345%` (`0,016994%` em $C_{17}$); hashes completos `f3557810652f35cfea73e84a76f308361f762776cf3ef6ffbcd3adcf6c28e2b5` e `57e9b13c1f3b5baa2ea0ca2cf4f4aad168a4dd57e3f69cc85c6bedbe15eca055` | **`EVIDÊNCIA NUMÉRICA DE VIABILIDADE NO POLITOPO CONTÍNUO`**; não é certificado racional exato nem prova de carteira finita inteira |
| Assinaturas estruturais distintas $\lvert \mathcal{A}_{\max}(V_4) \rvert$ | `432` (`432/432` presentes em $V_4^{(\le 128)}$) | Em `J = 500` limita `S_div_est <= 0,918400`; em `J = 10.000` limita `S_div_est <= 0,425920`, com referência prática condicional `F_ref_pratica(10.000) = 0,965940` e cota algébrica trivial `F_cota_algebrica_Sdiv1(10.000) = 0,968004` |

---

## 5. Matriz Quantitativa Fechada Multi-Escala (Camada A, Camada B e Indicadores de Excelência)

Para impedir qualquer flexibilização silenciosa ou contradição entre pisos mínimos da Especificação V2 e a preservação da qualidade histórica dos catálogos homologados em `d1babf1`, todos os critérios quantitativos ficam **fechados antes de qualquer ensaio empírico** em três componentes claramente nomeados e independentes:

- **Camada A (Critérios Absolutos Obrigatórios Bloqueantes da Especificação V2, `M01` a `M11`)**: definem a validade matemática e de engenharia de qualquer carteira sob o novo invariante `V4` (`max_seq <= 4`) nas cinco escalas (`J = 500`, `1.000`, `2.000`, `5.000` e `10.000`).
- **Camada B (Critérios Comparativos Explícitos contra `d1babf1`)**: aplicam-se exclusivamente às escalas com catálogo histórico homologado (`J = 1.000`, `2.000` e `5.000`), comparando a carteira `V4` contra os valores integrais sem arredondamento extraídos de [referencia_historica_d1babf1.json](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/especificacao_v2_v4/referencia_historica_d1babf1.json) na unidade canônica definida na Seção 5.1.3. Para `J = 500` e `J = 10.000` (sem catálogo histórico), a Camada B é `N/A`, vedada qualquer extrapolação artificial.
- **Indicadores de Excelência (`E01` a `E04`, Não Bloqueantes)**: metas informativas de excelência em `J = 10.000`, estritamente separadas dos portões bloqueantes.

### 5.1 Camada A: Critérios absolutos obrigatórios bloqueantes (`M01` a `M11`) nas cinco escalas

Nenhum portão bloqueante da Especificação V1 (`M01` a `M11`) foi flexibilizado em `J = 10.000`; somente `M02` foi tornado mais restritivo (regime `V4`: `max_seq <= 6` para `max_seq <= 4`). Caso execução futura encontre dificuldade em conciliar `V4` com qualquer portão de `M03` a `M09`, a ocorrência deverá ser documentada formalmente (classificando qualquer tentativa isolada estritamente como `CANDIDATA_REPROVADA` e reservando `INCOMPATIBILIDADE_EMPIRICA_DOCUMENTADA` exclusivamente a protocolo investigativo pré-registrado multi-estratégia e multi-semente nos termos quantitativos da Seção 3.5.1 dos Contratos Revisão 8, sem jamais flexibilizar silenciosamente nenhum critério).

A classificação epistemológica abaixo separa rigorosamente três dimensões distintas: **existência matemática isolada**, **existência conjunta de carteira finita satisfazendo todos os critérios (`M01` a `M09`)** e **requisitos de processo de validação e engenharia operacional (`M10` e `M11`)**, estes últimos não caracterizando propriedades intrínsecas do universo $V_4$ nem evidência de viabilidade matemática. Fica estabelecido ainda que **`M02`** é o identificador canônico único do portão de consecutivas (sendo `V4` apenas qualificador descritivo do regime `max_seq <= 4`), e que **`M09`** é um **portão composto obrigatório** formado simultaneamente pelos subcritérios **`M09a`** (`S_div`) e **`M09b`** (`prop_pares_ge_13`), cuja aprovação exige ambos e cuja falha em qualquer subcritério reprova integralmente `M09`.

#### 5.1.1 Critérios matemáticos e combinatórios obrigatórios (`M01` a `M09`)

| ID | Métrica | `J = 500` | `J = 1.000` | `J = 2.000` | `J = 5.000` | `J = 10.000` | Classificação epistemológica atual (`J = 10.000`) |
|---|---|---|---|---|---|---|---|
| `M01` | Quantidade e unicidade | `500` únicos, `0` dup. | `1.000` únicos, `0` dup. | `2.000` únicos, `0` dup. | `5.000` únicos, `0` dup. | `10.000` únicos, `0` dup. | Existência isolada garantida ($\lvert V_4 \rvert = 1.401.444$); garantia conjunta condicionada à carteira construída e validada |
| `M02` | Sequências consecutivas (regime `V4`) | `max_seq <= 4` (`seq>=5: 0`) | `max_seq <= 4` (`seq>=5: 0`) | `max_seq <= 4` (`seq>=5: 0`) | `max_seq <= 4` (`seq>=5: 0`) | `max_seq <= 4` (`seq>=5: 0`) | Existência isolada garantida (definição de $V_4$); garantia conjunta condicionada à carteira construída e validada |
| `M03` | Cobertura `t = 1..4` | `100%` (`12.650/12.650`) | `100%` (`12.650/12.650`) | `100%` (`12.650/12.650`) | `100%` (`12.650/12.650`) | `100%` (`12.650/12.650`) | **Existência isolada (`M01+M02+M03`): demonstrada probabilisticamente (não construtiva); construção efetiva: ainda não realizada; satisfação conjunta com `M04` a `M09`: `INCONCLUSIVO`** |
| `M04` | Equilíbrio marginal | `SS_obs == 0` (`u_d = 300`) | `SS_obs == 0` (`u_d = 600`) | `SS_obs == 0` (`u_d = 1.200`) | `SS_obs == 0` (`u_d = 3.000`) | `SS_obs == 0` (`u_d = 6.000`) | Nível 1: evidência numérica no politopo contínuo; carteira finita (isolada e conjunta): `VIABILIDADE INCONCLUSIVA NA CARTEIRA FINITA` |
| `M05` | Interseção extrema | `k_max <= 13` (`pares_14 = 0`) | `k_max <= 13` (`pares_14 = 0`) | `k_max <= 13` (`pares_14 = 0`) | `k_max <= 13` (`pares_14 = 0`) | `k_max <= 13` (`pares_14 = 0`) | **Garantia matemática estrutural isolada** (classes de Graham-Sloane e núcleo $V_4^{(\le 128)}$), sem implicar existência de carteira completa conjunta; garantia conjunta condicionada à carteira construída e validada |
| `M06` | Uniformidade `300` pares (`cv300` integral) | `< 1,50%` (`cv_sq < 9/40000`) | `< 1,00%` (`cv_sq < 1/10000`) | `< 0,75%` (`cv_sq < 9/160000`) | `< 0,50%` (`cv_sq < 1/40000`) | `< 0,50%` (`cv_sq < 1/40000`) | Nível 1: evidência numérica no politopo contínuo; carteira finita (isolada e conjunta): `VIABILIDADE INCONCLUSIVA NA CARTEIRA FINITA` |
| `M07` | Descorrelação direta (`cov_p2` em `Fraction` exata) | `cov_p2 < 0` | `cov_p2 < 0` | `cov_p2 < 0` | `cov_p2 < 0` | `cov_p2 < 0` (equivalência racional exata: $\operatorname{Var}_{\mathrm{dep}} < 52.252.046.275 / 55.190.041$, aprox. `946,76585355318`) | `INCONCLUSIVO` (existência isolada e conjunta) |
| `M08` | Função objetivo oficial (`F_exato = Fraction.from_float(F_MODO4) >= F_min_frac`) | `>= 489/500` (`0,9780`) | `>= 243/250` (`0,9720`) | `>= 1937/2000` (`0,9685`) | `>= 483/500` (`0,9660`) | `>= 193/200` (`0,9650`; guarda-corpo 2C alinhado) | `INCONCLUSIVO` (`F_ref_pratica = 0,965940` não bloqueia) |
| `M09` *(composto: `M09a` e `M09b`)* | Diversificação pareada (`M09a`: `S_div`; `M09b`: `prop_pares_ge_13`, ambos em `Fraction` exata; falha em qualquer subcritério reprova `M09`) | `M09a`: `S_div >= 4947/5000` (`0,98940`); `M09b`: `prop < 14917/10000000` (`<= 186` pares) | `M09a`: `S_div >= 19789/20000` (`0,98945`); `M09b`: `prop < 14917/10000000` (`<= 745` pares) | `M09a`: `S_div >= 24737/25000` (`0,98948`); `M09b`: `prop < 14917/10000000` (`<= 2.981` pares) | `M09a`: `S_div >= 1979/2000` (`0,98950`); `M09b`: `prop < 14917/10000000` (`<= 18.642` pares) | `M09a`: `S_div >= 1979/2000` (`0,98950`); `M09b`: `prop < 14917/10000000` (`<= 74.577` pares) | `INCONCLUSIVO` (ressalva epistemológica V1 preservada; `S_div_est` não integra `M09`) |

Em `M07`, a referência normativa é estritamente a condição racional exata $\operatorname{cov}_{p2} < 0$, equivalente matematicamente para `J = 10.000` a $\operatorname{Var}_{\mathrm{dep}} < \operatorname{Var}_{\mathrm{ind}}(10.000) = \frac{52.252.046.275}{55.190.041}$ (a forma decimal `946,76585355318` serve apenas para apresentação, nunca como critério truncado). Em `M08`, o valor `float64` integral retornado por `IMPL_2` (`etapa2_funcao_objetivo.py`, registrado com `float.hex()`) é convertido sem arredondamento intermediário por $F_{\mathrm{exato}} = \operatorname{Fraction.from\_float}(F_{\mathrm{MODO4}})$ e comparado diretamente contra a constante racional exata $F_{\min,\mathrm{frac}}(J) \in \{\frac{489}{500}, \frac{243}{250}, \frac{1937}{2000}, \frac{483}{500}, \frac{193}{200}\}$; essa mesma regra vale identicamente na Camada A, no guarda-corpo da Fase `2C` e na definição de $d_{\mathrm{M08}}^{\mathrm{norm}}$ em $D_{\mathrm{comb}}$, garantindo `M08 aprovado <=> d_M08_norm == 0` sem conversões implícitas entre decimal, `Fraction` e `float`.

#### 5.1.2 Requisitos obrigatórios de validação matemática e engenharia operacional (`M10` e `M11`)

Os dois portões abaixo são bloqueantes no protocolo operacional, porém **não constituem propriedades intrínsecas do universo $V_4$ nem evidência de viabilidade matemática de uma carteira finita**:

| ID | Requisito obrigatório | Critério nas cinco escalas (`J = 500` a `10.000`) | Classificação de validação / engenharia (separada da viabilidade matemática) |
|---|---|---|---|
| `M10` | Tripla validação matemática e independência verificável do auditor | Três caminhos distintos padronizados: **`IMPL_1`** (motor incremental `V4`), **`IMPL_2`** (`lotofacil_modo4/etapa2_funcao_objetivo.py` congelada e imutável) e **`AUDITOR_3`** (**auditor independente em arquivo Python fisicamente separado**, sem imports nem compartilhamento de funções matemáticas centrais ou tabelas auxiliares com o motor, recalculando integralmente do zero a partir do arquivo persistido da carteira, com **independência verificável por inspeção AST estática recursiva de imports (`stdlib`-only) e proibição estrita de imports dinâmicos e execução dinâmica [`__import__`, `importlib.import_module`, `importlib.util`, `runpy`, `exec`, `eval`, `compile`], execução em subprocesso isolado `python -I -B` com validação dinâmica da origem física resolvida `os.path.realpath(module.__spec__.origin)` dentro de `stdlib`/`platstdlib` e política `fail-closed` para módulos sem `__spec__`, com `origin is None` ou origem não verificável [exceções normativas estritas: `__main__` verificado por `SHA-256`, `builtin` em `sys.builtin_module_names` e `frozen` em `sys.stdlib_module_names`], registro de grafo de dependências e `modulos_origem_nao_stdlib == []`**, declaração explícita de fórmulas, reconciliação dos valores intermediários, reconstrução independente do objeto normativo `versao_norm_1e = "NORM_1E_V2_V4_REV1"` com `norm_1e_spec_sha256 = d892cfecd3eec19179d907bebda7d273cfbbb7547c3176d1d47da723a9bf458f` [`1.395` bytes em `CPython 3.12.10`] e reconstrução integral do vetor canônico `V_dom` confirmando `N_D` real e `sha256_v_dom`). Divergência exatamente `0` em grandezas inteiras (Cat. 1) e racionais `Fraction` (Cat. 2), e divergência absoluta máxima `<= 1e-12` em grandezas `float64` (Cat. 3). **Separação vinculante**: a tolerância `<= 1e-12` aplica-se exclusivamente à concordância matemática entre implementações heterogêneas de `M10` (`IMPL_1`, `IMPL_2`, `AUDITOR_3`), nunca para flexibilizar a paridade bit a bit (`0` divergência) entre implementações de motor (`P2-V4`/Trilha vs `P1-V4`) nem o determinismo `EXEC_A == EXEC_B == EXEC_C`. | **Propriedade do processo de validação matemática** (Etapa 2 congelada independente de `max_seq`), aplicável apenas sobre carteira efetivamente construída |
| `M11` | Determinismo, ambiente, manifesto AST fechado e telemetria Win32 separada | (a) Reprodução bit a bit das três passagens padronizadas **`EXEC_A == EXEC_B == EXEC_C`** (`EXEC_A`: `python` com `PYTHONHASHSEED=1`; `EXEC_B`: `python` com `PYTHONHASHSEED=42`; `EXEC_C`: `python -O` com `PYTHONHASHSEED=1`; divergência `0`) vinculada ao ambiente de referência fechado (CPython `3.12.10`, Windows `AMD64`, `little`, IEEE-754 binary64, registrando `sys.executable` e seu `SHA-256`); (b) **manifesto JSON fechado de escopo AST e dependências** listando cada arquivo Python envolvido (excluída apenas a biblioteca padrão; vedadas bibliotecas de terceiros não autorizadas) com `caminho_relativo`, `SHA-256` completo (`64` caracteres), classificação estrita (`codigo_proprio_portao`, `dependencia_interna_projeto` ou `dependencia_externa_congelada`), contagem individual de `ast.Assert` (`0` obrigatório nas duas primeiras classes), e versão, origem, `SHA-256` e justificativa individual para cada `dependencia_externa_congelada` (`etapa2_funcao_objetivo.py` e `leitor.py`); (c) **telemetria Win32 `GetProcessMemoryInfo` (`PROCESS_MEMORY_COUNTERS_EX`)** sem `tracemalloc` nos laços quentes, reportando separadamente `PeakWorkingSetSize` (métrica principal de pico residente), `WorkingSetSize` (memória residente atual) e `PrivateUsage` (memória privada comprometida), cada uma em `bytes` (`int`), `MiB` (`bytes / 1.048.576`) e `MB_decimais` (`bytes / 1.000.000`). | **Propriedade da implementação, do determinismo e do ambiente operacional**, não constituindo evidência de viabilidade matemática do universo ou da carteira finita |

#### 5.1.3 Unidade canônica, fórmula fechada e conversão exata de `prop_pares_ge_13`

Para eliminar qualquer risco de ambiguidade de fator `100` entre proporção (`0` a `1`) e pontos percentuais (`0` a `100`), fica estabelecida como **única grandeza normativa canônica da Especificação V2** a **proporção racional exata** $\operatorname{prop\_pares\_ge\_13} \in [0, 1]$:

$$
\operatorname{prop\_pares\_ge\_13} = \frac{h_{13} + h_{14} + h_{15}}{\binom{J}{2}} = \frac{\text{pares\_ge\_13}}{\binom{J}{2}},
$$

onde $h_c$ denota o número inteiro exato de pares não ordenados distintos $\{i, j\}$ ($1 \le i < j \le J$) com $\lvert B_i \cap B_j \rvert = c$ e $\binom{J}{2} = J(J - 1)/2$. A conversão para pontos percentuais ($\operatorname{pct\_pares\_ge\_13} = 100 \cdot \operatorname{prop\_pares\_ge\_13} \in [0, 100]$) tem uso exclusivamente de apresentação e de mapeamento legado exato com o arquivo histórico imutável [referencia_historica_d1babf1.json](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/especificacao_v2_v4/referencia_historica_d1babf1.json), cujo extrator [extrair_referencia_historica_d1babf1.py](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/especificacao_v2_v4/extrair_referencia_historica_d1babf1.py#L272-L273) computou `pct_pares_ge_13 = Fraction(100 * pares_ge_13, n_pares)` em pontos percentuais (`0` a `100`). Assim, vale sempre a identidade racional exata:

$$
\operatorname{prop\_pares\_ge\_13} = \frac{\operatorname{pct\_pares\_ge\_13}}{100}.
$$

Os limites normativos exatos ficam, portanto, fechados sem margem interpretativa:

- **`M09b` (subcritério `b` do portão composto `M09 = M09a e M09b`, Camada A, todas as escalas)**: $\operatorname{prop\_pares\_ge\_13} < \frac{14.917}{10.000.000}$ (apresentação `0,14917%`; equivalência inteira exata: `pares_ge_13 <= 186` em `J = 500`, `<= 745` em `J = 1.000`, `<= 2.981` em `J = 2.000`, `<= 18.642` em `J = 5.000` e `<= 74.577` em `J = 10.000`). A aprovação de `M09` exige simultaneamente `M09a` (`S_div >= S_div_min(J)`) e `M09b`.
- **`E02` (Indicador de Excelência, `J = 10.000`)**: $\operatorname{prop\_pares\_ge\_13} \le \frac{27}{20.000}$ (apresentação `0,135%`; equivalência inteira exata: `pares_ge_13 <= 67.493` em `J = 10.000`).
- **Camada B (referência histórica imutável em `d1babf1`, derivada exatamente por divisão por `100` do campo percentual `pct_pares_ge_13`)**:
  - `J = 1.000` (`883` pares em `499.500`): $\operatorname{prop\_pares\_ge\_13} \le \frac{883}{499.500}$ (`pct_pares_ge_13 <= 883/4995` em pontos percentuais, isto é, `0,1767767768%`);
  - `J = 2.000` (`3.226` pares em `1.999.000`): $\operatorname{prop\_pares\_ge\_13} \le \frac{1.613}{999.500}$ (`pct_pares_ge_13 <= 1613/9995` em pontos percentuais, isto é, `0,1613806903%`);
  - `J = 5.000` (`16.201` pares em `12.497.500`): $\operatorname{prop\_pares\_ge\_13} \le \frac{16.201}{12.497.500}$ (`pct_pares_ge_13 <= 16201/124975` em pontos percentuais, isto é, `0,1296339268%`).

**Origem distinta dos limites de `M06` (`cv300`)**:

- Nas escalas **`J = 500`, `1.000`, `2.000` e `5.000`**, os tetos de `< 1,50%`, `< 1,00%`, `< 0,75%` e `< 0,50%` correspondem a aproximadamente **`50%`** (`48,91%`, `46,13%`, `48,94%` e `51,60%`, respectivamente) do ponto de equilíbrio de Fubini `cv_var150` ($\operatorname{Var}(I) = 1{,}50$, igual a `3,0671%`, `2,1677%`, `1,5324%` e `0,9690%`), mantendo margem ampla de dispersão abaixo do ponto neutro.
- Na escala **`J = 10.000`**, o teto **`< 0,50%`** corresponde a **`72,98%`** de `cv_var150 = 0,6852%` e decorre de uma **escolha explícita de engenharia herdada integralmente da Especificação V1 selada**, e **não** da regra de `50%` utilizada nas escalas menores.

### 5.2 Indicadores de Excelência (`E01` a `E04`, Não Bloqueantes) e Regra de Seleção em `J = 10.000`

Os indicadores `E01` a `E04` permanecem estritamente **indicadores de excelência não bloqueantes**, preservando integralmente a separação adotada na Especificação V1 selada (sem transformar critérios de excelência em requisitos bloqueantes retroativos e sem conflito terminológico com Camada A e Camada B):

- `E01`: `cv300 < 0,10%` (`cv300_quadrado < 1/1000000`, `VIABILIDADE INCONCLUSIVA NA CARTEIRA FINITA`; evidência numérica contínua no Nível 1).
- `E02`: **critério racional canônico** $\operatorname{prop\_pares\_ge\_13} \le \frac{27}{20.000}$ (apresentação `<= 0,135%`, equivalente a `pares_ge_13 <= 67.493` em `J = 10.000`; `INCONCLUSIVO`).
- `E03`: **critério único normativo** $\operatorname{cov}_{p2} \le -320$ (em `Fraction` exata; `INCONCLUSIVO`). Sob a identidade $\operatorname{Var}_{\mathrm{dep}} = J\,p_1(1 - p_1) + 2\,\operatorname{cov}_{p2}$, sua equivalência matemática exata para `J = 10.000` é:

$$
\operatorname{Var}_{\mathrm{dep}} \le \frac{52.252.046.275}{55.190.041} - 640 = \frac{16.930.420.035}{55.190.041} \approx 306{,}76585355318.
$$

  O limite de $\operatorname{Var}_{\mathrm{dep}}$ figura exclusivamente como equivalência matemática derivada, não como segundo critério independente, e nenhum limite arredondado em `S_prob` (como `0,986800`) é admitido como critério paralelo ou equivalência normativa competindo com $\operatorname{cov}_{p2} \le -320$.
- `E04`: `assinaturas_distintas >= 300` (`S_div_est >= 0,4180`, `INCONCLUSIVO`; o limite estrutural de `432` assinaturas em $V_4$ não bloqueia `E04`).
- **Regra de seleção entre carteiras aprovadas `11/11` na Camada A (`Regra A`)**: maior `F_MODO4` oficial na Etapa 2 congelada, com desempate lexicográfico por (1) menor `pares_13`, (2) menor `cv300_quadrado` (racional exato) e (3) menor `cov_p2` (racional exato).

### 5.3 Demonstração rastreável de `M08` em `etapa2_funcao_objetivo.py` e tabela de referências condicionais

Todas as identidades estruturais usadas para calibrar `M08` nas cinco escalas decorrem diretamente da implementação congelada de [etapa2_funcao_objetivo.py](file:///C:/Users/Luis%20Brun/Desktop/GitHub/B2B%20LOTERIAS/lotofacil_modo4/etapa2_funcao_objetivo.py) (`VERSAO 2.1.0-etapa2-ressalvas`, `SHA-256: bbdab3bc7efb25602cc118c6998e37eab1cc4e4d03d62210926ae2a908db484e`), sob as hipóteses explícitas $p = 25$, $f = 0$, $e = 0$, jogos simples ($m_i = 15$), $J \in \{500, 1.000, 2.000, 5.000, 10.000\}$ ($5 \mid J$ e $J \ge 500 > 432 = \lvert \mathcal{A}_{\max}(V_4) \rvert$), com cumprimento de `M01`, `M03` e `M04`:

1. **`S_cov = 1,0`** (`avaliar_cobertura_subconjuntos_exata`, linhas 783 a 816: `teto_alcancavel` linha 798, `eficiencia_teto` linha 802, `s_cov_composto` linha 811).
2. **`S_dist = 1,0`** (`_cota_minima_variancia_uso_exata`, linhas 668 a 690, e `avaliar_distribuicao_dezenas`, linhas 1211 a 1262: `ss_obs = 0.0` linha 1244, `raz = 0.0` linha 1248, `s_dist = 1.0` linha 1249).
3. **`S_cb = 1,0`** (`avaliar_custo_beneficio`, linhas 1265 a 1312: `total_comb_pagas = J` linha 1283, `taxa_unicidade = 1.0` linha 1295, `s_cb = 1.0` linha 1300).
4. **`S_div` (`diversificacao_sobreposicao`, peso `0,20`) versus `S_div_est` (`diversidade_estrutural`, peso `0,05`): métricas distintas e não intercambiáveis**:
   - **`S_div`** (`avaliar_diversificacao_sobreposicao`, linhas 1095 a 1208): escore **pareado** dependente exclusivamente do histograma de interseções $h_0 \dots h_{15}$ e da cota mínima de Schur/Cauchy-Schwarz $S_{I,\min} = (9J^2 - 15J)/2$, $I_{\min}(J) = (9J - 15)/(J - 1)$:
     $$
     S_{\mathrm{div}}(C) = \operatorname{clip}_{[0, 1]}\!\Bigl(1 - 0{,}50\,E_{\mathrm{medio}}(C) - 0{,}50\,E_{\mathrm{pico}}(C)\Bigr), \qquad E_{\mathrm{pico}}(C) = \frac{1}{\binom{J}{2}}\sum_{c=0}^{15} h_c \left(\frac{\max(0,\, c - I_{\min}(J))}{\max(1,\, 15 - I_{\min}(J))}\right)^2.
     $$
     `S_div` **não depende** de `assinaturas_distintas` nem do teto estrutural de `432` assinaturas em $V_4$. O valor $S_{\mathrm{div}}(H, J)$ listado abaixo é o **benchmark teórico esperado sob sorteio puramente aleatório hipergeométrico $H(25, 15, 15)$** (com $E_{\mathrm{medio}} = 0$), **não** uma carteira construída nem um teto superior de `S_div`; os pisos de engenharia `M09a` (`4947/5000 = 0,98940` em `J = 500` até `1979/2000 = 0,98950` em `J = 5.000` e `10.000`) ficam intencionalmente acima de $S_{\mathrm{div}}(H, J)$ para exigir superação estrita do sorteio aleatório (sem demonstrar previamente a existência de carteira finita em $V_4$ que os atinja em conjunto com `M01` a `M08`).
   - **`S_div_est`** (`avaliar_estrutura_e_descritivo`, linhas 1315 a 1360): componente separado de peso `0,05` em `F_MODO4`, medindo a variedade de assinaturas estruturais `(pares, moldura, soma // 15)` e o equilíbrio na matriz `5×5`: sob `M04` (`linhas_tot`/`colunas_tot = 3J`, `equilibrio_5x5 = 1,0`), reduz-se a `S_div_est = 0,40 + 0,60 * (A / J)`. `S_div_est` **não integra `M09`**: seu teto mecânico sob $A \le 432$ (`0,918400` em `J = 500`; `0,425920` em `J = 10.000`) limita apenas o termo de peso `0,05` em `F_MODO4` (já incorporado nos pisos de `M08` e no indicador informativo `E04` em `J = 10.000`), jamais restringindo `M09a` (`S_div`) nem `M09b` (`prop_pares_ge_13`).
5. **Decomposição completa e redução algébrica exata** (`PERFIS_PESOS_ETAPA2["padrao_modo4"]`, linhas 175 a 184, e `avaliar_carteira_etapa2`, linha 1490):

$$
F_{\mathrm{MODO4}} = 0{,}30\,S_{\mathrm{cov}} + 0{,}25\,S_{\mathrm{prob}} + 0{,}20\,S_{\mathrm{div}} + 0{,}10\,S_{\mathrm{dist}} + 0{,}10\,S_{\mathrm{cb}} + 0{,}05\,S_{\mathrm{div\_est}} = 0{,}52 + 0{,}25\,S_{\mathrm{prob}}(\operatorname{cov}_{p2}, J) + 0{,}20\,S_{\mathrm{div}} + \frac{0{,}03}{J}\,A.
$$

Com base nessa identidade exata, aplicam-se quatro grandezas com significado estrito:

- **`F_base(J)`**: valor de `F_MODO4` na fronteira exata de `M07` ($\operatorname{cov}_{p2} = 0$, $S_{\mathrm{prob},0}(J)$) e `M09a` ($S_{\mathrm{div},\min}(J)$), sem contribuição de $A$.
- **`A_min_suf(J)` (condição suficiente condicional)**: número mínimo de assinaturas distintas tal que `M01 + M03 + M04 + M07 + M09` somados a $A \ge A_{\min}^{\mathrm{suf}}(J)$ implicam matematicamente $F_{\mathrm{MODO4}} \ge F_{\min}(J)$.
- **`F_ref_pratica(J)` (referência prática condicional, nunca máximo matemático absoluto)**: valor calculado sob `M01 + M03 + M04`, $A = 432$, $S_{\mathrm{prob}} = S_{\mathrm{prob}}^{\max}(J)$ ($\operatorname{Var}_{\mathrm{dep}} = 0$) e a **hipótese convencional de engenharia** $S_{\mathrm{div}}^{\mathrm{ref}}(J) = S_{\mathrm{div}}(H, J) + 0{,}0002$ (não provada como teto universal). Em contraste, **`F_cota_algebrica_Sdiv1(J)`** usa a cota algébrica trivial $S_{\mathrm{div}} = 1{,}0$.
- **`A_min_nec_ref(J)` (condição necessária condicional sob hipótese convencional)**: número mínimo de assinaturas exigido **somente** sob a hipótese convencional $S_{\mathrm{div}} \le S_{\mathrm{div}}(H, J) + 0{,}0002$.

| Grandeza de calibração de `M08` | `J = 500` | `J = 1.000` | `J = 2.000` | `J = 5.000` | `J = 10.000` |
|---|---:|---:|---:|---:|---:|
| $S_{\mathrm{prob},0}(J)$ / $S_{\mathrm{prob}}^{\max}(J)$ | `0,9861379 / 0,9881142` | `0,9864515 / 0,9874389` | `0,9866081 / 0,9871016` | `0,9867020 / 0,9868994` | `0,9867333 / 0,9868320` |
| Benchmark aleatório $S_{\mathrm{div}}(H, J)$ / piso `M09a` | `0,98937408 / 0,98940` | `0,98943102 / 0,98945` | `0,98945929 / 0,98948` | `0,98947619 / 0,98950` | `0,98948181 / 0,98950` |
| $F_{\mathrm{base}}(J)$ | `0,9644145` | `0,9645029` | `0,9645480` | `0,9645755` | `0,9645833` |
| Piso bloqueante `M08` (`F_min_frac`, Camada A) | `489/500` (`0,9780`) | `243/250` (`0,9720`) | `1937/2000` (`0,9685`) | `483/500` (`0,9660`) | `193/200` (`0,9650`) |
| `A_min_suf(J)` (suficiente condicional) | `227` | `250` | `264` | `238` | `139` |
| `A_min_nec_ref(J)` (necessária sob $S_{\mathrm{div}} \le S_{\mathrm{div}}(H)+2\cdot 10^{-4}$) | `218` | `241` | `253` | `224` | `119` |
| `F_ref_pratica(J)` (referência prática condicional, $A = 432$) | `0,990863` | `0,977746` | `0,971187` | `0,967252` | `0,965940` |
| `F_cota_algebrica_Sdiv1(J)` (cota algébrica trivial, $S_{\mathrm{div}} = 1$) | `0,992949` | `0,979820` | `0,973255` | `0,969317` | `0,968004` |

### 5.4 Camada B: Critérios comparativos explícitos contra `d1babf1` (extração histórica verificada)

#### 5.4.1 Contrato de precisão em três categorias

Toda comparação entre carteiras candidatas `V4` e os catálogos históricos preservados em `d1babf1` obedece rigorosamente a três categorias de representação numérica, eliminando arredondamentos espúrios e erros de representação decimal:

1. **Categoria 1 (Contagens e métricas inteiras)**: representadas e comparadas como inteiro exato (`int`), cobrindo `J`, `jogos_unicos`, `duplicatas`, `max_seq`, `jogos_seq_ge_5`, `jogos_seq_ge_7`, coberturas `t = 1..4`, histograma completo de interseções, `k_max`, `pares_13`, `pares_14`, `pares_15`, `pares_ge_13`, extremos de `u_d` e `u_ab`, `soma_u_d_sq`, `soma_u_ab_sq`, `assinaturas_distintas` e **`SS_obs` em todas as escalas padronizadas em que $5 \mid J$** (`J = 500`, `1.000`, `2.000`, `5.000` e `10.000`, nas quais $u_d^{\mathrm{alvo}} = 3J/5 \in \mathbb{Z}$, garantindo $\mathrm{SS}_{\mathrm{obs}} = \sum_{d=1}^{25} (u_d - 3J/5)^2 \in \mathbb{Z}_{\ge 0}$).
2. **Categoria 2 (Métricas racionais)**: representadas e comparadas como fração racional exata (`Fraction(numerador, denominador)`), acompanhadas de `float64` integral e `float.hex()`, cobrindo `SS_obs` **exclusivamente em escalas genéricas fora da grade em que $5 \nmid J$** (registrando-se que, no arquivo histórico preservado e imutável [referencia_historica_d1babf1.json](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/especificacao_v2_v4/referencia_historica_d1babf1.json), os valores inteiros `14`, `30` e `0` de `J = 1.000`, `2.000` e `5.000` foram serializados em representação fracionária trivial `14/1`, `30/1` e `0/1`, equivalentes exatos aos inteiros `14`, `30` e `0`), `media_I`, `Var_I`, `var_u_ab`, `cv300_quadrado`, `prop_pares_ge_13` (proporção canônica em `[0, 1]`, acompanhada opcionalmente de `pct_pares_ge_13 = 100 * prop_pares_ge_13` apenas para apresentação), `cov_p2`, `Var_dep`, `S_prob_exato`, `S_div_exato` e `S_div_est_exato`.
3. **Categoria 3 (Métricas derivadas com raiz quadrada ou ponto flutuante)**: representadas como `float64` integral sem arredondamento intermediário + representação hexadecimal binária (`float.hex()`), acompanhadas dos componentes exatos que reproduzem o cálculo, cobrindo `std_300`, `cv300_pct` e `F_MODO4` (mais os seis componentes `float64` de `etapa2_funcao_objetivo.py`). Como `cv300_pct = 100 * sqrt(cv300_quadrado)` é função estritamente crescente de `cv300_quadrado >= 0`, a comparação de não regressão `cv300_quadrado_V4 <= cv300_quadrado_hist` em `Fraction` exata é matematicamente equivalente a `cv300_V4 <= cv300_hist` e elimina qualquer ambiguidade de `1` ULP da raiz quadrada.

#### 5.4.2 Linha de base histórica integral extraída de `d1babf1` e ressalvas metodológicas do extrator

Os valores abaixo foram extraídos por [extrair_referencia_historica_d1babf1.py](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/especificacao_v2_v4/extrair_referencia_historica_d1babf1.py) com paridade bit a bit entre `python` e `python -O` (hash canônico de resultados `5685df59fbe956c29c7d719b545570b4cd7e9c8415c39b5191105105f9346790`, divergência `0.0` frente à Etapa 2 congelada em `S_prob`, `S_div`, `cov_p2` e `Var_dep`, e `5.55e-17` = `1` ULP em `S_div_est` de `J = 5.000`), observando expressamente **três ressalvas metodológicas de auditoria**:

1. **Delimitação de leitura e escrita**: o extrator operou **sem alterações no repositório `B2B LOTERIAS`, nos catálogos oficiais ou na API**, realizando gravação restrita exclusivamente ao arquivo de evidência autorizado [referencia_historica_d1babf1.json](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/especificacao_v2_v4/referencia_historica_d1babf1.json) em `scratch/escala_j10000/` (não devendo ser descrito como globalmente somente leitura).
2. **Escopo da verificação AST de zero `assert`**: a função `auditar_zero_assert_proprio()` examina exclusivamente o AST do próprio extrator (`extrair_referencia_historica_d1babf1.py`), não estendendo automaticamente essa garantia aos módulos importados (`etapa2_funcao_objetivo.py` e `leitor.py`).
3. **Natureza parcial da validação cruzada**: a concordância entre o caminho em `Fraction` e a Etapa 2 congelada constitui validação cruzada parcial sobre o mesmo modelo matemático e as mesmas entradas; ela não substitui a revisão independente integral das fórmulas nem uma terceira especificação externa.

| Métrica (Categoria) | `J = 1.000` (`LOTOFACIL_MODO4_J1000_CANONICA`) | `J = 2.000` (`LOTOFACIL_MODO4_J2000_CANONICA`) | `J = 5.000` (`LOTOFACIL_MODO4_J5000_CANONICA`) |
|---|---|---|---|
| Algoritmo / semente | `algoritmo_guloso` / `2027` | `algoritmo_guloso` / `2027` | `motor_ciclo2_fubini_uab_regra_a` / `2029` |
| `duplicatas` / `t = 1..4` (Cat. 1) | `0` / `25, 300, 2.300, 12.650` | `0` / `25, 300, 2.300, 12.650` | `0` / `25, 300, 2.300, 12.650` |
| `max_seq` / `jogos_seq_ge_5` / `ge_7` (Cat. 1) | `15` / `572` / `192` | `6` / `1.057` / `0` | `6` / `3.145` / `0` |
| `k_max` / `pares_13` / `pares_14` / `pares_ge_13` (Cat. 1) | `14` / `840` / `43` / `883` | `14` / `3.109` / `117` / `3.226` | `13` / `16.201` / `0` / `16.201` |
| `u_d` min..max / `u_ab` min..max (Cat. 1) | `599..601` / `326..375` | `1.198..1.202` / `667..727` | `3.000..3.000` / `1.748..1.752` |
| `assinaturas_distintas` (Cat. 1) | `380` | `379` | `286` |
| `SS_obs` (Cat. 1 em $5 \mid J$; legado JSON `14/1`, `30/1`, `0/1`) | `14` (JSON: `14/1`, `14.0`, `0x1.c000000000000p+3`) | `30` (JSON: `30/1`, `30.0`, `0x1.e000000000000p+4`) | `0` (JSON: `0/1`, `0.0`, `0x0.0p+0`) |
| `var_u_ab` (Cat. 2) | `15239/150` (`101.59333333333333`) | `13949/75` (`185.98666666666668`) | `64/75` (`0.8533333333333334`) |
| `cv300_quadrado` (Cat. 2) | `311/375000` (`0.0008293333333333333`, `0x1.b2cf3c5a6af73p-11`) | `13949/36750000` (`0.0003795646258503401`, `0x1.8e009a79d69d1p-12`) | `16/57421875` (`2.786394557823129e-07`, `0x1.2b2fd494ed824p-22`) |
| `prop_pares_ge_13` canônico em `[0, 1]` (Cat. 2) | `883/499500` (`0.0017677677677677678`) | `1613/999500` (`0.0016138069034517258`) | `16201/12497500` (`0.0012963392678535707`) |
| `pct_pares_ge_13` legado no JSON em `0..100` (`100 * prop`) | `883/4995` (`0.17677677677677678%`, `0x1.6a09f15796a0ap-3`) | `1613/9995` (`0.16138069034517258%`, `0x1.4a81f599e8485p-3`) | `16201/124975` (`0.12963392678535707%`, `0x1.097d831ff61a2p-3`) |
| `cov_p2` (Cat. 2) | `-7143679801/1214180902` (`-5.883538267842068`, `-0x1.788be417495aep+2`) | `-80799970367/4856723608` (`-16.636724032206857`, `-0x1.0a300589ee7dcp+4`) | `-416718003993/2428361804` (`-171.60457857086274`, `-0x1.57358b528b6f9p+7`) |
| `Var_dep` (Cat. 2) | `100667142203/1214180902` (`82.90950881963387`, `0x1.4ba35647af011p+6`) | `379018036853/2428361804` (`156.07972264622228`, `0x1.3828d1681c8cfp+7`) | `79027252516/607090451` (`130.1737696348645`, `0x1.0458f855658fdp+7`) |
| `S_prob_exato` (Cat. 2) | `15460201193/15670591200` (`0.9865742138050286`, `0x1.f920415ebd306p-1`) | `41246331781/41802521600` (`0.9866948261082891`, `0x1.f930107288f6ep-1`) | `12088203706/12249342375` (`0.9868451167363178`, `0x1.f943c35d33175p-1`) |
| `S_div_exato` (Cat. 2) | `988369611139/999000000000` (`0.9893589701091091`, `0x1.fa8d42493ee83p-1`) | `569633391730667/575712000000000` (`0.9894415814342362`, `0x1.fa98164320089p-1`) | `11130797607660431/11247750000000000` (`0.9896021522224828`, `0x1.faad221fb18cdp-1`) |
| `S_div_est_exato` (Cat. 2) | `37679/60000` (`0.6279833333333333`, `0x1.4187080e33104p-1`) | `61643/120000` (`0.5136916666666667`, `0x1.070298191f442p-1`) | `5429/12500` (`0.43432`, `0x1.bcbe61cffeb07p-2`; Etapa 2: `0x1.bcbe61cffeb08p-2`) |
| `cv300_pct` (Cat. 3, `100*sqrt(cv_sq)` / `100*std/media`) | `2.87981480886069` (`0x1.709dc58b4bec8p+1`, `0` ULP) | `1.9482418377869317` (`0x1.f2bffa21fe6a4p+0`, `0` ULP) | `0.052786310325908636` (`0x1.b06cea90d7530p-5`) / `0.05278631032590864` (`0x1.b06cea90d7531p-5`, `1` ULP) |
| `F_MODO4` Etapa 2 congelada (Cat. 3) | `0.9759142808064123` (`0x1.f3ab095f869b0p-1`) | `0.9702464811472529` (`0x1.f0c425932c4dep-1`) | `0.9663477096285761` (`0x1.eec52082d6a67p-1`) |

**Divergências documentadas nos cabeçalhos originais dos catálogos em `d1babf1` (por que a linha de base oficial da Camada B é o recálculo integral e nunca o cabeçalho arredondado)**:

- Em todos os três catálogos, o campo `funcao_objetivo_F` do cabeçalho estava arredondado a `12` casas decimais, divergindo do `float64` integral da Etapa 2 congelada em `+4,123368 × 10⁻¹³` (`J = 1.000`), `+2,529088 × 10⁻¹³` (`J = 2.000`) e `-4,238832 × 10⁻¹³` (`J = 5.000`).
- Em `J = 5.000`, `pares_300_cv_pct` no cabeçalho estava arredondado para `0.0528` (divergência de `-1,368967 × 10⁻⁵` frente a `0.052786310325908636`) e `pct_pares_ge_13` (em pontos percentuais `0..100`) estava arredondado para `0.129634` (divergência de `-7,321464 × 10⁻⁸` frente a `0.12963392678535707%`, correspondente a `prop_pares_ge_13 = 16201/12497500`).
- Em `J = 1.000` e `J = 2.000`, os cabeçalhos originais não armazenavam `soma_covariancias_p2`, `pares_eq_14`, `pct_pares_ge_13`, `pares_300_cv_pct` nem `assinaturas_distintas` (e em `J = 1.000` tampouco `maior_sequencia_consecutiva`), todos agora recalculados integralmente a partir dos arrays canônicos `jogos`.

#### 5.4.3 Regras comparativas fechadas da Camada B e distinção obrigatória de veredictos

As regras abaixo foram pré-fixadas antes da extração dos valores históricos e ficam vinculadas aos valores exatos de [referencia_historica_d1babf1.json](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/especificacao_v2_v4/referencia_historica_d1babf1.json) na unidade canônica da Seção 5.1.3:

| Métrica comparada | `J = 1.000` (`LOTOFACIL_MODO4_J1000_CANONICA`) | `J = 2.000` (`LOTOFACIL_MODO4_J2000_CANONICA`) | `J = 5.000` (`LOTOFACIL_MODO4_J5000_CANONICA`) |
|---|---|---|---|
| `max_seq` (Cat. 1) | Melhoria estrita: `<= 4` (`< 15`) | Melhoria estrita: `<= 4` (`< 6`) | Melhoria estrita: `<= 4` (`< 6`) |
| `duplicatas` e `t = 1..4` (Cat. 1) | Não regressão exata: `0` e `12.650/12.650` | Não regressão exata: `0` e `12.650/12.650` | Não regressão exata: `0` e `12.650/12.650` |
| `SS_obs` (Cat. 1 em $5 \mid J$; JSON histórico: `14/1`, `30/1`, `0/1`) | Melhoria estrita: `0 < 14` | Melhoria estrita: `0 < 30` | Não regressão exata: `0 == 0` |
| `pares_14` (Cat. 1) | Piso absoluto com melhoria: `0 < 43` | Piso absoluto com melhoria: `0 < 117` | Não regressão exata: `0 == 0` |
| `cv300` via `cv300_quadrado` (Cat. 2) | Não regressão exata: `<= 311/375000` (Camada A `< 1/10000` já é estritamente menor) | Não regressão exata: `<= 13949/36750000` (Camada A `< 9/160000` já é estritamente menor) | Não regressão exata: `<= 16/57421875` (`<= 0.052786310325908636%`, mais estrito que Camada A) |
| `prop_pares_ge_13` canônico em `[0, 1]` (Cat. 2) | Não regressão exata: `<= 883/499500` (`<= 883` pares; legado JSON `pct <= 883/4995` = `0,176777%`; Camada A `< 14917/10000000` já é menor) | Não regressão exata: `<= 1613/999500` (`<= 3.226` pares; legado JSON `pct <= 1613/9995` = `0,161381%`; Camada A `< 14917/10000000` já é menor) | Não regressão exata: `<= 16201/12497500` (`<= 16.201` pares; legado JSON `pct <= 16201/124975` = `0,129634%`, mais estrito que Camada A) |
| `S_div` (Cat. 2) | Não regressão exata: `>= 988369611139/999000000000` (Camada A `>= 0,98945` já é maior) | Não regressão exata: `>= 569633391730667/575712000000000` (Camada A `>= 0,98948` já é maior) | Não regressão exata: `>= 11130797607660431/11247750000000000` (`>= 0.9896021522224828`, mais estrito que Camada A) |
| `cov_p2` (Cat. 2) | **Melhoria estrita exata**: `< -7143679801/1214180902` (`< -5.883538267842068`) | **Melhoria estrita exata**: `< -80799970367/4856723608` (`< -16.636724032206857`) | **Não regressão exata**: `<= -416718003993/2428361804` (`<= -171.60457857086274`) |
| `F_MODO4` (Cat. 3, Etapa 2 congelada) | Não regressão integral avaliada explicitamente: `>= 0.9759142808064123` (`0x1.f3ab095f869b0p-1`); delta sempre reportado | Não regressão integral avaliada explicitamente: `>= 0.9702464811472529` (`0x1.f0c425932c4dep-1`); delta sempre reportado | Não regressão integral avaliada explicitamente: `>= 0.9663477096285761` (`0x1.eec52082d6a67p-1`); delta sempre reportado |

Para `J = 500` e `J = 10.000`, a Camada B é **`N/A`** (sem catálogo histórico em `d1babf1`). Para `J = 1.000`, `2.000` e `5.000`, toda avaliação final aprovada na Camada A obrigatoriamente separa dois veredictos distintos:

1. **`APROVADO_V2_ABSOLUTO_SEM_REGRESSAO_HISTORICA`**: carteira aprovada `11/11` na Camada A **e** `100%` em todos os critérios individuais da Camada B.
2. **`APROVADO_V2_ABSOLUTO_COM_REGRESSAO_HISTORICA_DOCUMENTADA`**: carteira aprovada `11/11` na Camada A, porém com regressão em ao menos um indicador da Camada B (por exemplo, `cv300_quadrado`, `S_div`, `cov_p2` ou `F_MODO4` em `J = 5.000` devido ao custo estrutural de `max_seq <= 4`). Este veredicto **não autoriza substituição automática do catálogo homologado**, exigindo documentação integral dos deltas e deliberação expressa do responsável.

---

## 6. Condições Prévias para Selagem Formal da Especificação V2

Esta minuta somente poderá ser promovida a **Especificação Congelada V2 (`V4`)** após:

1. Aprovação técnica formal desta Revisão 8, da Revisão 4 de [DOSSIE_ESTUDO_IMPACTO_V4.md](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/estudo_v4/DOSSIE_ESTUDO_IMPACTO_V4.md) (inalterada) e da Revisão 8 de [MINUTA_CONTRATOS_P1_V4_E_P2_V4.md](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/especificacao_v2_v4/MINUTA_CONTRATOS_P1_V4_E_P2_V4.md) pelo revisor e pelo responsável pelo projeto.
2. Autorização expressa específica e independente para selagem da V2 (gerando `ESPECIFICACAO_CONGELADA_V2_V4.json` e manifesto `.sha256` dedicado em `scratch/escala_j10000/especificacao_v2_v4/`, mantendo a V1 selada `7/7`, o P1 histórico `3/3`, o Estudo V4 original, o extrator e o JSON históricos, os catálogos homologados, o repositório `d1babf1` e a API completamente intactos).
