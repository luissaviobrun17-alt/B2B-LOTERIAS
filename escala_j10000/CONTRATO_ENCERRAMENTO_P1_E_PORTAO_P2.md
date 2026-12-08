# Encerramento Formal do Portão P1 e Contrato Fechado do Portão P2 (J = 10.000)

- **Natureza deste documento:** encerramento documental do Portão P1 (com reconciliação contábil e de unidades) e especificação fechada do contrato do Portão P2. Não implementa código P2, não gera carteira `J = 10.000` e não altera os artefatos congelados de P1, os 7 artefatos selados da especificação, o repositório (`d1babf1`) nem a API de produção (`127.0.0.1:8000`).
- **Especificação congelada de referência (`7/7` intactos):** [ESPECIFICACAO_CONGELADA_PORTOES_J10000.json](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/ESPECIFICACAO_CONGELADA_PORTOES_J10000.json) (`SHA-256: 5325b8d2...`), verificada pelo instrumento [ESPECIFICACAO_CONGELADA_PORTOES_J10000.sha256](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/ESPECIFICACAO_CONGELADA_PORTOES_J10000.sha256).
- **Relatório congelado do Portão P1 (intocado):** [relatorio_portao_p1_j10000.json](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/piloto_j10000/relatorio_portao_p1_j10000.json) (`SHA-256: dc319c33...`).
- **Juiz oficial congelado (somente leitura):** [etapa2_funcao_objetivo.py](file:///C:/Users/Luis%20Brun/Desktop/GitHub/B2B%20LOTERIAS/lotofacil_modo4/etapa2_funcao_objetivo.py) (`SHA-256: bbdab3bc7efb25602cc118c6998e37eab1cc4e4d03d62210926ae2a908db484e`).

---

## Parte 1: Encerramento Formal do Portão P1 (`J <= 500`)

### 1.1. Reconciliação contábil explícita dos 6 blocos segregados (`1.200` trocas avaliadas)

Em [testar_portao_p1_j10000.py](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/piloto_j10000/testar_portao_p1_j10000.py), cada bloco avalia exatamente `200` trocas acopladas. Há sobreposição explícita entre `aceitas_brutas` e `revertidas_por_rollback`, sem duplicação de avaliações: as trocas revertidas no rollback controlado do passo 195 são exatamente o subconjunto das trocas aceitas entre o passo 180 (captura do snapshot de 30 itens) e o passo 194. Portanto, valem em todos os 6 blocos as duas identidades exatas:

$$\text{avaliadas} = \text{aceitas\_brutas} + \text{rejeitadas} = 200, \qquad \text{aceitas\_líquidas\_retidas} = \text{aceitas\_brutas} - \text{revertidas\_por\_rollback}.$$

| Bloco `(J, seed)` | Avaliadas | Aceitas brutas | Rejeitadas | Soma (Brutas + Rej.) | Revertidas (subconj. brutas) | Aceitas líquidas retidas | `max_div_F` vs Etapa 2 | `div_tripla` | Erros estado |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `J = 250`, `seed 101` | 200 | 123 | 77 | **200** | 10 | 113 | `2,22e-16` | `2,22e-16` | 0 |
| `J = 250`, `seed 202` | 200 | 127 | 73 | **200** | 9 | 118 | `2,22e-16` | `2,22e-16` | 0 |
| `J = 250`, `seed 303` | 200 | 120 | 80 | **200** | 10 | 110 | `2,22e-16` | `1,11e-16` | 0 |
| `J = 500`, `seed 101` | 200 | 127 | 73 | **200** | 10 | 117 | `3,33e-16` | `1,11e-16` | 0 |
| `J = 500`, `seed 202` | 200 | 130 | 70 | **200** | 10 | 120 | `2,22e-16` | `1,11e-16` | 0 |
| `J = 500`, `seed 303` | 200 | 130 | 70 | **200** | 10 | 120 | `2,22e-16` | `1,11e-16` | 0 |
| **Total (6 blocos)** | **1.200** | **757** | **443** | **1.200** | **59** | **698** | **`3,33e-16`** | **`2,22e-16`** | **0** |

### 1.2. Esclarecimento da unidade de memória (`GetProcessMemoryInfo`)

A Win32 API `psapi.GetProcessMemoryInfo` (`PROCESS_MEMORY_COUNTERS_EX`) retorna `WorkingSetSize`, `PeakWorkingSetSize`, `PrivateUsage` e `PagefileUsage` nativamente em **bytes** (inteiro de 64 bits `SIZE_T`). Como o código de P1 dividiu os bytes por $1024^2 = 1.048.576$, os valores registrados no relatório P1 correspondem a **MiB (mebibytes binários)**:
- Passagem `python` (`__debug__ = True`, `181,31 s`): pico `34,488 MiB` (`~36,164 MB` decimais).
- Passagem `python -O` (`__debug__ = False`, `192,118 s`): pico `34,129 MiB` (`~35,787 MB` decimais).

No Portão P2, a telemetria registrará explicitamente os três campos em paralelo (`bytes`, `mib` e `mb_decimal`) para eliminar qualquer ambiguidade de unidade.

### 1.3. Inventário congelado de custódia do Portão P1 (proibida edição em P2)

Os três artefatos abaixo permanecem congelados e imutáveis como prova histórica do Portão P1 (incluindo sua trava fail-closed `MAX_J_AUTORIZADO = 500`):

| Artefato P1 em `scratch/escala_j10000/piloto_j10000/` | SHA-256 congelado | AST `assert` |
|---|---|---:|
| [motor_ciclo2_j10000.py](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/piloto_j10000/motor_ciclo2_j10000.py) | `66df217b6a743e1548e8bcb39381336b03e760ca78d8e260ecfbaa7e5abf1116` | `0` |
| [testar_portao_p1_j10000.py](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/piloto_j10000/testar_portao_p1_j10000.py) | `14ce7a5b7bf368db47b2d74dda9ff334a65d16f4ecfa709f82d16c595b8a18dd` | `0` |
| [relatorio_portao_p1_j10000.json](file:///C:/Users/Luis%20Brun/.gemini/antigravity/brain/a8afbd56-47b7-4778-818d-70190aa1b9bc/scratch/escala_j10000/piloto_j10000/relatorio_portao_p1_j10000.json) | `dc319c33a492ff0058ac24e4db36b0c0215581416e8c3e3c6cec26b3bc0ff518` | |

**Veredito e limite epistemológico de P1:** o Portão P1 fica encerrado como **tecnicamente aprovado nas escalas `J = 250` e `J = 500`**, tendo comprovado guarda-corpo $O(1)$ (`max_div_F = 3,33e-16`), rollback de 30 itens, detecção de falhas injetadas, trava `J <= 500`, AST zero `assert` sob `python` e `python -O`, e determinismo inter-processos (`5/5` eixos). Ele **não demonstra** cumprimento de `M01` a `M11` em `J = 10.000`, superioridade sobre `J = 5.000` nem ganho de assertividade.

---

## Parte 2: Contrato Fechado do Portão P2 (Piloto Exploratório Isolado `J = 10.000`)

### 2.1. Separação arquitetural, rastreabilidade de código e prova de paridade algorítmica (sem contornar P1)

O Portão P2 será tratado como etapa completamente independente em diretório próprio: `scratch/escala_j10000/piloto_p2_j10000/`.
- **Proibição de contorno a P1:** o motor P1 (`motor_ciclo2_j10000.py`, trava `MAX_J_AUTORIZADO = 500`) **não será editado, nem subclasseado com mutação de constante, nem contornado**. Todos os 3 hashes congelados de P1 serão verificados antes e depois da execução de P2.
- **Módulo independente de P2 com rastreabilidade de código (`motor_ciclo2_p2_j10000.py`, versão `3.1.0-p2-exploratorio-j10000-unico`):**
  - Rastreabilidade explícita frente a `motor_ciclo2_j10000.py`: o runner P2 registrará o diff estrutural documentando que o núcleo algorítmico (geração construtiva Fase 1, invariante `pares_14 == 0`, estágios 2A/2B/2C, guarda-corpo preditivo $O(1)$ e snapshot de 30 itens) permanece idêntico, restringindo as diferenças exclusivamente às salvaguardas de escopo P2, aos checkpoints somente-auditoria e à telemetria de tempo e memória (`bytes`, `mib` e `mb_decimal`).
  - Trava fail-closed própria: `ESCALAS_PERMITIDAS_P2 = frozenset({250, 500, 10_000})`, onde `250` e `500` servem exclusivamente à prova pré-voo de paridade algorítmica contra P1 e `10.000` exige contrato explícito `autorizado_p2_j10000=True`, `semente == 2029` e `b_cand_total == 32`. Qualquer outra escala (`J = 501`, `J = 5.000`, `J = 10.001`), semente diferente de `2029` ou invocação com `autorizado_p2_j10000=False` dispara `RuntimeError("ESCOPO_BLOQUEADO_PORTAO_P2")`.
  - **Testes negativos pré-voo obrigatórios no runner P2 (`executar_piloto_p2_j10000.py`):** antes de gerar `J = 10.000`, confirmar rejeição fail-closed para `J = 10.000` com `autorizado_p2_j10000=False`, `J = 10.001`, `J = 5.000` e semente `!= 2029`.
  - **Prova pré-voo completa de paridade algorítmica P2 vs P1 (em `J = 250 / seed 101` e `J = 500 / seed 101`):** antes de iniciar `J = 10.000`, o runner P2 executa ambas as escalas certificadas tanto no motor P1 congelado quanto no motor P2 (sob mesma semente e `PYTHONHASHSEED`), exigindo igualdade reproduzível **integral** nos cinco elementos (não apenas no hash da carteira):
    1. Carteira canônica completa e `sha256_carteira` (`97a2bbdbd132d32ea21694d79ae7376d7331e276a172e99c36c22de2100162b1` em `J = 250` e `31774ce4af8a481f7ddb743df234b9db91c2fbd0ddcb08f6e1b746dd6269f11a` em `J = 500`);
    2. Métricas completas (`F_MODO4 = 0,9780894417177523` em `J = 250` e `0,9736440415443827` em `J = 500`, 6 componentes, `cov_p2`, `var_dep`, `cv300`, `pares_13` e `assinaturas_distintas`);
    3. Histórico completo de operações (`log_trocas_len = 20` / `32` e `sha256_log_trocas = 0d17bccc...` / `4a8a2599...`);
    4. Chave de desempate (`chave_desempate_sha256 = cdf0b097...` / `df3736e8...`);
    5. Estado final completo (recomputação independente das 25 estruturas mutáveis com `0` erros e igualdade de `sha256_estado_completo()` de 30 itens entre motor P1 e motor P2).
    Qualquer divergência bloqueia imediatamente a execução de `J = 10.000`. A equivalência matemática em `J = 10.000` continua sendo comprovada separadamente pela tripla validação integral contra `etapa2_funcao_objetivo.py` congelada (`<= 1e-12`), nunca presumida a partir de `J = 250` ou `J = 500`.

### 2.2. Escopo operacional, fundamentação dos limites de tempo e política de checkpoints

- **Configuração única autorizada:** `J = 10.000`, 1 semente única (`seed = 2029`), `B32` (`b_cand_total = 32`, `frac_par_balanceado = 0,65`, pesos auxiliares `0,45 / 0,35 / 0,15 / 0,05`).
- **Invariante `pares_14 == 0` absoluto:** validado contra toda a carteira atual em cada passo $k = 1..10.000$ (reamostragem balanceada `128` + uniforme em $V_6$ `128`; esgotamento dispara `ABORTADO_SEM_CANDIDATO_N14_ZERO` sem relaxamento) e conferido após cada inclusão e cada troca.
- **Fase 2 em `J = 10.000`:**
  - `2A`: leva `SS_obs` exatamente a `0,0` ($u_d = 6.000$) sob `d_h14 == 0`; falha aborta como `REPROVADO_M04_POS_2A`.
  - `2B`: acionada somente se `cv300_pos_2a > 0,20%` (`max_tentativas_2b = 140.000`, `max_verif_exatas_2b = 6.500`), preservando `SS_obs = 0` e `pares_14 = 0`.
  - `2C`: `max_tentativas_2c = 100.000`, `max_verif_exatas_2c = 7.500`, guarda-corpo preditivo $O(1)$ em `F_MODO4 >= 0,9650 + 1e-12`, validação integral imediata na zona de fronteira `[0,9650, 0,9651)` e snapshot integral de **30 itens** a cada `K = 50` trocas com rollback atômico, truncamento exato de `log_trocas` e trava irreversível `fase2c_encerrada_por_rollback = True`.
- **Checkpoints estritamente somente-auditoria (proibida retomada):**
  - Checkpoints gravados a cada `1.000` jogos em `scratch/escala_j10000/piloto_p2_j10000/checkpoints/checkpoint_fase1_k{1000..10000}.json` contêm exclusivamente estatísticas diagnósticas, tempos por bloco/operação e leituras de memória para auditoria. **Não permitem retomada** de uma execução interrompida; toda execução válida inicia do zero em processo limpo. A proibição de retomada após rollback na Fase 2C permanece igualmente absoluta.
- **Fundamentação quantitativa dos limites de tempo (derivados dos benchmarks reais de `J = 5.000`):**

| Etapa (`B32`, processo limpo Windows / `Python 3.12.10`) | Medido em `J = 5.000` (5 sementes) | Complexidade / fator | Projeção esperada `J = 10.000` | Limite P2 | Margem de segurança |
|---|---:|---|---:|---:|---:|
| Fase 1 construtiva (`B32`) | `35,55 s` (máx. `40,94 s`, `11,2 M popc/s`) | $O(B \cdot J^2)$ (`4,0x`) | `142 s` a `175 s` | **`480 s`** | `2,7x` a `3,4x` |
| Fase 2A + 2B | `~0,2 s` (até `~6 s` se 2B ativa) | $O(J)$ por troca (`2,0x`) | `~0,5 s` a `25 s` | **`120 s`** | `> 4,8x` |
| Fase 2C (`7.500` verif. exatas) | `12,35 s` (máx. `15,37 s`) | $O(J)$ por verif. (`2,0x`) | `25 s` a `35 s` | **`180 s`** | `> 5,1x` |
| Tripla validação (`etapa2` + `Fraction`) | `6,30 s` (`4,65 s` + `1,64 s`) | $O(J^2)$ (`4,0x`) | `25 s` a `36 s` | **`120 s`** | `> 3,3x` |
| **Passagem completa (`1` processo)** | **`55,9 s`** | | **`198 s` a `275 s`** (`3,3` a `4,6 min`) | **`900 s`** | **`3,3x` a `4,5x`** |
| **Matriz completa de 3 passagens** | | `3 x passagem` | `~10` a `14 min` | **`3.000 s`** | `> 3,5x` |

  - **Comportamento obrigatório ao atingir qualquer limite de tempo:** interrupção segura imediata, gravação do último checkpoint e telemetria completa acumulada, e classificação obrigatória como **`EXECUCAO_INCONCLUSIVA_POR_TEMPO`** (jamais aprovação parcial, e sem retomada por checkpoint).
- **Telemetria e limites de memória:** `GetProcessMemoryInfo` (`tracemalloc` desligado) reportada em `bytes`, `mib` e `mb_decimal` em 6 marcos (`baseline`, `pos_fase1`, `pos_2a`, `pos_2b`, `pos_2c`, `pos_tripla_validacao`) e nos checkpoints; alerta diagnóstico `> 150 MiB`; **kill-switch de emergência `> 512 MiB`** (classificando como `EXECUCAO_INCONCLUSIVA_POR_MEMORIA`).

### 2.3. Matriz explícita de execução: separação entre determinismo inter-processos e paridade entre modos

Para distinguir rigorosamente **determinismo inter-processos** de **paridade entre modos de execução (`python` vs `python -O`)**, o Portão P2 executará uma matriz fechada de **3 processos limpos e independentes** para `J = 10.000` (`B32 / seed 2029`):

| ID da passagem | Modo Python | `__debug__` | `PYTHONHASHSEED` | Papel específico na matriz de prova |
|---|---|---:|---:|---|
| `P2-A` | `python` | `True` | `1` | Passagem principal de referência |
| `P2-B` | `python` | `True` | `42` | **Determinismo inter-processos (`P2-A` vs `P2-B`)**: mesmo modo `python`, variando exclusivamente `PYTHONHASHSEED` |
| `P2-C` | `python -O` | `False` | `1` | **Paridade entre modos (`P2-A` vs `P2-C`)**: mesmo `PYTHONHASHSEED = 1`, variando exclusivamente `python` vs `python -O` |

- **Critério obrigatório em `M11`:** igualdade bit a bit nos **5 eixos** tanto em `P2-A == P2-B` (determinismo inter-processos) quanto em `P2-A == P2-C` (paridade entre modos, e consequentemente `P2-B == P2-C`):
  1. Carteira canônica completa (`10.000` jogos ordenados);
  2. `SHA-256` canônico da carteira;
  3. Métricas completas sem arredondamento (`F_MODO4`, 6 componentes, `cov_p2`, `Var_dep`, `cv300`, `pares_13`, `assinaturas_distintas`);
  4. Comprimento e `SHA-256` do histórico completo de trocas (`log_trocas`);
  5. `chave_desempate_sha256` idêntica.
- **Conformidade AST:** `0` instruções `assert` verificadas via `ast.walk` em `motor_ciclo2_p2_j10000.py` e `executar_piloto_p2_j10000.py`.

### 2.4. Critério decisório central: avaliação matemática segregada e sem arredondamento

O relatório final do Portão P2 apresentará **seis blocos estritamente separados**, sempre reportando métricas integrais em `float64` e `Fraction` sem arredondamento antes de qualquer decisão booleana:

1. **Bloco 1 (Critérios obrigatórios `M01` a `M11`):** tabela individual com valor observado integral, limiar exigido, margem exata e veredito booleano para cada um dos 11 portões (`M01` a `M11`), incluindo `S_div >= 0,9895` (`Fraction >= 1979/2000`) com margem em `>= 12` casas e tripla validação `<= 1e-12` contra `etapa2_funcao_objetivo.py` congelada e validador independente `Fraction`. **Qualquer falha em um único critério `M01` a `M11` reprova a carteira, mesmo que `F_MODO4` seja elevado.**
2. **Bloco 2 (Objetivos de excelência `E01` a `E04`):** registro diagnóstico não bloqueante (`cv300 < 0,10%`, `pct_pares_ge_13 <= 0,135%`, `cov_p2 <= -320,0`, `assinaturas_distintas >= 300`).
3. **Bloco 3 (Comparação contra referência hipergeométrica $H(25, 15, 15)$ em `J = 10.000`):** contraste direto em `cov_p2` (`vs 0`), `Var_dep` (`vs 946,7659`), razão `Var_dep / Var_ind` (`vs 1,0`), `S_prob` (`vs 0,98673331`), `S_div` (`vs 0,989481808237`) e `pct_pares_ge_13` (`vs 0,14917%`).
4. **Bloco 4 (Comparação contra `J = 5.000`, mesma configuração `B32 / seed 2029`):** contraste objetivo métrica a métrica (`F_MODO4`, 6 componentes, `cv300`, `cov_p2`, `Var_dep / Var_ind`, `cota_dawson_sankoff`, `pct_pares_ge_13`, `assinaturas_distintas`, tempo e memória), respondendo com evidência verificável onde `J = 10.000` melhora a qualidade combinatória/probabilística e onde sofre compressão de escala.
5. **Bloco 5 (Métricas integrais sem arredondamento):** dump completo em `float64` integral (`repr`) e frações exatas `Fraction` (`S_div`, `cov_p2`, `Var_dep`, `S_prob`).
6. **Bloco 6 (Matriz de processos independentes):** saída individual de `P2-A`, `P2-B` e `P2-C`, comparação bit a bit `P2-A vs P2-B` (determinismo inter-processos) e `P2-A vs P2-C` (paridade `python` vs `python -O`).

### 2.5. Fronteiras invioláveis de custódia e efeito do encerramento de P2

- **Custódia verificada antes e depois de P2:** integridade inalterada de `etapa2_funcao_objetivo.py` (`bbdab3bc...`), dos 3 arquivos congelados de P1 (`66df217b...`, `14ce7a5b...`, `dc319c33...`) e dos `7/7` artefatos selados da especificação congelada (`--verificar`).
- **Proibições absolutas durante P2:** nenhuma escrita fora de `scratch/escala_j10000/piloto_p2_j10000/`, nenhuma alteração no repositório (`d1babf1`), nenhum commit ou push, nenhuma instalação no catálogo oficial e nenhuma alteração ou reinicialização na API `127.0.0.1:8000` / flag `LOTOFACIL_MODO4_ATIVO`.
- **Efeito limitado de um eventual `APROVADO_EXPLORATORIO` (`11/11`):** não homologa `J = 10.000` para o catálogo oficial; fornece exclusivamente evidência matemática reproduzível para decidir, em portão futuro independente, sobre eventual bateria confirmatória multi-semente sob a Regra A. Qualquer falha em `M01` a `M11` classifica o piloto como **`REPROVADO`**, bloqueando avanço sem revisão de causa raiz.
