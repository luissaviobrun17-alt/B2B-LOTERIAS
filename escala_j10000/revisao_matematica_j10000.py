# -*- coding: utf-8 -*-
"""
REVISAO MATEMATICA COMPLEMENTAR PARA LOTOFACIL MODO 4 (J=10.000)
================================================================
Execucao 100% isolada em scratch/escala_j10000/, SEM piloto, SEM geracao de
carteiras e SEM qualquer acesso de escrita ao repositorio.

Calcula com aritmetica exata (inteiros / Fraction) e enumeracao exaustiva de
C(25, 15) = 3.268.760:
  1. Contagem exata |V_6| (consecutivos <= 6) por DP e por enumeracao exaustiva;
  2. Tamanho exato de cada uma das 25 classes de cor de Graham-Sloane dentro de V_6;
  3. Frequencias marginais exatas de dezenas e de pares u_ab dentro de V_6 (vies de borda/adjacencia);
  4. Cota deterministica incondicional de extensao gulosa vs modelo heuristico de Poisson (58,39%);
  5. Derivacao exata de Fubini (ordens 1 e 2), decomposicao ortogonal de gamma(c) na
     base de Hahn discreta (termo 2a ordem vs residuo de cauda >= 3a ordem) e
     relacao afim exata cov_p2 <-> S_prob;
  6. Solucao exata do problema de momentos de Krein-Markov (em Fraction) para cov_p2
     dado (I_bar, cv300), exibindo contraexemplos construtivos que provam que
     cv300 < 0,6852% (e mesmo cv300 = 0%) NAO e condicao suficiente para cov_p2 < 0;
  7. Quantidade exata de assinaturas estruturais distintas |A_max(V_6)|, teto exato
     de S_div_est e F_MODO4 em J=10.000, e calibracao do guarda-corpo da Fase 2C.
"""
from __future__ import annotations

from datetime import datetime, timezone
from fractions import Fraction
import json
import math
from pathlib import Path
import time
from typing import Any, Dict, List, Tuple

DIR_J10K = Path(__file__).resolve().parent
OUT_JSON = DIR_J10K / "resultado_revisao_matematica_j10000.json"
REF_J5000_RESUMO = DIR_J10K.parent / "escala_j5000_ciclo2" / "bateria_10_ensaios" / "B32_seed2029" / "resumo_ensaio.json"

N_UNIV = 25
M_APOSTA = 15
K_MIN = 11
ESPACO = math.comb(N_UNIV, M_APOSTA)  # 3_268_760
MOLDURA_MASK = sum(1 << (d - 1) for d in (1, 2, 3, 4, 5, 6, 10, 11, 15, 16, 20, 21, 22, 23, 24, 25))
PARES_MASK = sum(1 << (d - 1) for d in range(2, 26, 2))


def exigir(cond: bool, msg: str) -> None:
    if not cond:
        raise RuntimeError(f"VERIFICACAO EXATA FALHOU: {msg}")


def calcular_np2_exato() -> Dict[int, int]:
    """Numeradores inteiros exatos N_p2(15, 15, c) sobre 3.268.760 para c in 5..15."""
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


def dp_exata_v6_e_graham_sloane() -> Dict[str, Any]:
    """
    Programacao dinamica exata sobre {0,1}^25 de peso 15:
      - Conta exatamente |V_L| para L=1..15 (maximo de bits 1 consecutivos <= L);
      - Conta exatamente cada classe de cor de Graham-Sloane r = (sum_{z in B} z) mod 25 em V_6.
    """
    # 1. DP para distribuicao exata de max_seq em C(25, 15)
    # estado: (ones_used, cur_run, max_run) -> count
    dp_max: Dict[Tuple[int, int, int], int] = {(0, 0, 0): 1}
    for _pos in range(N_UNIV):
        nxt: Dict[Tuple[int, int, int], int] = {}
        for (ones, run, mrun), cnt in dp_max.items():
            # bit 0
            k0 = (ones, 0, mrun)
            nxt[k0] = nxt.get(k0, 0) + cnt
            # bit 1
            if ones < M_APOSTA:
                nrun = run + 1
                nmrun = nrun if nrun > mrun else mrun
                k1 = (ones + 1, nrun, nmrun)
                nxt[k1] = nxt.get(k1, 0) + cnt
        dp_max = nxt

    dist_max_seq: Dict[int, int] = {}
    for (ones, _run, mrun), cnt in dp_max.items():
        if ones == M_APOSTA:
            dist_max_seq[mrun] = dist_max_seq.get(mrun, 0) + cnt
    exigir(sum(dist_max_seq.values()) == ESPACO, "Soma de dist_max_seq != C(25,15)")
    v6_dp = sum(cnt for mrun, cnt in dist_max_seq.items() if mrun <= 6)

    # 2. DP para classes de cor Graham-Sloane (sum z mod 25) dentro de V_6
    # estado: (ones, cur_run, sum_mod_25) -> count
    dp_gs: Dict[Tuple[int, int, int], int] = {(0, 0, 0): 1}
    for pos in range(N_UNIV):
        nxt_gs: Dict[Tuple[int, int, int], int] = {}
        for (ones, run, smod), cnt in dp_gs.items():
            # bit 0
            k0 = (ones, 0, smod)
            nxt_gs[k0] = nxt_gs.get(k0, 0) + cnt
            # bit 1 (se manter run <= 6)
            if ones < M_APOSTA and run < 6:
                k1 = (ones + 1, run + 1, (smod + pos) % N_UNIV)
                nxt_gs[k1] = nxt_gs.get(k1, 0) + cnt
        dp_gs = nxt_gs

    classes_v6 = [0] * N_UNIV
    for (ones, _run, smod), cnt in dp_gs.items():
        if ones == M_APOSTA:
            classes_v6[smod] += cnt
    exigir(sum(classes_v6) == v6_dp, "Soma das 25 classes de cor != |V_6|")

    return {
        "distribuicao_exata_max_seq": {str(k): dist_max_seq[k] for k in sorted(dist_max_seq)},
        "v6_exato_dp": v6_dp,
        "fracao_v6_exata": str(Fraction(v6_dp, ESPACO)),
        "fracao_v6_pct": round(100.0 * v6_dp / ESPACO, 6),
        "classes_graham_sloane_em_v6": {
            "tamanhos_por_classe_r": classes_v6,
            "min_classe": min(classes_v6),
            "max_classe": max(classes_v6),
            "r_max": classes_v6.index(max(classes_v6)),
            "media_por_classe": round(v6_dp / N_UNIV, 4),
            "cota_pombal_teto": math.ceil(v6_dp / N_UNIV),
            "razao_J10000_sobre_max_classe_v6_pct": round(100.0 * 10_000 / max(classes_v6), 4),
        },
    }


def enumeracao_exaustiva_v6() -> Dict[str, Any]:
    """
    Enumera exaustivamente todos os 3.268.760 bilhetes de C(25, 15) via Gosper's hack:
      - Confirma |V_6| e classes de cor independentemente da DP;
      - Calcula |A_max(V_6)| e |A_max(C(25,15))| (assinaturas estruturais distintas);
      - Calcula frequencia marginal exata de cada dezena d=1..25 em V_6;
      - Calcula frequencia exata de pares adjacentes vs nao adjacentes em V_6 (amostra exata total!).
    """
    t0 = time.perf_counter()
    limit = 1 << N_UNIV
    mask = (1 << M_APOSTA) - 1

    # Precomputar soma e soma_mod_25 por chunks de 13 + 12 bits para maxima velocidade
    low_bits = 13
    low_mask = (1 << low_bits) - 1
    low_sum = [0] * (1 << low_bits)
    high_sum = [0] * (1 << (N_UNIV - low_bits))
    for x in range(1, 1 << low_bits):
        lsb = x & -x
        idx = lsb.bit_length() - 1
        low_sum[x] = low_sum[x ^ lsb] + (idx + 1)
    for x in range(1, 1 << (N_UNIV - low_bits)):
        lsb = x & -x
        idx = lsb.bit_length() - 1
        high_sum[x] = high_sum[x ^ lsb] + (low_bits + idx + 1)

    v6_cnt = 0
    total_cnt = 0
    sigs_v6 = set()
    sigs_total = set()
    classes_v6 = [0] * N_UNIV
    freq_d_v6 = [0] * N_UNIV
    # Frequencia por distancia |b-a| in 1..24 dentro de V_6 (agregado em 300 pares via matriz 25x25)
    # Para 2,78M bilhetes, atualizar 300 pares em Python seria 2,78M * 105 = 290M ops (lento).
    # Em vez disso, calculamos frequencia marginal exata u_d (25 bits -> via chunks 13+12 em O(1)!)
    # e frequencia exata de pares por distancia via DP exata em < 5 ms!
    hist_low = [0] * (1 << low_bits)
    hist_high = [0] * (1 << (N_UNIV - low_bits))

    pares_mask = PARES_MASK
    mold_mask = MOLDURA_MASK

    while mask < limit:
        total_cnt += 1
        lo = mask & low_mask
        hi = mask >> low_bits
        s_val = low_sum[lo] + high_sum[hi]
        sig = ((mask & pares_mask).bit_count(), (mask & mold_mask).bit_count(), s_val // 15)
        sigs_total.add(sig)

        # Checar >= 7 bits consecutivos ligados em O(1)
        m1 = mask & (mask >> 1)
        m2 = m1 & (m1 >> 2)
        if (m2 & (m2 >> 2) & (mask >> 6)) == 0:
            v6_cnt += 1
            sigs_v6.add(sig)
            # sum_{z in B} z = s_val - 15
            classes_v6[(s_val - 15) % N_UNIV] += 1
            hist_low[lo] += 1
            hist_high[hi] += 1

        # Gosper's hack para proxima combinacao de 15 bits
        c = mask & -mask
        r = mask + c
        mask = (((r ^ mask) >> 2) // c) | r

    # Reconstruir frequencia marginal exata de cada dezena z=0..24 em V_6
    for x, cnt in enumerate(hist_low):
        if cnt:
            tmp = x
            while tmp:
                lsb = tmp & -tmp
                freq_d_v6[lsb.bit_length() - 1] += cnt
                tmp ^= lsb
    for x, cnt in enumerate(hist_high):
        if cnt:
            tmp = x
            while tmp:
                lsb = tmp & -tmp
                freq_d_v6[low_bits + lsb.bit_length() - 1] += cnt
                tmp ^= lsb

    exigir(total_cnt == ESPACO, f"Enumeracao total {total_cnt} != {ESPACO}")

    # Calcular frequencia EXATA dos 300 pares {a, b} em V_6 via DP (forcar bit a=1 e bit b=1)
    # Em vez de 300 DPs separadas, uma DP de 25 passos com 2 bits marcados? 300 * 2800 = 840k ops -> < 0.25s!
    pares_v6: Dict[Tuple[int, int], int] = {}
    for a in range(N_UNIV):
        for b in range(a + 1, N_UNIV):
            # DP contando bilhetes em V_6 contendo a e b
            dp: Dict[Tuple[int, int], int] = {(0, 0): 1}
            for pos in range(N_UNIV):
                nxt: Dict[Tuple[int, int], int] = {}
                for (ones, run), cnt in dp.items():
                    if pos != a and pos != b:
                        k0 = (ones, 0)
                        nxt[k0] = nxt.get(k0, 0) + cnt
                    if ones < M_APOSTA and run < 6:
                        k1 = (ones + 1, run + 1)
                        nxt[k1] = nxt.get(k1, 0) + cnt
                dp = nxt
            pares_v6[(a, b)] = sum(cnt for (ones, _run), cnt in dp.items() if ones == M_APOSTA)

    # Estatisticas de vies intrinseco de V_6 (comparado ao uniforme ideal 105/300 = 35% e 15/25 = 60%)
    prob_d_v6 = [round(100.0 * c / v6_cnt, 4) for c in freq_d_v6]
    vals_pares = list(pares_v6.values())
    media_par_v6 = sum(vals_pares) / 300.0
    var_par_v6 = sum((v - media_par_v6) ** 2 for v in vals_pares) / 300.0
    cv300_intrinseco_v6_pct = 100.0 * math.sqrt(var_par_v6) / media_par_v6

    # Media de frequencia de pares por distancia |b-a|
    por_dist: Dict[int, List[float]] = {}
    for (a, b), cnt in pares_v6.items():
        d_ab = b - a
        por_dist.setdefault(d_ab, []).append(100.0 * cnt / v6_cnt)
    media_prob_par_por_dist = {
        str(k): round(sum(v) / len(v), 4) for k, v in sorted(por_dist.items())
    }

    # Grau medio exato no grafo de intersecao 14 restrito a V_6 (via amostragem ou exato? Calculamos via DP!)
    # Cada aresta {B1, B2} em V_6 com |B1 inter B2| = 14 equivale a um par (u < v) onde B1 = S U {u}, B2 = S U {v}
    # e ambos estao em V_6. Contamos exatamente via DP de 25 passos mantendo (ones_S, run_u, run_v) onde:
    # para pos == u: bit=1 em B1, bit=0 em B2; para pos == v: bit=0 em B1, bit=1 em B2; demais: bit igual!
    soma_arestas_14_v6 = 0
    for u in range(N_UNIV):
        for v in range(u + 1, N_UNIV):
            # estado: (ones_S, run1, run2)
            dp_e: Dict[Tuple[int, int, int], int] = {(0, 0, 0): 1}
            for pos in range(N_UNIV):
                nxt_e: Dict[Tuple[int, int, int], int] = {}
                if pos == u:
                    # B1=1, B2=0
                    for (os_, r1, r2), cnt in dp_e.items():
                        if r1 < 6:
                            k = (os_, r1 + 1, 0)
                            nxt_e[k] = nxt_e.get(k, 0) + cnt
                elif pos == v:
                    # B1=0, B2=1
                    for (os_, r1, r2), cnt in dp_e.items():
                        if r2 < 6:
                            k = (os_, 0, r2 + 1)
                            nxt_e[k] = nxt_e.get(k, 0) + cnt
                else:
                    for (os_, r1, r2), cnt in dp_e.items():
                        # ambos 0
                        k0 = (os_, 0, 0)
                        nxt_e[k0] = nxt_e.get(k0, 0) + cnt
                        # ambos 1
                        if os_ < 14 and r1 < 6 and r2 < 6:
                            k1 = (os_ + 1, r1 + 1, r2 + 1)
                            nxt_e[k1] = nxt_e.get(k1, 0) + cnt
                dp_e = nxt_e
            soma_arestas_14_v6 += sum(cnt for (os_, _r1, _r2), cnt in dp_e.items() if os_ == 14)

    grau_medio_14_em_v6 = (2.0 * soma_arestas_14_v6) / v6_cnt

    dt = round(time.perf_counter() - t0, 3)
    return {
        "tempo_enumeracao_e_dps_s": dt,
        "total_enumerado": total_cnt,
        "v6_exato_enumeracao": v6_cnt,
        "classes_graham_sloane_enumeracao": classes_v6,
        "assinaturas_estruturais_distintas": {
            "total_em_C25_15": len(sigs_total),
            "exato_em_V6": len(sigs_v6),
            "s_div_est_teto_absoluto_J5000": round(0.40 + 0.60 * len(sigs_v6) / 5000.0, 6),
            "s_div_est_teto_absoluto_J10000": round(0.40 + 0.60 * len(sigs_v6) / 10000.0, 6),
        },
        "vies_intrinseco_de_V6": {
            "prob_marginal_uniforme_ideal_pct": 60.0,
            "prob_marginal_por_dezena_1_a_25_pct": prob_d_v6,
            "prob_marginal_min_pct": min(prob_d_v6),
            "prob_marginal_max_pct": max(prob_d_v6),
            "prob_par_uniforme_ideal_pct": 35.0,
            "cv300_intrinseco_do_universo_V6_pct": round(cv300_intrinseco_v6_pct, 4),
            "prob_par_min_pct": round(100.0 * min(vals_pares) / v6_cnt, 4),
            "prob_par_max_pct": round(100.0 * max(vals_pares) / v6_cnt, 4),
            "media_prob_par_por_distancia_pct": media_prob_par_por_dist,
        },
        "grafo_intersecao_14_em_V6": {
            "arestas_inter14_exatas_em_V6": soma_arestas_14_v6,
            "grau_maximo_teorico_em_C25_15": 150,
            "grau_medio_exato_em_V6": round(grau_medio_14_em_v6, 4),
            "cota_deterministica_pior_caso_livres_passo_10000": v6_cnt - 151 * 9999,
            "fracao_deterministica_minima_passo_10000_pct": round(100.0 * (v6_cnt - 151 * 9999) / v6_cnt, 4),
            "sobrevivencia_heuristica_poisson_grau150_pct": round(100.0 * math.exp(-9999 * 150.0 / v6_cnt), 4),
            "sobrevivencia_heuristica_poisson_grau_medio_V6_pct": round(100.0 * math.exp(-9999 * grau_medio_14_em_v6 / v6_cnt), 4),
        },
    }


def resolver_krein_markov_exato(
    suporte: List[int],
    i_bar: Fraction,
    m2_alvo: Fraction,
    gamma: Dict[int, Fraction],
) -> Dict[str, Any]:
    """
    Resolve EXATAMENTE em Fraction o problema de momentos discreto (Krein-Markov):
      min / max  sum_{c in S} q_c * gamma(c)
      sujeito a: q_c >= 0, sum q_c = 1, sum c*q_c = i_bar, sum c^2*q_c = m2_alvo.

    Pelo Teorema de Caratheodory / LP basico, os extremos sao atingidos em solucoes
    basicas viaveis de suporte <= 3 pontos {c1, c2, c3} em S (determinante de Vandermonde
    estritamente nao nulo para c1 < c2 < c3).
    """
    melhor_min: Tuple[Fraction, Dict[int, Fraction]] | None = None
    melhor_max: Tuple[Fraction, Dict[int, Fraction]] | None = None

    n = len(suporte)
    # Tambem testar suportes de 2 pontos (caso degenerado)
    for i in range(n):
        c1 = suporte[i]
        for j in range(i + 1, n):
            c2 = suporte[j]
            q2 = (i_bar - c1) / Fraction(c2 - c1, 1)
            q1 = Fraction(1, 1) - q2
            if q1 >= 0 and q2 >= 0 and (q1 * c1 * c1 + q2 * c2 * c2 == m2_alvo):
                val = q1 * gamma[c1] + q2 * gamma[c2]
                dist = {c1: q1, c2: q2}
                if melhor_min is None or val < melhor_min[0]:
                    melhor_min = (val, dist)
                if melhor_max is None or val > melhor_max[0]:
                    melhor_max = (val, dist)

    for i in range(n):
        c1 = Fraction(suporte[i], 1)
        for j in range(i + 1, n):
            c2 = Fraction(suporte[j], 1)
            for k in range(j + 1, n):
                c3 = Fraction(suporte[k], 1)
                # Solucao fechada via polinomios de Lagrange / Vandermonde:
                # q1 = (m2 - (c2+c3)*i_bar + c2*c3) / ((c1-c2)*(c1-c3))
                q1 = (m2_alvo - (c2 + c3) * i_bar + c2 * c3) / ((c1 - c2) * (c1 - c3))
                if q1 < 0:
                    continue
                q2 = (m2_alvo - (c1 + c3) * i_bar + c1 * c3) / ((c2 - c1) * (c2 - c3))
                if q2 < 0:
                    continue
                q3 = Fraction(1, 1) - q1 - q2
                if q3 < 0:
                    continue
                val = q1 * gamma[int(c1)] + q2 * gamma[int(c2)] + q3 * gamma[int(c3)]
                dist = {int(c1): q1, int(c2): q2, int(c3): q3}
                if melhor_min is None or val < melhor_min[0]:
                    melhor_min = (val, dist)
                if melhor_max is None or val > melhor_max[0]:
                    melhor_max = (val, dist)

    exigir(melhor_min is not None and melhor_max is not None, "Problema de momentos inviavel!")
    return {
        "e_gamma_min": melhor_min[0],
        "dist_min": {str(k): round(float(v), 9) for k, v in melhor_min[1].items() if v > 0},
        "e_gamma_max": melhor_max[0],
        "dist_max": {str(k): round(float(v), 9) for k, v in melhor_max[1].items() if v > 0},
    }


def derivacao_cv300_covp2_sprob() -> Dict[str, Any]:
    np2 = calcular_np2_exato()
    p1 = Fraction(sum(math.comb(15, k) * math.comb(10, 15 - k) for k in range(11, 16)), ESPACO)
    p1_sq = p1 * p1
    p2_f = {c: Fraction(np2[c], ESPACO) for c in range(5, 16)}
    gamma = {c: p2_f[c] - p1_sq for c in range(5, 16)}
    h_hyp = {c: Fraction(math.comb(15, c) * math.comb(10, 15 - c), ESPACO) for c in range(5, 16)}

    # 1. Verificar identidade exata E_H[gamma(H)] == 0
    e_h_gamma = sum(h_hyp[c] * gamma[c] for c in range(5, 16))
    exigir(e_h_gamma == 0, f"E_H[gamma(H)] != 0: {e_h_gamma}")
    e_h_c = sum(h_hyp[c] * c for c in range(5, 16))
    var_h = sum(h_hyp[c] * (c - e_h_c) ** 2 for c in range(5, 16))
    exigir(e_h_c == Fraction(9, 1) and var_h == Fraction(3, 2), "Momentos de H(25,15,15) incorretos")

    # Tabela detalhada de gamma(c), primeiras e segundas diferencas
    tabela_gamma = []
    for c in range(5, 16):
        d1 = float(gamma[c + 1] - gamma[c]) if c <= 14 else None
        d2 = float(gamma[c + 2] - 2 * gamma[c + 1] + gamma[c]) if c <= 13 else None
        tabela_gamma.append({
            "c": c,
            "p2_fracao": f"{p2_f[c].numerator}/{p2_f[c].denominator}",
            "p2_float": float(p2_f[c]),
            "gamma_float": float(gamma[c]),
            "h_hyp_float": float(h_hyp[c]),
            "delta1_gamma": d1,
            "delta2_gamma": d2,
        })

    # 2. Decomposicao ortogonal exata de gamma(c) na base {1, x, x^2 - 3/2 - beta*x} ponderada por h_hyp (x = c - 9)
    # Como H(25, 15, 15) e assimetrica (15 != 10), calcular momento 3 exato mu3 = E[(H-9)^3] e mu4 = E[(H-9)^4]
    mu2 = var_h  # 3/2
    mu3 = sum(h_hyp[c] * (c - 9) ** 3 for c in range(5, 16))
    mu4 = sum(h_hyp[c] * (c - 9) ** 4 for c in range(5, 16))

    # Base ortogonal discreta de Hahn de grau 0, 1, 2 sob h_hyp:
    # phi0(c) = 1
    # phi1(c) = c - 9
    # phi2(c) = (c - 9)^2 - (mu3/mu2)*(c - 9) - mu2
    beta_hahn = mu3 / mu2
    phi1 = {c: Fraction(c - 9, 1) for c in range(5, 16)}
    phi2 = {c: (c - 9) ** 2 - beta_hahn * (c - 9) - mu2 for c in range(5, 16)}

    # Verificar ortogonalidade exata em Fraction
    exigir(sum(h_hyp[c] * phi1[c] for c in range(5, 16)) == 0, "phi1 nao ortogonal a 1")
    exigir(sum(h_hyp[c] * phi2[c] for c in range(5, 16)) == 0, "phi2 nao ortogonal a 1")
    exigir(sum(h_hyp[c] * phi1[c] * phi2[c] for c in range(5, 16)) == 0, "phi2 nao ortogonal a phi1")

    norm1 = sum(h_hyp[c] * phi1[c] ** 2 for c in range(5, 16))
    norm2 = sum(h_hyp[c] * phi2[c] ** 2 for c in range(5, 16))
    c_hahn_1 = sum(h_hyp[c] * gamma[c] * phi1[c] for c in range(5, 16)) / norm1
    c_hahn_2 = sum(h_hyp[c] * gamma[c] * phi2[c] for c in range(5, 16)) / norm2

    # Expandindo gamma_quad(c) = c_hahn_1*(c-9) + c_hahn_2*((c-9)^2 - beta*(c-9) - 3/2)
    # = a1*(c-9) + a2*((c-9)^2 - 3/2), onde a1 = c_hahn_1 - c_hahn_2 * beta_hahn, a2 = c_hahn_2
    a1 = c_hahn_1 - c_hahn_2 * beta_hahn
    a2 = c_hahn_2
    residuo_r = {c: gamma[c] - (a1 * (c - 9) + a2 * ((c - 9) ** 2 - mu2)) for c in range(5, 16)}

    # Verificar R^2 ponderado por h_hyp da aproximacao quadratica
    var_gamma_h = sum(h_hyp[c] * gamma[c] ** 2 for c in range(5, 16))
    var_res_h = sum(h_hyp[c] * residuo_r[c] ** 2 for c in range(5, 16))
    r2_quad_h = float(1 - var_res_h / var_gamma_h)

    # 3. Formula fechada exata de Var_BIBD(J) e K(J), e relacao afim exata cov_p2 <-> S_prob para J=10.000 e J=5.000
    escalas_exatas = {}
    for j in (1000, 2000, 5000, 10000):
        n_pares = Fraction(j * (j - 1), 2)
        i_min = Fraction(9 * j - 15, j - 1)
        mu_ab = Fraction(7 * j, 20)
        # Var_BIBD direto da definicao Fubini:
        soma_i2_bibd = Fraction(25 * (3 * j // 5) * (3 * j // 5 - 1), 2) + 300 * mu_ab * mu_ab - 105 * j
        var_bibd_direta = soma_i2_bibd / n_pares - i_min * i_min
        # Formula fechada racional: Var_BIBD(J) = 3/2 - (9*J - 21) / (2*(J-1)^2) ? Vamos derivar e verificar!
        # (73.5*J^2 - 210*J)/(J(J-1)/2) + (9 - 6/(J-1)) - (9 - 6/(J-1))^2
        # = (147*J - 420)/(J-1) + 9 - 6/(J-1) - 81 + 108/(J-1) - 36/(J-1)^2
        # = (147*(J-1) - 273)/(J-1) - 72 + 102/(J-1) - 36/(J-1)^2 ? Wait:
        # 147/2 * J/(J-1) ... let's check exact rational expression:
        # 300 * (7/20)^2 * J^2 / (J(J-1)/2) = 147*J / (2*(J-1))
        # -105*J / (J(J-1)/2) = -210 / (J-1)
        # + 2*(9 - 6/(J-1))? No: sum I^2 = 2*sum C(I,2) + sum I = (300*mu_ab^2 - 105*J) + sum I
        # => E[I^2] = (147*J - 420)/(2*(J-1)) + (9 - 6/(J-1))
        # E[I^2] - E[I]^2 = (147*J - 420)/(2*(J-1)) + 9 - 6/(J-1) - 81 + 108/(J-1) - 36/(J-1)^2
        # = (147*(J-1) - 273)/(2*(J-1)) - 72 + 102/(J-1) - 36/(J-1)^2
        # = 73.5 - 72 + (-273 + 204)/(2*(J-1)) - 36/(J-1)^2
        # = 3/2 - 69/(2*(J-1)) - 36/(J-1)^2 = 3/2 - (69*(J-1) + 72)/(2*(J-1)^2) = 3/2 - (69*J + 3)/(2*(J-1)^2)
        var_bibd_fechada = Fraction(3, 2) - Fraction(69 * j + 3, 2 * (j - 1) ** 2)
        exigir(var_bibd_direta == var_bibd_fechada, f"Formula fechada Var_BIBD falhou em J={j}: {var_bibd_direta} != {var_bibd_fechada}")

        k_coef = Fraction(147 * j, 2 * (j - 1))
        folga_var = Fraction(3, 2) - var_bibd_fechada  # exatamente (69*J + 3) / (2*(J-1)^2)
        cv_star_sq = folga_var / k_coef  # exatamente (69*J + 3) / (147 * J * (J - 1))
        cv_star_pct = 100.0 * math.sqrt(float(cv_star_sq))

        # Relacao afim exata S_prob = S_prob_0 - alpha * cov_p2
        c_low = i_min.numerator // i_min.denominator
        c_high = c_low + (1 if i_min > c_low else 0)
        frac_c = i_min - c_low
        p2_ref = p2_f[c_low] + frac_c * (p2_f[c_high] - p2_f[c_low])
        denom_por_par = p1 - p2_ref
        s_prob_cov0 = (p1 - p1_sq) / denom_por_par
        alpha_sprob = Fraction(1, 1) / (n_pares * denom_por_par)

        # Limite incondicional de variancia nao-negativa: Var(N_prem) = J*p1*(1-p1) + 2*cov_p2 >= 0
        var_ind = Fraction(j, 1) * p1 * (1 - p1)
        cov_p2_piso_fisico = -var_ind / 2
        s_prob_teto_fisico = s_prob_cov0 - alpha_sprob * cov_p2_piso_fisico

        # Predicao puramente quadratica (Hahn grau <= 2) para cov_p2(cv300) quando SS_1 = 0
        # E_quad[gamma] = a1*(i_min - 9) + a2*((i_min - 9)^2 + Var_BIBD + K*cv^2 - 3/2)
        e_quad_cv0 = a1 * (i_min - 9) + a2 * ((i_min - 9) ** 2 + var_bibd_fechada - mu2)
        cv_hahn_zero_sq = (-e_quad_cv0) / (a2 * k_coef)
        cv_hahn_zero_pct = 100.0 * math.sqrt(float(cv_hahn_zero_sq))

        cov_quad_cv0 = float(n_pares * e_quad_cv0)
        cov_quad_cv010 = float(n_pares * (e_quad_cv0 + a2 * k_coef * Fraction(1, 1000) ** 2))
        cov_quad_cv050 = float(n_pares * (e_quad_cv0 + a2 * k_coef * Fraction(5, 1000) ** 2))
        cov_quad_cvstar = float(n_pares * (e_quad_cv0 + a2 * k_coef * cv_star_sq))

        escalas_exatas[f"J{j}"] = {
            "J": j,
            "N_pares": int(n_pares),
            "i_min_fracao": f"{i_min.numerator}/{i_min.denominator}",
            "i_min_float": float(i_min),
            "var_bibd_fracao": f"{var_bibd_fechada.numerator}/{var_bibd_fechada.denominator}",
            "var_bibd_float": float(var_bibd_fechada),
            "folga_var_abaixo_3_sobre_2_float": float(folga_var),
            "K_coef_cv300_sq_float": float(k_coef),
            "cv300_breakeven_var_1_50_pct": round(cv_star_pct, 6),
            "cv300_breakeven_hahn_grau2_cov0_pct": round(cv_hahn_zero_pct, 6),
            "s_prob_cov0_exato": float(s_prob_cov0),
            "alpha_inclinacao_sprob_por_covp2": float(alpha_sprob),
            "var_ind_N_prem": float(var_ind),
            "cov_p2_piso_fisico_var_ge_0": round(float(cov_p2_piso_fisico), 6),
            "s_prob_teto_fisico_var_ge_0": float(s_prob_teto_fisico),
            "cov_p2_aprox_hahn_grau2": {
                "cv300_0_00_pct": round(cov_quad_cv0, 4),
                "cv300_0_10_pct": round(cov_quad_cv010, 4),
                "cv300_0_50_pct": round(cov_quad_cv050, 4),
                "cv300_breakeven_var_1_50": round(cov_quad_cvstar, 4),
            },
        }

    # 4. Problema de Momentos Exato de Krein-Markov para J=10.000 (prova de nao-suficiencia!)
    j10k = 10_000
    n10k = Fraction(j10k * (j10k - 1), 2)
    i_bar_10k = Fraction(9 * j10k - 15, j10k - 1)
    var_bibd_10k = Fraction(3, 2) - Fraction(69 * j10k + 3, 2 * (j10k - 1) ** 2)
    k_10k = Fraction(147 * j10k, 2 * (j10k - 1))

    krein_markov_10k = {}
    for nome_cv, cv_frac in [
        ("cv300_0_00_pct_BIBD", Fraction(0, 1)),
        ("cv300_0_10_pct_excelencia", Fraction(1, 1000)),
        ("cv300_0_50_pct_portao", Fraction(5, 1000)),
        ("cv300_0_6852_pct_breakeven_var", Fraction(6852, 1_000_000)),
        ("cv300_1_00_pct", Fraction(1, 100)),
    ]:
        var_i = var_bibd_10k + k_10k * cv_frac * cv_frac
        m2_alvo = i_bar_10k * i_bar_10k + var_i

        km_ate14 = resolver_krein_markov_exato(list(range(5, 15)), i_bar_10k, m2_alvo, gamma)
        km_ate13 = resolver_krein_markov_exato(list(range(5, 14)), i_bar_10k, m2_alvo, gamma)

        krein_markov_10k[nome_cv] = {
            "cv300_pct": round(float(cv_frac) * 100.0, 4),
            "var_I_exata": round(float(var_i), 6),
            "suporte_5_a_14_p14_livre": {
                "cov_p2_min_exato": round(float(n10k * km_ate14["e_gamma_min"]), 2),
                "cov_p2_max_exato": round(float(n10k * km_ate14["e_gamma_max"]), 2),
                "dist_min": km_ate14["dist_min"],
                "dist_max_contraexemplo": km_ate14["dist_max"],
                "garante_cov_negativa": bool(km_ate14["e_gamma_max"] < 0),
            },
            "suporte_5_a_13_p14_zero": {
                "cov_p2_min_exato": round(float(n10k * km_ate13["e_gamma_min"]), 2),
                "cov_p2_max_exato": round(float(n10k * km_ate13["e_gamma_max"]), 2),
                "dist_min": km_ate13["dist_min"],
                "dist_max_contraexemplo": km_ate13["dist_max"],
                "garante_cov_negativa": bool(km_ate13["e_gamma_max"] < 0),
            },
        }

    # 5. Calibracao empirica exata da decomposicao de Hahn sobre a carteira homologada J=5.000 (B32 / seed 2029)
    calibracao_j5000 = None
    if REF_J5000_RESUMO.is_file():
        res5 = json.loads(REF_J5000_RESUMO.read_text(encoding="utf-8"))
        mf = res5["metricas_finais"]
        hist_raw = mf["intersecoes"]["histograma"]
        hist5 = {int(k): int(v) for k, v in hist_raw.items()}
        for c_miss in range(5, 16):
            hist5.setdefault(c_miss, 0)
        n5 = Fraction(5000 * 4999, 2)
        exigir(sum(hist5.values()) == int(n5), "Soma do histograma J=5000 != C(5000,2)")

        i_bar_5 = sum(Fraction(c * hist5[c], 1) for c in range(5, 16)) / n5
        i_min_5 = Fraction(9 * 5000 - 15, 4999)
        exigir(i_bar_5 == i_min_5, "Media empirica J=5000 != I_min(5000)")
        var_i_5 = sum(Fraction(hist5[c], 1) * (Fraction(c, 1) - i_bar_5) ** 2 for c in range(5, 16)) / n5
        var_bibd_5 = Fraction(3, 2) - Fraction(69 * 5000 + 3, 2 * 4999 * 4999)
        k_5 = Fraction(147 * 5000, 2 * 4999)
        cv300_sq_fubini_5 = (var_i_5 - var_bibd_5) / k_5
        cv300_pct_exato_5 = 100.0 * math.sqrt(float(cv300_sq_fubini_5))

        cov_p2_exato_5 = sum(Fraction(hist5[c], 1) * gamma[c] for c in range(5, 16))
        termo_linear_5 = n5 * a1 * (i_bar_5 - 9)
        termo_quad_bibd_5 = n5 * a2 * ((i_bar_5 - 9) ** 2 + var_bibd_5 - mu2)
        termo_quad_cv300_5 = n5 * a2 * (var_i_5 - var_bibd_5)
        termo_hahn_grau2_total_5 = termo_linear_5 + termo_quad_bibd_5 + termo_quad_cv300_5
        termo_residuo_ordem_ge3_5 = sum(Fraction(hist5[c], 1) * residuo_r[c] for c in range(5, 16))
        exigir(
            termo_hahn_grau2_total_5 + termo_residuo_ordem_ge3_5 == cov_p2_exato_5,
            "Soma da decomposicao de Hahn nao iguala cov_p2 exato em J=5000!",
        )

        # Comparacao contra a hipergeometrica H(25,15,15) por nivel c no residuo r(c):
        # Como E_H[r(H)] == 0, sum_c n_c r(c) = sum_c (n_c - N*h_c) r(c)
        exigir(sum(h_hyp[c] * residuo_r[c] for c in range(5, 16)) == 0, "E_H[r(H)] != 0")
        contrib_residuo_por_c = {
            str(c): round(float((Fraction(hist5[c], 1) - n5 * h_hyp[c]) * residuo_r[c]), 4)
            for c in range(5, 16)
        }

        # Verificar identidade afim S_prob e Var_dep com precisao < 1e-12
        s_prob_ref5 = Fraction(escalas_exatas["J5000"]["s_prob_cov0_exato"])
        c_low5 = i_min_5.numerator // i_min_5.denominator
        p2_ref5 = p2_f[c_low5] + (i_min_5 - c_low5) * (p2_f[c_low5 + 1] - p2_f[c_low5])
        s_prob_exato_5 = (p1 - p1_sq) / (p1 - p2_ref5) - cov_p2_exato_5 / (n5 * (p1 - p2_ref5))
        var_dep_exato_5 = Fraction(5000, 1) * p1 * (1 - p1) + 2 * cov_p2_exato_5

        cov_p2_registrado = float(mf["probabilidade_exata"]["soma_covariancias_p2"])
        s_prob_registrado = float(mf["componentes"]["probabilidade_conjunta"])
        var_dep_registrado = float(mf["probabilidade_exata"]["variancia_dependente_exata"])
        exigir(abs(float(cov_p2_exato_5) - cov_p2_registrado) < 1e-11, "Divergencia cov_p2 J=5000")
        exigir(abs(float(s_prob_exato_5) - s_prob_registrado) < 1e-12, "Divergencia S_prob J=5000")
        exigir(abs(float(var_dep_exato_5) - var_dep_registrado) < 1e-11, "Divergencia Var_dep J=5000")

        calibracao_j5000 = {
            "identificador": res5["identificador_experimental"],
            "sha256_jogos_canonicos": res5["sha256_jogos_canonicos"],
            "var_I_exata_histograma": round(float(var_i_5), 8),
            "var_I_registrada": mf["variancia_intersecoes"],
            "cv300_pct_reconstruido_exato_fubini": round(cv300_pct_exato_5, 6),
            "cv300_pct_registrado": mf["pares_300"]["cv_pct"],
            "cov_p2_exato": round(float(cov_p2_exato_5), 6),
            "s_prob_exato_via_lei_afim": float(s_prob_exato_5),
            "s_prob_registrado": s_prob_registrado,
            "erro_abs_lei_afim_sprob": abs(float(s_prob_exato_5) - s_prob_registrado),
            "var_dep_exata_via_identidade": round(float(var_dep_exato_5), 6),
            "decomposicao_hahn_exata_cov_p2": {
                "termo_1a_ordem_media": round(float(termo_linear_5), 6),
                "termo_2a_ordem_bibd_base": round(float(termo_quad_bibd_5), 6),
                "termo_2a_ordem_penalidade_cv300": round(float(termo_quad_cv300_5), 6),
                "subtotal_grau_le_2": round(float(termo_hahn_grau2_total_5), 6),
                "pct_grau_le_2_sobre_cov_p2": round(100.0 * float(termo_hahn_grau2_total_5 / cov_p2_exato_5), 4),
                "termo_residuo_ordem_ge_3": round(float(termo_residuo_ordem_ge3_5), 6),
                "pct_residuo_ge_3_sobre_cov_p2": round(100.0 * float(termo_residuo_ordem_ge3_5 / cov_p2_exato_5), 4),
                "contribuicao_residuo_vs_H_por_c": contrib_residuo_por_c,
            },
        }

    return {
        "p1_fracao": f"{p1.numerator}/{p1.denominator}",
        "p1_float": float(p1),
        "momentos_hipergeometrica_H25_15_15": {
            "media": float(e_h_c),
            "variancia": float(mu2),
            "mu3_fracao": f"{mu3.numerator}/{mu3.denominator}",
            "mu3_float": float(mu3),
            "mu4_fracao": f"{mu4.numerator}/{mu4.denominator}",
            "mu4_float": float(mu4),
            "e_h_gamma_exato": str(e_h_gamma),
        },
        "decomposicao_ortogonal_hahn_grau2": {
            "beta_hahn": float(beta_hahn),
            "a1_linear_em_c_menos_9": float(a1),
            "a2_quadratico_em_var_menos_1_5": float(a2),
            "r2_explicado_por_grau2_sob_H": round(r2_quad_h, 6),
            "residuo_r_por_c": {str(c): float(residuo_r[c]) for c in range(5, 16)},
        },
        "tabela_gamma_e_convexidade": tabela_gamma,
        "identidades_exatas_por_escala": escalas_exatas,
        "krein_markov_J10000_prova_nao_suficiencia": krein_markov_10k,
        "calibracao_j5000_b32_2029": calibracao_j5000,
    }


def analise_guardrail_e_portoes(enum_v6: Dict[str, Any], deriv: Dict[str, Any]) -> Dict[str, Any]:
    a_max_v6 = enum_v6["assinaturas_estruturais_distintas"]["exato_em_V6"]
    esc10 = deriv["identidades_exatas_por_escala"]["J10000"]
    s_prob_cov0 = esc10["s_prob_cov0_exato"]
    alpha10 = esc10["alpha_inclinacao_sprob_por_covp2"]
    cov_piso_fisico = esc10["cov_p2_piso_fisico_var_ge_0"]
    # Analise de F_MODO4 em J=10.000 com S_cov=1, S_dist=1, S_cb=1, eq_5x5=1
    # Todos os cenarios respeitam estritamente Var(N_prem) >= 0 <=> cov_p2 >= -473,3829 <=> S_prob <= 0,9868320
    # Pesos oficiais congelados Etapa 2: 0.30, 0.25, 0.20, 0.10, 0.10, 0.05
    cenarios_f = {}
    for nome, cov_c, s_div, sigs in [
        ("fronteira_cov0_286sigs", 0.0, 0.98950, 286),
        ("conservador_c2_cv050_286sigs", -270.0, 0.98958, 286),
        ("esperado_c2_cv005_300sigs", -350.0, 0.98960, 300),
        ("tipico_c2_cv005_350sigs", -355.0, 0.98960, 350),
        ("teto_fisico_absoluto_V6", cov_piso_fisico, 0.98962, a_max_v6),
    ]:
        s_prob = s_prob_cov0 - alpha10 * cov_c
        var_dep = esc10["var_ind_N_prem"] + 2.0 * cov_c
        exigir(var_dep >= -1e-6, f"Cenario {nome} viola Var(N_prem) >= 0!")
        s_est = 0.40 + 0.60 * (sigs / 10_000.0)
        f_val = 0.30 + 0.25 * s_prob + 0.20 * s_div + 0.10 + 0.10 + 0.05 * s_est
        cenarios_f[nome] = {
            "cov_p2": round(cov_c, 4),
            "Var_dep": round(max(0.0, var_dep), 4),
            "S_prob": round(s_prob, 7),
            "S_div": round(s_div, 6),
            "assinaturas": sigs,
            "S_div_est": round(s_est, 6),
            "F_MODO4": round(f_val, 6),
            "margem_acima_0_9650": round(f_val - 0.9650, 6),
            "margem_acima_0_9655_legado": round(f_val - 0.9655, 6),
        }

    return {
        "conflito_guardrail_legado_j5000": {
            "valor_legado_motor_j5000": 0.9655,
            "mecanismo_legado": "break tardio apos 50 trocas em motor_ciclo2_j5000.py linhas 1098 e 1543-1546",
            "diagnostico_em_J10000": (
                "Com S_div_est limitado mecanicamente por 0,40 + 0,60*|A|/10.000 <= "
                f"{0.40 + 0.60 * a_max_v6 / 10_000.0:.6f} e S_prob limitado fisicamente por Var(N_prem) >= 0 "
                f"a <= {esc10['s_prob_teto_fisico_var_ge_0']:.7f}, F_MODO4 em J=10.000 orbita 0,9654..0,9658 "
                "(teto fisico absoluto 0,966192); o piso legado 0,9655 abortaria prematuramente a Fase 2C "
                "em carteiras plenamente validas e diverge do portao oficial 0,9650."
            ),
            "alinhamento_proposto": {
                "piso_homologatorio_oficial": 0.9650,
                "guardrail_fase2c_alinhado": 0.9650,
                "mecanismo_seguro_proposto": "Verificacao preventiva (ou rollback atomico do bloco de trocas) impedindo F_MODO4 < 0,9650.",
            },
        },
        "cenarios_analiticos_F_MODO4_J10000": cenarios_f,
        "portoes_propostos_J10000": {
            "camada_1_obrigatorios_bloqueantes": [
                {"id": "M01", "metrica": "quantidade_e_unicidade", "criterio": "J = 10.000, duplicatas = 0 (100% unicos), 15 dezenas em 1..25"},
                {"id": "M02", "metrica": "consecutivos", "criterio": "max_seq <= 6 (jogos_seq_ge_7 = 0)"},
                {"id": "M03", "metrica": "cobertura_t1_a_t4", "criterio": "t=1, 2, 3 e 4 iguais a 100,0% (12.650/12.650 quadras)"},
                {"id": "M04", "metrica": "equilibrio_dezenas", "criterio": "SS_obs = 0,0 exato (u_d = 6.000 para todas as 25 dezenas)"},
                {"id": "M05", "metrica": "intersecao_extrema", "criterio": "k_max <= 13 (pares_14 = 0)"},
                {"id": "M06", "metrica": "uniformidade_300_pares", "criterio": "cv300 < 0,50% (portao independente de 2o momento)"},
                {"id": "M07", "metrica": "descorrelacao_direta", "criterio": "cov_p2 < 0 (independente de cv300; equivalente exato a Var_dep < Var_ind = 946,77 e S_prob > 0,9867333)"},
                {"id": "M08", "metrica": "funcao_objetivo_oficial", "criterio": "F_MODO4 >= 0,9650 (Etapa 2 congelada)"},
                {"id": "M09", "metrica": "diversificacao_e_cauda13", "criterio": "S_div >= 0,9895 e pct_pares_ge_13 < 0,14917% (abaixo de P(H>=13) = 4.876/3.268.760)"},
                {"id": "M10", "metrica": "tripla_validacao", "criterio": "divergencia maxima <= 1e-12 entre motor Ciclo 2, etapa2 congelada e validador independente"},
                {"id": "M11", "metrica": "determinismo_e_telemetria", "criterio": "reproducao bit-a-bit por semente; memoria Windows GetProcessMemoryInfo sem tracemalloc nos lacos quentes"},
            ],
            "camada_2_excelencia_nao_bloqueante": [
                {"id": "E01", "metrica": "cv300_excelencia", "faixa": "cv300 < 0,10%"},
                {"id": "E02", "metrica": "compressao_cauda_13", "faixa": "pct_pares_ge_13 <= 0,135%"},
                {"id": "E03", "metrica": "descorrelacao_excelencia", "faixa": "cov_p2 <= -320,0 (equivalente exato a S_prob >= 0,986800 e Var_dep <= 306,8; teto fisico S_prob <= 0,986832)"},
                {"id": "E04", "metrica": "diversidade_estrutural", "faixa": "assinaturas_distintas >= 300 (S_div_est >= 0,4180, margem confortavel acima de 0,9650)"},
            ],
            "regra_selecao_entre_aprovados": (
                "Regra A (Juiz Oficial Estrito): dentre ensaios que passarem 100% na Camada 1, "
                "selecionar maior F_MODO4 oficial (Etapa 2 congelada), com desempate lexicografico: "
                "1) menor pares_13; 2) menor cv300; 3) menor cov_p2."
            ),
        },
    }


def main() -> int:
    t0 = time.perf_counter()
    dp_res = dp_exata_v6_e_graham_sloane()
    enum_res = enumeracao_exaustiva_v6()

    # Cross-check independente: DP vs enumeracao exaustiva
    exigir(dp_res["v6_exato_dp"] == enum_res["v6_exato_enumeracao"], "Divergencia DP vs enumeracao em |V_6|!")
    exigir(
        dp_res["classes_graham_sloane_em_v6"]["tamanhos_por_classe_r"] == enum_res["classes_graham_sloane_enumeracao"],
        "Divergencia DP vs enumeracao nas 25 classes de Graham-Sloane!",
    )

    deriv_res = derivacao_cv300_covp2_sprob()
    portoes_res = analise_guardrail_e_portoes(enum_res, deriv_res)

    saida = {
        "etapa": "REVISAO_MATEMATICA_COMPLEMENTAR_J10000",
        "executado_em_utc": datetime.now(timezone.utc).isoformat(),
        "tempo_total_s": round(time.perf_counter() - t0, 3),
        "carteira_gerada": False,
        "piloto_executado": False,
        "alteracoes_no_repositorio": False,
        "ponto1_viabilidade_v6_e_graham_sloane": {
            "dp_exata": dp_res,
            "enumeracao_exaustiva": enum_res,
            "concordancia_dp_vs_enumeracao_exata": True,
        },
        "ponto2_derivacao_cv300_covp2_sprob": deriv_res,
        "ponto3_e_4_guardrail_e_portoes": portoes_res,
    }
    OUT_JSON.write_text(json.dumps(saida, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Resumo compacto no stdout
    print(json.dumps({
        "arquivo_salvo": str(OUT_JSON),
        "tempo_total_s": saida["tempo_total_s"],
        "v6_exato": dp_res["v6_exato_dp"],
        "fracao_v6_pct": dp_res["fracao_v6_pct"],
        "gs_min_max_em_v6": [
            dp_res["classes_graham_sloane_em_v6"]["min_classe"],
            dp_res["classes_graham_sloane_em_v6"]["max_classe"],
        ],
        "grau_medio_14_em_v6": enum_res["grafo_intersecao_14_em_V6"]["grau_medio_exato_em_V6"],
        "fracao_det_min_passo_10000_pct": enum_res["grafo_intersecao_14_em_V6"]["fracao_deterministica_minima_passo_10000_pct"],
        "poisson_150_vs_grau_medio_pct": [
            enum_res["grafo_intersecao_14_em_V6"]["sobrevivencia_heuristica_poisson_grau150_pct"],
            enum_res["grafo_intersecao_14_em_V6"]["sobrevivencia_heuristica_poisson_grau_medio_V6_pct"],
        ],
        "assinaturas_exatas_V6_vs_total": [
            enum_res["assinaturas_estruturais_distintas"]["exato_em_V6"],
            enum_res["assinaturas_estruturais_distintas"]["total_em_C25_15"],
        ],
        "cv300_intrinseco_V6_pct": enum_res["vies_intrinseco_de_V6"]["cv300_intrinseco_do_universo_V6_pct"],
        "hahn_r2_grau2": deriv_res["decomposicao_ortogonal_hahn_grau2"]["r2_explicado_por_grau2_sob_H"],
        "km_cv0_p14_livre_max": deriv_res["krein_markov_J10000_prova_nao_suficiencia"]["cv300_0_00_pct_BIBD"]["suporte_5_a_14_p14_livre"]["cov_p2_max_exato"],
        "km_cv0_p14_zero_max": deriv_res["krein_markov_J10000_prova_nao_suficiencia"]["cv300_0_00_pct_BIBD"]["suporte_5_a_13_p14_zero"]["cov_p2_max_exato"],
        "km_cv050_p14_zero_max": deriv_res["krein_markov_J10000_prova_nao_suficiencia"]["cv300_0_50_pct_portao"]["suporte_5_a_13_p14_zero"]["cov_p2_max_exato"],
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
