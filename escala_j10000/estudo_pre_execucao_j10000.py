# -*- coding: utf-8 -*-
"""
ESTUDO MATEMATICO E COMPUTACIONAL PRE-EXECUCAO PARA LOTOFACIL MODO 4 (J=10.000)
===============================================================================
Execucao estritamente isolada em scratch/escala_j10000/, SEM geracao ou gravacao
de nenhuma carteira definitiva e SEM alteracoes no repositorio.

Objetivos quantitativos:
  1. Constantes exatas em Fraction para J in {1000, 2000, 5000, 10000}:
     pares, mu_1, mu_ab, I_min, Var_BIBD(J), break-even CV_300 para Var(I_ij)<=1.50,
     esperanca de premiados, cota inferior de Graham-Sloane para A(25, 4, 15) e
     probabilidade de sobrevivencia sem intersecao 14 no passo k=10.000.
  2. Comportamento assintotico exato de F_MODO4, S_prob, S_div e S_est em J=10.000
     (comparando distribuicao hipergeometrica pura, truncamento em c<=13 com
     variancia BIBD e amostras sinteticas transientes em RAM sem persistencia).
  3. Benchmark computacional e de memoria (Windows GetProcessMemoryInfo, sem
     tracemalloc) em RAM para:
       - etapa2_funcao_objetivo.avaliar_carteira_etapa2(J=10.000)
       - validador_independente_escala(J=10.000)
       - taxa real de varredura bit_count sobre 10.000 mascaras (projecao B32/B48)
  4. Verificacao somente leitura de integridade do repositorio e preservacao do Nivel 1.
"""

from __future__ import annotations

import ctypes
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import time

REPO = Path(r"C:\Users\Luis Brun\Desktop\GitHub\B2B LOTERIAS")
DIR_C1 = Path(__file__).resolve().parent.parent / "escala_j5000"
DIR_J10K = Path(__file__).resolve().parent

for p in (REPO, DIR_C1):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

_UNIVERSO = 25
_SORTEIO = 15
_MIN_PREMIO = 11
_ESPACO = math.comb(25, 15)  # 3_268_760


class _PROCESS_MEMORY_COUNTERS_EX(ctypes.Structure):
    _fields_ = [
        ("cb", ctypes.c_ulong),
        ("PageFaultCount", ctypes.c_ulong),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
        ("PrivateUsage", ctypes.c_size_t),
    ]


def medir_memoria_windows() -> dict:
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    kernel32.GetCurrentProcess.argtypes = []
    kernel32.GetCurrentProcess.restype = ctypes.c_void_p
    psapi.GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong]
    psapi.GetProcessMemoryInfo.restype = ctypes.c_int
    pmc = _PROCESS_MEMORY_COUNTERS_EX()
    pmc.cb = ctypes.sizeof(pmc)
    ok = psapi.GetProcessMemoryInfo(kernel32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb)
    if not ok:
        return {"disponivel": False}
    mb = 1024.0 * 1024.0
    return {
        "disponivel": True,
        "working_set_mb": round(pmc.WorkingSetSize / mb, 3),
        "peak_working_set_mb": round(pmc.PeakWorkingSetSize / mb, 3),
        "private_usage_mb": round(pmc.PrivateUsage / mb, 3),
    }


def _np2_exato() -> list[int]:
    tab = [0] * 16
    for c in range(5, 16):
        n0, n1, n2, n3 = c, 15 - c, 15 - c, 25 - 30 + c
        fav = 0
        for x0 in range(max(0, 2 * _MIN_PREMIO - _SORTEIO), min(n0, _SORTEIO) + 1):
            c0 = math.comb(n0, x0)
            for x1 in range(max(0, _MIN_PREMIO - x0), min(n1, _SORTEIO - x0) + 1):
                c01 = c0 * math.comb(n1, x1)
                for x2 in range(max(0, _MIN_PREMIO - x0), min(n2, _SORTEIO - x0 - x1) + 1):
                    x3 = _SORTEIO - x0 - x1 - x2
                    if 0 <= x3 <= n3:
                        fav += c01 * math.comb(n2, x2) * math.comb(n3, x3)
        tab[c] = fav
    return tab


def _tem_consec_gt6(mask: int) -> bool:
    m = mask & (mask >> 1)
    m &= (m >> 2)
    return (m & (m >> 2) & (mask >> 6)) != 0


def analisar_constantes_exatas_por_escala() -> dict:
    np2 = _np2_exato()
    p_1 = Fraction(sum(math.comb(15, k) * math.comb(10, 15 - k) for k in range(11, 16)), _ESPACO)
    # Probabilidades exatas da hipergeometrica H(25, 15, 15)
    p_hyp = {c: Fraction(math.comb(15, c) * math.comb(10, 15 - c), _ESPACO) for c in range(5, 16)}

    # Estimar fracao do espaco com consecutivos <= 6 por amostragem de 200.000 bilhetes
    rng = random.Random(20261204)
    pool = list(range(25))
    n_amostra = 200_000
    validos_c6 = 0
    assinaturas_observadas_c6 = set()
    moldura_z = {0, 1, 2, 3, 4, 5, 9, 10, 14, 15, 19, 20, 21, 22, 23, 24}
    for _ in range(n_amostra):
        g = rng.sample(pool, 15)
        mk = 0
        for z in g:
            mk |= 1 << z
        if not _tem_consec_gt6(mk):
            validos_c6 += 1
            pares = sum(1 for z in g if (z + 1) % 2 == 0)
            mold = sum(1 for z in g if z in moldura_z)
            soma_b = sum(z + 1 for z in g) // 15
            assinaturas_observadas_c6.add((pares, mold, soma_b))

    frac_c6 = validos_c6 / n_amostra
    espaco_c6_est = int(round(_ESPACO * frac_c6))

    escalas = {}
    for j in (1000, 2000, 5000, 10000):
        pares = j * (j - 1) // 2
        m_tot = j * 15
        mu_1 = Fraction(m_tot, 25)
        mu_ab = Fraction(j * 105, 300)
        q_i, r_i = divmod(m_tot, 25)
        s_i_min = (25 - r_i) * (q_i * (q_i - 1) // 2) + r_i * ((q_i + 1) * q_i // 2)
        i_min = Fraction(s_i_min, pares)

        # Identidade exata de Fubini para u_ab constante = mu_ab (inteiro para J in {1000,2000,5000,10000})
        assert mu_ab.denominator == 1
        mu_ab_int = int(mu_ab)
        soma_i2_bibd = s_i_min + 300 * (mu_ab_int * mu_ab_int) - (j * 105)
        var_bibd = float(Fraction(soma_i2_bibd, pares) - i_min * i_min)
        folga_abaixo_iid = 1.5 - var_bibd

        # Coeficiente exacto de CV_300^2 na variancia de I_ij: (300 / pares) * mu_ab^2
        coef_cv2 = float(Fraction(300 * mu_ab_int * mu_ab_int, pares))
        cv_breakeven_pct = 100.0 * math.sqrt(folga_abaixo_iid / coef_cv2)

        # Constantes exatas da Etapa 2 para S_prob e S_div
        c_low = i_min.numerator // i_min.denominator
        c_high = c_low + (1 if i_min > c_low else 0)
        frac_c = i_min - c_low
        pl = Fraction(np2[c_low], _ESPACO)
        ph = Fraction(np2[c_high], _ESPACO)
        termo_par = pl + frac_c * (ph - pl)
        soma_p2_ref_min = pares * termo_par
        p2_max = Fraction(np2[15], _ESPACO)
        den_p2 = pares * p2_max - soma_p2_ref_min

        # Valor teorico de S_prob e S_div sob distribuicao hipergeometrica pura (cov_p2 = 0)
        e_p2_hyp = sum(p_hyp[c] * Fraction(np2[c], _ESPACO) for c in range(5, 16))
        s_prob_hyp = float((pares * p2_max - pares * e_p2_hyp) / den_p2)

        denom_pico = 15.0 - float(i_min)
        e_pico_hyp = sum(
            float(p_hyp[c]) * ((max(0.0, c - float(i_min)) / denom_pico) ** 2)
            for c in range(5, 16)
        )
        # Sob hipergeometrica exata, E[I] = 9.0 > i_min, logo ex_med_hyp > 0; com SS_obs=0, ex_med = 0!
        s_div_hyp_ss0 = 1.0 - 0.50 * e_pico_hyp

        # Sobrevivencia esperada sem intersecao 14 no passo k=J (150 vizinhos por bilhete)
        # Modelo Poisson/independencia aproximado: exp(-J * 150 / espaco_c6)
        prob_sem_inter14_no_ultimo_passo = math.exp(-(j - 1) * 150.0 / espaco_c6_est)
        prob_falha_lote_b32 = (1.0 - prob_sem_inter14_no_ultimo_passo) ** 32
        prob_falha_lote_b48 = (1.0 - prob_sem_inter14_no_ultimo_passo) ** 48

        # Projecao de S_est com 286..350 assinaturas e eq_5x5 = 1.0
        s_est_286 = 0.60 * (286 / j) + 0.40
        s_est_350 = 0.60 * (350 / j) + 0.40

        # Projecao de F_MODO4 com S_cov=1, S_dist=1, S_cb=1, S_prob=0.98684, S_div=0.98960
        f_proj_286 = 0.30 + 0.25 * 0.98684 + 0.20 * 0.98960 + 0.10 + 0.10 + 0.05 * s_est_286
        f_proj_350 = 0.30 + 0.25 * 0.98684 + 0.20 * 0.98960 + 0.10 + 0.10 + 0.05 * s_est_350

        escalas[f"J{j}"] = {
            "J": j,
            "pares_avaliados": pares,
            "fator_pares_vs_J5000": round(pares / 12_497_500, 4),
            "mu_dezena": float(mu_1),
            "mu_par_300": float(mu_ab),
            "i_min_teorico": round(float(i_min), 9),
            "var_bibd_exata": round(var_bibd, 6),
            "folga_var_abaixo_iid_1_50": round(folga_abaixo_iid, 6),
            "coef_cv300_quadrado": round(coef_cv2, 4),
            "cv300_breakeven_cov_p2_zero_pct": round(cv_breakeven_pct, 4),
            "esperanca_bilhetes_premiados": round(float(j * p_1), 4),
            "s_prob_hipergeom_cov_zero": round(s_prob_hyp, 7),
            "s_div_hipergeom_ss0": round(s_div_hyp_ss0, 7),
            "pares_13_esperados_hipergeom": round(float(pares * p_hyp[13]), 1),
            "pares_14_esperados_hipergeom": round(float(pares * p_hyp[14]), 1),
            "pct_ge13_hipergeom": round(float((p_hyp[13] + p_hyp[14]) * 100), 4),
            "prob_candidato_sem_inter14_no_passo_J": round(prob_sem_inter14_no_ultimo_passo, 4),
            "prob_lote_B32_todo_com_inter14_no_passo_J": f"{prob_falha_lote_b32:.2e}",
            "prob_lote_B48_todo_com_inter14_no_passo_J": f"{prob_falha_lote_b48:.2e}",
            "s_est_com_286_sigs_eq1": round(s_est_286, 6),
            "s_est_com_350_sigs_eq1": round(s_est_350, 6),
            "F_projetado_286_sigs_nucleo_c2": round(f_proj_286, 6),
            "F_projetado_350_sigs_nucleo_c2": round(f_proj_350, 6),
        }

    # Cota inferior exata de Graham-Sloane para A(25, 4, 15) (zero intersecao 14)
    graham_sloane_min = math.ceil(_ESPACO / 25)
    return {
        "espaco_total_C25_15": _ESPACO,
        "cota_inferior_graham_sloane_kmax_le_13": graham_sloane_min,
        "razao_J10000_sobre_graham_sloane_pct": round(100.0 * 10_000 / graham_sloane_min, 2),
        "estimativa_espaco_consec_le_6": {
            "amostra_monte_carlo": n_amostra,
            "fracao_valida_consec_le_6": round(frac_c6, 5),
            "bilhetes_validos_estimados": espaco_c6_est,
            "assinaturas_distintas_observadas_em_200k": len(assinaturas_observadas_c6),
        },
        "escalas": escalas,
    }


def benchmark_computacional_in_memory_j10000() -> dict:
    """
    Mede empiricamente tempo e Working Set (GetProcessMemoryInfo) em RAM para
    J=10.000 usando amostra sintetica transiente (NENHUMA carteira gravada em disco).
    """
    from lotofacil_modo4.etapa2_funcao_objetivo import avaliar_carteira_etapa2
    import validador_independente_escala as val_ind

    mem_inicio = medir_memoria_windows()

    # Gerar 10.000 bilhetes sinteticos transientes em RAM (apenas para medir validadores e bit_count)
    rng = random.Random(20261204)
    pool = list(range(1, 26))
    seen = set()
    jogos_sint = []
    masks_sint = []
    while len(jogos_sint) < 10_000:
        g = tuple(sorted(rng.sample(pool, 15)))
        if g not in seen:
            mk = 0
            for d in g:
                mk |= 1 << (d - 1)
            if not _tem_consec_gt6(mk):
                seen.add(g)
                jogos_sint.append(list(g))
                masks_sint.append(mk)

    mem_apos_sint = medir_memoria_windows()

    # 1) Benchmark de taxa real de bit_count sobre 10.000 mascaras (1.000 candidatos = 10M bit_counts)
    t0_bc = time.perf_counter()
    acc = 0
    for idx in range(1000):
        cm = masks_sint[idx]
        h = [0] * 16
        for om in masks_sint:
            h[(cm & om).bit_count()] += 1
        acc += h[9]
    dt_bc = time.perf_counter() - t0_bc
    taxa_bitcount_m_s = (10_000_000 / dt_bc) / 1e6

    # Projecao realista de Fase 1 (B32 e B48) e Fase 2 (10.000 verif exatas) sem tracemalloc
    # Em J=5.000, B32 Fase 1 mediu 35.55 s (159.984 cands, ~400M bit_counts) e B48 mediu 56.33 s (~600M bit_counts)
    # Em J=10.000: B32 = 1.600M bit_counts (4.0x), B48 = 2.400M bit_counts (4.0x)
    # Fase 2: custo linear em J (2.0x)
    tempo_proj_b32_f1_s = round(35.55 * 4.0, 1)
    tempo_proj_b32_f2_s = round(13.97 * 2.0, 1)
    tempo_proj_b48_f1_s = round(56.33 * 4.0, 1)
    tempo_proj_b48_f2_s = round(10.72 * 2.0, 1)

    # 2) Benchmark real da Etapa 2 congelada em J=10.000 (in-memory)
    t0_e2 = time.perf_counter()
    av_e2 = avaliar_carteira_etapa2(jogos_sint, pool=range(1, 26))
    dt_e2 = time.perf_counter() - t0_e2
    mem_apos_e2 = medir_memoria_windows()

    # 3) Benchmark real do Validador Independente Escala em J=10.000 (in-memory)
    t0_vi = time.perf_counter()
    av_vi = val_ind.avaliar_carteira_independente_escala(
        jogos_sint, pool=range(1, 26), calcular_metricas_pares_300=True
    )
    dt_vi = time.perf_counter() - t0_vi
    mem_apos_vi = medir_memoria_windows()

    div_e2_vi = abs(float(av_e2["funcao_objetivo_F"]) - float(av_vi["funcao_objetivo_F"]))

    # Estimativa do tamanho fisico de lotofacil_carteira_10000.json (esquema v2.0) e memoria Etapa 4 ref
    tamanho_json_est_mb = round((786_521 * 2.0) / (1024 * 1024), 2)
    mem_etapa4_ref_est_gb = round((49_995_000 * 110) / (1024 ** 3), 2)

    return {
        "carteira_sintetica_gravada_em_disco": False,
        "checksum_dummy_bitcount": acc,
        "taxa_bitcount_com_histograma_M_por_s": round(taxa_bitcount_m_s, 2),
        "benchmark_validadores_J10000": {
            "tempo_etapa2_congelada_s": round(dt_e2, 4),
            "tempo_validador_independente_s": round(dt_vi, 4),
            "divergencia_etapa2_vs_validador_ind": div_e2_vi,
            "aprovado_1e12": div_e2_vi <= 1e-12,
            "amostra_sintetica_consec_le_6_metricas_referencia": {
                "F": round(float(av_e2["funcao_objetivo_F"]), 6),
                "S_prob": round(float(av_vi["componentes"]["probabilidade_conjunta"]), 6),
                "S_div": round(float(av_vi["componentes"]["diversificacao_sobreposicao"]), 6),
                "S_est": round(float(av_vi["componentes"]["diversidade_estrutural"]), 6),
                "sigs": av_vi["estrutura_e_consecutivos"]["assinaturas_distintas"],
                "cv300_pct": av_vi["pares_300"]["cv_pct"],
                "cov_p2": round(float(av_vi["probabilidade_exata"]["soma_covariancias_p2"]), 2),
                "pares_13": av_vi["intersecoes"]["pares_eq_13"],
                "pares_14": av_vi["intersecoes"]["pares_eq_14"],
            },
        },
        "memoria_windows_benchmark_J10000": {
            "inicio": mem_inicio,
            "apos_10k_sintetico": mem_apos_sint,
            "apos_etapa2_congelada": mem_apos_e2,
            "apos_validador_independente": mem_apos_vi,
        },
        "projecao_custo_otimizacao_ciclo2_J10000": {
            "B32_por_ensaio_s": round(tempo_proj_b32_f1_s + tempo_proj_b32_f2_s, 1),
            "B32_fase1_s": tempo_proj_b32_f1_s,
            "B32_fase2_s": tempo_proj_b32_f2_s,
            "B48_por_ensaio_s": round(tempo_proj_b48_f1_s + tempo_proj_b48_f2_s, 1),
            "B48_fase1_s": tempo_proj_b48_f1_s,
            "B48_fase2_s": tempo_proj_b48_f2_s,
            "bateria_10_ensaios_5_workers_min": round(
                (tempo_proj_b32_f1_s + tempo_proj_b32_f2_s + tempo_proj_b48_f1_s + tempo_proj_b48_f2_s) / 60.0 * 1.15,
                1,
            ),
            "peak_working_set_estimado_por_worker_mb": "75 a 110 MB",
            "tamanho_estimado_json_v2_mb": tamanho_json_est_mb,
            "memoria_proibitiva_ref_etapa4_original_gb": mem_etapa4_ref_est_gb,
        },
    }


def verificar_preservacao_repo_readonly() -> dict:
    from lotofacil_modo4.promocao_producao import verificar_integridade_promocao

    st = subprocess.run(["git", "-C", str(REPO), "status", "--porcelain"], capture_output=True)
    linhas = [l for l in st.stdout.decode("utf-8", errors="replace").splitlines() if l.strip()]
    modificados = [l for l in linhas if not l.startswith("?? ")]
    novos = sorted(l[3:] for l in linhas if l.startswith("?? "))
    integ = verificar_integridade_promocao()
    return {
        "zero_rastreados_modificados": len(modificados) == 0,
        "exatos_5_arquivos_nivel1_preservados": novos
        == [
            "catalogo_lotofacil_10000/PARECER_HOMOLOGACAO_J5000.md",
            "catalogo_lotofacil_10000/leitor_experimental_5000.py",
            "catalogo_lotofacil_10000/lotofacil_carteira_5000.json",
            "catalogo_lotofacil_10000/lotofacil_carteira_5000.json.sha256",
            "testes/test_lotofacil_modo4_catalogo_5000_isolado.py",
        ],
        "promocao_integro": bool(integ.get("integro")),
        "etapas_1_a_5_integro": bool(integ.get("integro_etapas_1_a_5")),
        "divergencias": integ.get("divergencias", []),
    }


def main() -> None:
    out = {
        "etapa": "ESTUDO_PRE_EXECUCAO_MATEMATICO_COMPUTACIONAL_J10000",
        "executado_em_utc": datetime.now(timezone.utc).isoformat(),
        "carteira_definitiva_gerada": False,
        "alteracoes_no_repositorio": False,
        "parte1_constantes_exatas_e_fronteiras": analisar_constantes_exatas_por_escala(),
        "parte2_benchmark_computacional_in_memory": benchmark_computacional_in_memory_j10000(),
        "parte3_preservacao_repo_readonly": verificar_preservacao_repo_readonly(),
    }
    dest = DIR_J10K / "resultado_estudo_pre_execucao_j10000.json"
    dest.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
