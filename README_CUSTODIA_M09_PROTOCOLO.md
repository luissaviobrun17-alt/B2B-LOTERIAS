# Custodia Documental: Diagnostico Causal M09 e Protocolo Experimental da Secao 3.5.1 (V2 Revisao 14)

Este repositorio isolado (branch orfa `docs/diagnostico-m09-e-protocolo-3-5-1`, com zero commits pais e exatamente cinco arquivos) preserva o diagnostico causal somente leitura de `M09_composto` no piloto `P2-V4` (`J = 10.000`) e o protocolo experimental documental conciliado (Revisao 2) da Secao 3.5.1 da Especificacao V2.

## Regra deterministica de normalizacao LF

Antes do calculo de `SHA-256` e da gravacao nesta branch de custodia, todos os arquivos textuais passam por normalizacao deterministica em UTF-8 estrito sem BOM (`0xEF 0xBB 0xBF`), substituindo qualquer sequencia CRLF (`\r\n`) ou CR isolado (`\r`) por LF (`\n`), garantindo terminacao em LF e verificando zero bytes `0x0D`. O arquivo `.gitattributes` fixa `* -text` para preservacao binaria exata entre clones e verificacoes no GitHub.

## Inventario e integridade SHA-256

| Arquivo | Tamanho (bytes) | Linhas | SHA-256 (LF canonico) |
|---|---:|---:|---|
| `diagnostico_causal_m09_p2_v4_j10000.md` | 24718 | 178 | `44ac81aeadedd60bfa99dd20271f622d397959e586876d7bb05f958ff89834c5` |
| `protocolo_experimental_secao_3_5_1_v2_j10000.md` | 44208 | 277 | `cd5f967d7c0ca752a8259b39c1a3e60203b8dcf38da0bd05da7b42a74dc19063` |
| `MANIFEST_DOC_M09_3_5_1.sha256` | 219 | 2 | `4024a813db6d2d9758bffe66832a074aaae1b5d479c6846085fbac96718c515f` |
| `.gitattributes` | 8 | 1 | `705fd4d6451a31d36b3df7de96f83f30ac976c9b4a6d1e51671d8e2f33e2d0da` |
| `README_CUSTODIA_M09_PROTOCOLO.md` | Ver evidencia de publicacao | Ver evidencia | Ver evidencia de publicacao |

O manifesto `MANIFEST_DOC_M09_3_5_1.sha256` registra os dois documentos normativos/tecnicos principais e foi validado integralmente (`2/2`) nos modos Python padrao (`python -I -S -B`, `__debug__ == True`) e otimizado (`python -I -S -B -O`, `__debug__ == False`), com identidade integral de hashes nos cinco arquivos da arvore.

## Ancoras preservadas (somente referencia, nao alteradas)

- Especificacao V2 selada (Revisao 14): branch `docs/especificacao-v2-v4-selada`, commit `890f6419f7ff9f9d6df4f01eaa951f738016642e`, SHA-256 da ancora `c1396fdab736e0a06913813b6253c4d20001d198ee97eeeb593cd99d96299a25`.
- Custodia dos pilotos P1-V4 e P2-V4: branch `docs/custodia-pilotos-p1-p2-v4`, commit `2f07591b108288d3de6152d402064ae77c86b2f9`, `MANIFEST_P1_V4.sha256` (`10/10`) e `MANIFEST_P2_V4.sha256` (`8/8`).
- Producao publica estatica (`luissaviobrun17-alt/loterias-caixa`, branch `master`, commit `fe391f8ebb166ee34cc1182ef8be52d6eb2fdcab`) e branches de codigo de `B2B-LOTERIAS` (`main`, `Rev5`, `Rev6`) integralmente intocadas.

## Veredictos e limites de governanca

1. A carteira piloto `J = 500` permanece com veredicto `CANDIDATA_REPROVADA` (`M08`).
2. A carteira piloto `J = 10.000` permanece com veredicto `CANDIDATA_REPROVADA` (`M09_composto`, nao homologada).
3. Esta custodia tem carater estritamente documental e nao autoriza nem executa os ensaios de alcancabilidade isolada (`ISO_M09b`, `ISO_M09a`, `ISO_M09_COMP`), os Blocos I e II do protocolo experimental ou a Trilha Comparativa Multi-Escala.
4. O sistema nao preve resultados futuros nem altera a probabilidade matematica individual de premiacao de qualquer bilhete; seu objetivo e exclusivamente a distribuicao combinatoria dos bilhetes de uma carteira.
