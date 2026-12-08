# -*- coding: utf-8 -*-
"""
ESTUDO MATEMATICO DE IMPACTO DE MAX_SEQ <= 4 (V4) PARA LOTOFACIL MODO 4
=======================================================================
Execucao 100% isolada em scratch/escala_j10000/estudo_v4/, SEM geracao de
carteiras, SEM codigo de motor P2, SEM alteracao na especificacao V1 selada
(7/7), SEM alteracao nos artefatos P1 (3/3) e SEM escrita no repositorio.

Calcula com aritmetica exata (inteiros / Fraction), DP exata, enumeracao
exaustiva de C(25, 15) = 3.268.760 e otimizacao convexa primal-dual:
  1. Contagem exata |V_4| (DP vs Gosper exaustivo) e 25 classes Graham-Sloane;
  2. Grafo de intersecao 14 induzido G_14[V_4]: grau exato de TODOS os
     1.401.444 vertices (histograma completo, delta, Delta com testemunhas,
     media, arestas exatas, cota adversarial top-(J-1), nucleos de grau
     limitado e margem construtiva para pares_14 = 0);
  3. Cobertura exaustiva e multiplicidade exata em V_4 de TODAS as 12.650
     quadras (t=4), 2.300 trincas (t=3), 300 pares (t=2) e 25 dezenas (t=1),
     identificando as quadras mais raras e o risco por escala J;
  4. Distribuicao exata de intersecoes de TODOS os 1.401.444^2 pares de
     V_4 x V_4 (DP exata triplamente conferida por Fubini), com benchmark
     exato de P(c >= 13), S_div e E[gamma(c)] em V_4 uniforme e condicionado
     a c <= 13;
  5. Viabilidade conjunta (M04 + M06) no politopo de momentos conv(V_4) e
     dentro da maior classe de Graham-Sloane conv(C_{r*} cap V_4) via
     Frank-Wolfe por pares (certificado primal verificado do zero e, se
     necessario, cota dual exaustiva sobre todos os 1.401.444 bilhetes);
  6. Assinaturas estruturais exatas |A_max(V_4)|, teto mecanico de S_div_est,
     envelope analitico de F_MODO4 e analise multi-escala exata para
     J in {500, 1.000, 2.000, 5.000, 10.000}.

Zero instrucoes assert (verificado via AST; validado em python e python -O).
"""
from __future__ import annotations

import ast
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import random
import time
from typing import Any, Dict, List, Sequence, Tuple

DIR_ESTUDO = Path(__file__).resolve().parent
OUT_JSON = DIR_ESTUDO / "resultado_estudo_impacto_v4.json"

N_UNIV = 25
M_APOSTA = 15
K_MIN = 11
MAX_SEQ_V4 = 4
ESPACO = math.comb(N_UNIV, M_APOSTA)  # 3_268_760
MOLDURA_MASK = sum(
    1 << (d - 1) for d in (1, 2, 3, 4, 5, 6, 10, 11, 15, 16, 20, 21, 22, 23, 24, 25)
)
PARES_MASK = sum(1 << (d - 1) for d in range(2, 26, 2))
ESCALAS_B2B = (500, 1000, 2000, 5000, 10000)

# Tabela exata w(L, R) para um bit-0 cercado por corridas de 1s de comprimentos L e R em [0..4]
W_RUN = [
    [15 if (L + R <= 3) else (8 - (L + R)) for R in range(5)]
    for L in range(5)
]


def exigir(cond: bool, msg: str) -> None:
    if not cond:
        raise RuntimeError(f"VERIFICACAO EXATA FALHOU: {msg}")


def tem_seq_ge_5(mask: int) -> bool:
    m1 = mask & (mask >> 1)
    m2 = m1 & (m1 >> 2)
    return (m2 & (mask >> 4)) != 0


def mask_para_dezenas(mask: int) -> List[int]:
    return [i + 1 for i in range(N_UNIV) if (mask >> i) & 1]


def grau_forca_bruta_v4(mask: int) -> int:
    """Conta diretamente os vizinhos em V_4 a distancia de intersecao 14 (150 testes)."""
    exigir(mask.bit_count() == M_APOSTA and not tem_seq_ge_5(mask), "Bilhete fora de V_4")
    ones = [i for i in range(N_UNIV) if (mask >> i) & 1]
    zeros = [i for i in range(N_UNIV) if not ((mask >> i) & 1)]
    deg = 0
    for u in ones:
        m_sem_u = mask ^ (1 << u)
        for v in zeros:
            if not tem_seq_ge_5(m_sem_u | (1 << v)):
                deg += 1
    return deg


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


def dp_exata_v4_e_graham_sloane() -> Dict[str, Any]:
    """DP exata independente para distribuicao de max_seq, |V_4| e 25 classes Graham-Sloane."""
    dp_max: Dict[Tuple[int, int, int], int] = {(0, 0, 0): 1}
    for _pos in range(N_UNIV):
        nxt: Dict[Tuple[int, int, int], int] = {}
        for (ones, run, mrun), cnt in dp_max.items():
            k0 = (ones, 0, mrun)
            nxt[k0] = nxt.get(k0, 0) + cnt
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
    v4_dp = sum(cnt for mrun, cnt in dist_max_seq.items() if mrun <= MAX_SEQ_V4)
    v6_dp = sum(cnt for mrun, cnt in dist_max_seq.items() if mrun <= 6)

    # DP para classes de cor Graham-Sloane r = (sum_{z in B} z) mod 25 em V_4
    dp_gs: Dict[Tuple[int, int, int], int] = {(0, 0, 0): 1}
    for pos in range(N_UNIV):
        nxt_gs: Dict[Tuple[int, int, int], int] = {}
        for (ones, run, smod), cnt in dp_gs.items():
            k0 = (ones, 0, smod)
            nxt_gs[k0] = nxt_gs.get(k0, 0) + cnt
            if ones < M_APOSTA and run < MAX_SEQ_V4:
                k1 = (ones + 1, run + 1, (smod + pos) % N_UNIV)
                nxt_gs[k1] = nxt_gs.get(k1, 0) + cnt
        dp_gs = nxt_gs

    classes_v4 = [0] * N_UNIV
    for (ones, _run, smod), cnt in dp_gs.items():
        if ones == M_APOSTA:
            classes_v4[smod] += cnt
    exigir(sum(classes_v4) == v4_dp, "Soma das 25 classes de cor != |V_4|")

    # Arestas exatas em G_14[V_4] via DP de 300 pares (u < v)
    soma_arestas_14_v4 = 0
    for u in range(N_UNIV):
        for v in range(u + 1, N_UNIV):
            dp_e: Dict[Tuple[int, int, int], int] = {(0, 0, 0): 1}
            for pos in range(N_UNIV):
                nxt_e: Dict[Tuple[int, int, int], int] = {}
                if pos == u:
                    for (os_, r1, r2), cnt in dp_e.items():
                        if r1 < MAX_SEQ_V4:
                            k = (os_, r1 + 1, 0)
                            nxt_e[k] = nxt_e.get(k, 0) + cnt
                elif pos == v:
                    for (os_, r1, r2), cnt in dp_e.items():
                        if r2 < MAX_SEQ_V4:
                            k = (os_, 0, r2 + 1)
                            nxt_e[k] = nxt_e.get(k, 0) + cnt
                else:
                    for (os_, r1, r2), cnt in dp_e.items():
                        k0 = (os_, 0, 0)
                        nxt_e[k0] = nxt_e.get(k0, 0) + cnt
                        if os_ < 14 and r1 < MAX_SEQ_V4 and r2 < MAX_SEQ_V4:
                            k1 = (os_ + 1, r1 + 1, r2 + 1)
                            nxt_e[k1] = nxt_e.get(k1, 0) + cnt
                dp_e = nxt_e
            soma_arestas_14_v4 += sum(cnt for (os_, _r1, _r2), cnt in dp_e.items() if os_ == 14)

    frac_v4 = Fraction(v4_dp, ESPACO)
    frac_red_vs_v6 = Fraction(v6_dp - v4_dp, v6_dp)
    return {
        "distribuicao_exata_max_seq": {str(k): dist_max_seq[k] for k in sorted(dist_max_seq)},
        "v4_exato_dp": v4_dp,
        "v6_referencia_dp": v6_dp,
        "removidos_v6_para_v4": v6_dp - v4_dp,
        "reducao_relativa_v6_para_v4_pct": round(100.0 * float(frac_red_vs_v6), 6),
        "fracao_v4_exata": f"{frac_v4.numerator}/{frac_v4.denominator}",
        "fracao_v4_pct": round(100.0 * float(frac_v4), 6),
        "arestas_inter14_exatas_dp": soma_arestas_14_v4,
        "classes_graham_sloane_em_v4": {
            "tamanhos_por_classe_r": classes_v4,
            "min_classe": min(classes_v4),
            "max_classe": max(classes_v4),
            "r_min": classes_v4.index(min(classes_v4)),
            "r_max": classes_v4.index(max(classes_v4)),
            "media_por_classe": round(v4_dp / N_UNIV, 4),
            "cota_pombal_teto": math.ceil(v4_dp / N_UNIV),
            "razao_max_classe_sobre_J10000": round(max(classes_v4) / 10_000.0, 4),
            "razao_J10000_sobre_max_classe_pct": round(100.0 * 10_000 / max(classes_v4), 4),
        },
    }


def _precomputar_tabelas_chunk(nbits: int) -> Tuple[List[bool], List[int], List[int], List[int], List[int], List[int], List[int]]:
    """
    Precomputa tabelas O(1) para chunks de `nbits` (13 para lo, 12 para hi):
      - valid[x]: sem corrida >= 5 dentro do chunk
      - trail1[x]: corrida de 1s no fim do chunk (bits altos)
      - lead1[x]: corrida de 1s no inicio do chunk (bits baixos)
      - inner_deg_lo[x]: soma de W_RUN para todos os zeros de lo EXCETO o ultimo zero
      - last0_L[x]: comprimento da corrida de 1s imediatamente a esquerda do ultimo zero de lo
      - inner_deg_hi[x]: soma de W_RUN para todos os zeros de hi EXCETO o primeiro zero
      - first0_R[x]: comprimento da corrida de 1s imediatamente a direita do primeiro zero de hi
    """
    size = 1 << nbits
    valid = [False] * size
    trail1 = [0] * size
    lead1 = [0] * size
    inner_deg_lo = [0] * size
    last0_L = [0] * size
    inner_deg_hi = [0] * size
    first0_R = [0] * size

    for x in range(size):
        # Checar corrida >= 5 dentro de nbits
        m1 = x & (x >> 1)
        m2 = m1 & (m1 >> 2)
        if (m2 & (x >> 4)) != 0:
            continue
        valid[x] = True

        zeros = [i for i in range(nbits) if not ((x >> i) & 1)]
        # Todo chunk de 12 ou 13 bits sem 5 consecutivos tem >= 2 zeros
        exigir(len(zeros) >= 2, f"Chunk {x} de {nbits} bits com < 2 zeros")

        lead1[x] = zeros[0]
        trail1[x] = (nbits - 1) - zeros[-1]

        # Comprimentos das corridas entre zeros consecutivos
        # Para zero zeros[idx]: left_run e right_run internos
        z_cnt = len(zeros)
        # lo: todos os zeros exceto zeros[-1]
        deg_lo = 0
        for idx in range(z_cnt - 1):
            l_run = zeros[idx] if idx == 0 else (zeros[idx] - zeros[idx - 1] - 1)
            r_run = zeros[idx + 1] - zeros[idx] - 1
            deg_lo += W_RUN[l_run][r_run]
        inner_deg_lo[x] = deg_lo
        last0_L[x] = zeros[-1] - zeros[-2] - 1

        # hi: todos os zeros exceto zeros[0]
        deg_hi = 0
        for idx in range(1, z_cnt):
            l_run = zeros[idx] - zeros[idx - 1] - 1
            r_run = ((nbits - 1) - zeros[idx]) if idx == z_cnt - 1 else (zeros[idx + 1] - zeros[idx] - 1)
            deg_hi += W_RUN[l_run][r_run]
        inner_deg_hi[x] = deg_hi
        first0_R[x] = zeros[1] - zeros[0] - 1

    return valid, trail1, lead1, inner_deg_lo, last0_L, inner_deg_hi, first0_R


def enumeracao_exaustiva_v4_e_grafo14(
    v4_esperado_dp: int,
    classes_esperadas_dp: List[int],
    arestas_esperadas_dp: int,
) -> Tuple[Dict[str, Any], List[int]]:
    """
    Enumera exaustivamente todos os 3.268.760 bilhetes de C(25, 15):
      - Confirma |V_4| e 25 classes Graham-Sloane vs DP;
      - Calcula grau EXATO de TODOS os 1.401.444 vertices em G_14[V_4] via O(1) chunk lookup;
      - Valida o calculo O(1) contra forca bruta de 150 vizinhos em testemunhas + 2.000 amostras
        e contra 2 * arestas_DP;
      - Calcula |A_max(V_4)|, frequencias marginais u_d e distribui cotas deterministicas por escala.
    Retorna (dict_resultado, lista_mascaras_V4) para verificacao direta de quadras e dual.
    """
    t0 = time.perf_counter()
    low_bits = 13
    high_bits = N_UNIV - low_bits  # 12
    low_mask = (1 << low_bits) - 1

    lo_valid, lo_trail1, _lo_lead1, lo_inner_deg, lo_last0_L, _lo_ih, _lo_f0 = _precomputar_tabelas_chunk(low_bits)
    hi_valid, _hi_trail1, hi_lead1, _hi_il, _hi_l0, hi_inner_deg, hi_first0_R = _precomputar_tabelas_chunk(high_bits)

    # Somas por chunk
    low_sum = [0] * (1 << low_bits)
    high_sum = [0] * (1 << high_bits)
    for x in range(1, 1 << low_bits):
        lsb = x & -x
        low_sum[x] = low_sum[x ^ lsb] + lsb.bit_length()
    for x in range(1, 1 << high_bits):
        lsb = x & -x
        high_sum[x] = high_sum[x ^ lsb] + (low_bits + lsb.bit_length())

    limit = 1 << N_UNIV
    mask = (1 << M_APOSTA) - 1
    total_cnt = 0
    v4_cnt = 0
    sigs_v4 = set()
    sigs_core128 = set()
    sigs_total = set()
    classes_v4 = [0] * N_UNIV
    hist_low = [0] * (1 << low_bits)
    hist_high = [0] * (1 << high_bits)

    deg_hist = [0] * 151
    deg_min = 151
    deg_max = -1
    witness_min_mask = 0
    witness_max_mask = 0
    # Amostra estratificada de ate 15 bilhetes por grau distinto para validacao por forca bruta
    amostras_por_grau: Dict[int, List[int]] = {}
    masks_v4: List[int] = []
    core128_cnt = 0

    pares_mask = PARES_MASK
    mold_mask = MOLDURA_MASK
    w_run = W_RUN

    while mask < limit:
        total_cnt += 1
        lo = mask & low_mask
        hi = mask >> low_bits
        s_val = low_sum[lo] + high_sum[hi]
        sig = ((mask & pares_mask).bit_count(), (mask & mold_mask).bit_count(), s_val // 15)
        sigs_total.add(sig)

        if lo_valid[lo] and hi_valid[hi]:
            b_run = lo_trail1[lo] + hi_lead1[hi]
            if b_run <= MAX_SEQ_V4:
                v4_cnt += 1
                masks_v4.append(mask)
                sigs_v4.add(sig)
                classes_v4[(s_val - 15) % N_UNIV] += 1
                hist_low[lo] += 1
                hist_high[hi] += 1

                deg = (
                    lo_inner_deg[lo]
                    + hi_inner_deg[hi]
                    + w_run[lo_last0_L[lo]][b_run]
                    + w_run[b_run][hi_first0_R[hi]]
                )
                deg_hist[deg] += 1
                if deg <= 128:
                    core128_cnt += 1
                    sigs_core128.add(sig)
                if deg < deg_min:
                    deg_min = deg
                    witness_min_mask = mask
                if deg > deg_max:
                    deg_max = deg
                    witness_max_mask = mask
                lst = amostras_por_grau.get(deg)
                if lst is None:
                    amostras_por_grau[deg] = [mask]
                elif len(lst) < 15:
                    lst.append(mask)

        c = mask & -mask
        r = mask + c
        mask = (((r ^ mask) >> 2) // c) | r

    exigir(total_cnt == ESPACO, f"Enumeracao total {total_cnt} != {ESPACO}")
    exigir(v4_cnt == v4_esperado_dp, f"Divergencia |V_4| enumeracao {v4_cnt} != DP {v4_esperado_dp}")
    exigir(classes_v4 == classes_esperadas_dp, "Divergencia classes Graham-Sloane enumeracao vs DP")

    # Tripla verificacao dos graus exatos:
    # 1) Soma dos graus == 2 * arestas_DP
    soma_graus = sum(d * cnt for d, cnt in enumerate(deg_hist))
    exigir(soma_graus % 2 == 0, "Soma dos graus impar!")
    exigir(
        soma_graus == 2 * arestas_esperadas_dp,
        f"Soma dos graus {soma_graus} != 2 * arestas_DP {2 * arestas_esperadas_dp}",
    )

    # 2) Validacao por forca bruta de 150 vizinhos nas testemunhas e em toda amostra estratificada por grau
    exigir(grau_forca_bruta_v4(witness_min_mask) == deg_min, "Testemunha deg_min falhou forca bruta!")
    exigir(grau_forca_bruta_v4(witness_max_mask) == deg_max, "Testemunha deg_max falhou forca bruta!")
    total_validados_fb = 0
    for d_alvo, m_list in sorted(amostras_por_grau.items()):
        for m_test in m_list:
            exigir(grau_forca_bruta_v4(m_test) == d_alvo, f"Divergencia forca bruta grau {d_alvo}")
            total_validados_fb += 1

    # Reconstruir frequencias marginais u_d em V_4
    freq_d_v4 = [0] * N_UNIV
    for x, cnt in enumerate(hist_low):
        if cnt:
            tmp = x
            while tmp:
                lsb = tmp & -tmp
                freq_d_v4[lsb.bit_length() - 1] += cnt
                tmp ^= lsb
    for x, cnt in enumerate(hist_high):
        if cnt:
            tmp = x
            while tmp:
                lsb = tmp & -tmp
                freq_d_v4[low_bits + lsb.bit_length() - 1] += cnt
                tmp ^= lsb
    exigir(sum(freq_d_v4) == M_APOSTA * v4_cnt, "Soma freq_d_v4 != 15 * |V_4|")

    # Estatisticas completas da distribuicao de graus em G_14[V_4]
    grau_medio = soma_graus / v4_cnt
    var_grau = sum(cnt * ((d - grau_medio) ** 2) for d, cnt in enumerate(deg_hist)) / v4_cnt
    desvio_grau = math.sqrt(var_grau)

    def quantil_grau(q: float) -> int:
        alvo = math.ceil(q * v4_cnt)
        acum = 0
        for d, cnt in enumerate(deg_hist):
            acum += cnt
            if acum >= alvo:
                return d
        return deg_max

    # Cota de Caro-Wei exata em Fraction: alpha(G_14[V_4]) >= sum_{v in V_4} 1 / (1 + deg(v))
    caro_wei = sum(Fraction(cnt, 1 + d) for d, cnt in enumerate(deg_hist) if cnt > 0)

    # Cota adversarial EXATA usando a soma dos (J - 1) MAIORES graus reais de G_14[V_4]:
    # Em qualquer passo J, quaisquer J - 1 bilhetes ja escolhidos bloqueiam no maximo sum_{i=1}^{J-1} (1 + d_{(i)})
    # vertices em V_4. Tambem computar o maior J_max^det_adv garantido contra escolha gulosa arbitraria!
    def soma_top_k_bloqueio(k: int) -> int:
        rest = k
        total_bloq = 0
        for d in range(deg_max, deg_min - 1, -1):
            cnt = deg_hist[d]
            if cnt == 0:
                continue
            usar = cnt if cnt <= rest else rest
            total_bloq += usar * (1 + d)
            rest -= usar
            if rest == 0:
                break
        return total_bloq

    # Achar maior J tal que |V_4| - soma_top_k_bloqueio(J - 1) >= 1
    bloq_acum = 0
    j_max_det_adv = 1
    escolhidos = 0
    for d in range(deg_max, deg_min - 1, -1):
        cnt = deg_hist[d]
        if cnt == 0:
            continue
        if bloq_acum + cnt * (1 + d) < v4_cnt:
            bloq_acum += cnt * (1 + d)
            escolhidos += cnt
        else:
            extras = (v4_cnt - 1 - bloq_acum) // (1 + d)
            escolhidos += extras
            bloq_acum += extras * (1 + d)
            break
    j_max_det_adv = escolhidos + 1
    exigir(v4_cnt - soma_top_k_bloqueio(j_max_det_adv - 1) >= 1, "Falha j_max_det_adv valido")
    exigir(v4_cnt - soma_top_k_bloqueio(j_max_det_adv) <= 0, "Falha j_max_det_adv maximal")

    cotas_grafo_por_escala = {}
    for j in ESCALAS_B2B:
        cota_ingenua_150 = v4_cnt - (deg_max + 1) * (j - 1)
        bloq_top = soma_top_k_bloqueio(j - 1)
        cota_adv_exata = v4_cnt - bloq_top
        cotas_grafo_por_escala[f"J{j}"] = {
            "J": j,
            "cota_ingenua_Delta150_livres_passo_J": cota_ingenua_150,
            "cota_adversarial_exata_top_graus_livres_passo_J": cota_adv_exata,
            "cota_adversarial_positiva": bool(cota_adv_exata >= 1),
            "fracao_adversarial_minima_pct": round(100.0 * cota_adv_exata / v4_cnt, 4),
            "sobrevivencia_heuristica_poisson_grau_medio_pct": round(
                100.0 * math.exp(-(j - 1) * grau_medio / v4_cnt), 4
            ),
            "razao_max_classe_graham_sloane_sobre_J": round(max(classes_v4) / j, 4),
        }

    # Analise de nucleo de grau limitado V_4^{(<= d_cut)}:
    # Se restringirmos a construcao a vertices de grau <= d_cut em G_14[V_4], o numero de
    # livres no passo 10.000 dentro desse nucleo e >= |V_4^{(<= d_cut)}| - (1 + d_cut) * 9.999!
    melhor_nucleo_10k = None
    acum_v = 0
    nucleos_notaveis = []
    for d_cut in range(deg_min, deg_max + 1):
        acum_v += deg_hist[d_cut]
        livres_10k = acum_v - (1 + d_cut) * 9999
        if d_cut in (80, 90, 95, 100, 105, 110, 115, 120, 130, 140, 150) or livres_10k > 0:
            if d_cut in (80, 90, 95, 100, 105, 110, 115, 120, 130, 140, 150):
                nucleos_notaveis.append({
                    "d_cut": d_cut,
                    "vertices_no_nucleo": acum_v,
                    "fracao_V4_pct": round(100.0 * acum_v / v4_cnt, 4),
                    "livres_deterministicos_passo_10000": livres_10k,
                })
        if melhor_nucleo_10k is None or livres_10k > melhor_nucleo_10k["livres_deterministicos_passo_10000"]:
            melhor_nucleo_10k = {
                "d_cut_otimo": d_cut,
                "vertices_no_nucleo": acum_v,
                "fracao_V4_pct": round(100.0 * acum_v / v4_cnt, 4),
                "livres_deterministicos_passo_10000": livres_10k,
                "garante_J10000_sem_backtracking": bool(livres_10k >= 1),
            }

    dt = round(time.perf_counter() - t0, 3)
    res = {
        "tempo_enumeracao_e_grafo14_s": dt,
        "total_enumerado": total_cnt,
        "v4_exato_enumeracao": v4_cnt,
        "classes_graham_sloane_enumeracao": classes_v4,
        "validacao_forca_bruta_graus": {
            "total_vertices_testados_150_vizinhos": total_validados_fb,
            "graus_distintos_cobertos": len(amostras_por_grau),
            "erros": 0,
        },
        "grafo_intersecao_14_em_V4": {
            "arestas_inter14_exatas": soma_graus // 2,
            "grau_minimo_delta": deg_min,
            "testemunha_grau_minimo": mask_para_dezenas(witness_min_mask),
            "qtd_vertices_grau_minimo": deg_hist[deg_min],
            "grau_maximo_Delta": deg_max,
            "testemunha_grau_maximo": mask_para_dezenas(witness_max_mask),
            "qtd_vertices_grau_maximo": deg_hist[deg_max],
            "grau_medio_exato": round(grau_medio, 6),
            "desvio_padrao_grau": round(desvio_grau, 6),
            "quantis_grau": {
                "p01": quantil_grau(0.01),
                "p05": quantil_grau(0.05),
                "p10": quantil_grau(0.10),
                "p25": quantil_grau(0.25),
                "p50_mediana": quantil_grau(0.50),
                "p75": quantil_grau(0.75),
                "p90": quantil_grau(0.90),
                "p95": quantil_grau(0.95),
                "p99": quantil_grau(0.99),
            },
            "cota_caro_wei_conjunto_independente": round(float(caro_wei), 4),
            "cota_caro_wei_inteiro_teto": math.ceil(caro_wei),
            "j_max_deterministico_adversarial_guloso": j_max_det_adv,
            "histograma_graus_completo": {str(d): cnt for d, cnt in enumerate(deg_hist) if cnt > 0},
            "cotas_por_escala": cotas_grafo_por_escala,
            "melhor_nucleo_grau_limitado_J10000": melhor_nucleo_10k,
            "nucleos_notaveis_J10000": nucleos_notaveis,
        },
        "assinaturas_estruturais_distintas": {
            "total_em_C25_15": len(sigs_total),
            "exato_em_V6_referencia": 520,
            "exato_em_V4": len(sigs_v4),
            "exato_no_nucleo_d_le_128": len(sigs_core128),
            "vertices_no_nucleo_d_le_128": core128_cnt,
            "reducao_vs_V6": 520 - len(sigs_v4),
            "s_div_est_teto_absoluto_por_escala": {
                f"J{j}": round(0.40 + 0.60 * min(1.0, len(sigs_v4) / j), 6)
                for j in ESCALAS_B2B
            },
        },
        "freq_marginal_dezenas_v4": {
            "contagens_exatas_1_a_25": freq_d_v4,
            "prob_pct_1_a_25": [round(100.0 * c / v4_cnt, 4) for c in freq_d_v4],
            "prob_min_pct": round(100.0 * min(freq_d_v4) / v4_cnt, 4),
            "prob_max_pct": round(100.0 * max(freq_d_v4) / v4_cnt, 4),
            "amplitude_pp": round(100.0 * (max(freq_d_v4) - min(freq_d_v4)) / v4_cnt, 4),
        },
    }
    return res, masks_v4


def cobertura_exaustiva_t1_a_t4_v4(
    v4_cnt: int,
    freq_d_v4: List[int],
    masks_v4: Sequence[int],
) -> Tuple[Dict[str, Any], Dict[Tuple[int, int], int]]:
    """
    Calcula EXATAMENTE em V_4 a multiplicidade de TODOS os:
      - 25 elementos (t=1)
      - 300 pares (t=2)
      - 2.300 trincas (t=3)
      - 12.650 quadras (t=4)
    via DP de segmentos PREF + MID + END_AT_D, com conferencia exata pelas
    identidades combinatorias de soma e varredura direta das 1.401.444 mascaras
    nas 10 quadras mais raras e 10 mais frequentes.
    """
    t0 = time.perf_counter()

    # 1. PREF[a][o][r]: maneiras de preencher 0..a com bit a=1, total o ones (1..15), corrida final r (1..4)
    # dp_before[pos][o][r]: maneiras de preencher 0..pos-1 com o ones e corrida final r (0..4)
    dp_before: List[List[List[int]]] = [[[0] * 5 for _ in range(M_APOSTA + 1)] for _ in range(N_UNIV + 1)]
    dp_before[0][0][0] = 1
    for pos in range(N_UNIV):
        cur = dp_before[pos]
        nxt = dp_before[pos + 1]
        for o in range(M_APOSTA + 1):
            row = cur[o]
            for r in range(5):
                cnt = row[r]
                if not cnt:
                    continue
                nxt[o][0] += cnt
                if o < M_APOSTA and r < MAX_SEQ_V4:
                    nxt[o + 1][r + 1] += cnt

    pref = [[[0] * 5 for _ in range(M_APOSTA + 1)] for _ in range(N_UNIV)]
    for a in range(N_UNIV):
        for o in range(M_APOSTA):
            for r in range(MAX_SEQ_V4):
                cnt = dp_before[a][o][r]
                if cnt:
                    pref[a][o + 1][r + 1] += cnt

    # 2. SUFF[d][r_d][o_rem]: maneiras de preencher d+1..24 adicionando o_rem ones,
    # dado que a posicao d tem bit=1 com corrida final r_d in 1..4
    suff = [[[0] * (M_APOSTA + 1) for _ in range(5)] for _ in range(N_UNIV)]
    for d in range(N_UNIV):
        for r_d in range(1, 5):
            dp = [[0] * 5 for _ in range(M_APOSTA + 1)]
            dp[0][r_d] = 1
            for _pos in range(d + 1, N_UNIV):
                nxt = [[0] * 5 for _ in range(M_APOSTA + 1)]
                for o in range(M_APOSTA + 1):
                    for r in range(5):
                        cnt = dp[o][r]
                        if not cnt:
                            continue
                        nxt[o][0] += cnt
                        if o < M_APOSTA and r < MAX_SEQ_V4:
                            nxt[o + 1][r + 1] += cnt
                dp = nxt
            for o_rem in range(M_APOSTA + 1):
                suff[d][r_d][o_rem] = sum(dp[o_rem])

    # 3. MID[gap][r_start][o_add][r_end]: gap = b - a in 1..24.
    # Comeca logo apos a (bit a=1, corrida r_start in 1..4), preenche a+1..b-1, coloca bit b=1,
    # somando o_add ones (incluindo b) e terminando com corrida r_end in 1..4.
    mid: List[Any] = [None] * N_UNIV
    for gap in range(1, N_UNIV):
        tbl = [[[[0] * 5 for _ in range(M_APOSTA + 1)] for _ in range(5)] for _ in range(1)]
        # tbl_g[r_start][o_add][r_end]
        tbl_g = [[[0] * 5 for _ in range(M_APOSTA + 1)] for _ in range(5)]
        for r_start in range(1, 5):
            dp = [[0] * 5 for _ in range(M_APOSTA + 1)]
            dp[0][r_start] = 1
            for _step in range(gap - 1):
                nxt = [[0] * 5 for _ in range(M_APOSTA + 1)]
                for o in range(M_APOSTA + 1):
                    for r in range(5):
                        cnt = dp[o][r]
                        if not cnt:
                            continue
                        nxt[o][0] += cnt
                        if o < M_APOSTA and r < MAX_SEQ_V4:
                            nxt[o + 1][r + 1] += cnt
                dp = nxt
            # Agora forcar bit=1 na posicao b
            for o in range(M_APOSTA):
                for r in range(MAX_SEQ_V4):
                    cnt = dp[o][r]
                    if cnt:
                        tbl_g[r_start][o + 1][r + 1] += cnt
        mid[gap] = tbl_g

    # 4. END_AT_D[c][d][r_c][o_rem]: maneiras de preencher c+1..24 forcando bit d=1,
    # adicionando o_rem ones no total (em c+1..24), dado bit c=1 com corrida r_c in 1..4.
    end_at_d: Dict[Tuple[int, int], List[List[int]]] = {}
    for c in range(N_UNIV):
        for d in range(c + 1, N_UNIV):
            m_cd = mid[d - c]
            s_d = suff[d]
            mat = [[0] * (M_APOSTA + 1) for _ in range(5)]
            for r_c in range(1, 5):
                m_rc = m_cd[r_c]
                for o_cd in range(1, M_APOSTA + 1):
                    row_ocd = m_rc[o_cd]
                    for r_d in range(1, 5):
                        cnt_mid = row_ocd[r_d]
                        if not cnt_mid:
                            continue
                        s_drd = s_d[r_d]
                        max_rem = M_APOSTA - o_cd
                        for o_after in range(max_rem + 1):
                            cnt_suf = s_drd[o_after]
                            if cnt_suf:
                                mat[r_c][o_cd + o_after] += cnt_mid * cnt_suf
            end_at_d[(c, d)] = mat

    # 5. Calcular TODOS os 300 pares, 2.300 trincas e 12.650 quadras!
    pares_v4: Dict[Tuple[int, int], int] = {}
    trincas_v4: Dict[Tuple[int, int, int], int] = {}
    quadras_v4: Dict[Tuple[int, int, int, int], int] = {}

    for a in range(N_UNIV):
        p_a = pref[a]
        # Conferir t=1 via PREF + SUFF
        cnt_a = 0
        for o in range(1, M_APOSTA + 1):
            for r in range(1, 5):
                if p_a[o][r]:
                    cnt_a += p_a[o][r] * suff[a][r][M_APOSTA - o]
        exigir(cnt_a == freq_d_v4[a], f"Divergencia t=1 na dezena {a+1}: {cnt_a} != {freq_d_v4[a]}")

        for b in range(a + 1, N_UNIV):
            # Combinar PREF[a] com MID[b-a] -> ab[o][r_b]
            m_ab = mid[b - a]
            ab = [[0] * 5 for _ in range(M_APOSTA + 1)]
            for o1 in range(1, M_APOSTA):
                for r_a in range(1, 5):
                    v1 = p_a[o1][r_a]
                    if not v1:
                        continue
                    m_ra = m_ab[r_a]
                    for o2 in range(1, M_APOSTA - o1 + 1):
                        row_o2 = m_ra[o2]
                        dest = ab[o1 + o2]
                        for r_b in range(1, 5):
                            v2 = row_o2[r_b]
                            if v2:
                                dest[r_b] += v1 * v2

            # t=2: par (a, b)
            cnt_ab = 0
            s_b = suff[b]
            for o in range(2, M_APOSTA + 1):
                for r_b in range(1, 5):
                    if ab[o][r_b]:
                        cnt_ab += ab[o][r_b] * s_b[r_b][M_APOSTA - o]
            pares_v4[(a, b)] = cnt_ab

            for c in range(b + 1, N_UNIV):
                m_bc = mid[c - b]
                abc = [[0] * 5 for _ in range(M_APOSTA + 1)]
                for o1 in range(2, M_APOSTA):
                    for r_b in range(1, 5):
                        v1 = ab[o1][r_b]
                        if not v1:
                            continue
                        m_rb = m_bc[r_b]
                        for o2 in range(1, M_APOSTA - o1 + 1):
                            row_o2 = m_rb[o2]
                            dest = abc[o1 + o2]
                            for r_c in range(1, 5):
                                v2 = row_o2[r_c]
                                if v2:
                                    dest[r_c] += v1 * v2

                # t=3: trinca (a, b, c)
                cnt_abc = 0
                s_c = suff[c]
                for o in range(3, M_APOSTA + 1):
                    for r_c in range(1, 5):
                        if abc[o][r_c]:
                            cnt_abc += abc[o][r_c] * s_c[r_c][M_APOSTA - o]
                trincas_v4[(a, b, c)] = cnt_abc

                # t=4: quadra (a, b, c, d)
                for d in range(c + 1, N_UNIV):
                    ed = end_at_d[(c, d)]
                    cnt_abcd = 0
                    for o in range(3, M_APOSTA):
                        rem = M_APOSTA - o
                        row_o = abc[o]
                        for r_c in range(1, 5):
                            v1 = row_o[r_c]
                            if v1:
                                cnt_abcd += v1 * ed[r_c][rem]
                    quadras_v4[(a, b, c, d)] = cnt_abcd

    # Conferencias combinatorias exatas de soma
    exigir(len(pares_v4) == 300, "Total pares != 300")
    exigir(len(trincas_v4) == 2300, "Total trincas != 2.300")
    exigir(len(quadras_v4) == 12650, "Total quadras != 12.650")
    exigir(sum(pares_v4.values()) == 105 * v4_cnt, "Soma pares != 105 * |V_4|")
    exigir(sum(trincas_v4.values()) == 455 * v4_cnt, "Soma trincas != 455 * |V_4|")
    exigir(sum(quadras_v4.values()) == 1365 * v4_cnt, "Soma quadras != 1.365 * |V_4|")

    # Ordenar quadras, trincas e pares por multiplicidade
    quadras_ord = sorted(quadras_v4.items(), key=lambda kv: (kv[1], kv[0]))
    trincas_ord = sorted(trincas_v4.items(), key=lambda kv: (kv[1], kv[0]))
    pares_ord = sorted(pares_v4.items(), key=lambda kv: (kv[1], kv[0]))

    # Verificacao direta sobre as 1.401.444 mascaras de V_4 para as 10 quadras mais raras e 10 mais frequentes
    amostra_q_check = quadras_ord[:10] + quadras_ord[-10:]
    q_masks = [((1 << a) | (1 << b) | (1 << c) | (1 << d), cnt, (a + 1, b + 1, c + 1, d + 1)) for (a, b, c, d), cnt in amostra_q_check]
    contagens_diretas = [0] * len(q_masks)
    for m in masks_v4:
        for idx, (qm, _cnt, _tupla) in enumerate(q_masks):
            if (m & qm) == qm:
                contagens_diretas[idx] += 1
    for idx, (_qm, cnt_dp, tupla) in enumerate(q_masks):
        exigir(
            contagens_diretas[idx] == cnt_dp,
            f"Divergencia quadra {tupla}: varredura direta {contagens_diretas[idx]} != DP {cnt_dp}",
        )

    # Estatisticas de pares u_ab (vies intrinseco de V_4)
    vals_pares = list(pares_v4.values())
    media_par = sum(vals_pares) / 300.0
    var_par = sum((v - media_par) ** 2 for v in vals_pares) / 300.0
    cv300_intrinseco_v4_pct = 100.0 * math.sqrt(var_par) / media_par

    por_dist: Dict[int, List[float]] = {}
    for (a, b), cnt in pares_v4.items():
        por_dist.setdefault(b - a, []).append(100.0 * cnt / v4_cnt)
    media_prob_par_por_dist = {str(k): round(sum(v) / len(v), 4) for k, v in sorted(por_dist.items())}

    # Risco na quadra mais rara por escala J (sob amostragem uniforme em V_4 vs C(25,15))
    min_q_cnt = quadras_ord[0][1]
    p_min_q = min_q_cnt / v4_cnt
    p_unif_q = 1365.0 / 12650.0  # 0.1079051383...
    quadras_abaixo_1pct = sum(1 for _, cnt in quadras_ord if cnt / v4_cnt < 0.01)
    quadras_abaixo_3pct = sum(1 for _, cnt in quadras_ord if cnt / v4_cnt < 0.03)
    quadras_abaixo_5pct = sum(1 for _, cnt in quadras_ord if cnt / v4_cnt < 0.05)

    estresse_quadras_por_escala = {}
    for j in ESCALAS_B2B:
        esp_v4_rara = j * p_min_q
        esp_unif = j * p_unif_q
        estresse_quadras_por_escala[f"J{j}"] = {
            "J": j,
            "multiplicidade_esperada_quadra_mais_rara_V4_unif": round(esp_v4_rara, 3),
            "multiplicidade_esperada_C25_15_unif": round(esp_unif, 3),
            "razao_compressao_quadra_mais_rara": round(p_min_q / p_unif_q, 6),
            "risco_poisson_descobrir_quadra_mais_rara_V4_unif": round(math.exp(-esp_v4_rara), 8),
        }

    res = {
        "tempo_cobertura_t1_a_t4_s": round(time.perf_counter() - t0, 3),
        "verificacao_direta_20_quadras_extremas_erros": 0,
        "cobertura_total_em_V4": {
            "t1_dezenas_cobertas": sum(1 for c in freq_d_v4 if c > 0),
            "t1_total": 25,
            "t2_pares_cobertos": sum(1 for c in pares_v4.values() if c > 0),
            "t2_total": 300,
            "t3_trincas_cobertas": sum(1 for c in trincas_v4.values() if c > 0),
            "t3_total": 2300,
            "t4_quadras_cobertas": sum(1 for c in quadras_v4.values() if c > 0),
            "t4_total": 12650,
            "todas_12650_quadras_alcancaveis_em_V4": bool(min_q_cnt > 0),
        },
        "vies_intrinseco_pares_V4": {
            "prob_par_uniforme_ideal_pct": 35.0,
            "cv300_intrinseco_do_universo_V4_pct": round(cv300_intrinseco_v4_pct, 4),
            "cv300_intrinseco_referencia_V6_pct": 2.2766,
            "razao_cv300_V4_sobre_V6": round(cv300_intrinseco_v4_pct / 2.2766, 4),
            "prob_par_min_pct": round(100.0 * pares_ord[0][1] / v4_cnt, 4),
            "par_mais_raro": [pares_ord[0][0][0] + 1, pares_ord[0][0][1] + 1],
            "contagem_par_mais_raro": pares_ord[0][1],
            "prob_par_max_pct": round(100.0 * pares_ord[-1][1] / v4_cnt, 4),
            "par_mais_frequente": [pares_ord[-1][0][0] + 1, pares_ord[-1][0][1] + 1],
            "contagem_par_mais_frequente": pares_ord[-1][1],
            "media_prob_par_por_distancia_pct": media_prob_par_por_dist,
            "top_5_pares_mais_raros": [
                {"par": [a + 1, b + 1], "contagem": cnt, "prob_pct": round(100.0 * cnt / v4_cnt, 4)}
                for (a, b), cnt in pares_ord[:5]
            ],
        },
        "extremos_trincas_V4": {
            "prob_uniforme_ideal_pct": round(100.0 * 455 / 2300, 4),
            "min_contagem": trincas_ord[0][1],
            "min_prob_pct": round(100.0 * trincas_ord[0][1] / v4_cnt, 4),
            "max_contagem": trincas_ord[-1][1],
            "max_prob_pct": round(100.0 * trincas_ord[-1][1] / v4_cnt, 4),
            "top_5_trincas_mais_raras": [
                {"trinca": [a + 1, b + 1, c + 1], "contagem": cnt, "prob_pct": round(100.0 * cnt / v4_cnt, 4)}
                for (a, b, c), cnt in trincas_ord[:5]
            ],
        },
        "extremos_quadras_V4": {
            "prob_uniforme_ideal_pct": round(100.0 * p_unif_q, 4),
            "min_contagem": min_q_cnt,
            "min_prob_pct": round(100.0 * p_min_q, 6),
            "max_contagem": quadras_ord[-1][1],
            "max_prob_pct": round(100.0 * quadras_ord[-1][1] / v4_cnt, 6),
            "qtd_quadras_abaixo_1pct_V4": quadras_abaixo_1pct,
            "qtd_quadras_abaixo_3pct_V4": quadras_abaixo_3pct,
            "qtd_quadras_abaixo_5pct_V4": quadras_abaixo_5pct,
            "top_10_quadras_mais_raras": [
                {"quadra": [a + 1, b + 1, c + 1, d + 1], "contagem": cnt, "prob_pct": round(100.0 * cnt / v4_cnt, 6)}
                for (a, b, c, d), cnt in quadras_ord[:10]
            ],
            "top_5_quadras_mais_frequentes": [
                {"quadra": [a + 1, b + 1, c + 1, d + 1], "contagem": cnt, "prob_pct": round(100.0 * cnt / v4_cnt, 6)}
                for (a, b, c, d), cnt in quadras_ord[-5:]
            ],
            "estresse_por_escala": estresse_quadras_por_escala,
        },
    }
    return res, pares_v4


def dp_exata_intersecoes_v4_x_v4(
    v4_cnt: int,
    arestas_14_v4: int,
    freq_d_v4: List[int],
    pares_v4: Dict[Tuple[int, int], int],
    np2: Dict[int, int],
) -> Dict[str, Any]:
    """
    DP exata sobre TODOS os |V_4|^2 = 1.964.045.285.136 pares ordenados (B1, B2) em V_4 x V_4:
    calcula a distribuicao exata de intersecoes c = |B1 inter B2| in 5..15.
    Triplamente verificada por:
      1) N(15) == |V_4|
      2) N(14) == 2 * |E(G_14[V_4])|
      3) sum N(c) == |V_4|^2
      4) sum c*N(c) == sum freq_d^2 (Fubini ordem 1)
      5) sum C(c,2)*N(c) == sum freq_ab^2 (Fubini ordem 2)
    """
    t0 = time.perf_counter()
    # Estado empacotado: (o1, o2, inter, r1, r2)
    # key = ((((o1 << 4) | o2) << 4) | inter) * 25 + (r1 * 5 + r2)
    dp: Dict[int, int] = {0: 1}
    for pos in range(N_UNIV):
        rem_after = N_UNIV - pos - 1
        nxt: Dict[int, int] = {}
        for key, cnt in dp.items():
            rr = key % 25
            r1 = rr // 5
            r2 = rr - 5 * r1
            tmp = key // 25
            inter = tmp & 15
            o2 = (tmp >> 4) & 15
            o1 = tmp >> 8

            # (0, 0)
            if o1 + rem_after >= M_APOSTA and o2 + rem_after >= M_APOSTA:
                k00 = ((((o1 << 4) | o2) << 4) | inter) * 25
                nxt[k00] = nxt.get(k00, 0) + cnt
            # (1, 0)
            if o1 < M_APOSTA and r1 < MAX_SEQ_V4 and (o2 + rem_after >= M_APOSTA):
                no1 = o1 + 1
                if no1 + rem_after >= M_APOSTA:
                    k10 = ((((no1 << 4) | o2) << 4) | inter) * 25 + (r1 + 1) * 5
                    nxt[k10] = nxt.get(k10, 0) + cnt
            # (0, 1)
            if o2 < M_APOSTA and r2 < MAX_SEQ_V4 and (o1 + rem_after >= M_APOSTA):
                no2 = o2 + 1
                if no2 + rem_after >= M_APOSTA:
                    k01 = ((((o1 << 4) | no2) << 4) | inter) * 25 + (r2 + 1)
                    nxt[k01] = nxt.get(k01, 0) + cnt
            # (1, 1)
            if o1 < M_APOSTA and o2 < M_APOSTA and r1 < MAX_SEQ_V4 and r2 < MAX_SEQ_V4:
                no1 = o1 + 1
                no2 = o2 + 1
                ninter = inter + 1
                if no1 + rem_after >= M_APOSTA and no2 + rem_after >= M_APOSTA:
                    k11 = ((((no1 << 4) | no2) << 4) | ninter) * 25 + (r1 + 1) * 5 + (r2 + 1)
                    nxt[k11] = nxt.get(k11, 0) + cnt
        dp = nxt

    hist_ord = {c: 0 for c in range(5, 16)}
    for key, cnt in dp.items():
        tmp = key // 25
        inter = tmp & 15
        o2 = (tmp >> 4) & 15
        o1 = tmp >> 8
        if o1 == M_APOSTA and o2 == M_APOSTA:
            hist_ord[inter] += cnt

    # 5 verificacoes algebricas exatas!
    exigir(hist_ord[15] == v4_cnt, f"N(15)={hist_ord[15]} != |V_4|={v4_cnt}")
    exigir(hist_ord[14] == 2 * arestas_14_v4, f"N(14)={hist_ord[14]} != 2*|E|={2*arestas_14_v4}")
    exigir(sum(hist_ord.values()) == v4_cnt * v4_cnt, "sum N(c) != |V_4|^2")
    soma_c_fub1 = sum(c * cnt for c, cnt in hist_ord.items())
    exigir(soma_c_fub1 == sum(u * u for u in freq_d_v4), "Fubini ordem 1 falhou em V_4 x V_4!")
    soma_c2_fub2 = sum((c * (c - 1) // 2) * cnt for c, cnt in hist_ord.items())
    exigir(soma_c2_fub2 == sum(u * u for u in pares_v4.values()), "Fubini ordem 2 falhou em V_4 x V_4!")

    # Metricas exatas sobre pares DISTINTOS (c <= 14) e sobre pares com c <= 13 (pares_14 = 0)
    p1 = Fraction(sum(math.comb(15, k) * math.comb(10, 15 - k) for k in range(11, 16)), ESPACO)
    gamma = {c: Fraction(np2[c], ESPACO) - p1 * p1 for c in range(5, 16)}
    h_hyp = {c: Fraction(math.comb(15, c) * math.comb(10, 15 - c), ESPACO) for c in range(5, 16)}

    # Referencia H(25,15,15) em J=10.000
    i_min_10k = Fraction(9 * 10_000 - 15, 9999)
    denom_pico_10k = Fraction(15, 1) - i_min_10k  # 60000/9999

    def resumir_dist(contagens: Dict[int, int], label: str) -> Dict[str, Any]:
        tot = sum(contagens.values())
        probs = {c: Fraction(contagens[c], tot) for c in range(5, 16)}
        i_med = sum(c * probs[c] for c in range(5, 16))
        var_i = sum(((c - i_med) ** 2) * probs[c] for c in range(5, 16))
        e_gamma = sum(probs[c] * gamma[c] for c in range(5, 16))
        p_ge_13 = sum(probs[c] for c in range(13, 16))
        # S_div exato avaliado contra i_min_10k: reportar tanto com excesso_medio real quanto sob M04 (excesso_medio=0)
        exc_med = max(Fraction(0, 1), (i_med - i_min_10k) / denom_pico_10k)
        e_pico = sum(
            probs[c] * ((max(Fraction(0, 1), Fraction(c, 1) - i_min_10k) / denom_pico_10k) ** 2)
            for c in range(5, 16)
        )
        s_div_com_exc = Fraction(1, 1) - (exc_med + e_pico) / 2
        s_div_sob_m04 = Fraction(1, 1) - e_pico / 2
        return {
            "descricao": label,
            "total_pares_ordenados": tot,
            "media_I": round(float(i_med), 8),
            "var_I": round(float(var_i), 8),
            "E_gamma_por_par": float(e_gamma),
            "cov_p2_projetada_J10000": round(float(Fraction(10_000 * 9999, 2) * e_gamma), 4),
            "pct_pares_ge_13": round(100.0 * float(p_ge_13), 6),
            "pct_pares_c13": round(100.0 * float(probs[13]), 6),
            "pct_pares_c14": round(100.0 * float(probs[14]), 6),
            "s_div_J10000_com_excesso_medio": float(s_div_com_exc),
            "s_div_J10000_termo_pico_sob_M04": float(s_div_sob_m04),
            "dist_pct_por_c": {str(c): round(100.0 * float(probs[c]), 6) for c in range(5, 16)},
        }

    dist_distintos = {c: (0 if c == 15 else hist_ord[c]) for c in range(5, 16)}
    dist_sem_14 = {c: (0 if c >= 14 else hist_ord[c]) for c in range(5, 16)}
    dist_H_int = {c: math.comb(15, c) * math.comb(10, 15 - c) for c in range(5, 16)}
    dist_H_sem14 = {c: (0 if c >= 14 else dist_H_int[c]) for c in range(5, 16)}

    return {
        "tempo_dp_v4_x_v4_s": round(time.perf_counter() - t0, 3),
        "verificacoes_fubini_e_grafo_ok": True,
        "contagens_exatas_V4_x_V4": {str(c): hist_ord[c] for c in range(5, 16)},
        "comparacao_benchmarks_J10000": {
            "V4_uniforme_distintos": resumir_dist(dist_distintos, "Pares distintos uniformes em V_4"),
            "V4_uniforme_condicionado_c_le_13": resumir_dist(dist_sem_14, "Pares em V_4 condicionados a c <= 13 (pares_14=0)"),
            "H_25_15_15_benchmark_V1": resumir_dist(dist_H_int, "Hipergeometrica H(25,15,15) sobre C(25,15)"),
            "H_25_15_15_condicionado_c_le_13": resumir_dist(dist_H_sem14, "H(25,15,15) condicionada a c <= 13"),
        },
    }


def _resolver_viabilidade_momentos_fw(
    rng_seed: int,
    classe_gs_alvo: int | None,
    max_iters: int = 3500,
    peso_marginal: float = 50.0,
) -> Dict[str, Any]:
    """
    Testa a viabilidade conjunta EXATA de M04 (p_d = 0,60 para todo d=1..25) e
    M06 (cv300 -> 0%, i.e., p_ab = 0,35 para todo par a < b) sobre o politopo de
    momentos conv(V_4) (quando classe_gs_alvo is None) ou conv(C_r cap V_4)
    (quando classe_gs_alvo in 0..24), usando Frank-Wolfe por pares (Pairwise FW)
    com busca linear exata e reavaliacao independente do certificado primal do zero.
    """
    t0 = time.perf_counter()
    rng = random.Random(rng_seed)

    # Mapeamento (a, b) -> indice 0..299
    pair_idx = [[-1] * N_UNIV for _ in range(N_UNIV)]
    idx_to_pair: List[Tuple[int, int]] = []
    idx_c = 0
    for a in range(N_UNIV):
        for b in range(a + 1, N_UNIV):
            pair_idx[a][b] = idx_c
            pair_idx[b][a] = idx_c
            idx_to_pair.append((a, b))
            idx_c += 1

    def gerar_bilhete_v4_aleatorio() -> int:
        # Gera bilhete aleatorio em V_4 (e na classe GS se especificado)
        while True:
            dezs = rng.sample(range(N_UNIV), M_APOSTA)
            m = 0
            smod = 0
            for z in dezs:
                m |= 1 << z
                smod += z
            if tem_seq_ge_5(m):
                continue
            if classe_gs_alvo is not None and (smod % N_UNIV) != classe_gs_alvo:
                # Ajustar 1 bit para acertar classe GS
                falt = (classe_gs_alvo - (smod % N_UNIV)) % N_UNIV
                achou = False
                for u in dezs:
                    v = (u + falt) % N_UNIV
                    if not ((m >> v) & 1):
                        m2 = (m ^ (1 << u)) | (1 << v)
                        if not tem_seq_ge_5(m2):
                            return m2
                continue
            return m

    def dot_grad_bilhete(mask: int, g_d: List[float], g_ab: List[float]) -> float:
        bits = [i for i in range(N_UNIV) if (mask >> i) & 1]
        val = 0.0
        for i_idx in range(M_APOSTA):
            a = bits[i_idx]
            val += g_d[a]
            row_a = pair_idx[a]
            for j_idx in range(i_idx + 1, M_APOSTA):
                val += g_ab[row_a[bits[j_idx]]]
        return val

    def lmo_busca_local(g_d: List[float], g_ab: List[float], starts: List[int]) -> Tuple[int, float]:
        best_m = starts[0]
        best_val = dot_grad_bilhete(best_m, g_d, g_ab)

        for m0 in starts:
            m = m0
            bits = [i for i in range(N_UNIV) if (m >> i) & 1]
            # Soma das contribuicoes de cada z in 0..24 contra os bits atuais em m
            # contrib[z] = g_d[z] + sum_{u in m, u != z} g_ab[z, u]
            contrib = [g_d[z] for z in range(N_UNIV)]
            for z in range(N_UNIV):
                row_z = pair_idx[z]
                s_z = contrib[z]
                for u in bits:
                    if u != z:
                        s_z += g_ab[row_z[u]]
                contrib[z] = s_z

            cur_val = dot_grad_bilhete(m, g_d, g_ab)

            if classe_gs_alvo is None:
                # Descida 1-swap em V_4
                for _pass in range(20):
                    melhor_delta = -1e-13
                    melhor_uv = None
                    ones_l = [i for i in range(N_UNIV) if (m >> i) & 1]
                    zeros_l = [i for i in range(N_UNIV) if not ((m >> i) & 1)]
                    for u in ones_l:
                        cu = contrib[u]
                        m_su = m ^ (1 << u)
                        row_u = pair_idx[u]
                        for v in zeros_l:
                            # Delta ao trocar u -> v: contrib[v] - g_ab[u, v] - contrib[u]
                            delta = contrib[v] - g_ab[row_u[v]] - cu
                            if delta < melhor_delta:
                                m_cand = m_su | (1 << v)
                                if not tem_seq_ge_5(m_cand):
                                    melhor_delta = delta
                                    melhor_uv = (u, v, m_cand)
                    if melhor_uv is None:
                        break
                    u, v, m = melhor_uv
                    cur_val += melhor_delta
                    row_u = pair_idx[u]
                    row_v = pair_idx[v]
                    for z in range(N_UNIV):
                        if z != u:
                            contrib[z] -= g_ab[row_u[z]]
                        if z != v:
                            contrib[z] += g_ab[row_v[z]]
            else:
                # Dentro de C_{r*} cap V_4: 2-swaps preservando (v1 + v2) == (u1 + u2) mod 25
                for _pass in range(10):
                    melhor_delta = -1e-13
                    melhor_move = None
                    ones_l = [i for i in range(N_UNIV) if (m >> i) & 1]
                    zeros_l = [i for i in range(N_UNIV) if not ((m >> i) & 1)]
                    # Agrupar pares de zeros por soma mod 25
                    z_pares_mod: Dict[int, List[Tuple[int, int, float]]] = {}
                    for i1 in range(len(zeros_l)):
                        v1 = zeros_l[i1]
                        rv1 = pair_idx[v1]
                        c_v1 = contrib[v1]
                        for i2 in range(i1 + 1, len(zeros_l)):
                            v2 = zeros_l[i2]
                            smod = (v1 + v2) % N_UNIV
                            gain = c_v1 + contrib[v2] + g_ab[rv1[v2]]
                            z_pares_mod.setdefault(smod, []).append((v1, v2, gain))
                    # Manter top 3 melhores pares por resto mod 25 para maxima velocidade
                    for smod in z_pares_mod:
                        z_pares_mod[smod].sort(key=lambda t: t[2])
                        z_pares_mod[smod] = z_pares_mod[smod][:4]

                    for i1 in range(len(ones_l)):
                        u1 = ones_l[i1]
                        ru1 = pair_idx[u1]
                        c_u1 = contrib[u1]
                        for i2 in range(i1 + 1, len(ones_l)):
                            u2 = ones_l[i2]
                            smod = (u1 + u2) % N_UNIV
                            cands_v = z_pares_mod.get(smod)
                            if not cands_v:
                                continue
                            ru2 = pair_idx[u2]
                            rem_cost = c_u1 + contrib[u2] - g_ab[ru1[u2]]
                            m_su = m ^ (1 << u1) ^ (1 << u2)
                            for v1, v2, v_gain in cands_v:
                                cross = g_ab[ru1[v1]] + g_ab[ru1[v2]] + g_ab[ru2[v1]] + g_ab[ru2[v2]]
                                delta = v_gain - cross - rem_cost
                                if delta < melhor_delta:
                                    m_cand = m_su | (1 << v1) | (1 << v2)
                                    if not tem_seq_ge_5(m_cand):
                                        melhor_delta = delta
                                        melhor_move = (u1, u2, v1, v2, m_cand)
                    if melhor_move is None:
                        break
                    u1, u2, v1, v2, m = melhor_move
                    cur_val += melhor_delta
                    ru1, ru2, rv1, rv2 = pair_idx[u1], pair_idx[u2], pair_idx[v1], pair_idx[v2]
                    for z in range(N_UNIV):
                        if z != u1:
                            contrib[z] -= g_ab[ru1[z]]
                        if z != u2:
                            contrib[z] -= g_ab[ru2[z]]
                        if z != v1:
                            contrib[z] += g_ab[rv1[z]]
                        if z != v2:
                            contrib[z] += g_ab[rv2[z]]

            if cur_val < best_val:
                best_val = cur_val
                best_m = m

        return best_m, best_val

    # Inicializar com 20 bilhetes aleatorios distintos em V_4 (ou C_r cap V_4)
    active_masks: List[int] = []
    mask_to_pos: Dict[int, int] = {}
    while len(active_masks) < 20:
        m0 = gerar_bilhete_v4_aleatorio()
        if m0 not in mask_to_pos:
            mask_to_pos[m0] = len(active_masks)
            active_masks.append(m0)

    weights = [1.0 / len(active_masks)] * len(active_masks)
    p_d = [0.0] * N_UNIV
    p_ab = [0.0] * 300

    # Armazenar listas de bits e indices de pares para cada atomo ativo
    active_bits: List[List[int]] = []
    active_pidx: List[List[int]] = []

    def extrair_estrutura(mask: int) -> Tuple[List[int], List[int]]:
        bits = [i for i in range(N_UNIV) if (mask >> i) & 1]
        pidx = []
        for i in range(M_APOSTA):
            row = pair_idx[bits[i]]
            for j in range(i + 1, M_APOSTA):
                pidx.append(row[bits[j]])
        return bits, pidx

    for m, w in zip(active_masks, weights):
        bits, pidx = extrair_estrutura(m)
        active_bits.append(bits)
        active_pidx.append(pidx)
        for z in bits:
            p_d[z] += w
        for k in pidx:
            p_ab[k] += w

    alvo_d = 0.60
    alvo_ab = 0.35
    iters_exec = 0

    for it in range(1, max_iters + 1):
        iters_exec = it
        g_d = [peso_marginal * (p_d[z] - alvo_d) for z in range(N_UNIV)]
        g_ab = [p_ab[k] - alvo_ab for k in range(300)]

        # Checar convergencia
        max_err_d = max(abs(p_d[z] - alvo_d) for z in range(N_UNIV))
        var_ab = sum((p_ab[k] - alvo_ab) ** 2 for k in range(300)) / 300.0
        cv300_pct = 100.0 * math.sqrt(var_ab) / alvo_ab
        if max_err_d < 1e-6 and cv300_pct < 0.01:
            break

        # Atomo away (maior produto interno com gradiente dentre os ativos com peso > 0)
        away_idx = -1
        away_dot = -1e100
        best_active_idx = -1
        best_active_dot = 1e100
        for idx_a, w_a in enumerate(weights):
            if w_a <= 1e-15:
                continue
            val = 0.0
            for z in active_bits[idx_a]:
                val += g_d[z]
            for k in active_pidx[idx_a]:
                val += g_ab[k]
            if val > away_dot:
                away_dot = val
                away_idx = idx_a
            if val < best_active_dot:
                best_active_dot = val
                best_active_idx = idx_a

        # Atomo forward via LMO (partindo do melhor ativo + 1 bilhete aleatorio)
        starts = [active_masks[best_active_idx], gerar_bilhete_v4_aleatorio()]
        fw_mask, fw_dot = lmo_busca_local(g_d, g_ab, starts)

        if fw_mask in mask_to_pos:
            fw_idx = mask_to_pos[fw_mask]
            fw_bits = active_bits[fw_idx]
            fw_pidx = active_pidx[fw_idx]
        else:
            fw_idx = len(active_masks)
            mask_to_pos[fw_mask] = fw_idx
            active_masks.append(fw_mask)
            weights.append(0.0)
            fw_bits, fw_pidx = extrair_estrutura(fw_mask)
            active_bits.append(fw_bits)
            active_pidx.append(fw_pidx)

        if fw_idx == away_idx:
            break

        # Passo exato Pairwise FW: mover gamma de away_idx para fw_idx
        # numerador = <grad, v_away - v_fw> = away_dot - fw_dot
        num = away_dot - fw_dot
        if num <= 1e-18:
            break

        # Denominador = ||v_fw - v_away||_W^2
        # Diferenca simetrica em dezenas e pares (usando bitmask!)
        diff_d_cnt = (active_masks[fw_idx] ^ active_masks[away_idx]).bit_count()
        inter_cnt = (active_masks[fw_idx] & active_masks[away_idx]).bit_count()
        # Pares em comum = C(inter_cnt, 2); pares na diferenca simetrica = 2*(105 - C(inter_cnt, 2))
        diff_ab_cnt = 2 * (105 - (inter_cnt * (inter_cnt - 1) // 2))
        den = peso_marginal * diff_d_cnt + diff_ab_cnt

        gamma_step = num / den
        w_max = weights[away_idx]
        if gamma_step > w_max:
            gamma_step = w_max

        weights[fw_idx] += gamma_step
        weights[away_idx] -= gamma_step
        aw_bits = active_bits[away_idx]
        aw_pidx = active_pidx[away_idx]
        for z in fw_bits:
            p_d[z] += gamma_step
        for z in aw_bits:
            p_d[z] -= gamma_step
        for k in fw_pidx:
            p_ab[k] += gamma_step
        for k in aw_pidx:
            p_ab[k] -= gamma_step

    # Reavaliacao INDEPENDENTE do zero do certificado primal!
    suporte = [(m, w) for m, w in zip(active_masks, weights) if w > 1e-14]
    soma_w = sum(w for _, w in suporte)
    suporte = [(m, w / soma_w) for m, w in suporte]

    p_d_verif = [0.0] * N_UNIV
    p_ab_verif = [0.0] * 300
    for m, w in suporte:
        exigir(m.bit_count() == M_APOSTA and not tem_seq_ge_5(m), "Certificado contem bilhete fora de V_4!")
        exigir(w >= 0.0, "Peso negativo no certificado!")
        if classe_gs_alvo is not None:
            smod = sum(i for i in range(N_UNIV) if (m >> i) & 1) % N_UNIV
            exigir(smod == classe_gs_alvo, "Certificado fora da classe GS alvo!")
        bits = [i for i in range(N_UNIV) if (m >> i) & 1]
        for i_idx in range(M_APOSTA):
            a = bits[i_idx]
            p_d_verif[a] += w
            row_a = pair_idx[a]
            for j_idx in range(i_idx + 1, M_APOSTA):
                p_ab_verif[row_a[bits[j_idx]]] += w

    max_err_d_v = max(abs(v - alvo_d) for v in p_d_verif)
    ss_equiv_10k = sum((10_000.0 * v - 6000.0) ** 2 for v in p_d_verif)
    max_err_ab_v = max(abs(v - alvo_ab) for v in p_ab_verif)
    var_ab_v = sum((v - alvo_ab) ** 2 for v in p_ab_verif) / 300.0
    cv300_verif_pct = 100.0 * math.sqrt(var_ab_v) / alvo_ab

    # Tambem calcular distribuicao de intersecoes (B1, B2) ~ mu* x mu* (pares fora da diagonal)
    p1 = Fraction(sum(math.comb(15, k) * math.comb(10, 15 - k) for k in range(11, 16)), ESPACO)
    np2 = calcular_np2_exato()
    gamma_f = {c: float(Fraction(np2[c], ESPACO) - p1 * p1) for c in range(5, 16)}

    dist_inter_mu = [0.0] * 16
    peso_fora_diag = 0.0
    n_sup = len(suporte)
    for i in range(n_sup):
        mi, wi = suporte[i]
        dist_inter_mu[15] += wi * wi
        for j in range(i + 1, n_sup):
            mj, wj = suporte[j]
            c = (mi & mj).bit_count()
            pij = 2.0 * wi * wj
            dist_inter_mu[c] += pij
            peso_fora_diag += pij

    # Momentos da distribuicao mu* x mu* completa (incluindo diagonal -> E[I]=9, Var=1.5 quando cv300=0)
    e_i_total = sum(c * dist_inter_mu[c] for c in range(5, 16))
    var_i_total = sum(((c - e_i_total) ** 2) * dist_inter_mu[c] for c in range(5, 16))
    e_gamma_total = sum(gamma_f[c] * dist_inter_mu[c] for c in range(5, 16))
    p_ge_13_fora = (dist_inter_mu[13] + dist_inter_mu[14]) / peso_fora_diag if peso_fora_diag > 0 else 0.0
    p_14_fora = dist_inter_mu[14] / peso_fora_diag if peso_fora_diag > 0 else 0.0
    e_gamma_fora = sum(gamma_f[c] * dist_inter_mu[c] for c in range(5, 15)) / peso_fora_diag if peso_fora_diag > 0 else 0.0

    # Hash canonico do certificado primal para auditabilidade
    cert_canon = json.dumps(
        [[m, round(w, 12)] for m, w in sorted(suporte, key=lambda t: t[0])],
        separators=(",", ":"),
    )
    sha_cert = hashlib.sha256(cert_canon.encode("utf-8")).hexdigest()
    soma_w2 = sum(w * w for _, w in suporte)

    return {
        "tempo_s": round(time.perf_counter() - t0, 3),
        "dominio": "V_4_completo" if classe_gs_alvo is None else f"classe_GS_r{classe_gs_alvo}_em_V4",
        "classe_gs_alvo": classe_gs_alvo,
        "iteracoes_fw": iters_exec,
        "tamanho_suporte_primal": len(suporte),
        "soma_pesos_quadrado_diagonal": round(soma_w2, 8),
        "tamanho_suporte_efetivo_1_sobre_sum_w2": round(1.0 / soma_w2, 2),
        "sha256_certificado_primal": sha_cert,
        "max_erro_marginal_p_d_abs": max_err_d_v,
        "ss_obs_equivalente_continuo_J10000": round(ss_equiv_10k, 8),
        "max_erro_par_p_ab_abs": max_err_ab_v,
        "cv300_certificado_pct": round(cv300_verif_pct, 8),
        "p_d_min_max_pct": [round(100.0 * min(p_d_verif), 6), round(100.0 * max(p_d_verif), 6)],
        "p_ab_min_max_pct": [round(100.0 * min(p_ab_verif), 6), round(100.0 * max(p_ab_verif), 6)],
        "atinge_M04_e_M06_0_50pct_no_politopo": bool(max_err_d_v < 1e-4 and cv300_verif_pct < 0.50),
        "atinge_M04_e_E01_0_10pct_no_politopo": bool(max_err_d_v < 1e-4 and cv300_verif_pct < 0.10),
        "diagnostico_momentos_mu_x_mu": {
            "nota_epistemologica": (
                "Em suporte finito K < J, a massa diagonal sum(w_i^2) e maior que 1/J; "
                "portanto E_gamma_fora_diagonal < 0 NAO constitui prova de M07 em J=10.000."
            ),
            "E_I_com_diagonal": round(e_i_total, 8),
            "Var_I_com_diagonal": round(var_i_total, 8),
            "E_gamma_com_diagonal": e_gamma_total,
            "E_gamma_fora_diagonal": e_gamma_fora,
            "pct_pares_14_fora_diagonal": round(100.0 * p_14_fora, 6),
            "pct_pares_ge_13_fora_diagonal": round(100.0 * p_ge_13_fora, 6),
        },
    }


def analise_multiescala_e_fmodo4_v4(
    a_max_v4: int,
    np2: Dict[int, int],
    dp_v4: Dict[str, Any],
    enum_v4: Dict[str, Any],
    cov_v4: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Calcula identidades exatas de Fubini, Hahn, S_prob, S_div(H), teto de S_div_est
    e envelope analitico de F_MODO4 em V_4 para TODAS as 5 escalas B2B Loterias:
      J in {500, 1.000, 2.000, 5.000, 10.000}.
    """
    p1 = Fraction(sum(math.comb(15, k) * math.comb(10, 15 - k) for k in range(11, 16)), ESPACO)
    p1_sq = p1 * p1
    p2_f = {c: Fraction(np2[c], ESPACO) for c in range(5, 16)}
    gamma = {c: p2_f[c] - p1_sq for c in range(5, 16)}
    h_hyp = {c: Fraction(math.comb(15, c) * math.comb(10, 15 - c), ESPACO) for c in range(5, 16)}

    mu2 = Fraction(3, 2)
    mu3 = sum(h_hyp[c] * (c - 9) ** 3 for c in range(5, 16))
    beta_hahn = mu3 / mu2
    phi1 = {c: Fraction(c - 9, 1) for c in range(5, 16)}
    phi2 = {c: (c - 9) ** 2 - beta_hahn * (c - 9) - mu2 for c in range(5, 16)}
    c1 = sum(h_hyp[c] * gamma[c] * phi1[c] for c in range(5, 16)) / sum(h_hyp[c] * phi1[c] ** 2 for c in range(5, 16))
    c2 = sum(h_hyp[c] * gamma[c] * phi2[c] for c in range(5, 16)) / sum(h_hyp[c] * phi2[c] ** 2 for c in range(5, 16))
    a1 = c1 - c2 * beta_hahn
    a2 = c2

    escalas: Dict[str, Any] = {}
    for j in ESCALAS_B2B:
        exigir((3 * j) % 5 == 0 and (7 * j) % 20 == 0, f"Escala J={j} sem alvos inteiros")
        u_d_alvo = (3 * j) // 5
        u_ab_alvo = (7 * j) // 20
        n_pares = Fraction(j * (j - 1), 2)
        i_min = Fraction(9 * j - 15, j - 1)
        var_bibd = Fraction(3, 2) - Fraction(69 * j + 3, 2 * (j - 1) ** 2)
        k_coef = Fraction(147 * j, 2 * (j - 1))
        cv_var150_pct = 100.0 * math.sqrt(float((Fraction(3, 2) - var_bibd) / k_coef))

        e_quad_cv0 = a1 * (i_min - 9) + a2 * ((i_min - 9) ** 2 + var_bibd - mu2)
        cv_hahn0_pct = 100.0 * math.sqrt(float((-e_quad_cv0) / (a2 * k_coef)))

        c_low = i_min.numerator // i_min.denominator
        c_high = c_low + (1 if i_min > c_low else 0)
        p2_ref = p2_f[c_low] + (i_min - c_low) * (p2_f[c_high] - p2_f[c_low])
        denom_par = p1 - p2_ref
        s_prob_cov0 = (p1 - p1_sq) / denom_par
        alpha_sprob = Fraction(1, 1) / (n_pares * denom_par)

        var_ind = Fraction(j, 1) * p1 * (1 - p1)
        cov_piso = -var_ind / 2
        s_prob_teto = s_prob_cov0 - alpha_sprob * cov_piso

        # S_div(H) exato na escala J
        denom_pico = Fraction(15, 1) - i_min
        e_pico_h = sum(
            h_hyp[c] * ((max(Fraction(0, 1), Fraction(c, 1) - i_min) / denom_pico) ** 2)
            for c in range(5, 16)
        )
        s_div_h = Fraction(1, 1) - e_pico_h / 2

        # S_div_est teto mecanico em V_4
        s_div_est_teto = 0.40 + 0.60 * min(1.0, a_max_v4 / j)
        s_div_est_300 = 0.40 + 0.60 * min(1.0, 300.0 / j)

        # F_MODO4 teto fisico absoluto em V_4 (S_cov=1, S_dist=1, S_cb=1, S_prob=teto, S_div<=0.98965 para J>=5000, ou <=1.0)
        # Usar cota superior rigorosa S_div <= 1.0 - 0.5 * e_pico_min? Como c<=13 e media i_min, cota conservadora S_div_ref = float(s_div_h) + 0.0002
        f_fronteira_cov0_sdivH_300 = (
            0.30 + 0.25 * float(s_prob_cov0) + 0.20 * float(s_div_h) + 0.10 + 0.10 + 0.05 * s_div_est_300
        )
        f_teto_fisico_V4_sdivH_plus = (
            0.30 + 0.25 * float(s_prob_teto) + 0.20 * min(1.0, float(s_div_h) + 0.0002) + 0.10 + 0.10 + 0.05 * s_div_est_teto
        )
        f_teto_absoluto_teorico_V4 = (
            0.30 + 0.25 * float(s_prob_teto) + 0.20 * 1.0 + 0.10 + 0.10 + 0.05 * s_div_est_teto
        )

        escalas[f"J{j}"] = {
            "J": j,
            "u_d_alvo_exato": u_d_alvo,
            "u_ab_alvo_exato": u_ab_alvo,
            "i_min_float": float(i_min),
            "var_bibd_float": float(var_bibd),
            "cv300_breakeven_var_1_50_pct": round(cv_var150_pct, 6),
            "cv300_breakeven_hahn_grau2_pct": round(cv_hahn0_pct, 6),
            "s_prob_cov0_exato": float(s_prob_cov0),
            "s_prob_teto_fisico_var_ge_0": float(s_prob_teto),
            "var_ind_N_prem": round(float(var_ind), 6),
            "cov_p2_piso_fisico_var_ge_0": round(float(cov_piso), 6),
            "s_div_H_exato": float(s_div_h),
            "s_div_est_teto_V4": round(s_div_est_teto, 6),
            "s_div_est_com_300_assinaturas": round(s_div_est_300, 6),
            "F_MODO4_fronteira_cov0_sdivH_300sigs": round(f_fronteira_cov0_sdivH_300, 6),
            "F_MODO4_teto_pratico_V4": round(f_teto_fisico_V4_sdivH_plus, 6),
            "F_MODO4_teto_absoluto_teorico_V4_Sdiv1": round(f_teto_absoluto_teorico_V4, 6),
            "grafo14_resumo": enum_v4["grafo_intersecao_14_em_V4"]["cotas_por_escala"][f"J{j}"],
            "quadra_rara_resumo": cov_v4["extremos_quadras_V4"]["estresse_por_escala"][f"J{j}"],
        }

    # Cenarios detalhados de F_MODO4 em J=10.000 sob V_4
    esc10 = escalas["J10000"]
    s_prob0 = esc10["s_prob_cov0_exato"]
    n10 = Fraction(10_000 * 9999, 2)
    i10 = Fraction(9 * 10_000 - 15, 9999)
    p2_ref10 = p2_f[8] + (i10 - 8) * (p2_f[9] - p2_f[8])
    alpha10 = float(Fraction(1, 1) / (n10 * (p1 - p2_ref10)))

    cenarios_f_v4_10k = {}
    for nome, cov_c, s_div, sigs in [
        ("fronteira_M07_M09_250sigs", 0.0, 0.98950, 250),
        ("fronteira_M07_M09_286sigs", 0.0, 0.98950, 286),
        ("conservador_V4_250sigs", -200.0, 0.98955, 250),
        ("esperado_V4_300sigs", -320.0, 0.98960, 300),
        ("teto_fisico_V4_a_max", esc10["cov_p2_piso_fisico_var_ge_0"], 0.98962, a_max_v4),
    ]:
        sigs_clamped = min(sigs, a_max_v4)
        s_prob = s_prob0 - alpha10 * cov_c
        s_est = 0.40 + 0.60 * (sigs_clamped / 10_000.0)
        f_val = 0.30 + 0.25 * s_prob + 0.20 * s_div + 0.10 + 0.10 + 0.05 * s_est
        cenarios_f_v4_10k[nome] = {
            "cov_p2": cov_c,
            "S_prob": round(s_prob, 7),
            "S_div": s_div,
            "assinaturas": sigs_clamped,
            "S_div_est": round(s_est, 6),
            "F_MODO4": round(f_val, 6),
            "atinge_M08_0_9650": bool(f_val >= 0.9650),
            "margem_sobre_0_9650": round(f_val - 0.9650, 6),
        }

    # Numero minimo de assinaturas estruturais necessarias para F_MODO4 >= 0,9650 na fronteira (cov=0, S_div=0,9895)
    base_sem_est = 0.30 + 0.25 * s_prob0 + 0.20 * 0.98950 + 0.10 + 0.10 + 0.05 * 0.40
    # 0.05 * 0.60 * sigs / 10000 >= 0.9650 - base_sem_est
    sigs_min_fronteira = math.ceil(max(0.0, (0.9650 - base_sem_est) / (0.05 * 0.60 / 10_000.0)))

    return {
        "escalas_B2B_J500_a_J10000": escalas,
        "J10000_V4_envelope_F_MODO4": {
            "a_max_V4": a_max_v4,
            "base_F_sem_taxa_perfis_fronteira": round(base_sem_front := base_sem_est, 7),
            "assinaturas_minimas_para_0_9650_na_fronteira": sigs_min_fronteira,
            "folga_assinaturas_a_max_menos_minimo": a_max_v4 - sigs_min_fronteira,
            "cenarios": cenarios_f_v4_10k,
        },
    }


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


def main() -> int:
    t0 = time.perf_counter()
    ast_info = auditar_zero_assert_proprio()
    np2 = calcular_np2_exato()

    dp_v4 = dp_exata_v4_e_graham_sloane()
    enum_v4, masks_v4 = enumeracao_exaustiva_v4_e_grafo14(
        v4_esperado_dp=dp_v4["v4_exato_dp"],
        classes_esperadas_dp=dp_v4["classes_graham_sloane_em_v4"]["tamanhos_por_classe_r"],
        arestas_esperadas_dp=dp_v4["arestas_inter14_exatas_dp"],
    )
    cov_v4, pares_v4 = cobertura_exaustiva_t1_a_t4_v4(
        v4_cnt=dp_v4["v4_exato_dp"],
        freq_d_v4=enum_v4["freq_marginal_dezenas_v4"]["contagens_exatas_1_a_25"],
        masks_v4=masks_v4,
    )
    inter_v4_x_v4 = dp_exata_intersecoes_v4_x_v4(
        v4_cnt=dp_v4["v4_exato_dp"],
        arestas_14_v4=dp_v4["arestas_inter14_exatas_dp"],
        freq_d_v4=enum_v4["freq_marginal_dezenas_v4"]["contagens_exatas_1_a_25"],
        pares_v4=pares_v4,
        np2=np2,
    )

    # Teste de viabilidade conjunta (M04 + M06) no politopo conv(V_4) e na maior classe GS em V_4
    r_max_gs = dp_v4["classes_graham_sloane_em_v4"]["r_max"]
    viab_v4 = _resolver_viabilidade_momentos_fw(
        rng_seed=202904, classe_gs_alvo=None, max_iters=8000, peso_marginal=15.0
    )
    viab_gs = _resolver_viabilidade_momentos_fw(
        rng_seed=202905, classe_gs_alvo=r_max_gs, max_iters=5000, peso_marginal=15.0
    )

    multiescala = analise_multiescala_e_fmodo4_v4(
        a_max_v4=enum_v4["assinaturas_estruturais_distintas"]["exato_em_V4"],
        np2=np2,
        dp_v4=dp_v4,
        enum_v4=enum_v4,
        cov_v4=cov_v4,
    )

    # Taxonomia rigorosa de classificacao dos criterios M01..M11 e E01..E04 sob V_4 (J=10.000)
    a_max_v4 = enum_v4["assinaturas_estruturais_distintas"]["exato_em_V4"]
    melhor_nucleo = enum_v4["grafo_intersecao_14_em_V4"]["melhor_nucleo_grau_limitado_J10000"]
    m04_m06_ok = viab_v4["atinge_M04_e_M06_0_50pct_no_politopo"]
    e01_politopo_ok = viab_v4["atinge_M04_e_E01_0_10pct_no_politopo"]
    m08_teto_ok = multiescala["J10000_V4_envelope_F_MODO4"]["cenarios"]["teto_fisico_V4_a_max"]["atinge_M08_0_9650"]
    e04_ok = a_max_v4 >= 300

    classificacao_criterios_J10000 = {
        "M01_unicidade_J10000": {
            "status": "GARANTIDO",
            "justificativa": f"|V_4| = {dp_v4['v4_exato_dp']} = 140,14x J = 10.000; unicidade e garantida por estrutura de conjunto/hash durante geracao e verificacao final.",
        },
        "M02_V4_max_seq_le_4": {
            "status": "GARANTIDO",
            "justificativa": "Predicado bit-a-bit O(1) exato (mask & (mask>>1) & (mask>>2) & (mask>>3) & (mask>>4)) == 0 aplicado em construcao e auditoria final, sem excecoes.",
        },
        "M03_cobertura_t1_a_t4_100pct": {
            "status": "DEMONSTRADO_VIAVEL",
            "justificativa": (
                f"12.650/12.650 quadras ocorrem em V_4 (minimo exato = {cov_v4['extremos_quadras_V4']['min_contagem']} "
                f"bilhetes = {cov_v4['extremos_quadras_V4']['min_prob_pct']:.4f}% de V_4). Cobertura integral e combinatoriamente "
                "viavel, mas exige protecao ativa contra perda de quadras consecutivas raras (nao e automatica sob otimizacao agressiva)."
            ),
        },
        "M04_equilibrio_marginal_u_d_6000": {
            "status": "DEMONSTRADO_VIAVEL" if m04_m06_ok else "INCONCLUSIVO",
            "justificativa": (
                f"Certificado primal independente em conv(V_4) atinge p_d = 60% com erro max = {viab_v4['max_erro_marginal_p_d_abs']:.2e} "
                f"e cv300 = {viab_v4['cv300_certificado_pct']:.6f}% simultaneamente. A realizacao inteira exata (u_d = 6.000 sem duplicatas "
                "em conjunto com M03..M09) permanece a comprovar em execucao real."
            ),
        },
        "M05_intersecao_max_le_13_pares14_zero": {
            "status": "GARANTIDO",
            "justificativa": (
                f"Existencia combinatoria e estrategia construtiva deterministica 100% garantidas: "
                f"(a) cada uma das 25 classes de Graham-Sloane em V_4 tem tamanho entre "
                f"{dp_v4['classes_graham_sloane_em_v4']['min_classe']} e {dp_v4['classes_graham_sloane_em_v4']['max_classe']} "
                f"(>= 5,60x J = 10.000) com ZERO arestas de intersecao 14; "
                f"(b) o nucleo espectral de grau limitado d <= {melhor_nucleo['d_cut_otimo']} retem "
                f"{melhor_nucleo['vertices_no_nucleo']} vertices ({melhor_nucleo['fracao_V4_pct']:.4f}% de V_4) e garante "
                f"+{melhor_nucleo['livres_deterministicos_passo_10000']} bilhetes livres no passo 10.000 sem backtracking."
            ),
        },
        "M06_uniformidade_300_pares_cv300_lt_0_50pct": {
            "status": "DEMONSTRADO_VIAVEL" if m04_m06_ok else "INCONCLUSIVO",
            "justificativa": (
                f"Apesar de V_4 uniforme elevar o cv300 intrinseco para {cov_v4['vies_intrinseco_pares_V4']['cv300_intrinseco_do_universo_V4_pct']:.4f}% "
                f"(2,92x V_6), o certificado primal verificado em conv(V_4) atinge simultaneamente p_d = 60% (erro {viab_v4['max_erro_marginal_p_d_abs']:.2e}) "
                f"e cv300 = {viab_v4['cv300_certificado_pct']:.6f}% (< 0,50%). A atingibilidade inteira conjunta com M05+M07+M09 exige execucao empirica futura."
            ),
        },
        "M07_descorrelacao_cov_p2_lt_0": {
            "status": "INCONCLUSIVO",
            "justificativa": (
                "Sob V_4 uniforme, o vies de pares eleva Var(I) = 1,5678 > 1,50 e projeta cov_p2 = +7.446,9; "
                "removendo o vies de 1o e 2o momentos (demonstrado viavel em conv(V_4)) e impondo pares_14 = 0, "
                "Hahn grau 2 prediz cov_p2 negativa, mas Krein-Markov prova que M04+M05+M06 nao constituem condicao suficiente. "
                "Exige comprovacao empirica em carteira real V_4."
            ),
        },
        "M08_funcao_objetivo_F_MODO4_ge_0_9650": {
            "status": "INCONCLUSIVO" if m08_teto_ok else "INVIAVEL",
            "justificativa": (
                f"Em V_4 existem exatamente |A_max(V_4)| = {a_max_v4} assinaturas estruturais distintas "
                f"(teto S_div_est = {enum_v4['assinaturas_estruturais_distintas']['s_div_est_teto_absoluto_por_escala']['J10000']:.6f}; "
                f"teto pratico F_MODO4 = {multiescala['J10000_V4_envelope_F_MODO4']['cenarios']['teto_fisico_V4_a_max']['F_MODO4']:.6f}). "
                f"Na fronteira M07/M09 bastam >= {multiescala['J10000_V4_envelope_F_MODO4']['assinaturas_minimas_para_0_9650_na_fronteira']} "
                f"assinaturas distintas (folga de {multiescala['J10000_V4_envelope_F_MODO4']['folga_assinaturas_a_max_menos_minimo']} abaixo do teto). "
                "Nao esta bloqueado pelo teto, mas depende de atingir M03..M09 simultaneamente em execucao real."
            ),
        },
        "M09_diversificacao_S_div_ge_0_9895_e_cauda13": {
            "status": "INCONCLUSIVO",
            "justificativa": (
                "Assim como na V1 (ressalva epistemologica formal), S_div >= 0,9895 e pct_pares_ge_13 < 0,14917% "
                "dependem da compressao da cauda c = 13 apos balanceamento conjunto em V_4. "
                "Sob V_4 uniforme condicionado a c <= 13 o vies de pares ainda produz pct_c13 = 0,1991% e S_div = 0,9875; "
                "o ganho apos balancear M04+M06+M05 permanece hipotese empirica a comprovar."
            ),
        },
        "M10_tripla_validacao_1e_12": {
            "status": "GARANTIDO",
            "justificativa": "A etapa2_funcao_objetivo.py congelada nao depende de max_seq na funcao F_MODO4; o motor incremental O(1) apenas substitui o predicado de elegibilidade para max_seq <= 4.",
        },
        "M11_determinismo_e_zero_assert": {
            "status": "GARANTIDO",
            "justificativa": "Determinismo bit-a-bit, zero ast.Assert e telemetria Win32 GetProcessMemoryInfo sao propriedades de engenharia independentes da troca de V_6 para V_4.",
        },
        "E01_cv300_lt_0_10pct": {
            "status": "DEMONSTRADO_VIAVEL" if e01_politopo_ok else "INCONCLUSIVO",
            "justificativa": (
                f"Certificado primal em conv(V_4) atingiu cv300 = {viab_v4['cv300_certificado_pct']:.6f}%. "
                "A realizacao inteira em J=10.000 sem degradar M03/M08 depende de ensaio real."
            ),
        },
        "E02_pct_pares_ge_13_le_0_135pct": {
            "status": "INCONCLUSIVO",
            "justificativa": "Depende da compressao empirica da cauda c = 13 sob o espaco reduzido V_4.",
        },
        "E03_cov_p2_le_menos_320": {
            "status": "INCONCLUSIVO",
            "justificativa": "Depende da descorrelacao empirica efetivamente obtida apos balanceamento conjunto em V_4.",
        },
        "E04_assinaturas_ge_300": {
            "status": "INCONCLUSIVO" if e04_ok else "INVIAVEL",
            "justificativa": (
                f"|A_max(V_4)| = {a_max_v4} assinaturas distintas em V_4 "
                f"({'acima' if e04_ok else 'estritamente abaixo'} de 300; teto nao bloqueia, mas exige confirmacao empirica)."
            ),
        },
        "CONJUNTO_SIMULTANEO_M04_M06_M07_M09_J10000": {
            "status": "INCONCLUSIVO",
            "justificativa": (
                "M04+M06 sao demonstrados conjuntamente viaveis no politopo continuo conv(V_4) (e M05 e garantido por "
                "Graham-Sloane e pelo nucleo d <= 128), mas a realizacao inteira simultanea de M04+M05+M06+M07+M08+M09 "
                "em uma carteira de 10.000 jogos distintos NAO e dedutivel por teorema (Krein-Markov) e exige comprovacao "
                "empirica em piloto controlado sob V_4."
            ),
        },
    }

    saida = {
        "etapa": "ESTUDO_MATEMATICO_IMPACTO_V4_MAX_SEQ_LE_4",
        "executado_em_utc": datetime.now(timezone.utc).isoformat(),
        "tempo_total_s": round(time.perf_counter() - t0, 3),
        "governanca": {
            "carteira_gerada": False,
            "piloto_executado": False,
            "codigo_motor_p2_criado": False,
            "alteracoes_v1_selada": False,
            "alteracoes_p1_historico": False,
            "alteracoes_no_repositorio": False,
            "api_alterada": False,
        },
        "auditoria_ast": ast_info,
        "parte1_universo_V4_e_graham_sloane_dp": dp_v4,
        "parte2_enumeracao_exaustiva_e_grafo14_completo": enum_v4,
        "parte3_cobertura_exaustiva_t1_a_t4_e_vies_V4": cov_v4,
        "parte4_intersecoes_exatas_V4_x_V4": inter_v4_x_v4,
        "parte5_viabilidade_conjunta_politopo_momentos": {
            "conv_V4_completo": viab_v4,
            "conv_maior_classe_GS_em_V4": viab_gs,
        },
        "parte6_analise_multiescala_B2B_e_envelope_F_MODO4": multiescala,
        "parte7_classificacao_rigorosa_criterios_J10000": classificacao_criterios_J10000,
    }

    # Calcular hash canonico deterministico excluindo campos temporais e flag python -O
    canon_obj = {k: v for k, v in saida.items() if k not in ("executado_em_utc", "tempo_total_s", "auditoria_ast")}
    # Tambem remover tempos internos para hash de paridade matematica pura
    def limpar_tempos(obj: Any) -> Any:
        if isinstance(obj, dict):
            return {
                k: limpar_tempos(v)
                for k, v in obj.items()
                if not k.startswith("tempo_") and k != "tempo_s"
            }
        if isinstance(obj, list):
            return [limpar_tempos(x) for x in obj]
        return obj

    canon_bytes = json.dumps(limpar_tempos(canon_obj), sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    saida["sha256_resultados_matematicos_canonico"] = hashlib.sha256(canon_bytes).hexdigest()

    OUT_JSON.write_text(json.dumps(saida, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Resumo compacto no stdout
    print(json.dumps({
        "arquivo_salvo": str(OUT_JSON),
        "modo_python_O": ast_info["modo_otimizado_python_O"],
        "zero_assert_ok": ast_info["zero_assert_ok"],
        "tempo_total_s": saida["tempo_total_s"],
        "sha256_resultados_matematicos_canonico": saida["sha256_resultados_matematicos_canonico"],
        "v4_exato": dp_v4["v4_exato_dp"],
        "fracao_v4_pct": dp_v4["fracao_v4_pct"],
        "gs_min_max": [dp_v4["classes_graham_sloane_em_v4"]["min_classe"], dp_v4["classes_graham_sloane_em_v4"]["max_classe"]],
        "grafo14_delta_media_Delta": [
            enum_v4["grafo_intersecao_14_em_V4"]["grau_minimo_delta"],
            enum_v4["grafo_intersecao_14_em_V4"]["grau_medio_exato"],
            enum_v4["grafo_intersecao_14_em_V4"]["grau_maximo_Delta"],
        ],
        "j_max_det_adv_guloso": enum_v4["grafo_intersecao_14_em_V4"]["j_max_deterministico_adversarial_guloso"],
        "melhor_nucleo_10k": enum_v4["grafo_intersecao_14_em_V4"]["melhor_nucleo_grau_limitado_J10000"],
        "caro_wei_teto": enum_v4["grafo_intersecao_14_em_V4"]["cota_caro_wei_inteiro_teto"],
        "assinaturas_V4": a_max_v4,
        "quadra_mais_rara": cov_v4["extremos_quadras_V4"]["top_10_quadras_mais_raras"][0],
        "cv300_intrinseco_V4_pct": cov_v4["vies_intrinseco_pares_V4"]["cv300_intrinseco_do_universo_V4_pct"],
        "viab_conv_V4": {
            "max_err_d": viab_v4["max_erro_marginal_p_d_abs"],
            "cv300_pct": viab_v4["cv300_certificado_pct"],
            "suporte": viab_v4["tamanho_suporte_primal"],
        },
        "viab_conv_GS": {
            "classe": viab_gs["classe_gs_alvo"],
            "max_err_d": viab_gs["max_erro_marginal_p_d_abs"],
            "cv300_pct": viab_gs["cv300_certificado_pct"],
            "suporte": viab_gs["tamanho_suporte_primal"],
        },
        "f_modo4_envelope_10k": multiescala["J10000_V4_envelope_F_MODO4"],
        "resumo_classificacao": {k: v["status"] for k, v in classificacao_criterios_J10000.items()},
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
