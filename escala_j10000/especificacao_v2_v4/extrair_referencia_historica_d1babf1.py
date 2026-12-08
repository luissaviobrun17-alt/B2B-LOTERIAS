# -*- coding: utf-8 -*-
"""
EXTRATOR SOMENTE LEITURA DE REFERENCIA HISTORICA DOS CATALOGOS OFICIAIS (d1babf1)
=================================================================================
Le em modo estritamente somente leitura os tres catalogos canonicos homologados
em B2B LOTERIAS (J=1.000, J=2.000 e J=5.000), confere seus hashes SHA-256 fisicos
e canonicos de jogos contra `catalogo_lotofacil_10000/leitor.py`, recalcula todas
as metricas do zero (independentemente e via `lotofacil_modo4/etapa2_funcao_objetivo.py`)
e grava a evidencia estruturada exclusivamente em:
  scratch/escala_j10000/especificacao_v2_v4/referencia_historica_d1babf1.json

Contrato de precisao em tres categorias:
  1. Contagens e metricas inteiras -> inteiro exato (`int`);
  2. Metricas racionais -> `Fraction` exata (`numerador`, `denominador`),
     acompanhada de `float64` integral e `float.hex()`;
  3. Metricas derivadas com raiz quadrada ou ponto flutuante -> `float64` integral
     sem arredondamento intermediario + `float.hex()`, acompanhadas dos componentes
     exatos que reproduzem o calculo.

Zero instrucoes assert (verificado via AST; validado em python e python -O).
Nenhuma escrita no repositorio `B2B LOTERIAS` ou na API.
"""
from __future__ import annotations

import ast
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import itertools
import json
import math
from pathlib import Path
import sys
import time
from typing import Any, Dict, List, Sequence, Tuple

DIR_V2 = Path(__file__).resolve().parent
OUT_JSON = DIR_V2 / "referencia_historica_d1babf1.json"

REPO_ROOT = Path(r"C:\Users\Luis Brun\Desktop\GitHub\B2B LOTERIAS")
ETAPA2_PATH = REPO_ROOT / "lotofacil_modo4" / "etapa2_funcao_objetivo.py"
LEITOR_PATH = REPO_ROOT / "catalogo_lotofacil_10000" / "leitor.py"

CATALOGOS_ALVO = (
    (1000, REPO_ROOT / "catalogo_lotofacil_10000" / "lotofacil_carteira_1000.json"),
    (2000, REPO_ROOT / "catalogo_lotofacil_10000" / "lotofacil_carteira_2000.json"),
    (5000, REPO_ROOT / "catalogo_lotofacil_10000" / "lotofacil_carteira_5000.json"),
)

N_UNIV = 25
M_APOSTA = 15
K_MIN = 11
ESPACO = math.comb(N_UNIV, M_APOSTA)  # 3_268_760
MOLDURA_SET = frozenset((1, 2, 3, 4, 5, 6, 10, 11, 15, 16, 20, 21, 22, 23, 24, 25))
LINHAS_5X5 = (
    frozenset(range(1, 6)),
    frozenset(range(6, 11)),
    frozenset(range(11, 16)),
    frozenset(range(16, 21)),
    frozenset(range(21, 26)),
)
COLUNAS_5X5 = tuple(frozenset(range(c, 26, 5)) for c in range(1, 6))


def exigir(cond: bool, msg: str) -> None:
    if not cond:
        raise RuntimeError(f"VERIFICACAO FALHOU: {msg}")


def sha256_arquivo(caminho: Path) -> str:
    return hashlib.sha256(caminho.read_bytes()).hexdigest()


def empacotar_fracao(val: Fraction) -> Dict[str, Any]:
    f = float(val)
    return {
        "numerador": val.numerator,
        "denominador": val.denominator,
        "fracao_str": f"{val.numerator}/{val.denominator}",
        "float64": f,
        "float64_hex": f.hex(),
    }


def empacotar_float(val: float) -> Dict[str, Any]:
    f = float(val)
    return {
        "float64": f,
        "float64_hex": f.hex(),
    }


def max_seq_dezenas(dezs: Sequence[int]) -> int:
    run = 1
    mrun = 1
    for i in range(1, len(dezs)):
        if dezs[i] == dezs[i - 1] + 1:
            run += 1
            if run > mrun:
                mrun = run
        else:
            run = 1
    return mrun


def calcular_np2_exato() -> Dict[int, int]:
    tab: Dict[int, int] = {}
    for c in range(5, 16):
        n0, n1, n2, n3 = c, 15 - c, 15 - c, 25 - 30 + c
        fav = 0
        for x0 in range(max(0, 2 * K_MIN - M_APOSTA), min(n0, M_APOSTA) + 1):
            c0 = math.comb(n0, x0)
            for x1 in range(max(0, K_MIN - x0), min(n1, M_APOSTA - x0) + 1):
                c01 = c0 * math.comb(n1, x1)
                for x2 in range(max(0, K_MIN - x0), min(n2, M_APOSTA - x0 - x1) + 1):
                    x3 = M_APOSTA - x0 - x1 - x2
                    if 0 <= x3 <= n3:
                        fav += c01 * math.comb(n2, x2) * math.comb(n3, x3)
        tab[c] = fav
    return tab


def auditar_zero_assert_proprio() -> Dict[str, Any]:
    src = Path(__file__).read_text(encoding="utf-8")
    tree = ast.parse(src, filename=str(Path(__file__)))
    n_asserts = sum(1 for node in ast.walk(tree) if isinstance(node, ast.Assert))
    exigir(n_asserts == 0, f"Script contem {n_asserts} instrucoes assert!")
    return {
        "arquivo": Path(__file__).name,
        "total_instrucoes_assert": n_asserts,
        "zero_assert_ok": True,
        "modo_otimizado_python_O": (not __debug__),
    }


def auditar_catalogo(
    j_esperado: int,
    caminho_json: Path,
    hashes_oficiais: Dict[str, str],
    np2: Dict[int, int],
    p1: Fraction,
    avaliar_carteira_etapa2: Any,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    exigir(caminho_json.is_file(), f"Catalogo ausente: {caminho_json}")

    sha_fisico = sha256_arquivo(caminho_json)
    exigir(
        sha_fisico == hashes_oficiais["fisico"],
        f"Hash fisico divergente em J={j_esperado}: {sha_fisico} != {hashes_oficiais['fisico']}",
    )

    doc = json.loads(caminho_json.read_text(encoding="utf-8"))
    jogos_raw = doc["jogos"]
    exigir(isinstance(jogos_raw, list) and len(jogos_raw) == j_esperado, f"Quantidade invalida em J={j_esperado}")

    # Hash canonico exatamente como definido em catalogo_lotofacil_10000/leitor.py
    serial_jogos = json.dumps(jogos_raw, separators=(",", ":"))
    sha_jogos = hashlib.sha256(serial_jogos.encode("utf-8")).hexdigest()
    exigir(
        sha_jogos == hashes_oficiais["jogos"],
        f"Hash de jogos divergente em J={j_esperado}: {sha_jogos} != {hashes_oficiais['jogos']}",
    )

    doc_sem_hash = {k: v for k, v in doc.items() if k != "sha256_documento_catalogo"}
    sha_doc = hashlib.sha256(
        json.dumps(doc_sem_hash, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    exigir(
        sha_doc == hashes_oficiais["documento"],
        f"Hash de documento divergente em J={j_esperado}: {sha_doc} != {hashes_oficiais['documento']}",
    )

    # Validacao independente de cada bilhete
    jogos_tuplas: List[Tuple[int, ...]] = []
    masks: List[int] = []
    u_d = [0] * N_UNIV
    u_ab = [[0] * N_UNIV for _ in range(N_UNIV)]
    max_seq_global = 0
    jogos_seq_ge_5 = 0
    jogos_seq_ge_7 = 0
    dist_max_seq: Dict[int, int] = {}
    assinaturas = set()
    linhas_tot = [0] * 5
    colunas_tot = [0] * 5

    cov1_set = set()
    cov2_set = set()
    cov3_set = set()
    cov4_set = set()

    for idx, jg in enumerate(jogos_raw):
        exigir(isinstance(jg, list) and len(jg) == M_APOSTA, f"Jogo {idx} tamanho != 15")
        t_ord = tuple(sorted(jg))
        exigir(
            len(set(t_ord)) == M_APOSTA and t_ord[0] >= 1 and t_ord[-1] <= N_UNIV and list(t_ord) == jg,
            f"Jogo {idx} fora do formato canonico ordenado 1..25",
        )
        jogos_tuplas.append(t_ord)
        m = 0
        for d in t_ord:
            m |= 1 << (d - 1)
            u_d[d - 1] += 1
        masks.append(m)

        for i in range(M_APOSTA):
            a = t_ord[i] - 1
            for k in range(i + 1, M_APOSTA):
                u_ab[a][t_ord[k] - 1] += 1

        ms = max_seq_dezenas(t_ord)
        dist_max_seq[ms] = dist_max_seq.get(ms, 0) + 1
        if ms > max_seq_global:
            max_seq_global = ms
        if ms >= 5:
            jogos_seq_ge_5 += 1
        if ms >= 7:
            jogos_seq_ge_7 += 1

        pares_cnt = sum(1 for d in t_ord if d % 2 == 0)
        mold_cnt = sum(1 for d in t_ord if d in MOLDURA_SET)
        soma_val = sum(t_ord)
        assinaturas.add((pares_cnt, mold_cnt, soma_val // 15))
        for r_i, lset in enumerate(LINHAS_5X5):
            linhas_tot[r_i] += sum(1 for d in t_ord if d in lset)
        for c_i, cset in enumerate(COLUNAS_5X5):
            colunas_tot[c_i] += sum(1 for d in t_ord if d in cset)

        if len(cov1_set) < 25:
            cov1_set.update(t_ord)
        if len(cov2_set) < 300:
            cov2_set.update(itertools.combinations(t_ord, 2))
        if len(cov3_set) < 2300:
            cov3_set.update(itertools.combinations(t_ord, 3))
        if len(cov4_set) < 12650:
            cov4_set.update(itertools.combinations(t_ord, 4))

    jogos_unicos = len(set(jogos_tuplas))
    duplicatas = j_esperado - jogos_unicos
    exigir(duplicatas == 0, f"Catalogo J={j_esperado} contem duplicatas!")

    # Histograma exato de todas as intersecoes pareadas
    hist = [0] * 16
    for i in range(j_esperado):
        mi = masks[i]
        for k in range(i + 1, j_esperado):
            hist[(mi & masks[k]).bit_count()] += 1

    n_pares = j_esperado * (j_esperado - 1) // 2
    exigir(sum(hist) == n_pares, f"Soma histograma != C(J,2) em J={j_esperado}")

    # Conferencias exatas de Fubini (ordens 1 e 2)
    soma_u_d_sq = sum(u * u for u in u_d)
    pares_300_vals = [u_ab[a][b] for a in range(N_UNIV) for b in range(a + 1, N_UNIV)]
    exigir(len(pares_300_vals) == 300, "Total de pares != 300")
    soma_u_ab_sq = sum(v * v for v in pares_300_vals)
    soma_inter = sum(c * hist[c] for c in range(16))
    exigir(soma_inter == (soma_u_d_sq - 15 * j_esperado) // 2, "Fubini ordem 1 falhou!")
    soma_c2 = sum((c * (c - 1) // 2) * hist[c] for c in range(16))
    exigir(soma_c2 == (soma_u_ab_sq - 105 * j_esperado) // 2, "Fubini ordem 2 falhou!")

    # Categoria 2: metricas racionais exatas em Fraction
    mu_d = Fraction(3 * j_esperado, 5)
    ss_obs_f = sum((Fraction(u, 1) - mu_d) ** 2 for u in u_d)
    media_i_f = Fraction(soma_inter, n_pares)
    var_i_f = sum(Fraction(hist[c], n_pares) * (Fraction(c, 1) - media_i_f) ** 2 for c in range(5, 16))

    media_u_ab_f = Fraction(7 * j_esperado, 20)
    var_u_ab_f = Fraction(soma_u_ab_sq, 300) - media_u_ab_f * media_u_ab_f
    cv300_sq_f = var_u_ab_f / (media_u_ab_f * media_u_ab_f)

    pares_ge_13 = hist[13] + hist[14] + hist[15]
    pct_ge_13_f = Fraction(100 * pares_ge_13, n_pares)

    p1_sq = p1 * p1
    p2_f = {c: Fraction(np2[c], ESPACO) for c in range(5, 16)}
    soma_p2_f = sum(Fraction(hist[c], 1) * p2_f[c] for c in range(5, 16))
    cov_p2_f = soma_p2_f - Fraction(n_pares, 1) * p1_sq
    var_ind_f = Fraction(j_esperado, 1) * p1 * (Fraction(1, 1) - p1)
    var_dep_f = var_ind_f + 2 * cov_p2_f

    # S_prob exato em Fraction (identico a etapa2_funcao_objetivo.py)
    i_min_f = Fraction(9 * j_esperado - 15, j_esperado - 1)
    s_i_min_int = (9 * j_esperado - 15) * j_esperado // 2
    c_low = i_min_f.numerator // i_min_f.denominator
    c_high = c_low + (1 if i_min_f > c_low else 0)
    p2_ref_f = p2_f[c_low] + (i_min_f - c_low) * (p2_f[c_high] - p2_f[c_low])
    soma_p2_max_f = Fraction(n_pares, 1) * p1
    soma_p2_ref_min_f = Fraction(n_pares, 1) * p2_ref_f
    s_prob_f = (soma_p2_max_f - soma_p2_f) / (soma_p2_max_f - soma_p2_ref_min_f)

    # S_div exato em Fraction (usando i_min_f racional exato)
    s_i_max_int = 15 * n_pares
    exc_med_f = Fraction(soma_inter - s_i_min_int, s_i_max_int - s_i_min_int)
    denom_pico_f = Fraction(15, 1) - i_min_f
    e_pico_f = sum(
        Fraction(hist[c], n_pares) * ((max(Fraction(0, 1), Fraction(c, 1) - i_min_f) / denom_pico_f) ** 2)
        for c in range(5, 16)
        if hist[c] > 0
    )
    s_div_f = Fraction(1, 1) - (exc_med_f + e_pico_f) / 2

    # S_div_est exato em Fraction
    total_marcas = 15 * j_esperado
    alvo_l_f = Fraction(total_marcas, 5)
    desv_l_f = sum(abs(Fraction(x, 1) - alvo_l_f) for x in linhas_tot)
    desv_c_f = sum(abs(Fraction(x, 1) - alvo_l_f) for x in colunas_tot)
    desv_norm_max_f = Fraction(8 * total_marcas, 5)
    eq_5x5_f = Fraction(1, 1) - (desv_l_f + desv_c_f) / (2 * desv_norm_max_f)
    s_div_est_f = Fraction(3, 5) * Fraction(len(assinaturas), j_esperado) + Fraction(2, 5) * eq_5x5_f

    # Categoria 3: metricas com raiz quadrada / float64 integral + hex binario
    std_300_val = math.sqrt(float(var_u_ab_f))
    cv300_pct_via_sq = 100.0 * math.sqrt(float(cv300_sq_f))
    cv300_pct_via_std = 100.0 * std_300_val / float(media_u_ab_f)

    # Avaliacao oficial via lotofacil_modo4/etapa2_funcao_objetivo.py congelada
    av_e2 = avaliar_carteira_etapa2(jogos_tuplas, pool=list(range(1, 26)))
    comp_e2 = av_e2["componentes"]
    det_prob_e2 = av_e2["detalhes"]["probabilidade_conjunta"]["separacao_indicadores_secao3"]["3_probabilidade_conjunta_carteira"]

    # Conferencia de consistencia entre independente e etapa2 congelada (<= 1e-12)
    div_s_prob = abs(float(s_prob_f) - float(comp_e2["probabilidade_conjunta"]))
    div_s_div = abs(float(s_div_f) - float(comp_e2["diversificacao_sobreposicao"]))
    div_s_est = abs(float(s_div_est_f) - float(comp_e2["diversidade_estrutural"]))
    div_cov_p2 = abs(float(cov_p2_f) - float(det_prob_e2["soma_covariancias_pares_float"]))
    div_var_dep = abs(float(var_dep_f) - float(det_prob_e2["variancia_bilhetes_dependente_exata"]))
    exigir(max(div_s_prob, div_s_div, div_s_est) <= 1e-12, f"Divergencia > 1e-12 vs etapa2 em J={j_esperado}")
    exigir(max(div_cov_p2, div_var_dep) <= 1e-10, f"Divergencia cov_p2/var_dep vs etapa2 em J={j_esperado}")

    # Extrair cabecalho original e calcular divergencias exatas (recalculado - cabecalho)
    mq_orig = doc.get("metricas_qualidade", {})
    comp_orig = mq_orig.get("componentes", {})

    def comp_cab(chave_cab: str, valor_cab: Any, valor_recalc: float) -> Dict[str, Any]:
        if valor_cab is None:
            return {
                "presente_no_cabecalho": False,
                "valor_cabecalho": None,
                "valor_recalculado": valor_recalc,
                "divergencia_abs": None,
            }
        v_c = float(valor_cab)
        return {
            "presente_no_cabecalho": True,
            "valor_cabecalho": valor_cab,
            "valor_recalculado": valor_recalc,
            "divergencia_recalc_menos_cab": valor_recalc - v_c,
            "divergencia_abs": abs(valor_recalc - v_c),
        }

    comparacao_cabecalho = {
        "funcao_objetivo_F": comp_cab("funcao_objetivo_F", mq_orig.get("funcao_objetivo_F"), float(av_e2["funcao_objetivo_F"])),
        "S_cov": comp_cab("cobertura_combinatoria", comp_orig.get("cobertura_combinatoria"), float(comp_e2["cobertura_combinatoria"])),
        "S_prob": comp_cab("probabilidade_conjunta", comp_orig.get("probabilidade_conjunta"), float(comp_e2["probabilidade_conjunta"])),
        "S_div": comp_cab("diversificacao_sobreposicao", comp_orig.get("diversificacao_sobreposicao"), float(comp_e2["diversificacao_sobreposicao"])),
        "S_dist": comp_cab("distribuicao_dezenas", comp_orig.get("distribuicao_dezenas"), float(comp_e2["distribuicao_dezenas"])),
        "S_cb": comp_cab("custo_beneficio", comp_orig.get("custo_beneficio"), float(comp_e2["custo_beneficio"])),
        "S_div_est": comp_cab("diversidade_estrutural", comp_orig.get("diversidade_estrutural"), float(comp_e2["diversidade_estrutural"])),
        "ss_observado": comp_cab("ss_observado", mq_orig.get("ss_observado"), float(ss_obs_f)),
        "p2_covariancia_esperada_Var_dep": comp_cab("p2_covariancia_esperada", mq_orig.get("p2_covariancia_esperada"), float(var_dep_f)),
        "soma_covariancias_p2": comp_cab("soma_covariancias_p2", mq_orig.get("soma_covariancias_p2"), float(cov_p2_f)),
        "maior_sequencia_consecutiva": comp_cab("maior_sequencia_consecutiva", mq_orig.get("maior_sequencia_consecutiva"), float(max_seq_global)),
        "pares_eq_14": comp_cab("pares_eq_14", mq_orig.get("pares_eq_14"), float(hist[14])),
        "pct_pares_ge_13": comp_cab("pct_pares_ge_13", mq_orig.get("pct_pares_ge_13"), float(pct_ge_13_f)),
        "pares_300_cv_pct": comp_cab("pares_300_cv_pct", mq_orig.get("pares_300_cv_pct"), cv300_pct_via_sq),
        "assinaturas_distintas": comp_cab("assinaturas_distintas", mq_orig.get("assinaturas_distintas"), float(len(assinaturas))),
    }

    return {
        "tempo_auditoria_s": round(time.perf_counter() - t0, 3),
        "identificacao_e_custodia": {
            "identificador": doc.get("identificador"),
            "caminho_origem": str(caminho_json),
            "sha256_arquivo_fisico": sha_fisico,
            "sha256_arquivo_fisico_confere_leitor": True,
            "sha256_jogos_canonicos": sha_jogos,
            "sha256_jogos_canonicos_confere_leitor": True,
            "sha256_documento_catalogo": sha_doc,
            "sha256_documento_catalogo_confere_leitor": True,
            "algoritmo_utilizado": doc.get("algoritmo_utilizado"),
            "semente": doc.get("semente"),
        },
        "categoria_1_inteiros_exatos": {
            "J": j_esperado,
            "jogos_unicos": jogos_unicos,
            "duplicatas": duplicatas,
            "max_seq": max_seq_global,
            "jogos_seq_ge_5": jogos_seq_ge_5,
            "jogos_seq_ge_7": jogos_seq_ge_7,
            "distribuicao_max_seq": {str(k): dist_max_seq[k] for k in sorted(dist_max_seq)},
            "cobertura_t1": len(cov1_set),
            "cobertura_t2": len(cov2_set),
            "cobertura_t3": len(cov3_set),
            "cobertura_t4": len(cov4_set),
            "pares_avaliados": n_pares,
            "k_max": max(c for c in range(16) if hist[c] > 0),
            "histograma_intersecoes": {str(c): hist[c] for c in range(5, 16) if hist[c] > 0},
            "pares_eq_13": hist[13],
            "pares_eq_14": hist[14],
            "pares_eq_15": hist[15],
            "pares_ge_13": pares_ge_13,
            "u_d_min": min(u_d),
            "u_d_max": max(u_d),
            "u_d_amplitude": max(u_d) - min(u_d),
            "u_ab_min": min(pares_300_vals),
            "u_ab_max": max(pares_300_vals),
            "soma_u_d_sq": soma_u_d_sq,
            "soma_u_ab_sq": soma_u_ab_sq,
            "assinaturas_distintas": len(assinaturas),
            "linhas_5x5": linhas_tot,
            "colunas_5x5": colunas_tot,
        },
        "categoria_2_racionais_exatos": {
            "SS_obs": empacotar_fracao(ss_obs_f),
            "media_I": empacotar_fracao(media_i_f),
            "Var_I": empacotar_fracao(var_i_f),
            "media_u_ab": empacotar_fracao(media_u_ab_f),
            "var_u_ab": empacotar_fracao(var_u_ab_f),
            "cv300_quadrado": empacotar_fracao(cv300_sq_f),
            "pct_pares_ge_13": empacotar_fracao(pct_ge_13_f),
            "cov_p2": empacotar_fracao(cov_p2_f),
            "Var_ind": empacotar_fracao(var_ind_f),
            "Var_dep": empacotar_fracao(var_dep_f),
            "S_prob_exato": empacotar_fracao(s_prob_f),
            "S_div_exato": empacotar_fracao(s_div_f),
            "S_div_est_exato": empacotar_fracao(s_div_est_f),
        },
        "categoria_3_float64_e_raiz_quadrada": {
            "std_300": empacotar_float(std_300_val),
            "cv300_pct_via_sqrt_cv_sq": empacotar_float(cv300_pct_via_sq),
            "cv300_pct_via_std_sobre_media": empacotar_float(cv300_pct_via_std),
            "diferenca_ulp_cv300_abs": abs(cv300_pct_via_sq - cv300_pct_via_std),
            "etapa2_congelada": {
                "F_MODO4": empacotar_float(av_e2["funcao_objetivo_F"]),
                "S_cov": empacotar_float(comp_e2["cobertura_combinatoria"]),
                "S_prob": empacotar_float(comp_e2["probabilidade_conjunta"]),
                "S_div": empacotar_float(comp_e2["diversificacao_sobreposicao"]),
                "S_dist": empacotar_float(comp_e2["distribuicao_dezenas"]),
                "S_cb": empacotar_float(comp_e2["custo_beneficio"]),
                "S_div_est": empacotar_float(comp_e2["diversidade_estrutural"]),
            },
            "divergencias_independente_vs_etapa2": {
                "S_prob": div_s_prob,
                "S_div": div_s_div,
                "S_div_est": div_s_est,
                "cov_p2": div_cov_p2,
                "Var_dep": div_var_dep,
            },
        },
        "comparacao_cabecalho_original_vs_recalculo": comparacao_cabecalho,
    }


def main() -> int:
    t0 = time.perf_counter()
    ast_info = auditar_zero_assert_proprio()

    exigir(ETAPA2_PATH.is_file() and LEITOR_PATH.is_file(), "Repositorio B2B LOTERIAS inacessivel")
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))

    from lotofacil_modo4.etapa2_funcao_objetivo import (
        VERSAO_MODELO_OBJETIVO_ETAPA2,
        avaliar_carteira_etapa2,
    )
    from catalogo_lotofacil_10000.leitor import (
        HASH_DOCUMENTO_OFICIAL_J1000,
        HASH_DOCUMENTO_OFICIAL_J2000,
        HASH_DOCUMENTO_OFICIAL_J5000,
        HASH_FISICO_OFICIAL_J1000,
        HASH_FISICO_OFICIAL_J2000,
        HASH_FISICO_OFICIAL_J5000,
        HASH_JOGOS_OFICIAL_J1000,
        HASH_JOGOS_OFICIAL_J2000,
        HASH_JOGOS_OFICIAL_J5000,
    )

    hashes_por_j = {
        1000: {"fisico": HASH_FISICO_OFICIAL_J1000, "jogos": HASH_JOGOS_OFICIAL_J1000, "documento": HASH_DOCUMENTO_OFICIAL_J1000},
        2000: {"fisico": HASH_FISICO_OFICIAL_J2000, "jogos": HASH_JOGOS_OFICIAL_J2000, "documento": HASH_DOCUMENTO_OFICIAL_J2000},
        5000: {"fisico": HASH_FISICO_OFICIAL_J5000, "jogos": HASH_JOGOS_OFICIAL_J5000, "documento": HASH_DOCUMENTO_OFICIAL_J5000},
    }

    np2 = calcular_np2_exato()
    p1 = Fraction(sum(math.comb(15, k) * math.comb(10, 15 - k) for k in range(11, 16)), ESPACO)

    catalogos_res = {}
    for j_val, caminho in CATALOGOS_ALVO:
        catalogos_res[f"J{j_val}"] = auditar_catalogo(
            j_esperado=j_val,
            caminho_json=caminho,
            hashes_oficiais=hashes_por_j[j_val],
            np2=np2,
            p1=p1,
            avaliar_carteira_etapa2=avaliar_carteira_etapa2,
        )

    saida = {
        "etapa": "EXTRACAO_SOMENTE_LEITURA_REFERENCIA_HISTORICA_D1BABF1",
        "executado_em_utc": datetime.now(timezone.utc).isoformat(),
        "tempo_total_s": round(time.perf_counter() - t0, 3),
        "governanca": {
            "somente_leitura_no_repositorio": True,
            "alteracoes_no_repositorio": False,
            "selagem_v2_executada": False,
            "codigo_motor_v4_criado": False,
            "carteira_gerada": False,
            "api_alterada": False,
        },
        "auditoria_ast": ast_info,
        "juiz_oficial_utilizado": {
            "arquivo": str(ETAPA2_PATH),
            "versao": VERSAO_MODELO_OBJETIVO_ETAPA2,
            "sha256": sha256_arquivo(ETAPA2_PATH),
            "leitor_catalogo_sha256": sha256_arquivo(LEITOR_PATH),
        },
        "catalogos_historicos_d1babf1": catalogos_res,
    }

    def limpar_tempos(obj: Any) -> Any:
        if isinstance(obj, dict):
            return {
                k: limpar_tempos(v)
                for k, v in obj.items()
                if not k.startswith("tempo_")
            }
        if isinstance(obj, list):
            return [limpar_tempos(x) for x in obj]
        return obj

    canon_obj = {k: v for k, v in saida.items() if k not in ("executado_em_utc", "tempo_total_s", "auditoria_ast")}
    canon_bytes = json.dumps(limpar_tempos(canon_obj), sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    saida["sha256_resultados_historicos_canonico"] = hashlib.sha256(canon_bytes).hexdigest()

    OUT_JSON.write_text(json.dumps(saida, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Resumo compacto no stdout
    resumo = {
        "arquivo_salvo": str(OUT_JSON),
        "modo_python_O": ast_info["modo_otimizado_python_O"],
        "zero_assert_ok": ast_info["zero_assert_ok"],
        "tempo_total_s": saida["tempo_total_s"],
        "etapa2_sha256": saida["juiz_oficial_utilizado"]["sha256"],
        "sha256_resultados_historicos_canonico": saida["sha256_resultados_historicos_canonico"],
        "resumo_catalogos": {
            k: {
                "max_seq": v["categoria_1_inteiros_exatos"]["max_seq"],
                "jogos_seq_ge_5": v["categoria_1_inteiros_exatos"]["jogos_seq_ge_5"],
                "SS_obs": v["categoria_2_racionais_exatos"]["SS_obs"]["fracao_str"],
                "pares_14": v["categoria_1_inteiros_exatos"]["pares_eq_14"],
                "pares_ge_13": v["categoria_1_inteiros_exatos"]["pares_ge_13"],
                "pct_pares_ge_13_float64": v["categoria_2_racionais_exatos"]["pct_pares_ge_13"]["float64"],
                "cv300_pct_float64": v["categoria_3_float64_e_raiz_quadrada"]["cv300_pct_via_sqrt_cv_sq"]["float64"],
                "cv300_pct_hex": v["categoria_3_float64_e_raiz_quadrada"]["cv300_pct_via_sqrt_cv_sq"]["float64_hex"],
                "cov_p2_float64": v["categoria_2_racionais_exatos"]["cov_p2"]["float64"],
                "S_div_float64": v["categoria_3_float64_e_raiz_quadrada"]["etapa2_congelada"]["S_div"]["float64"],
                "F_MODO4_float64": v["categoria_3_float64_e_raiz_quadrada"]["etapa2_congelada"]["F_MODO4"]["float64"],
                "assinaturas": v["categoria_1_inteiros_exatos"]["assinaturas_distintas"],
            }
            for k, v in catalogos_res.items()
        },
    }
    print(json.dumps(resumo, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
