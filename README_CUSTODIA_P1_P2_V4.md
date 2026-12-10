# Custodia Auditavel dos Pilotos P1-V4 e P2-V4 (`max_seq <= 4`)

## 1. Enquadramento de Governanca e Distincao Obrigatoria

- **Branch de custodia**: `docs/custodia-pilotos-p1-p2-v4` (branch orfa exclusiva de custodia documental e tecnica, sem ancestral comum com `main`, `Rev5`, `Rev6` ou o site publico).
- **Ancora normativa vinculada (Especificacao V2, Revisao 14)**:
  - Branch imutavel: `docs/especificacao-v2-v4-selada`
  - Commit: `890f6419f7ff9f9d6df4f01eaa951f738016642e`
  - Identificador: `ESPECIFICACAO_CONGELADA_LOTOFACIL_MODO4_V2_V4_REV14`
  - Ancora externa SHA-256 (`ESPECIFICACAO_CONGELADA_V2_V4.sha256`): `c1396fdab736e0a06913813b6253c4d20001d198ee97eeeb593cd99d96299a25`
- **Data da empacotagem de custodia (UTC)**: `2026-12-10T18:59:46Z`
- **Regra de preservacao binaria**: `.gitattributes` configurado com `* -text` para preservar integralmente os bytes e hashes SHA-256 de todos os artefatos.

> **CLAUSULA OBRIGATORIA DE NAO HOMOLOGACAO DE CARTEIRAS:**
> Este arquivamento preserva os artefatos integrais ja produzidos localmente nos portoes `P1-V4` (09/12/2026) e `P2-V4` (10/12/2026), sem reexecucao de motores e sem recalculo de carteiras. A certificacao tecnica dos motores **nao homologa nenhuma carteira** para producao:
> - **Portao `P1-V4` (`J <= 500`)**: certificacao de engenharia `APROVADO_TECNICAMENTE_P1_V4`; carteira piloto `J = 500` permanece **`CANDIDATA_REPROVADA`** (`10/11` portoes da Camada A; reprovou em `M08_F_ge_489_500`, `D_comb = 654155888341159/21673573206720512`).
> - **Portao `P2-V4` (`J = 10.000`)**: engenharia, paridade `P2 vs P1`, tripla validacao `M10` e determinismo bit a bit `M11` (`34/34` campos) aprovados; carteira candidata `J = 10.000` permanece **`CANDIDATA_REPROVADA`** (`10/11` portoes da Camada A; reprovou exclusivamente em `M09_composto`, com `S_div = 0.9893472806349801 < 0.9895` e `prop_pares_ge_13 = 13834/6249375 = 0.0022136613661366137 >= 14917/10000000`, `110.672` pares `k = 13`, `D_comb = 223074999447663038749/3132256743000000000000`).
> - **Escopos bloqueados**: investigacao matematica de `M09`, Trilha Comparativa Multi-Escala e qualquer alteracao em `Rev5`, `Rev6`, `main`, `docs/especificacao-v2-v4-selada` ou no site publico permanecem nao autorizados.

## 2. Inventario Integral e Hashes SHA-256

### 2.1 Pacote `piloto_p1_v4/` (`10` artefatos + `MANIFEST_P1_V4.sha256`: `10/10` OK)

| Caminho relativo | Bytes | SHA-256 |
|---|---:|---|
| `piloto_p1_v4/auditor_independente_v4.py` | `47379` | `3d4d3d6f881909d9e9953285ff3e1cca5f9f6917cfdcfbd8e63c2973ac1007f0` |
| `piloto_p1_v4/carregador_controlado_v11.py` | `16601` | `88c290e7da2a70f8a6eefd3a6b529415f7e05a08c7acbf93c84a0c3b5f49054f` |
| `piloto_p1_v4/carteira_piloto_p1_v4_j250.json` | `42392` | `a1398f7e8181bf2050dfadc58bd85ca56445758234eca3143d06d21c22dade45` |
| `piloto_p1_v4/carteira_piloto_p1_v4_j500.json` | `81565` | `a9b25ea9130b0e0af8eea088af24da012c180fb999dd23b7ca035cb91ec9d7ea` |
| `piloto_p1_v4/MANIFEST_P1_V4.sha256` | `966` | `54b8ceba61b16f8b903908fe1bb38bb8de563a57bfcb5bc419a470f004334d50` |
| `piloto_p1_v4/manifesto_dependencias_ast_p1_v4.json` | `10512` | `acca64a18c506721b3aea70cc0f3c3f3166c499d035911b16e6c9a653cc81860` |
| `piloto_p1_v4/motor_v4_p1.py` | `161078` | `d23a995b601e4a25d74a3c83781d6bbe5210a446d0f003fa51168f4edc16e19a` |
| `piloto_p1_v4/relatorio_auditor_independente_j250.json` | `27101` | `19dddf656a000c805a1565e481413a70d291dfb6c4a25250a08ec774bcbd10ef` |
| `piloto_p1_v4/relatorio_auditor_independente_j500.json` | `28085` | `100f81cfda9409bf34a02ee3e647b88a783251513fbc92713e0bb16137e6662f` |
| `piloto_p1_v4/relatorio_portao_p1_v4.json` | `44169` | `b9bc91b512edd2c5efd403f00eac4d9a91c1b8bf78c97671ab48d86dd7be4c57` |
| `piloto_p1_v4/testar_portao_p1_v4.py` | `116934` | `e21e39fd21f961b1753e45253d3c7ce69d12250b4999ec53e48a13171332f553` |

### 2.2 Pacote `piloto_p2_v4_j10000/` (`8` artefatos + `MANIFEST_P2_V4.sha256`: `8/8` OK)

| Caminho relativo | Bytes | SHA-256 |
|---|---:|---|
| `piloto_p2_v4_j10000/auditor_independente_v4_p2.py` | `44050` | `cf09b8ca7793d62f8c2b226efafb23b4bbd5fcb7679025a4c12689219639f416` |
| `piloto_p2_v4_j10000/carregador_controlado_v11_p2.py` | `18599` | `280e6ab013b98067c7b65407f499d8601dec954c8b737d56753ed1ba9e40b6db` |
| `piloto_p2_v4_j10000/carteira_piloto_p2_v4_j10000.json` | `1569694` | `aee26d702f816edc3c273b7690f8144bd4d883f879f22fedeb35a0273bc54c0b` |
| `piloto_p2_v4_j10000/executar_portao_p2_v4.py` | `115678` | `7f9369a5e26e6eed885fe44bbdb13e65106afb5663070a20fd51d9b1d46b077f` |
| `piloto_p2_v4_j10000/MANIFEST_P2_V4.sha256` | `783` | `b961c0b4df02c351dfa336d1fbe7eba178f454d37942e708029a43753d37c099` |
| `piloto_p2_v4_j10000/manifesto_dependencias_ast_p2_v4.json` | `11471` | `f446eb65387f482e434b4e9a215ad659a2634ff4ea349cf01a86b65382b7b54d` |
| `piloto_p2_v4_j10000/motor_v4_p2_j10000.py` | `187975` | `f871b4aeb4367bdec5c471c838e6427932a0f54bcadc20e67b1ed382b5aad9c4` |
| `piloto_p2_v4_j10000/relatorio_auditor_independente_p2_j10000.json` | `28483` | `42c6626a121d5c6f86cca9d666c05aba916064f3902cf37ffa4ee43517eadd98` |
| `piloto_p2_v4_j10000/relatorio_portao_p2_v4.json` | `131324` | `d11ad646e94296470b5bc1620d265f6c365d1cef930825f18527df5e9a9d2ad7` |

## 3. Verificacao Passiva Executada Antes da Publicacao

Foram executadas verificacoes estritamente passivas (sem execucao dos motores `motor_v4_p1.py` ou `motor_v4_p2_j10000.py` e sem recalculo de carteiras):

- Conferencia de `MANIFEST_P1_V4.sha256` (`10/10` OK) e `MANIFEST_P2_V4.sha256` (`8/8` OK) em `python -I -S -B` e `python -I -S -B -O`.
- Reexecucao passiva dos auditores independentes (`auditor_independente_v4.py` e `auditor_independente_v4_p2.py`) exclusivamente sobre as tres carteiras ja persistidas, comparando `12/12` blocos estruturais contra os relatorios originais arquivados:

| Carteira persistida | Modo Python | Saida | Duracao | Comparacao contra relatorio original |
|---|---|---:|---:|---|
| `carteira_piloto_p1_v4_j250.json` | `python -I -S -B` | `0` | `0.856 s` | `12/12` identico a `relatorio_auditor_independente_j250.json` |
| `carteira_piloto_p1_v4_j250.json` | `python -I -S -B -O` | `0` | `0.869 s` | `12/12` identico a `relatorio_auditor_independente_j250.json` |
| `carteira_piloto_p1_v4_j500.json` | `python -I -S -B` | `0` | `5.745 s` | `12/12` identico a `relatorio_auditor_independente_j500.json` |
| `carteira_piloto_p1_v4_j500.json` | `python -I -S -B -O` | `0` | `5.787 s` | `12/12` identico a `relatorio_auditor_independente_j500.json` |
| `carteira_piloto_p2_v4_j10000.json` | `python -I -S -B` | `0` | `21.789 s` | `12/12` identico a `relatorio_auditor_independente_p2_j10000.json` |
| `carteira_piloto_p2_v4_j10000.json` | `python -I -S -B -O` | `0` | `22.218 s` | `12/12` identico a `relatorio_auditor_independente_p2_j10000.json` |

## 4. Comandos de Verificacao Independente

A partir da raiz de um clone limpo desta branch:

```bash
python -I -S -B piloto_p1_v4/auditor_independente_v4.py piloto_p1_v4/carteira_piloto_p1_v4_j250.json
python -I -S -B piloto_p1_v4/auditor_independente_v4.py piloto_p1_v4/carteira_piloto_p1_v4_j500.json --verificar-nucleo-e-vdom
python -I -S -B piloto_p2_v4_j10000/auditor_independente_v4_p2.py piloto_p2_v4_j10000/carteira_piloto_p2_v4_j10000.json --verificar-nucleo-e-vdom
```

Os mesmos comandos podem ser repetidos com `-O` (`python -I -S -B -O`) para confirmacao sob modo otimizado.
