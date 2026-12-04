# PARECER TÉCNICO DE HOMOLOGAÇÃO EXPERIMENTAL: CATÁLOGO LOTOFÁCIL MODO 4 (J=5.000)

**Documento:** PARECER_HOMOLOGACAO_J5000.md  
**Data de Emissão:** 4 de dezembro de 2026  
**Identificador Canônico:** `LOTOFACIL_MODO4_J5000_CANONICA`  
**Modalidade:** Lotofácil (Caixa Econômica Federal)  
**Tamanho da Carteira:** 5.000 jogos simples de 15 dezenas (pool 1 a 25)  
**Versão do Formato:** 2.0  
**Política de Seleção Aplicada:** Regra A (Juiz Oficial Estrito: portões obrigatórios `12/12` + maior `F_MODO4` da Etapa 2 congelada)  
**Nível de Instalação:** Nível 1 (Instalação Experimental Isolada e Desacoplada)  
**Estado de Governança:** `OFF_STANDBY` (`LOTOFACIL_MODO4_ATIVO = False`, sem integração em `leitor.py`, `integracao_api.py`, `api.py` ou frontend)

> **Cláusula Matemática Obrigatória:** O sistema não prevê resultados futuros nem altera a probabilidade matemática individual de premiação de qualquer bilhete. Seu objetivo é otimizar a distribuição combinatória dos bilhetes de uma carteira, buscando reduzir a redundância entre eventos premiados e melhorar a cobertura conjunta observada.

---

## 1. Identificação e Custódia Criptográfica (Triplo Hash SHA-256)

A carteira de 5.000 jogos selecionada pela Regra A (`B32 / seed 2029`) foi empacotada no esquema oficial `2.0` com os `5.000` bilhetes ordenados lexicograficamente (preservando integralmente o mesmo conjunto exato de bilhetes da bateria confirmatória do Ciclo 2, sem inclusão, exclusão ou alteração) e selada em três níveis independentes de hash SHA-256:

| Componente | Algoritmo | Hash Criptográfico Certificado |
|---|---|---|
| Arquivo Físico em Disco (`lotofacil_carteira_5000.json`, 786.521 bytes) | SHA-256 | `da09c96a7a74b6e30160b7f70e6ec1401c13bf93972f1d18afb55256aa826dd4` |
| Jogos Canônicos Ordenados (`json.dumps(jogos, separators=(",", ":"))`) | SHA-256 | `99852abc12e044b6a36353c5c62b66cf2d1e2a9a9d6c3954e1fdc5ab3c9dee7d` |
| Documento Estrutural (JSON sem `sha256_documento_catalogo`, `sort_keys=True`) | SHA-256 | `f41b3a2fc306f568784ca8767aaae719909a82052939bb5dd3c43c0e1fe7e1d9` |
| Manifesto Físico (`lotofacil_carteira_5000.json.sha256`, 95 bytes) | SHA-256 | `232e71db949821dc4891db1d599d9e1029c6eec8efcbd19785c6d2ceeee4c2fa` |
| Artefato Experimental Original (`B32_seed2029`, cópia binária preservada) | SHA-256 | `44ba552b0fdcee3b3f66911a22cbe6f1a3934f10473f7c39e052934e3d46a3ac` |

Localização isolada no repositório (Nível 1):
- `catalogo_lotofacil_10000/lotofacil_carteira_5000.json`
- `catalogo_lotofacil_10000/lotofacil_carteira_5000.json.sha256`
- `catalogo_lotofacil_10000/leitor_experimental_5000.py`
- `catalogo_lotofacil_10000/PARECER_HOMOLOGACAO_J5000.md`
- `testes/test_lotofacil_modo4_catalogo_5000_isolado.py`

Localização da custódia externa isolada (fora da árvore Git):
- `C:\Users\Luis Brun\.gemini\antigravity\scratch\backup_oficial_lotofacil_5000\lotofacil_carteira_5000.json`
- `C:\Users\Luis Brun\.gemini\antigravity\scratch\backup_oficial_lotofacil_5000\lotofacil_carteira_5000.json.sha256`
- `C:\Users\Luis Brun\.gemini\antigravity\scratch\backup_oficial_lotofacil_5000\origem_experimental_b32_seed2029\`

---

## 2. Parâmetros de Geração, Seleção pela Regra A e Metodologia de Medição

A carteira foi selecionada dentre os 10 ensaios confirmatórios pareados do Ciclo 2 (`B32` e `B48` nas cinco sementes `2027`, `2029`, `2031`, `2033` e `2035`, com `10/10` aprovações integrais nos `12/12` critérios do protocolo original) mediante aplicação formal da **Regra A (Juiz Oficial Estrito)**:

- **Configuração vencedora:** `B32 / seed 2029` (`b_cand = 32`, semente determinística `2029`).
- **Avaliações combinatórias:** `159.984` na Fase 1 construtiva auxiliar + `7.500` verificações exatas no Estágio `2C` (`1` troca no Estágio `2A`, `0` no Estágio `2B`, `169` trocas acopladas no Estágio `2C`).
- **Metodologia de desempenho (Ciclo 2, sem `tracemalloc` nos laços quentes):** tempo real de otimização `47,5653 s` (`34,1776 s` Fase 1 + `13,3246 s` Fase 2) e pico de memória do processo Windows medido separadamente via `GetProcessMemoryInfo` (`PeakWorkingSetSize = 50,969 MB`, `PrivateUsage = 39,180 MB`). Essa métrica é metodologicamente distinta da medição de heap Python sob `tracemalloc` utilizada em `J=1.000` e `J=2.000`.

---

## 3. Certificação Matemática e Métricas Combinatórias Oficiais

Todas as métricas abaixo foram recalculadas diretamente sobre `lotofacil_carteira_5000.json` após a ordenação lexicográfica canônica, tendo a `etapa2_funcao_objetivo.py` congelada como juiz oficial:

| Métrica Homologada | Meta do Protocolo | Resultado Medido (`B32 / 2029`) | Parecer |
|---|---|---|:---:|
| Validade Regras da Caixa | 15 dezenas em `1..25` | 5.000 bilhetes válidos | Aprovado |
| Unicidade da Carteira | `0` duplicatas | 5.000 jogos únicos (`100,00%`) | Aprovado |
| Cobertura `t=1` a `t=4` | `25` / `300` / `2.300` / `12.650` | `100,00%` integral (`t=4` saturado no 44º jogo) | Aprovado |
| Equilíbrio de Dezenas (`1..25`) | `SS_obs <= 10` (`= 0` excel.) | `SS_obs = 0,0` exato (`[3.000, 3.000]`) | Aprovado |
| Limite de Consecutivos | Máximo `6` dezenas | `6` dezenas (`0` jogos com `>= 7`) | Aprovado |
| Sobreposição Máxima (`k_max`) | `<= 13` e `0` pares com `14` | `k_max = 13`, `pares_14 = 0` em `12.497.500` pares | Aprovado |
| Pares com Interseção `>= 13` | `< 0,15%` (meta secundária) | `16.201` pares (`0,129634%`) | Aprovado |
| Probabilidade Conjunta (`S_prob`) | `>= 0,9867` (obrigatória) | `0,986845116736` | Aprovado |
| Diversificação / Sobreposição (`S_div`) | `>= 0,9895` (obrigatória) | `0,989602152222` | Aprovado |
| Dispersão dos 300 Pares (`cv300`) | `< 1,95%` (`< 1,2%` exp.) | `0,0528%` (`[1.748, 1.752]`, ideal `1.750,0`, `std = 0,9238`) | Aprovado |
| Soma de Covariâncias (`cov_p2`) | Referência (`<= 0`) | `-171,604579` (`Var_dep = 130,1738`, `DS = 0,999537`) | Aprovado |
| Escore Oficial `F_MODO4` (Etapa 2) | `>= 0,9650` (obrigatória) | `0,966347709629` (`S_est = 0,43432`, `286` assinaturas) | Aprovado |
| Tripla Validação Matemática | Divergência `<= 1e-12` | `max_div = 1,11e-16` (`Motor` vs `Etapa 2` vs `Validador Ind.`) | Aprovado |

---

## 4. Isolamento Operacional e Escopo do Nível 1

1. **Desacoplamento integral:** `leitor_experimental_5000.py` não importa nem modifica `catalogo_lotofacil_10000/leitor.py` nem `catalogo_lotofacil_10000/integracao_api.py`.
2. **Não regressão:** Etapas 1 a 5 congeladas, manifesto `rev4`, catálogos homologados `J=1.000` e `J=2.000`, `api.py`, frontend, Git e processo na porta `127.0.0.1:8000` permanecem inalterados.
3. **Promoção pendente:** a futura incorporação ao leitor multicarteira, eventual exposição via API/frontend, commit/publicação no Git e qualquer alteração na feature flag permanecem expressamente fora deste escopo e sujeitas a autorizações próprias.
