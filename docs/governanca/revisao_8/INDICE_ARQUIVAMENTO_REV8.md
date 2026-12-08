# Índice de Custódia e Arquivamento Documental da Revisão 8

> **STATUS GLOBAL: DOCUMENTAÇÃO RECEBIDA E EM REVISÃO / MINUTAS NÃO SELADAS.**
> Este arquivamento tem natureza exclusivamente documental e de custódia histórica no GitHub. Ele **não** representa aprovação técnica final da Revisão 8, **não** constitui selagem formal da Especificação V2, **não** autoriza implementação ou execução de `P1-V4`, `P2-V4` ou da Trilha Comparativa Multi-Escala e **não** homologa qualquer carteira.

---

## 1. Identificação e Origem do Arquivamento

| Campo | Valor verificado |
|---|---|
| Projeto | `B2B LOTERIAS` (Lotofácil MODO 4 multi-escala, Especificação V2 sob invariante `V4` / `max_seq <= 4`) |
| Repositório remoto (`origin`) | `https://github.com/luissaviobrun17-alt/B2B-LOTERIAS.git` |
| Branch de origem (preservada intocada) | `feat/lotofacil-modo4-catalogo-j5000-rev5` |
| Commit base (`HEAD` de origem) | `d1babf16e6bea3aa31fdf5e2d8f9e5be20f5d039` (`d1babf1`) |
| Branch documental independente | `docs/arquivo-revisao8` |
| Diretório de arquivamento | `docs/governanca/revisao_8/` |
| Método de isolamento | `git worktree` temporário isolado em `scratch/` (árvore principal de `B2B LOTERIAS` sem troca de branch e sem escrita) |
| Data do arquivamento inicial | `2026-12-08` |
| Tag ou release de homologação | Nenhuma criada |

---

## 2. Inventário Integral dos Documentos Arquivados

Todos os três documentos fonte foram copiados bit a bit a partir dos artefatos persistidos em `scratch/escala_j10000/` (finais de linha `LF` puros, `0` `CRLF`), garantindo conferência direta de `SHA-256` tanto no sistema de arquivos quanto nos blobs Git:

| Arquivo em `docs/governanca/revisao_8/` | Versão / Papel | Tamanho (bytes) | Linhas | `SHA-256` completo (`64` hex) | Estado documental |
|---|---|---:|---:|---|---|
| `MINUTA_ESPECIFICACAO_V2_V4_MULTIESCALA.md` | Revisão 8 (Especificação V2 multi-escala) | `57.532` | `304` | `276f6f4b6367dade8fe709e957e9b557bc372060b93975f2c85dc91fa95db547` | Minuta não selada; Partes `1` a `3` revisadas (`R8-1` e `R8-2` pendentes) |
| `MINUTA_CONTRATOS_P1_V4_E_P2_V4.md` | Revisão 8 (Contratos `P1-V4`, `P2-V4` e Trilha) | `152.411` | `606` | `ec14a857f7d11fd05348cabb7c50fab7b84c5c05e8e418ea3d9873bb4f70ceb5` | Minuta não selada; Partes `1` e `2` revisadas (`R8-3` a `R8-8` pendentes); Parte `3` (`L291..L338`) em revisão externa; Partes `4` a `7` pendentes de envio sequencial |
| `DOSSIE_ESTUDO_IMPACTO_V4.md` | Revisão 4 (Dossiê combinatório `V4`, imutável) | `37.412` | `277` | `112ccf571d0e16fb7a45201b07ca7bc4160a7f72d2fb278a5de83d0fce35f41e` | Base imutável preservada sem alteração |
| `REGISTRO_PENDENCIAS_REV8.md` | Registro consolidado de `R8-1` a `R8-8` | `14.185` | `101` | `87447625a1a0107ed1e8c4abc5d49a4b74428298bf19d42030e10ac8dbfa3e7c` | Em andamento; será atualizado na mesma branch a cada novo parecer das Partes `3` a `7` |
| `INDICE_ARQUIVAMENTO_REV8.md` | Índice de custódia e mapa da Revisão 8 | Registrado na auditoria do commit | Registrado na auditoria do commit | Registrado na auditoria externa do commit (sem autorreferência circular) | Em andamento; atualizado junto a `REGISTRO_PENDENCIAS_REV8.md` |

---

## 3. Mapa de Andamento da Revisão Externa Cruzada

| Documento | Bloco de revisão | Intervalo de linhas | Tamanho do recorte | Escopo principal | Situação atual | Pendências registradas |
|---|---|---|---:|---|---|---|
| `MINUTA_ESPECIFICACAO_V2_V4_MULTIESCALA.md` | Parte `1` de `3` | `1` a `109` | `18.201` bytes | Governança, separação V1/V2, invariantes `V4` e politopo contínuo | Revisada (favorável) | Nenhuma |
| `MINUTA_ESPECIFICACAO_V2_V4_MULTIESCALA.md` | Parte `2` de `3` | `110` a `192` | `18.301` bytes | Matriz `M01` a `M11`, `M09a`/`M09b`, `M08` exato e `E01` a `E04` | Revisada (favorável) | Nenhuma |
| `MINUTA_ESPECIFICACAO_V2_V4_MULTIESCALA.md` | Parte `3` de `3` | `193` a `304` | `21.030` bytes | Decomposição `M08`, benchmark `S_div(H, J)`, Camada B histórica e condições de selagem | Revisada (favorável após esclarecimento de `E_medio` e `A_min`) | `R8-1`, `R8-2` |
| `MINUTA_CONTRATOS_P1_V4_E_P2_V4.md` | Parte `1` de `7` | `1` a `149` | `28.064` bytes | Isolamento, `M10` (`AUDITOR_3`), `M11`, `P1-V4` itens `1` a `3` e `20` quadras raras | Revisada (ressalva técnica `M10`) | `R8-3` |
| `MINUTA_CONTRATOS_P1_V4_E_P2_V4.md` | Parte `2` de `7` | `150` a `290` | `27.285` bytes | `P1-V4` itens `4` a `7`, snapshot `30` itens, rollback `9/9`, paridade `3.2` e núcleo espectral `53` graus | Revisada (favorável com precisões de snapshot/rollback/paridade) | `R8-4`, `R8-5`, `R8-6`, `R8-7`, `R8-8` |
| `MINUTA_CONTRATOS_P1_V4_E_P2_V4.md` | **Parte `3` de `7`** | **`291` a `338`** | **`21.253` bytes** | Três configurações experimentais (`ESTR_ESPECTRAL`, `ESTR_GS_PURO`, `ESTR_GS_HIBRIDA`), ciclo de vida dos `3` PRNGs (`seed(..., version=2)`), ordenações canônicas, Etapas `1A`, `1B`, `1C` e `1D`, regras de `vistos_mask` e `jogos_set`, Fallbacks `1`, `2` e `3` e construção/ordenação/hash de `V_dom` | **Arquivada integralmente no documento completo; em revisão externa** | Aguardando parecer |
| `MINUTA_CONTRATOS_P1_V4_E_P2_V4.md` | Parte `4` de `7` | `339` a `440` | `23.484` bytes | Etapa `1E` (`NORM_1E_V2_V4_REV1`) e Fases `2A`/`2B`/`2C` (`delta_ss_ab`, `cj`, desempate) | Arquivada integralmente no documento completo; retida até retorno da Parte `3` | Pendente de envio |
| `MINUTA_CONTRATOS_P1_V4_E_P2_V4.md` | Parte `5` de `7` | `441` a `492` | `19.853` bytes | Fases `2A-GS`/`2B-GS`/`2C-GS`, telemetria, `M08`/`M09` composto, determinismo e taxonomia | Arquivada integralmente no documento completo; retida até retorno da Parte `4` | Pendente de envio |
| `MINUTA_CONTRATOS_P1_V4_E_P2_V4.md` | Parte `6` de `7` | `493` a `539` | `16.526` bytes | Seção `3.5.1` (`D_comb` em `Fraction`, progresso `10%`, pareamento `B -> 2B` e `Delta_orc`) | Arquivada integralmente no documento completo; retida até retorno da Parte `5` | Pendente de envio |
| `MINUTA_CONTRATOS_P1_V4_E_P2_V4.md` | Parte `7` de `7` | `540` a `606` | `15.946` bytes | Seção `4` completa (`4.1` a `4.5`, reconciliação `J = 500` e Trilha Multi-Escala) | Arquivada integralmente no documento completo; retida até retorno da Parte `6` | Pendente de envio |

---

## 4. Pendências Pendentes de Consolidação Final

As oito pendências registradas até o momento (`R8-1` a `R8-8`, detalhadas integralmente em `REGISTRO_PENDENCIAS_REV8.md`) permanecem **abertas e pendentes de consolidação final pelo revisor externo** e de autorização independente antes de qualquer atualização documental nas minutas.

## 5. Garantias de Governança e Isolamento Preservadas

1. Nenhum arquivo preexistente do repositório `B2B LOTERIAS` (`d1babf1`) foi alterado, substituído ou removido.
2. A branch histórica congelada `feat/lotofacil-modo4-catalogo-j5000-rev5`, os três catálogos oficiais (`J = 1.000`, `2.000` e `5.000`), o juiz congelado `etapa2_funcao_objetivo.py`, o leitor oficial `leitor.py`, os artefatos históricos selados da V1 e a API local (`127.0.0.1:8000`) permaneceram intocados.
3. A Especificação V2 continua **não selada**, e os portões futuros `P1-V4`, `P2-V4` e Trilha Comparativa Multi-Escala continuam **estritamente bloqueados**.
4. Nas partes seguintes (`Partes 3 a 7`), esta mesma branch `docs/arquivo-revisao8` receberá apenas atualizações incrementais em `REGISTRO_PENDENCIAS_REV8.md` e `INDICE_ARQUIVAMENTO_REV8.md`, mantendo os documentos completos da Revisão 8 inalterados até eventual autorização específica de consolidação.
