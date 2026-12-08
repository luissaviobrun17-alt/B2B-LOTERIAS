# Arquivo Documental: Especificacao Controlada V2 (`V4`, `max_seq <= 4`) Selada

## Identificacao e enquadramento de governanca

- **Identificador da selagem**: `ESPECIFICACAO_CONGELADA_LOTOFACIL_MODO4_V2_V4_REV14`
- **Qualificacao da selagem**: Selagem documental com verificacao de integridade interna (Marco 1 concluido)
- **Qualificacao desta branch (`docs/especificacao-v2-v4-selada`)**: branch orfa documental de publicacao unica sob **imunidade de historico e imutabilidade por governanca** (sem ancestral comum com `main` ou `feat/lotofacil-modo4-catalogo-j5000-rev5`, sem alteracao administrativa de rulesets no GitHub)
- **Ancora externa de confianca (`sha256_manifesto_sha256`)**: `c1396fdab736e0a06913813b6253c4d20001d198ee97eeeb593cd99d96299a25`

## Artefatos principais da triade documental e da selagem V2 (`26` arquivos obrigatorios em `escala_j10000/`)

| Caminho relativo em `escala_j10000/` | Revisao / Papel | Tamanho | SHA-256 |
|---|---|---:|---|
| `especificacao_v2_v4/MINUTA_ESPECIFICACAO_V2_V4_MULTIESCALA.md` | Revisao 14 (Especificacao V2 `V4` multi-escala) | `69.609` B | `0358cb908d64137dd8c5f84979fe4511e1a44a8ad37d053318ccb2001c922426` |
| `especificacao_v2_v4/MINUTA_CONTRATOS_P1_V4_E_P2_V4.md` | Revisao 14 (Contratos `P1-V4`, `P2-V4` e Trilha Comparativa) | `194.164` B | `b86a143ba2049ca98f196d960fc1ed070b9fa7850e7e714637f6de29cc1d5fc7` |
| `estudo_v4/DOSSIE_ESTUDO_IMPACTO_V4.md` | Revisao 4 imutavel (Dossie do Estudo de Impacto `V4`) | `37.412` B | `112ccf571d0e16fb7a45201b07ca7bc4160a7f72d2fb278a5de83d0fce35f41e` |
| `especificacao_v2_v4/congelar_especificacao_v2_v4.py` | Verificador/emissor stdlib puro (`0` `ast.Assert`) | `42.556` B | `19decc4519ddcefe4d44299f771953dfd7211cd9a4755feb1759c4f9f95c3019` |
| `especificacao_v2_v4/ESPECIFICACAO_CONGELADA_V2_V4.json` | Manifesto estruturado dos `24` artefatos internos | `13.913` B | `448b7fad47bb833a0e5fa88224864f48e1d7951e72d7fdb25f0183a58f8e944a` |
| `especificacao_v2_v4/ESPECIFICACAO_CONGELADA_V2_V4.sha256` | Manifesto externo de `25` hashes (`ancora externa`) | `2.713` B | `c1396fdab736e0a06913813b6253c4d20001d198ee97eeeb593cd99d96299a25` |

## Comando de verificacao independente ponta a ponta

A partir da raiz deste clone, execute:

```bash
python -I -S -B escala_j10000/especificacao_v2_v4/congelar_especificacao_v2_v4.py --verificar --ancora-sha256 c1396fdab736e0a06913813b6253c4d20001d198ee97eeeb593cd99d96299a25
```

Resultado esperado: codigo de saida `0`, `integridade_interna_aprovada: true`, `ancora_externa_fornecida: true`, `ancora_externa_verificada: true`, `physical_files_count: 26`, `allowed_optional_files_found: []`, `missing: []`, `mismatch: []`, `extras: []`.

## Registro de auditoria e limites obrigatorios

- **Historico integral das duas execucoes do harness de testes do Marco 1 (em `%TEMP%`)**: a primeira execucao terminou com codigo `1` porque a fixture do Teste `11a` gravou `CRLF` no Windows via `write_text` e foi recusada `fail-closed` (`CRLF_PROIBIDO`); apos correcao exclusiva da fixture em `%TEMP%` para `write_bytes(b"bad_line\n")`, sem nenhuma alteracao no ambiente selado, a segunda execucao concluiu com `15/15` testes aprovados (`exit code 0`).
- **Referencia historica V1 (`7/7`)**: registrada exclusivamente como referencia historica imutavel, nao constituindo validacao de `V4`.
- **Delimitacao da evidencia AST/dinamica (Revisao 14)**: os testes dinamicos de `self._log_lock` e a guarda AST de grafo de chamadas intra-classe foram exercitados sobre fixtures em memoria e nao representam validacao de um motor `P1-V4` implementado.
- **Portoes bloqueados**: este arquivamento documental **nao** autoriza implementacao ou execucao de `P1-V4`, `P2-V4`, Trilha Comparativa, geracao ou homologacao de carteiras, nem alteracao no repositorio principal (`d1babf1`) ou na API local.
