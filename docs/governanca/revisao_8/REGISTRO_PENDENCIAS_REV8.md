# Registro Consolidado de Pendências da Revisão 8 (`R8-1` a `R8-8`)

> **STATUS: REGISTRO DOCUMENTAL EM ANDAMENTO (REVISÃO 8 NÃO CONSOLIDADA E ESPECIFICAÇÃO V2 NÃO SELADA).**
> Este registro preserva integralmente todas as pendências técnicas e de rastreabilidade identificadas durante a revisão externa cruzada da Especificação V2 (Revisão 8, Partes 1 a 3) e dos Contratos `P1-V4` / `P2-V4` (Revisão 8, Partes 1 e 2 de 7). Nenhuma dessas pendências foi ainda aplicada às minutas congeladas; todas permanecem pendentes de consolidação final após o encerramento da revisão das Partes 3 a 7. O presente arquivamento é estritamente documental e não representa aprovação técnica, selagem da V2, autorização de execução ou homologação de carteiras.

---

## Quadro Resumo das Pendências (`R8-1` a `R8-8`)

| ID | Documento alvo | Seção / Linhas | Origem na revisão | Classificação | Situação |
|---|---|---|---|---|---|
| `R8-1` | `MINUTA_ESPECIFICACAO_V2_V4_MULTIESCALA.md` | Seção `5.3`, linha `205` | Especificação V2 Rev8, Parte 3 de 3 | Rastreabilidade matemática (esclarecida conceitualmente; ajuste redacional pendente) | Pendente de consolidação final |
| `R8-2` | `MINUTA_ESPECIFICACAO_V2_V4_MULTIESCALA.md` | Seção `5.3`, linhas `220` a `229` | Especificação V2 Rev8, Parte 3 de 3 | Rastreabilidade numérica dos intermediários de `M08` | Pendente de consolidação final |
| `R8-3` | `MINUTA_CONTRATOS_P1_V4_E_P2_V4.md` | Seção `1.2.1` item `3` (linhas `39` a `43`) e Seção `2.2` item `4` (linha `151`) | Contratos Rev8, Parte 1 de 7 | **Ajuste técnico obrigatório (`M10` / `AUDITOR_3`)** | Pendente de consolidação final |
| `R8-4` | `MINUTA_CONTRATOS_P1_V4_E_P2_V4.md` | Seção `2.2.1`, itens `#29` e `#30` (linhas `204` e `205`) | Contratos Rev8, Parte 2 de 7 | Precisão contratual de validação de snapshot | Pendente de consolidação final |
| `R8-5` | `MINUTA_CONTRATOS_P1_V4_E_P2_V4.md` | Seção `2.2.1`, protocolo de rollback Etapa `1` (linha `209`) | Contratos Rev8, Parte 2 de 7 | Precisão contratual de coerência temporal e atomicidade | Pendente de consolidação final |
| `R8-6` | `MINUTA_CONTRATOS_P1_V4_E_P2_V4.md` | Seção `2.2.1`, protocolo de rollback Etapa `1` (linha `209`) | Contratos Rev8, Parte 2 de 7 | Precisão redacional de falha na preparação | Pendente de consolidação final |
| `R8-7` | `MINUTA_CONTRATOS_P1_V4_E_P2_V4.md` | Seção `2.2.1`, bateria pós-rollback `9/9` (linhas `211` a `219`) | Contratos Rev8, Parte 2 de 7 | Precisão contratual entre verificação funcional e igualdade binária | Pendente de consolidação final |
| `R8-8` | `MINUTA_CONTRATOS_P1_V4_E_P2_V4.md` | Seção `3.2`, paridade `P2-V4` vs `P1-V4`, saída `2` (linha `249`) | Contratos Rev8, Parte 2 de 7 | Precisão contratual de comparação binária de floats | Pendente de consolidação final |

---

## Detalhamento Técnico Integral por Pendência

### `R8-1`: Definição explícita do benchmark `S_div(H, J)` e condicionamento `E_medio = 0`

- **Documento e localização**: `MINUTA_ESPECIFICACAO_V2_V4_MULTIESCALA.md`, Seção `5.3`, linha `205`.
- **Origem**: parecer da Parte 3 de 3 da Especificação V2 Rev8 e esclarecimento subsequente validado pelo revisor externo.
- **Conteúdo técnico integral**:
  1. Na implementação congelada `lotofacil_modo4/etapa2_funcao_objetivo.py` (`VERSAO 2.1.0-etapa2-ressalvas`, linhas `1140` a `1193`), tem-se `excesso_medio = max(0.0, (soma_inter - s_i_min) / (s_i_max - s_i_min))` e, para $5 \mid J$, pela identidade de Fubini de ordem `1`, $S_I - S_{I,\min} = \frac{1}{2}\mathrm{SS}_1$. Assim, `E_medio = 0` ocorre se, e somente se, $\mathrm{SS}_1 = 0$ (`M04`), condição que força $\bar{I} = I_{\min}(J) = 9 - \frac{6}{J - 1}$.
  2. Em sorteio aleatório irrestrito de bilhetes em $\binom{25}{15}$, a interseção média esperada é `9`, superior a $I_{\min}(J)$, resultando em $E_{\mathrm{medio}}(H) = \frac{3J}{3J^2} = \frac{1}{J} > 0$ (penalidade adicional de $-\frac{1}{2J}$ em $S_{\mathrm{div}}$).
  3. Os valores de $S_{\mathrm{div}}(H, J)$ apresentados na Seção `5.3` correspondem especificamente ao **escore analítico de referência plug-in** (funcional híbrido condicionado a `M04`), calculado aplicando as probabilidades hipergeométricas $h_c = \mathbb{P}(H(25, 15, 15) = c)$ na parcela de cauda $E_{\mathrm{pico}}$ e impondo `E_medio = 0` pelo condicionamento à restrição `M04` ($\mathrm{SS}_1 = 0$), com clipping inativo por pertencer a `(0, 1)`:
     $$S_{\mathrm{div}}(H, J) \triangleq 1 - \frac{1}{2}\sum_{c=9}^{15} h_c \left(\frac{c - I_{\min}(J)}{15 - I_{\min}(J)}\right)^2.$$
  4. A versão consolidada da Especificação V2 deve distinguir explicitamente essas três grandezas (o `E_medio` de uma carteira concreta, o escore plug-in condicionado a `M04` e a esperança do escore de uma carteira aleatória irrestrita), mantendo intocada a fórmula congelada da Etapa 2 e registrando que `M09a` não depende do benchmark para seus pisos normativos.

### `R8-2`: Rastreabilidade numérica exata dos intermediários de `A_min_suf(J)` e `A_min_nec_ref(J)`

- **Documento e localização**: `MINUTA_ESPECIFICACAO_V2_V4_MULTIESCALA.md`, Seção `5.3`, linhas `220` a `229`.
- **Origem**: parecer da Parte 3 de 3 da Especificação V2 Rev8 e validação subsequente da derivação por função teto ($\lceil \cdot \rceil$) com passo $\Delta_A(J) = \frac{0{,}03}{J}$.
- **Conteúdo técnico integral**:
  1. Os dez resultados inteiros das cinco escalas (`A_min_suf`: `227`, `250`, `264`, `238`, `139`; `A_min_nec_ref`: `218`, `241`, `253`, `224`, `119`) decorrem da aplicação da função teto inteiro sobre a diferença frente a $F_{\min}(J)$ dividida por $\Delta_A(J) = \frac{0{,}03}{J}$.
  2. Para fechamento integral da rastreabilidade na consolidação, apresentar os valores de entrada e intermediários ($S_{\mathrm{prob},0}(J)$, $S_{\mathrm{prob}}^{\max}(J)$, $S_{\mathrm{div}}(H, J)$, $F_{\mathrm{base}}(J)$ e $F_{\mathrm{sem\_A,ref}}(J)$) em representação exata (frações racionais `Fraction` ou valores binários `float.hex()` acompanhados de suas origens exatas), sem depender exclusivamente dos decimais arredondados de apresentação, preservando a distinção de que `A_min_suf` é limite suficiente condicional e `A_min_nec_ref` depende de hipótese convencional de engenharia sobre `S_div` (não sendo limite necessário universal).

### `R8-3`: Política `fail-closed` de origem física do `AUDITOR_3` para extensões oficiais em `DLLs` (`M10`)

- **Documento e localização**: `MINUTA_CONTRATOS_P1_V4_E_P2_V4.md`, Seção `1.2.1` item `3` (linhas `39` a `43`) e referência resumida na Seção `2.2` item `4` (linha `151`).
- **Origem**: parecer da Parte 1 de 7 dos Contratos Rev8 (incompatibilidade técnica relevante identificada pelo revisor externo) e confirmação na Parte 2 de 7.
- **Conteúdo técnico integral**:
  1. No ambiente executável de referência Windows / `CPython 3.12.10`, módulos legítimos da biblioteca padrão podem ser extensões compiladas carregadas do diretório oficial `DLLs` (sob `sys.base_prefix` / `sys.base_exec_prefix`, ex.: `_hashlib`, requerida por `hashlib` para os cálculos `SHA-256` exigidos pelo contrato), fora de `sysconfig.get_paths()["stdlib"]` e `sysconfig.get_paths()["platstdlib"]`. A redação atual cria risco de falso positivo determinístico sobre o próprio auditor legítimo.
  2. A correção obrigatória deve manter política estritamente `fail-closed` e exigir cumulativamente:
     - resolução da origem física por `os.path.realpath(__spec__.origin)`;
     - localização estrita em diretório oficial verificável da instalação de referência `CPython 3.12.10`, incluindo o diretório oficial `DLLs` obtido por configuração verificável do ambiente, sem autorização genérica para qualquer arquivo presente nesse diretório;
     - validação conjunta de nome do módulo pertencente a `sys.stdlib_module_names`, origem física e classificação;
     - rejeição absoluta de origens em `site-packages`, `scratch/`, `B2B LOTERIAS` ou quaisquer diretórios não autorizados, mantendo falha imediata (`REPROVADO_TECNICAMENTE`, Prioridade `1`) quando a origem não puder ser resolvida ou classificada;
     - registro explícito no relatório de auditoria da classificação e da origem física de cada extensão admitida no inventário de `sys.modules`;
     - declaração explícita de separação entre `M11` e `M10`: o registro das duas dependências externas congeladas no manifesto geral (`M11`) jamais autoriza sua importação pelo `AUDITOR_3`.

### `R8-4`: Validação hexadecimal canônica `SHA-256`, limites `uint32` e estado `MT19937` nos campos `#29` e `#30`

- **Documento e localização**: `MINUTA_CONTRATOS_P1_V4_E_P2_V4.md`, Seção `2.2.1`, itens `#29` (`estado_log_trocas`) e `#30` (`estado_desempate_e_prng_forense`), linhas `204` e `205`.
- **Origem**: parecer da Parte 2 de 7 dos Contratos Rev8 (item `2.2`).
- **Conteúdo técnico integral**:
  1. Não basta exigir codificabilidade em ASCII para os campos de hash em `#29` e `#30`; deve ser acrescentada validação explícita de formato hexadecimal canônico (`64` caracteres exatos pertencentes ao conjunto `[0-9a-f]`) para:
     - `sha256_log_trocas`: exatamente `64` caracteres `[0-9a-f]`;
     - `chave_desempate_sha256`: exatamente `64` caracteres `[0-9a-f]`;
     - `prng_state_sha256_forense`: exatamente `64` caracteres `[0-9a-f]`.
  2. Validar explicitamente que `len_log` e `passo` residam dentro dos limites representáveis pelos respectivos campos binários `uint32` (`0 <= val < 2^32`).
  3. Validar explicitamente que a versão (`ver`) e o comprimento do vetor de palavras (`len(w)`) do estado interno do PRNG `MT19937` sejam coerentes com a representação especificada no ambiente de referência (`ver == 3`, `len(w) == 625` no `CPython 3.12.10`, com palavras `uint32` e índice válido).

### `R8-5`: Captura atômica do prefixo do log e validação contra `#29` antes do commit

- **Documento e localização**: `MINUTA_CONTRATOS_P1_V4_E_P2_V4.md`, Seção `2.2.1`, protocolo de rollback Etapa `1`, linha `209`.
- **Origem**: parecer da Parte 2 de 7 dos Contratos Rev8 (item `2.1` e seção `3`).
- **Conteúdo técnico integral**:
  1. O campo `#29` armazena apenas o comprimento (`len_log`) e o `SHA-256` do log, enquanto a redação atual obtém posteriormente o prefixo por fatiamento `novo_log = self.log_trocas[:L_snap]`, o que por si só não demonstra indivisibilidade temporal caso o log possa ser alterado entre a captura do snapshot e a preparação do rollback.
  2. A especificação deve definir explicitamente o mecanismo que garante a indivisibilidade temporal entre o snapshot de referência e o prefixo do log (por exemplo, captura sob bloqueio transacional em fronteira sequencial, versão monotônica do estado ou cópia imutável do prefixo capturada juntamente com os demais `29` itens do snapshot).
  3. Na Etapa `1` (preparação isolada fora de `self.*`), o prefixo a restaurar deve ser obrigatoriamente validado contra o comprimento (`L_snap`) e contra o hash `SHA-256` registrados em `#29` **antes** de qualquer commit em `self.*`, disparando falha `fail-closed` diante de qualquer divergência.

### `R8-6`: Distinção entre ausência de mutação parcial dos dados e alteração deliberada das flags de segurança

- **Documento e localização**: `MINUTA_CONTRATOS_P1_V4_E_P2_V4.md`, Seção `2.2.1`, protocolo de rollback Etapa `1`, linha `209`.
- **Origem**: parecer da Parte 2 de 7 dos Contratos Rev8 (item `2.3`).
- **Conteúdo técnico integral**:
  1. A Etapa `1` declara que nenhum atributo vivo é modificado parcialmente em caso de exceção na preparação, mas determina simultaneamente a gravação de `self.estado_valido = False` e `self.rollback_falhou = True`.
  2. Embora essas flags sejam controles de segurança necessários para impedir uso de estado potencialmente inconsistente, a redação deve distinguir explicitamente: (a) a ausência de alteração parcial nas estruturas de dados da carteira e nas métricas vivas; e (b) a alteração deliberada das flags de controle de segurança (`estado_valido = False`, `rollback_falhou = True`) para invalidar o motor em modo `fail-closed`, eliminando contradição literal no texto contratual.

### `R8-7`: Separação entre tolerância funcional `1e-12` em `F` e igualdade binária do hash integral (`9/9`)

- **Documento e localização**: `MINUTA_CONTRATOS_P1_V4_E_P2_V4.md`, Seção `2.2.1`, bateria pós-rollback `9/9`, linhas `211` a `219`.
- **Origem**: parecer da Parte 2 de 7 dos Contratos Rev8 (seção `3`).
- **Conteúdo técnico integral**:
  1. Explicitar que a tolerância absoluta `1e-12` prevista na verificação `F_igual_snapshot_1e12` (item `8` da bateria `9/9`) aplica-se exclusivamente à verificação funcional da recomputação de `F_MODO4`.
  2. Registrar de forma expressa que essa tolerância funcional **não substitui nem relaxa** a exigência de igualdade binária bit a bit verificada pelo item `1` (`hash_integral_30_itens_igual`), que incorpora a representação IEEE-754 `<d` exata de `#26 F_snapshot` e todos os `30` itens canônicos do snapshot.

### `R8-8`: Comparação de paridade de métricas flutuantes por representação binária efetiva IEEE-754

- **Documento e localização**: `MINUTA_CONTRATOS_P1_V4_E_P2_V4.md`, Seção `3.2`, paridade algorítmica prévia `P2-V4` versus `P1-V4`, saída obrigatória `2`, linha `249`.
- **Origem**: parecer da Parte 2 de 7 dos Contratos Rev8 (seção `5`).
- **Conteúdo técnico integral**:
  1. Na verificação prévia de paridade bit a bit em `J = 250` e `J = 500` entre `P2-V4` e `P1-V4` (onde a tolerância `1e-12` é inaplicável), explicitar que a igualdade das métricas em ponto flutuante listadas na saída `2` é aferida sobre suas **representações binárias efetivas IEEE-754** (`float.hex()` / empacotamento `<d`), nunca sobre representações decimais arredondadas para exibição.
  2. Manter expresso que o atendimento da paridade é pré-requisito técnico para iniciar `J = 10.000` e não se confunde com aprovação do piloto.
