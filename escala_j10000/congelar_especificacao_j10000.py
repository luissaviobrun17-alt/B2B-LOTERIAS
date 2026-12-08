# -*- coding: utf-8 -*-
"""
CONGELAMENTO FORMAL DA ESPECIFICACAO E MATRIZ DE PORTOES J=10.000
=================================================================
Escopo estritamente restrito a scratch/escala_j10000/:
  - Emite e sela ESPECIFICACAO_CONGELADA_PORTOES_J10000.json e
    ESPECIFICACAO_CONGELADA_PORTOES_J10000.sha256;
  - Em modo `--verificar`, revalida integralmente hashes SHA-256, AST (0 `assert`)
    e invariantes sem modificar nenhum arquivo;
  - Sem piloto, sem geracao de carteira e sem qualquer alteracao no repositorio.
"""
from __future__ import annotations

import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
from typing import Any, Dict, List

DIR_J10K = Path(__file__).resolve().parent
ARQ_REV_PY = DIR_J10K / "revisao_matematica_j10000.py"
ARQ_REV_JSON = DIR_J10K / "resultado_revisao_matematica_j10000.json"
ARQ_AUD_PY = DIR_J10K / "auditoria_consistencia_j10000.py"
ARQ_AUD_JSON = DIR_J10K / "relatorio_auditoria_consistencia_j10000.json"
ARQ_DOSSIE_MD = DIR_J10K / "DOSSIE_REVISAO_MATEMATICA_J10000.md"
ARQ_SELF_PY = Path(__file__).resolve()

OUT_SPEC_JSON = DIR_J10K / "ESPECIFICACAO_CONGELADA_PORTOES_J10000.json"
OUT_SHA256 = DIR_J10K / "ESPECIFICACAO_CONGELADA_PORTOES_J10000.sha256"


def exigir(cond: bool, msg: str) -> None:
    if not cond:
        raise RuntimeError(f"CONGELAMENTO/VERIFICACAO FALHOU: {msg}")


def sha256_arquivo(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verificar_ast_zero_assert(scripts: List[Path]) -> Dict[str, Any]:
    res: Dict[str, Any] = {}
    for arq in scripts:
        tree = ast.parse(arq.read_text(encoding="utf-8"), filename=str(arq))
        linhas = [int(getattr(n, "lineno", -1)) for n in ast.walk(tree) if isinstance(n, ast.Assert)]
        exigir(len(linhas) == 0, f"Instrucao `assert` encontrada em {arq.name}: linhas {linhas}")
        res[arq.name] = {
            "total_instrucoes_assert": 0,
            "zero_assert_ok": True,
            "sha256": sha256_arquivo(arq),
        }
    return res


def validar_precondicoes_evidencias() -> Dict[str, Any]:
    for arq in (ARQ_REV_PY, ARQ_REV_JSON, ARQ_AUD_PY, ARQ_AUD_JSON, ARQ_DOSSIE_MD):
        exigir(arq.is_file(), f"Artefato obrigatorio ausente: {arq}")

    rev = json.loads(ARQ_REV_JSON.read_text(encoding="utf-8"))
    aud = json.loads(ARQ_AUD_JSON.read_text(encoding="utf-8"))
    dossie_txt = ARQ_DOSSIE_MD.read_text(encoding="utf-8")

    # Verificar zero travessoes e presenca obrigatoria das clausulas de governanca no dossie
    exigir("\u2014" not in dossie_txt and "\u2013" not in dossie_txt, "Travessao detectado no dossie!")
    exigir(
        "decisão de engenharia e governança" in dossie_txt and "hipótese de projeto" in dossie_txt,
        "Ressalva epistemologica de S_div ausente no dossie!",
    )
    exigir(
        "não representam aprovação matemática ou operacional de uma carteira" in dossie_txt,
        "Clausula obrigatoria de nao homologacao de carteira ausente no dossie!",
    )

    # Conferir invariantes essenciais das auditorias previas
    exigir(aud["auditoria_ast_zero_assert"]["todos_zero_assert_ok"] is True, "AST da auditoria nao ok")
    exigir(aud["execucoes_validadas"]["execucao_python"]["todas_verificacoes_ok"] is True, "Execucao python nao ok")
    exigir(aud["execucoes_validadas"]["execucao_python_O"]["todas_verificacoes_ok"] is True, "Execucao python -O nao ok")
    exigir(aud["ponto1_cota_deterministica_e_testemunha"]["cota_deterministica_incondicional"]["antes_da_10000a_escolha_m_9999"]["min_livres_garantidos"] == 1_278_178, "Cota m=9999 divergente")
    exigir(aud["ponto1_cota_deterministica_e_testemunha"]["cota_deterministica_incondicional"]["apos_10000_escolhas_m_10000"]["min_livres_garantidos"] == 1_278_027, "Cota m=10000 divergente")
    exigir(aud["ponto1_cota_deterministica_e_testemunha"]["verificacao_adicional_igualdade_delta_150"]["prova_Delta_igual_150"] is True, "Testemunha grau 150 falhou")
    exigir(aud["ponto2_25_classes_graham_sloane"]["soma_exata_25_classes"] == 2_788_027, "Soma das 25 classes GS divergente")
    exigir(aud["ponto3_formulas_oficiais_etapa2"]["validacao_numerica_contra_B32_seed2029_J5000"]["todas_divergencias_le_1e12"] is True, "Conferencia Etapa 2 falhou")
    exigir(aud["ponto4_complemento_s_div"]["exemplos_avaliacao_sem_arredondamento"][0]["aprovado_sem_arredondamento_Fraction"] is False, "Caso A hipergeometrico deveria reprovar")
    exigir(rev["ponto1_viabilidade_v6_e_graham_sloane"]["concordancia_dp_vs_enumeracao_exata"] is True, "Concordancia DP vs enumeracao falhou")

    return {"rev": rev, "aud": aud}


def emitir_especificacao_congelada() -> Dict[str, Any]:
    dados = validar_precondicoes_evidencias()
    ast_res = verificar_ast_zero_assert([ARQ_REV_PY, ARQ_AUD_PY, ARQ_SELF_PY])

    invariantes_exatos = {
        "universo_C_25_15": 3_268_760,
        "V6_consecutivos_le_6": 2_788_027,
        "V6_fracao_exata": "253457/297160",
        "V6_fracao_pct": 85.293108,
        "Delta_G14_V6": 150,
        "bloqueio_maximo_por_escolha": 151,
        "cota_deterministica_m9999": 1_278_178,
        "cota_deterministica_m10000": 1_278_027,
        "grau_medio_G14_V6_apenas_heuristica": 139.822706,
        "graham_sloane_25_classes_min_max": [111_512, 111_531],
        "graham_sloane_classe_max_r": 5,
        "assinaturas_estruturais_max_V6": 520,
        "assinaturas_estruturais_max_C25_15": 563,
        "S_div_est_teto_mecanico_J10000": 0.4312,
        "I_min_J10000_fracao": "29995/3333",
        "Var_BIBD_J10000_fracao": "16625000/11108889",
        "cv300_breakeven_Var_1_50_pct": 0.685155,
        "cv300_breakeven_Hahn_grau2_pct": 1.012016,
        "S_prob_cov0_J10000": 0.9867333100631844,
        "alpha_S_prob_J10000": 2.084637906107331e-07,
        "Var_ind_N_prem_J10000": 946.76585355318,
        "cov_p2_piso_fisico_Var_ge_0": -473.382927,
        "S_prob_teto_fisico_Var_ge_0": 0.9868319932625107,
        "S_div_hipergeometrica_H_J10000_fracao": "4704550626171/4754560000000",
        "S_div_hipergeometrica_H_J10000_float64": 0.9894818082369347,
        "P_H_ge_13_fracao": "4876/3268760",
        "P_H_ge_13_pct": 0.14917,
    }

    camada_1_obrigatorios_bloqueantes = [
        {
            "id": "M01",
            "metrica": "quantidade_e_unicidade",
            "criterio": "J = 10.000, duplicatas = 0 (100% unicos), 15 dezenas ordenadas em 1..25",
            "regra_comparacao": "igualdade exata em inteiros",
        },
        {
            "id": "M02",
            "metrica": "consecutivos",
            "criterio": "max_seq <= 6 (jogos_seq_ge_7 = 0)",
            "regra_comparacao": "igualdade exata em inteiros",
        },
        {
            "id": "M03",
            "metrica": "cobertura_t1_a_t4",
            "criterio": "t=1 (25/25), t=2 (300/300), t=3 (2.300/2.300) e t=4 (12.650/12.650) iguais a 100,0%",
            "regra_comparacao": "igualdade exata em inteiros",
        },
        {
            "id": "M04",
            "metrica": "equilibrio_marginal",
            "criterio": "SS_obs = 0,0 exato (u_d = 6.000 para todas as 25 dezenas)",
            "regra_comparacao": "igualdade exata u_d == 6000",
        },
        {
            "id": "M05",
            "metrica": "intersecao_extrema",
            "criterio": "k_max <= 13 (pares_14 = 0 e pares_15 = 0)",
            "regra_comparacao": "igualdade exata em inteiros",
        },
        {
            "id": "M06",
            "metrica": "uniformidade_300_pares",
            "criterio": "cv300 < 0,50% (controle independente de 2o momento)",
            "regra_comparacao": "float64 integral sem arredondamento intermediario (cv300_pct < 0.5)",
        },
        {
            "id": "M07",
            "metrica": "descorrelacao_direta",
            "criterio": "cov_p2 < 0 (independente de M06; equivalente exato a Var_dep < 946,76585355 e S_prob > 0,986733310063)",
            "regra_comparacao": "Fraction exata < 0 e float64 integral < 0",
        },
        {
            "id": "M08",
            "metrica": "funcao_objetivo_oficial",
            "criterio": "F_MODO4 >= 0,9650 (Etapa 2 congelada: lotofacil_modo4/etapa2_funcao_objetivo.py)",
            "regra_comparacao": "float64 integral >= 0.9650 sem arredondamento intermediario",
        },
        {
            "id": "M09",
            "metrica": "diversificacao_pareada_e_cauda13",
            "criterio": "S_div >= 0,9895 e pct_pares_ge_13 < 0,14917% (estritamente abaixo de P(H>=13) = 4.876/3.268.760)",
            "regra_comparacao": (
                "Proibido arredondamento previo: comparar s_div_float64 >= 0.9895 e "
                "s_div_exact >= Fraction(1979, 2000) no validador independente; reportar margem com >= 8 casas."
            ),
            "ressalva_epistemologica": (
                "A derivacao de S_div(H) = 0,9894818082369347 e exata, mas o limite 0,9895 e uma decisao de "
                "engenharia e governanca, nao um teorema decorrente do benchmark. A atingibilidade simultanea "
                "do ganho residual de 0,000002104496 alem da exclusao de c >= 14 em conjunto com M01..M11 "
                "constitui hipotese de projeto a ser comprovada em execucao real futura."
            ),
        },
        {
            "id": "M10",
            "metrica": "tripla_validacao",
            "criterio": "divergencia maxima <= 1e-12 entre motor Ciclo 2, etapa2 congelada e validador independente",
            "regra_comparacao": "float64 absoluto <= 1e-12",
        },
        {
            "id": "M11",
            "metrica": "determinismo_e_telemetria",
            "criterio": "reproducao bit a bit por semente; memoria Windows GetProcessMemoryInfo sem tracemalloc nos lacos quentes; scripts com 0 ast.Assert validados em python e python -O",
            "regra_comparacao": "igualdade exata de SHA-256 canonico e verificacao AST",
        },
    ]

    camada_2_excelencia_nao_bloqueante = [
        {"id": "E01", "metrica": "cv300_excelencia", "faixa": "cv300 < 0,10%"},
        {"id": "E02", "metrica": "compressao_cauda_13", "faixa": "pct_pares_ge_13 <= 0,135%"},
        {
            "id": "E03",
            "metrica": "descorrelacao_excelencia",
            "faixa": "cov_p2 <= -320,0 (equivalente exato a S_prob >= 0,986800 e Var_dep <= 306,8; teto fisico S_prob <= 0,986832)",
        },
        {
            "id": "E04",
            "metrica": "diversidade_estrutural",
            "faixa": "assinaturas_distintas >= 300 (S_div_est >= 0,4180)",
        },
    ]

    artefatos_selados_anteriores = {
        arq.name: {
            "caminho": str(arq),
            "bytes": arq.stat().st_size,
            "sha256": sha256_arquivo(arq),
        }
        for arq in (ARQ_DOSSIE_MD, ARQ_REV_PY, ARQ_REV_JSON, ARQ_AUD_PY, ARQ_AUD_JSON, ARQ_SELF_PY)
    }

    especificacao = {
        "identificador": "ESPECIFICACAO_CONGELADA_LOTOFACIL_MODO4_J10000_V1",
        "status": "ESPECIFICACAO_MATEMATICA_E_PORTOES_CONGELADOS_EM_SCRATCH",
        "congelado_em_utc": datetime.now(timezone.utc).isoformat(),
        "autorizacao_formal": (
            "AUTORIZO O CONGELAMENTO FORMAL DA ESPECIFICACAO E DA MATRIZ DE PORTOES DE J=10.000 "
            "EXCLUSIVAMENTE EM SCRATCH/ESCALA_J10000/, COM REGISTRO DA RESSALVA EPISTEMOLOGICA "
            "SOBRE S_DIV, SEM PILOTO, SEM GERACAO DE CARTEIRA E SEM ALTERACOES NO REPOSITORIO."
        ),
        "clausula_obrigatoria_nao_homologacao_carteira": (
            "A aprovacao e o congelamento formal desta especificacao nao representam aprovacao matematica "
            "ou operacional de uma carteira J=10.000. A homologacao de qualquer carteira J=10.000 somente "
            "podera ocorrer apos execucao real formalmente autorizada, com demonstracao individual de todos "
            "os 11 portoes obrigatorios bloqueantes (M01 a M11). E01 a E04 permanecem criterios de excelencia "
            "nao bloqueantes e nao constituem garantia de resultado."
        ),
        "escopo_e_limites_governanca": {
            "repositorio_congelado_branch": "feat/lotofacil-modo4-catalogo-j5000-rev5",
            "repositorio_congelado_commit": "d1babf16e6bea3aa31fdf5e2d8f9e5be20f5d039",
            "etapa2_congelada_intocada": "lotofacil_modo4/etapa2_funcao_objetivo.py (VERSAO 2.1.0-etapa2-ressalvas)",
            "carteira_gerada": False,
            "piloto_executado": False,
            "alteracoes_no_repositorio": False,
            "commit_ou_push_executado": False,
            "modo4_ativado": False,
            "api_porta_8000_alterada": False,
        },
        "invariantes_matematicos_exatos": invariantes_exatos,
        "guarda_corpo_fase2c": {
            "piso_F_MODO4": 0.965,
            "mecanismo_obrigatorio": "Verificacao preventiva ou rollback atomico do bloco de trocas, proibindo F_MODO4 < 0,9650 (substituindo o piso legado 0,9655 e o break tardio de J=5.000).",
            "etapa2_inalterada": True,
        },
        "camada_1_obrigatorios_bloqueantes": camada_1_obrigatorios_bloqueantes,
        "camada_2_excelencia_nao_bloqueante": camada_2_excelencia_nao_bloqueante,
        "regra_selecao_entre_aprovados": {
            "nome": "Regra A (Juiz Oficial Estrito)",
            "precondicao": "Aprovacao integral 11/11 na Camada 1 (M01 a M11).",
            "criterio_principal": "Maior F_MODO4 oficial calculada na Etapa 2 congelada.",
            "desempate_lexicografico": [
                "1) menor pares_13",
                "2) menor cv300",
                "3) menor cov_p2",
            ],
        },
        "auditoria_ast_zero_assert_scripts_j10000": ast_res,
        "artefatos_componentes_congelados": artefatos_selados_anteriores,
    }

    OUT_SPEC_JSON.write_text(json.dumps(especificacao, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Emitir manifesto .sha256 cobrindo o proprio JSON congelado e todos os artefatos da especificacao
    lista_manifesto = [
        OUT_SPEC_JSON,
        ARQ_DOSSIE_MD,
        ARQ_REV_PY,
        ARQ_REV_JSON,
        ARQ_AUD_PY,
        ARQ_AUD_JSON,
        ARQ_SELF_PY,
    ]
    linhas_sha = [f"{sha256_arquivo(arq)}  {arq.name}" for arq in lista_manifesto]
    OUT_SHA256.write_text("\n".join(linhas_sha) + "\n", encoding="utf-8")

    return verificar_selagem_existente()


def verificar_selagem_existente() -> Dict[str, Any]:
    exigir(OUT_SPEC_JSON.is_file(), f"Especificacao congelada ausente: {OUT_SPEC_JSON}")
    exigir(OUT_SHA256.is_file(), f"Manifesto SHA-256 ausente: {OUT_SHA256}")

    validar_precondicoes_evidencias()
    ast_res = verificar_ast_zero_assert([ARQ_REV_PY, ARQ_AUD_PY, ARQ_SELF_PY])

    spec = json.loads(OUT_SPEC_JSON.read_text(encoding="utf-8"))
    exigir(len(spec["camada_1_obrigatorios_bloqueantes"]) == 11, "Esperados 11 portoes obrigatorios M01..M11")
    exigir(len(spec["camada_2_excelencia_nao_bloqueante"]) == 4, "Esperadas 4 faixas de excelencia E01..E04")
    exigir(spec["guarda_corpo_fase2c"]["piso_F_MODO4"] == 0.965, "Guarda-corpo Fase 2C != 0.965")
    exigir(spec["escopo_e_limites_governanca"]["carteira_gerada"] is False, "Flag carteira_gerada invalida")
    exigir(spec["escopo_e_limites_governanca"]["piloto_executado"] is False, "Flag piloto_executado invalida")
    exigir(spec["escopo_e_limites_governanca"]["alteracoes_no_repositorio"] is False, "Flag alteracoes_no_repositorio invalida")

    # Conferir cada linha do manifesto .sha256 contra o disco
    linhas = [ln.strip() for ln in OUT_SHA256.read_text(encoding="utf-8").splitlines() if ln.strip()]
    exigir(len(linhas) == 7, f"Manifesto SHA-256 deveria conter 7 entradas; encontradas {len(linhas)}")
    hashes_verificados: Dict[str, str] = {}
    for ln in linhas:
        partes = ln.split("  ", 1)
        exigir(len(partes) == 2, f"Formato invalido no manifesto .sha256: {ln}")
        esperado, nome = partes
        alvo = DIR_J10K / nome
        exigir(alvo.is_file(), f"Arquivo do manifesto ausente: {nome}")
        atual = sha256_arquivo(alvo)
        exigir(atual == esperado, f"Divergencia SHA-256 em {nome}: esperado {esperado}, atual {atual}")
        hashes_verificados[nome] = atual

    # Conferir tambem os hashes internos registrados dentro do JSON congelado
    for nome, meta in spec["artefatos_componentes_congelados"].items():
        exigir(hashes_verificados.get(nome) == meta["sha256"], f"Hash interno divergente para {nome}")

    return {
        "modo_python": "python" if __debug__ else "python -O",
        "debug_flag": bool(__debug__),
        "python_version": sys.version.split()[0],
        "verificacao_integridade_7_arquivos_ok": True,
        "todos_3_scripts_zero_assert_ok": all(v["zero_assert_ok"] for v in ast_res.values()),
        "portoes_camada_1": len(spec["camada_1_obrigatorios_bloqueantes"]),
        "faixas_camada_2": len(spec["camada_2_excelencia_nao_bloqueante"]),
        "guarda_corpo_fase2c": spec["guarda_corpo_fase2c"]["piso_F_MODO4"],
        "hashes_sha256": hashes_verificados,
    }


def main() -> int:
    apenas_verificar = "--verificar" in sys.argv[1:]
    if apenas_verificar:
        res = verificar_selagem_existente()
    else:
        res = emitir_especificacao_congelada()
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
