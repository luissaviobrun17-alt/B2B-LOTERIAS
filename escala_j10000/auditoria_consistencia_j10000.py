# -*- coding: utf-8 -*-
"""
AUDITORIA MATEMATICA COMPLEMENTAR DE CONSISTENCIA (J=10.000)
============================================================
Escopo estritamente restrito a scratch/escala_j10000/:
  - Sem piloto, sem geracao de carteira e sem qualquer alteracao no repositorio.
  - Zero instrucoes `assert` (verificado via AST e validado sob `python` e `python -O`).

Verifica e persiste com aritmetica exata (inteiros / Fraction):
  1. Prova formal da cota deterministica de bilhetes livres em V_6 pelo grau maximo
     Delta(G_14[V_6]) <= Delta(J(25,15)) = 150 (151 bloqueados por escolha), reconciliando
     m = 9.999 (1.278.178 livres) e m = 10.000 (1.278.027 livres) e separando o grau medio
     139,8227 exclusivamente para a heuristica de Poisson;
  2. Verificacao adicional de igualdade Delta(G_14[V_6]) = 150 via testemunha explicita B* in V_6
     cujos 150 vizinhos de intersecao 14 pertencem integralmente a V_6;
  3. Revalidacao independente (DP exata vs enumeracao exaustiva registrada) de todas as 25 classes
     de cor de Graham-Sloane em V_6 (r = 0..24) e verificacao formal/computacional de independencia;
  4. Conferencia numerica exata (< 1e-12) das formulas oficiais congeladas da Etapa 2
     (S_prob, S_div, S_div_est e F_MODO4) contra a carteira homologada J=5.000 (B32 / seed 2029),
     incluindo o benchmark hipergeometrico exato de S_div em J=5.000 e J=10.000;
  5. Auditoria AST (zero instrucoes `assert`) sobre os scripts de scratch/escala_j10000/ e registro
     de execucao sob `python` (__debug__=True) e `python -O` (__debug__=False).
"""
from __future__ import annotations

import ast
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import sys
import time
from typing import Any, Dict, List, Tuple

DIR_J10K = Path(__file__).resolve().parent
SCRIPT_REV = DIR_J10K / "revisao_matematica_j10000.py"
JSON_REV = DIR_J10K / "resultado_revisao_matematica_j10000.json"
REF_J5000_RESUMO = (
    DIR_J10K.parent
    / "escala_j5000_ciclo2"
    / "bateria_10_ensaios"
    / "B32_seed2029"
    / "resumo_ensaio.json"
)
OUT_JSON = DIR_J10K / "relatorio_auditoria_consistencia_j10000.json"

N_UNIV = 25
M_APOSTA = 15
K_MIN = 11
ESPACO = math.comb(N_UNIV, M_APOSTA)  # 3.268.760


def exigir(cond: bool, msg: str) -> None:
    if not cond:
        raise RuntimeError(f"AUDITORIA FALHOU: {msg}")


def max_seq_consecutiva(dezenas: Tuple[int, ...]) -> int:
    run = 1
    melhor = 1
    for i in range(1, len(dezenas)):
        if dezenas[i] == dezenas[i - 1] + 1:
            run += 1
            if run > melhor:
                melhor = run
        else:
            run = 1
    return melhor


def sha256_arquivo(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def auditar_ast_zero_assert(arquivos: List[Path]) -> Dict[str, Any]:
    rel: Dict[str, Any] = {}
    todos_ok = True
    for arq in arquivos:
        codigo = arq.read_text(encoding="utf-8")
        arvore = ast.parse(codigo, filename=str(arq))
        linhas_assert = [
            int(getattr(node, "lineno", -1))
            for node in ast.walk(arvore)
            if isinstance(node, ast.Assert)
        ]
        ok = len(linhas_assert) == 0
        if not ok:
            todos_ok = False
        rel[arq.name] = {
            "caminho": str(arq),
            "sha256": sha256_arquivo(arq),
            "total_instrucoes_assert": len(linhas_assert),
            "linhas_assert": linhas_assert,
            "zero_assert_ok": ok,
        }
    exigir(todos_ok, "Encontrada instrucao `assert` proibida em script da revisao!")
    return {
        "todos_zero_assert_ok": todos_ok,
        "arquivos": rel,
    }


def verificar_cota_deterministica_e_testemunha(rev: Dict[str, Any]) -> Dict[str, Any]:
    v6_exato = int(rev["ponto1_viabilidade_v6_e_graham_sloane"]["dp_exata"]["v6_exato_dp"])
    v6_enum = int(rev["ponto1_viabilidade_v6_e_graham_sloane"]["enumeracao_exaustiva"]["v6_exato_enumeracao"])
    exigir(v6_exato == 2_788_027 and v6_enum == 2_788_027, "Divergencia em |V_6| exato!")

    arestas_v6 = int(
        rev["ponto1_viabilidade_v6_e_graham_sloane"]["enumeracao_exaustiva"]["grafo_intersecao_14_em_V6"][
            "arestas_inter14_exatas_em_V6"
        ]
    )
    grau_medio_frac = Fraction(2 * arestas_v6, v6_exato)
    grau_medio_float = float(grau_medio_frac)
    exigir(abs(grau_medio_float - 139.8227) < 1e-4, "Grau medio exato fora do esperado!")

    # 1. Prova pelo grau maximo do grafo de Johnson J(25, 15):
    grau_max_johnson = M_APOSTA * (N_UNIV - M_APOSTA)  # 15 * 10 = 150
    exigir(grau_max_johnson == 150, "Grau de J(25,15) != 150")
    bloqueio_max_por_escolha = 1 + grau_max_johnson  # 151

    # Cota deterministica incondicional: |V_6 \ U_{i=1}^m N_{V_6}[B_i]| >= |V_6| - 151 * m
    cota_m9999 = v6_exato - bloqueio_max_por_escolha * 9_999
    cota_m10000 = v6_exato - bloqueio_max_por_escolha * 10_000
    exigir(cota_m9999 == 1_278_178, f"Cota m=9999 inesperada: {cota_m9999}")
    exigir(cota_m10000 == 1_278_027, f"Cota m=10000 inesperada: {cota_m10000}")

    # Contrastar explicitamente com o calculo invalido por grau medio (registrado apenas para demonstrar nao uso)
    valor_invalido_se_usasse_grau_medio = round(v6_exato - (1.0 + grau_medio_float) * 9_999, 2)
    exigir(abs(valor_invalido_se_usasse_grau_medio - cota_m9999) > 100_000, "Contraste de cota inconsistente")

    # 2. Verificacao adicional (nao necessaria para a validade da cota):
    #    Testemunha explicita B* em V_6 demonstrando igualdade exata Delta(G_14[V_6]) = 150.
    testemunha = (1, 2, 4, 5, 7, 8, 10, 11, 13, 14, 16, 17, 19, 20, 22)
    exigir(len(testemunha) == M_APOSTA and len(set(testemunha)) == M_APOSTA, "Testemunha invalida")
    exigir(min(testemunha) >= 1 and max(testemunha) <= N_UNIV, "Testemunha fora de 1..25")
    seq_testemunha = max_seq_consecutiva(testemunha)
    exigir(seq_testemunha <= 6, "Testemunha fora de V_6")

    externas = tuple(d for d in range(1, N_UNIV + 1) if d not in testemunha)
    exigir(len(externas) == N_UNIV - M_APOSTA, "Complemento da testemunha != 10")

    vizinhos_gerados = 0
    vizinhos_em_v6 = 0
    maior_seq_entre_vizinhos = 0
    for u in testemunha:
        base = [d for d in testemunha if d != u]
        for v in externas:
            viz = tuple(sorted(base + [v]))
            exigir(len(set(testemunha) & set(viz)) == 14, "Intersecao do vizinho != 14")
            vizinhos_gerados += 1
            s_viz = max_seq_consecutiva(viz)
            if s_viz > maior_seq_entre_vizinhos:
                maior_seq_entre_vizinhos = s_viz
            if s_viz <= 6:
                vizinhos_em_v6 += 1

    exigir(vizinhos_gerados == 150 and vizinhos_em_v6 == 150, "Testemunha nao atingiu grau 150 em V_6")

    # 3. Heuristicas de Poisson (claramente separadas da prova deterministica)
    poisson_grau150_pct = round(100.0 * math.exp(-9_999 * 150.0 / v6_exato), 4)
    poisson_grau_medio_pct = round(100.0 * math.exp(-9_999 * grau_medio_float / v6_exato), 4)

    return {
        "v6_exato": v6_exato,
        "grau_regular_johnson_J25_15": grau_max_johnson,
        "cota_grau_maximo_em_V6": "Delta(G_14[V_6]) <= 150 (condicao suficiente para a cota deterministica)",
        "bloqueio_maximo_por_escolha": bloqueio_max_por_escolha,
        "cota_deterministica_incondicional": {
            "formula": "|V_6 \\ U_{i=1}^m N_{V_6}[B_i]| >= 2.788.027 - 151 * m",
            "antes_da_10000a_escolha_m_9999": {
                "m": 9_999,
                "max_bloqueados": 151 * 9_999,
                "min_livres_garantidos": cota_m9999,
                "fracao_minima_v6_pct": round(100.0 * cota_m9999 / v6_exato, 4),
            },
            "apos_10000_escolhas_m_10000": {
                "m": 10_000,
                "max_bloqueados": 151 * 10_000,
                "min_livres_garantidos": cota_m10000,
                "fracao_minima_v6_pct": round(100.0 * cota_m10000 / v6_exato, 4),
            },
        },
        "verificacao_adicional_igualdade_delta_150": {
            "status_logico": "verificacao_adicional_nao_necessaria_para_a_cota_inferior",
            "testemunha_B_estrela": list(testemunha),
            "max_seq_testemunha": seq_testemunha,
            "vizinhos_johnson_verificados": vizinhos_gerados,
            "vizinhos_em_V6": vizinhos_em_v6,
            "maior_max_seq_entre_150_vizinhos": maior_seq_entre_vizinhos,
            "grau_induzido_exato_testemunha": vizinhos_em_v6,
            "prova_Delta_igual_150": vizinhos_em_v6 == 150,
        },
        "separacao_grau_medio_e_heuristicas": {
            "arestas_inter14_exatas_em_V6": arestas_v6,
            "grau_medio_exato_em_V6_fracao": f"{grau_medio_frac.numerator}/{grau_medio_frac.denominator}",
            "grau_medio_exato_em_V6": round(grau_medio_float, 6),
            "usado_na_cota_deterministica": False,
            "valor_erroneo_se_multiplicasse_grau_medio_m9999": valor_invalido_se_usasse_grau_medio,
            "heuristica_poisson_grau_150_m9999_pct": poisson_grau150_pct,
            "heuristica_poisson_grau_medio_V6_m9999_pct": poisson_grau_medio_pct,
            "nota_classificacao": "O grau medio 139,8227 entra apenas na heuristica de Poisson sob independencia, nunca na prova deterministica.",
        },
    }


def verificar_25_classes_graham_sloane(rev: Dict[str, Any]) -> Dict[str, Any]:
    # 1. Recomputacao independente por DP exata das 25 classes em V_6
    dp: Dict[Tuple[int, int, int], int] = {(0, 0, 0): 1}
    for pos in range(N_UNIV):
        nxt: Dict[Tuple[int, int, int], int] = {}
        for (ones, run, smod), cnt in dp.items():
            k0 = (ones, 0, smod)
            nxt[k0] = nxt.get(k0, 0) + cnt
            if ones < M_APOSTA and run < 6:
                k1 = (ones + 1, run + 1, (smod + pos) % N_UNIV)
                nxt[k1] = nxt.get(k1, 0) + cnt
        dp = nxt

    classes_dp = [0] * N_UNIV
    for (ones, _run, smod), cnt in dp.items():
        if ones == M_APOSTA:
            classes_dp[smod] += cnt

    classes_enum_rev = rev["ponto1_viabilidade_v6_e_graham_sloane"]["enumeracao_exaustiva"][
        "classes_graham_sloane_enumeracao"
    ]
    classes_dp_rev = rev["ponto1_viabilidade_v6_e_graham_sloane"]["dp_exata"][
        "classes_graham_sloane_em_v6"
    ]["tamanhos_por_classe_r"]

    exigir(classes_dp == classes_enum_rev == classes_dp_rev, "Divergencia nas 25 classes Graham-Sloane!")
    exigir(sum(classes_dp) == 2_788_027, "Soma das 25 classes != 2.788.027!")

    # 2. Verificacao formal exaustiva da propriedade de independencia sobre todos os 300 pares (u < v):
    #    Para quaisquer B1, B2 com |B1 inter B2| = 14, B1 \ B2 = {u}, B2 \ B1 = {v}, u != v em 0..24.
    #    Logo sum(B1) - sum(B2) = u - v (mod 25) != 0, impedindo mesma classe de cor.
    pares_testados = 0
    colisoes_mod25 = 0
    for u in range(N_UNIV):
        for v in range(u + 1, N_UNIV):
            pares_testados += 1
            if (v - u) % N_UNIV == 0:
                colisoes_mod25 += 1
    exigir(pares_testados == 300 and colisoes_mod25 == 0, "Falha na prova modular Graham-Sloane!")

    # 3. Verificacao empirica complementar: gerar 500 primeiros bilhetes reais da classe r=5 em V_6
    #    e conferir diretamente pares_14 = 0 e max_seq <= 6 entre todos os C(500, 2) = 124.750 pares.
    amostra_r5: List[int] = []
    limit = 1 << N_UNIV
    mask = (1 << M_APOSTA) - 1
    while mask < limit and len(amostra_r5) < 500:
        m1 = mask & (mask >> 1)
        m2 = m1 & (m1 >> 2)
        if (m2 & (m2 >> 2) & (mask >> 6)) == 0:
            s_idx = 0
            tmp = mask
            while tmp:
                lsb = tmp & -tmp
                s_idx += lsb.bit_length() - 1
                tmp ^= lsb
            if (s_idx % N_UNIV) == 5:
                amostra_r5.append(mask)
        c = mask & -mask
        r = mask + c
        mask = (((r ^ mask) >> 2) // c) | r

    exigir(len(amostra_r5) == 500, "Amostra da classe r=5 incompleta")
    pares_14_amostra = 0
    max_inter_amostra = 0
    for i in range(len(amostra_r5)):
        mi = amostra_r5[i]
        for j in range(i + 1, len(amostra_r5)):
            inter = (mi & amostra_r5[j]).bit_count()
            if inter > max_inter_amostra:
                max_inter_amostra = inter
            if inter >= 14:
                pares_14_amostra += 1
    exigir(pares_14_amostra == 0 and max_inter_amostra <= 13, "Intersecao >= 14 encontrada na classe r=5!")

    tabela_25 = [
        {
            "classe_r_mod_25": r,
            "tamanho_exato_em_V6": classes_dp[r],
            "fracao_de_V6_pct": round(100.0 * classes_dp[r] / 2_788_027, 6),
            "razao_sobre_J10000": round(classes_dp[r] / 10_000.0, 4),
        }
        for r in range(N_UNIV)
    ]

    return {
        "total_classes": N_UNIV,
        "soma_exata_25_classes": sum(classes_dp),
        "concordancia_dp_auditoria_vs_dp_rev_vs_enumeracao": True,
        "min_classe": min(classes_dp),
        "classes_que_atingem_min": [r for r, sz in enumerate(classes_dp) if sz == min(classes_dp)],
        "max_classe": max(classes_dp),
        "classes_que_atingem_max": [r for r, sz in enumerate(classes_dp) if sz == max(classes_dp)],
        "cota_pombal_teto": math.ceil(2_788_027 / N_UNIV),
        "prova_formal_independencia": {
            "definicao_cor": "r(B) = (sum_{z in B} z) mod 25, com z in {0, 1, ..., 24} (equivalente a (sum d - 15) mod 25 para d in 1..25)",
            "pares_distintos_u_v_verificados": pares_testados,
            "colisoes_v_menos_u_mod_25": colisoes_mod25,
            "conclusao": "Nenhum par com intersecao 14 pode compartilhar a mesma classe de cor; cada classe e um conjunto independente exato em G_14[V_6].",
            "verificacao_direta_amostra_500_bilhetes_r5": {
                "bilhetes_verificados": 500,
                "pares_verificados": 500 * 499 // 2,
                "max_intersecao_observada": max_inter_amostra,
                "pares_ge_14_observados": pares_14_amostra,
            },
        },
        "tabela_completa_25_classes": tabela_25,
    }


def verificar_formulas_oficiais_etapa2() -> Dict[str, Any]:
    exigir(REF_J5000_RESUMO.is_file(), f"Referencia J=5000 nao encontrada: {REF_J5000_RESUMO}")
    res5 = json.loads(REF_J5000_RESUMO.read_text(encoding="utf-8"))
    mf = res5["metricas_finais"]
    hist5 = {int(k): int(v) for k, v in mf["intersecoes"]["histograma"].items()}
    for c_miss in range(5, 16):
        hist5.setdefault(c_miss, 0)

    # Tabela exata p1, p2(c) e h_hyp(c)
    p1 = Fraction(sum(math.comb(15, k) * math.comb(10, 15 - k) for k in range(11, 16)), ESPACO)
    p2_f: Dict[int, Fraction] = {}
    h_hyp: Dict[int, Fraction] = {}
    for c in range(5, 16):
        h_hyp[c] = Fraction(math.comb(15, c) * math.comb(10, 15 - c), ESPACO)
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
        p2_f[c] = Fraction(fav, ESPACO)

    # 1. Conferencia exata de S_prob, S_div, S_div_est e F_MODO4 sobre B32 / seed 2029 (J=5.000)
    j5 = 5_000
    n_pares_5 = j5 * (j5 - 1) // 2
    s_i_min_5 = 25 * math.comb(3 * j5 // 5, 2)  # 112.462.500
    i_min_5_frac = Fraction(s_i_min_5, n_pares_5)
    i_min_5 = float(i_min_5_frac)

    # S_prob oficial (etapa2_funcao_objetivo.py linhas 906-956):
    soma_p2_pares_5 = sum(Fraction(hist5[c], 1) * p2_f[c] for c in range(5, 16))
    soma_p2_max_5 = Fraction(n_pares_5, 1) * p2_f[15]
    c_low_5 = i_min_5_frac.numerator // i_min_5_frac.denominator
    c_high_5 = c_low_5 + (1 if i_min_5_frac > c_low_5 else 0)
    p2_ref_5 = p2_f[c_low_5] + (i_min_5_frac - c_low_5) * (p2_f[c_high_5] - p2_f[c_low_5])
    soma_p2_ref_5 = Fraction(n_pares_5, 1) * p2_ref_5
    s_prob_calc_5 = min(1.0, max(0.0, float((soma_p2_max_5 - soma_p2_pares_5) / (soma_p2_max_5 - soma_p2_ref_5))))
    s_prob_reg_5 = float(mf["componentes"]["probabilidade_conjunta"])
    err_s_prob = abs(s_prob_calc_5 - s_prob_reg_5)
    exigir(err_s_prob <= 1e-12, f"Erro em S_prob: {err_s_prob}")

    # S_div oficial (etapa2_funcao_objetivo.py linhas 1140-1192):
    soma_inter_5 = sum(c * cnt for c, cnt in hist5.items())
    s_i_max_5 = 15 * n_pares_5
    excesso_medio_5 = max(0.0, (soma_inter_5 - s_i_min_5) / (s_i_max_5 - s_i_min_5))
    denom_pico_5 = max(1.0, 15.0 - i_min_5)
    soma_pen_pico_5 = sum(
        cnt * ((max(0.0, c - i_min_5) / denom_pico_5) ** 2)
        for c, cnt in hist5.items()
        if cnt > 0
    )
    e_pico_5 = soma_pen_pico_5 / n_pares_5
    s_div_calc_5 = min(1.0, max(0.0, 1.0 - (0.50 * excesso_medio_5 + 0.50 * e_pico_5)))
    s_div_reg_5 = float(mf["componentes"]["diversificacao_sobreposicao"])
    err_s_div = abs(s_div_calc_5 - s_div_reg_5)
    exigir(err_s_div <= 1e-12, f"Erro em S_div: {err_s_div}")

    # S_div_est oficial (etapa2_funcao_objetivo.py linhas 1329-1343):
    sigs_5 = int(mf["estrutura_e_consecutivos"]["assinaturas_distintas"])
    eq_5x5_5 = float(mf["estrutura_e_consecutivos"]["equilibrio_5x5"])
    s_div_est_calc_5 = min(1.0, max(0.0, 0.60 * (sigs_5 / j5) + 0.40 * eq_5x5_5))
    s_div_est_reg_5 = float(mf["componentes"]["diversidade_estrutural"])
    err_s_div_est = abs(s_div_est_calc_5 - s_div_est_reg_5)
    exigir(err_s_div_est <= 1e-12, f"Erro em S_div_est: {err_s_div_est}")

    # F_MODO4 oficial (etapa2_funcao_objetivo.py linhas 175-184 e 1487-1490):
    f_calc_5 = (
        0.30 * float(mf["componentes"]["cobertura_combinatoria"])
        + 0.25 * s_prob_calc_5
        + 0.20 * s_div_calc_5
        + 0.10 * float(mf["componentes"]["distribuicao_dezenas"])
        + 0.10 * float(mf["componentes"]["custo_beneficio"])
        + 0.05 * s_div_est_calc_5
    )
    f_reg_5 = float(mf["funcao_objetivo_F"])
    err_f = abs(f_calc_5 - f_reg_5)
    exigir(err_f <= 1e-12, f"Erro em F_MODO4: {err_f}")

    # 2. Benchmark hipergeometrico exato de S_div sob H(25,15,15) com SS_1 = 0 em J=5.000 e J=10.000
    benchmarks_s_div: Dict[str, Any] = {}
    for j in (5_000, 10_000):
        i_min_j = float(Fraction(9 * j - 15, j - 1))
        denom_j = 15.0 - i_min_j
        e_pico_h = sum(float(h_hyp[c]) * ((max(0.0, c - i_min_j) / denom_j) ** 2) for c in range(5, 16))
        s_div_h = 1.0 - 0.50 * e_pico_h
        # Teto absoluto de S_div_est em V_6 (|A_max(V_6)| = 520, eq_5x5 = 1.0)
        s_div_est_teto = 0.40 + 0.60 * (520 / j)
        benchmarks_s_div[f"J{j}"] = {
            "I_min": round(i_min_j, 8),
            "E_pico_hipergeometrica_H": round(e_pico_h, 8),
            "S_div_hipergeometrica_H_SS0": round(s_div_h, 8),
            "S_div_est_teto_absoluto_V6": round(s_div_est_teto, 6),
        }

    # 3. Verificacao da ausencia de saturacao do clip [0, 1] em S_prob para J=10.000
    j10 = 10_000
    n_pares_10 = Fraction(j10 * (j10 - 1), 2)
    i_min_10 = Fraction(9 * j10 - 15, j10 - 1)
    p2_ref_10 = p2_f[8] + (i_min_10 - 8) * (p2_f[9] - p2_f[8])
    s_prob_cov0_10 = (p1 - p1 * p1) / (p1 - p2_ref_10)
    alpha_10 = Fraction(1, 1) / (n_pares_10 * (p1 - p2_ref_10))
    cov_piso_10 = -Fraction(j10, 1) * p1 * (1 - p1) / 2
    s_prob_teto_10 = s_prob_cov0_10 - alpha_10 * cov_piso_10
    exigir(0 < s_prob_cov0_10 < s_prob_teto_10 < 1, "Clip [0,1] de S_prob ativo inesperadamente!")

    return {
        "fonte_congelada_auditada_somente_leitura": "lotofacil_modo4/etapa2_funcao_objetivo.py (VERSAO 2.1.0-etapa2-ressalvas)",
        "linhas_referencia": {
            "pesos_F_MODO4": "175-184 e 1487-1491",
            "S_prob": "895-957 (avaliar_probabilidade_conjunta_carteira)",
            "S_div": "1095-1193 (avaliar_diversificacao_sobreposicao)",
            "S_div_est": "1315-1362 (avaliar_estrutura_e_descritivo)",
        },
        "validacao_numerica_contra_B32_seed2029_J5000": {
            "S_prob_calculado": s_prob_calc_5,
            "S_prob_registrado": s_prob_reg_5,
            "erro_abs_S_prob": err_s_prob,
            "S_div_calculado": s_div_calc_5,
            "S_div_registrado": s_div_reg_5,
            "erro_abs_S_div": err_s_div,
            "S_div_est_calculado": s_div_est_calc_5,
            "S_div_est_registrado": s_div_est_reg_5,
            "erro_abs_S_div_est": err_s_div_est,
            "F_MODO4_calculado": f_calc_5,
            "F_MODO4_registrado": f_reg_5,
            "erro_abs_F_MODO4": err_f,
            "todas_divergencias_le_1e12": max(err_s_prob, err_s_div, err_s_div_est, err_f) <= 1e-12,
        },
        "benchmarks_S_div_e_S_div_est": benchmarks_s_div,
        "verificacao_clip_S_prob_J10000": {
            "S_prob_cov0": float(s_prob_cov0_10),
            "S_prob_teto_fisico_Var_ge_0": float(s_prob_teto_10),
            "clip_0_1_inativo_em_todo_dominio_valido": bool(0 < s_prob_cov0_10 < s_prob_teto_10 < 1),
        },
    }


def auditar_complemento_s_div() -> Dict[str, Any]:
    """
    Complementacao matematica e numerica exata (Fraction + IEEE 754 float64) restrita a S_div:
      1. Origem exata termo a termo de S_div(H) = 0,98948181 em J=10.000 (c = 5..15);
      2. Decomposicao exata do hiato 0,9895 - S_div(H) = 0,00001819 entre cauda proibida c in {14,15}
         e ganho residual em c in {10..13}, alem da continuidade historica J=1.000/2.000/5.000;
      3. Confirmacao da precisao numerica (float64 integral vs Fraction, proibicao de arredondamento
         prematuro que mascararia 0,98948181 como 0,9895);
      4. Exemplos concretos de avaliacao do portao S_div >= 0,9895 sem arredondamento intermediario.
    """
    exigir(REF_J5000_RESUMO.is_file(), f"Referencia J=5000 nao encontrada: {REF_J5000_RESUMO}")
    res5 = json.loads(REF_J5000_RESUMO.read_text(encoding="utf-8"))
    mf = res5["metricas_finais"]
    hist5 = {int(k): int(v) for k, v in mf["intersecoes"]["histograma"].items()}
    for c_miss in range(5, 16):
        hist5.setdefault(c_miss, 0)

    portao_frac = Fraction(9895, 10_000)
    portao_f64 = 0.9895
    h_hyp = {c: Fraction(math.comb(15, c) * math.comb(10, 15 - c), ESPACO) for c in range(5, 16)}
    exigir(sum(h_hyp.values(), Fraction(0, 1)) == Fraction(1, 1), "Soma de h_hyp != 1")

    j10 = 10_000
    i_min_10 = Fraction(9 * j10 - 15, j10 - 1)  # 29995/3333
    denom_10 = Fraction(15, 1) - i_min_10       # 20000/3333

    tabela_termos_h: List[Dict[str, Any]] = []
    e_pico_h_frac = Fraction(0, 1)
    e_pico_h_f64 = 0.0
    i_min_10_f64 = float(i_min_10)
    denom_10_f64 = 15.0 - i_min_10_f64

    contrib_c14_15_sdiv_frac = Fraction(0, 1)
    for c in range(5, 16):
        if c > i_min_10:
            w_frac = ((Fraction(c, 1) - i_min_10) / denom_10) ** 2
            termo_epico_frac = h_hyp[c] * w_frac
            termo_sdiv_frac = Fraction(1, 2) * termo_epico_frac
            w_f64 = ((c - i_min_10_f64) / denom_10_f64) ** 2
            termo_epico_f64 = float(h_hyp[c]) * w_f64
        else:
            w_frac = Fraction(0, 1)
            termo_epico_frac = Fraction(0, 1)
            termo_sdiv_frac = Fraction(0, 1)
            w_f64 = 0.0
            termo_epico_f64 = 0.0

        e_pico_h_frac += termo_epico_frac
        e_pico_h_f64 += termo_epico_f64
        if c >= 14:
            contrib_c14_15_sdiv_frac += termo_sdiv_frac

        tabela_termos_h.append(
            {
                "c": c,
                "h_c_fracao": f"{h_hyp[c].numerator}/{h_hyp[c].denominator}",
                "h_c_float": float(h_hyp[c]),
                "peso_w_c_float": float(w_frac),
                "contrib_E_pico_float": float(termo_epico_frac),
                "contrib_penalidade_S_div_float": float(termo_sdiv_frac),
            }
        )

    s_div_h_frac = Fraction(1, 1) - Fraction(1, 2) * e_pico_h_frac
    s_div_h_f64 = 1.0 - 0.50 * e_pico_h_f64
    exigir(abs(float(s_div_h_frac) - s_div_h_f64) < 1e-15, "Divergencia Fraction vs float64 em S_div(H)")

    hiato_portao_frac = portao_frac - s_div_h_frac
    # Realocacao da massa h14 + h15 para c = 9 (cenario truncado em c <= 13 preservando demais h_c)
    w_9_frac = ((Fraction(9, 1) - i_min_10) / denom_10) ** 2
    w_10_frac = ((Fraction(10, 1) - i_min_10) / denom_10) ** 2
    ganho_trunc_para_c9_frac = contrib_c14_15_sdiv_frac - Fraction(1, 2) * (h_hyp[14] + h_hyp[15]) * w_9_frac
    ganho_trunc_para_c10_frac = contrib_c14_15_sdiv_frac - Fraction(1, 2) * (h_hyp[14] + h_hyp[15]) * w_10_frac
    s_div_trunc_c9_frac = s_div_h_frac + ganho_trunc_para_c9_frac
    s_div_trunc_c10_frac = s_div_h_frac + ganho_trunc_para_c10_frac
    residuo_alem_c14_15_frac = portao_frac - s_div_trunc_c9_frac
    exigir(s_div_h_frac < s_div_trunc_c10_frac < s_div_trunc_c9_frac < portao_frac, "Ordenacao S_div truncado inconsistente")

    # Armadilha de arredondamento prematuro a 4 casas decimais:
    arredondado_4_casas_h = round(s_div_h_f64, 4)
    exigir(arredondado_4_casas_h == 0.9895, "Esperava-se round(S_div(H), 4) == 0.9895")
    exigir((s_div_h_f64 >= portao_f64) is False and (s_div_h_frac >= portao_frac) is False, "H deveria reprovar!")

    # Caso C: Carteira real homologada B32 / seed 2029 (J=5.000) em Fraction exata e float64 sem arredondamento
    j5 = 5_000
    n5 = Fraction(j5 * (j5 - 1), 2)
    i_min_5 = Fraction(9 * j5 - 15, j5 - 1)
    denom_5 = Fraction(15, 1) - i_min_5
    e_pico_b32_frac = sum(
        (Fraction(hist5[c], 1) / n5) * (((Fraction(c, 1) - i_min_5) / denom_5) ** 2)
        for c in range(9, 16)
    )
    s_div_b32_frac = Fraction(1, 1) - Fraction(1, 2) * e_pico_b32_frac
    s_div_b32_f64_reg = float(mf["componentes"]["diversificacao_sobreposicao"])
    exigir(abs(float(s_div_b32_frac) - s_div_b32_f64_reg) < 1e-15, "Divergencia Fraction vs Etapa2 em B32 S_div")

    # Caso D (ilustrativo aritmetico, NAO carteira gerada): mesmas proporcoes q_c de B32/2029 avaliadas sob I_min(10.000)
    e_pico_ilust10_frac = sum(
        (Fraction(hist5[c], 1) / n5) * (((Fraction(c, 1) - i_min_10) / denom_10) ** 2)
        for c in range(9, 16)
    )
    s_div_ilust10_frac = Fraction(1, 1) - Fraction(1, 2) * e_pico_ilust10_frac
    s_div_ilust10_f64 = float(s_div_ilust10_frac)
    exigir(s_div_ilust10_frac >= portao_frac and s_div_ilust10_f64 >= portao_f64, "Caso ilustrativo D deveria aprovar")

    def montar_exemplo(nome: str, descricao: str, s_frac: Fraction, s_f64: float) -> Dict[str, Any]:
        margem_frac = s_frac - portao_frac
        margem_f64 = s_f64 - portao_f64
        aprovado_exato = bool(s_frac >= portao_frac)
        aprovado_f64 = bool(s_f64 >= portao_f64)
        exigir(aprovado_exato == aprovado_f64, f"Divergencia booleana Fraction vs float64 em {nome}")
        return {
            "caso": nome,
            "descricao": descricao,
            "S_div_float64_integral": repr(s_f64),
            "S_div_12_casas": f"{s_f64:.12f}",
            "portao_exigido": "0.9895 (Fraction 1979/2000)",
            "margem_float64": f"{margem_f64:+.12f}",
            "margem_exact_float": float(margem_frac),
            "aprovado_sem_arredondamento_float64": aprovado_f64,
            "aprovado_sem_arredondamento_Fraction": aprovado_exato,
            "valor_se_arredondado_4_casas": f"{round(s_f64, 4):.4f}",
            "passaria_indevidamente_se_arredondasse_4_casas": bool((not aprovado_exato) and (round(s_f64, 4) >= 0.9895)),
        }

    return {
        "origem_exata_benchmark_hipergeometrico_J10000": {
            "I_min_10000_fracao": f"{i_min_10.numerator}/{i_min_10.denominator}",
            "I_min_10000_float64": float(i_min_10),
            "denom_15_menos_I_min_fracao": f"{denom_10.numerator}/{denom_10.denominator}",
            "E_medio_sob_SS1_zero": 0.0,
            "E_pico_H_fracao_reduzida": f"{e_pico_h_frac.numerator}/{e_pico_h_frac.denominator}",
            "E_pico_H_float64": float(e_pico_h_frac),
            "S_div_H_fracao_reduzida": f"{s_div_h_frac.numerator}/{s_div_h_frac.denominator}",
            "S_div_H_float64_integral": repr(s_div_h_f64),
            "S_div_H_12_casas": f"{float(s_div_h_frac):.12f}",
            "erro_abs_float64_vs_Fraction": abs(float(s_div_h_frac) - s_div_h_f64),
            "tabela_termos_c_5_a_15": tabela_termos_h,
        },
        "fundamento_hiato_0_9895_vs_H": {
            "hiato_total_portao_menos_H_float": float(hiato_portao_frac),
            "hiato_total_12_casas": f"{float(hiato_portao_frac):.12f}",
            "reducao_relativa_exigida_em_E_pico_pct": round(100.0 * float(2 * hiato_portao_frac / e_pico_h_frac), 6),
            "penalidade_bruta_cauda_proibida_c14_15_em_S_div": float(contrib_c14_15_sdiv_frac),
            "pct_do_hiato_coberto_por_eliminar_c14_15_para_c9": round(
                100.0 * float(ganho_trunc_para_c9_frac / hiato_portao_frac), 4
            ),
            "pct_do_hiato_coberto_por_eliminar_c14_15_para_c10": round(
                100.0 * float(ganho_trunc_para_c10_frac / hiato_portao_frac), 4
            ),
            "ganho_residual_exigido_alem_de_c14_15_para_c9": float(residuo_alem_c14_15_frac),
            "S_div_H_truncado_c_le_13_realocado_c9": f"{float(s_div_trunc_c9_frac):.12f}",
            "S_div_H_truncado_c_le_13_realocado_c10": f"{float(s_div_trunc_c10_frac):.12f}",
            "continuidade_historica_J5000_bateria_10_ensaios": {
                "piso_homologatorio_J1000_J2000_J5000": 0.9895,
                "observado_B32_seed2029_J5000": s_div_b32_f64_reg,
                "margem_B32_seed2029_acima_0_9895": round(s_div_b32_f64_reg - 0.9895, 10),
            },
        },
        "politica_precisao_numerica_portao_M09": {
            "precisao_calculo_etapa2": "IEEE 754 float64 (53 bits de mantissa, ~15 a 17 digitos decimais), sem arredondamento intermediario",
            "regra_comparacao_bloqueante": "Comparar diretamente s_div_float64 >= 0.9895 (e conferir em Fraction >= 1979/2000 no validador independente), proibindo qualquer arredondamento previo",
            "tolerancia_tripla_validacao_M10": 1e-12,
            "razao_seguranca_hiato_sobre_tolerancia_M10": round(float(hiato_portao_frac) / 1e-12, 1),
            "armadilha_arredondamento_4_casas_demonstrada": {
                "S_div_H_sem_arredondar": f"{s_div_h_f64:.12f}",
                "round_4_casas": f"{arredondado_4_casas_h:.4f}",
                "risco": "Arredondar S_div a 4 casas antes do teste booleano aprovaria indevidamente uma distribuicao puramente hipergeometrica (0,98948181 -> 0,9895).",
            },
        },
        "exemplos_avaliacao_sem_arredondamento": [
            montar_exemplo(
                "Caso_A_Hipergeometrica_J10000",
                "Distribuicao hipergeometrica H(25,15,15) com SS_1 = 0 em J=10.000 (nao e carteira gerada)",
                s_div_h_frac,
                s_div_h_f64,
            ),
            montar_exemplo(
                "Caso_B_Hipergeometrica_Truncada_c_le_13_J10000",
                "Distribuicao H(25,15,15) apenas removendo c in {14,15} e realocando massa em c=9 (nao e carteira gerada)",
                s_div_trunc_c9_frac,
                float(s_div_trunc_c9_frac),
            ),
            montar_exemplo(
                "Caso_C_Carteira_Homologada_J5000_B32_2029",
                "Carteira real homologada J=5.000 (B32 / seed 2029), comparada exatamente contra etapa2 congelada",
                s_div_b32_frac,
                s_div_b32_f64_reg,
            ),
            montar_exemplo(
                "Caso_D_Perfil_Distribuicao_Ilustrativo_J10000",
                "Exercicio aritmetico aplicando as proporcoes q_c de B32/2029 a formula de J=10.000 (nao representa carteira gerada)",
                s_div_ilust10_frac,
                s_div_ilust10_f64,
            ),
        ],
    }


def main() -> int:
    t0 = time.perf_counter()
    exigir(JSON_REV.is_file(), f"Arquivo de revisao nao encontrado: {JSON_REV}")
    rev = json.loads(JSON_REV.read_text(encoding="utf-8"))

    ast_res = auditar_ast_zero_assert([SCRIPT_REV, Path(__file__).resolve()])
    cota_res = verificar_cota_deterministica_e_testemunha(rev)
    gs_res = verificar_25_classes_graham_sloane(rev)
    etapa2_res = verificar_formulas_oficiais_etapa2()
    sdiv_res = auditar_complemento_s_div()

    modo_exec = "python" if __debug__ else "python -O"
    chave_exec = "execucao_python" if __debug__ else "execucao_python_O"

    # Preservar historico de ambos os modos (python e python -O) no mesmo relatorio consolidado
    execucoes_previas: Dict[str, Any] = {}
    if OUT_JSON.is_file():
        try:
            prev = json.loads(OUT_JSON.read_text(encoding="utf-8"))
            if isinstance(prev.get("execucoes_validadas"), dict):
                execucoes_previas = prev["execucoes_validadas"]
        except Exception:
            execucoes_previas = {}

    dt = round(time.perf_counter() - t0, 4)
    execucoes_previas[chave_exec] = {
        "modo": modo_exec,
        "debug_flag": bool(__debug__),
        "python_version": sys.version.split()[0],
        "executado_em_utc": datetime.now(timezone.utc).isoformat(),
        "tempo_s": dt,
        "todas_verificacoes_ok": True,
    }

    saida = {
        "etapa": "AUDITORIA_MATEMATICA_COMPLEMENTAR_CONSISTENCIA_J10000_COM_COMPLEMENTO_SDIV",
        "autorizacao_formal": (
            "AUTORIZO A COMPLEMENTACAO DOCUMENTAL E NUMERICA RESTRITA A S_DIV EM SCRATCH/ESCALA_J10000/, "
            "COM REEXECUCAO EM PYTHON E PYTHON -O SEM ASSERT, SEM CONGELAMENTO AUTOMATICO, "
            "SEM PILOTO E SEM ALTERACOES NO REPOSITORIO."
        ),
        "carteira_gerada": False,
        "piloto_executado": False,
        "alteracoes_no_repositorio": False,
        "portoes_congelados_automaticamente": False,
        "auditoria_ast_zero_assert": ast_res,
        "ponto1_cota_deterministica_e_testemunha": cota_res,
        "ponto2_25_classes_graham_sloane": gs_res,
        "ponto3_formulas_oficiais_etapa2": etapa2_res,
        "ponto4_complemento_s_div": sdiv_res,
        "execucoes_validadas": execucoes_previas,
    }

    OUT_JSON.write_text(json.dumps(saida, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(
        json.dumps(
            {
                "arquivo_salvo": str(OUT_JSON),
                "modo": modo_exec,
                "debug_flag": bool(__debug__),
                "tempo_s": dt,
                "todos_zero_assert_ok": ast_res["todos_zero_assert_ok"],
                "S_div_H_J10000_12c": sdiv_res["origem_exata_benchmark_hipergeometrico_J10000"]["S_div_H_12_casas"],
                "hiato_0_9895_menos_H": sdiv_res["fundamento_hiato_0_9895_vs_H"]["hiato_total_12_casas"],
                "pct_hiato_coberto_c14_15_para_c9": sdiv_res["fundamento_hiato_0_9895_vs_H"][
                    "pct_do_hiato_coberto_por_eliminar_c14_15_para_c9"
                ],
                "caso_A_H_reprovado_sem_arred": not sdiv_res["exemplos_avaliacao_sem_arredondamento"][0][
                    "aprovado_sem_arredondamento_Fraction"
                ],
                "caso_A_armadilha_4_casas": sdiv_res["exemplos_avaliacao_sem_arredondamento"][0][
                    "passaria_indevidamente_se_arredondasse_4_casas"
                ],
                "caso_C_B32_aprovado": sdiv_res["exemplos_avaliacao_sem_arredondamento"][2][
                    "aprovado_sem_arredondamento_Fraction"
                ],
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
