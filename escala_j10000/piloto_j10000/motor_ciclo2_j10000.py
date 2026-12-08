# -*- coding: utf-8 -*-
"""
MOTOR ISOLADO CICLO 2 (PORTAO P1 - TRAVA FAIL-CLOSED J <= 500)
==============================================================
Escopo estritamente restrito a scratch/escala_j10000/piloto_j10000/:
  - Trava fail-closed MAX_J_AUTORIZADO = 500 em todas as entradas;
  - Invariante absoluto pares_14 == 0 desde o passo 1 (sem tolerancia intermediaria);
  - Guarda-corpo preditivo O(1) exato para F_MODO4 com desativacao automatica se
    min_cov4 <= 2 e verificacao de fronteira;
  - Snapshot integral fechado de 30 itens com SHA-256 canonico completo, truncamento
    exato do log de trocas e flag irreversivel proibindo retomada pos-rollback;
  - Zero instrucoes `assert` (validavel via AST sob `python` e `python -O`);
  - Telemetria Windows GetProcessMemoryInfo 64-bit safe, sem tracemalloc.
"""
from __future__ import annotations

from array import array
import ctypes
from fractions import Fraction
import hashlib
import math
import random
import struct
import sys
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

VERSAO_MOTOR_P1 = "3.0.0-p1-isolado-trava-j500"
VERSAO_SERIALIZACAO_SNAPSHOT = "SNAP_CICLO2_J10K_V1"
MAX_J_AUTORIZADO = 500

_UNIVERSO = 25
_SORTEIO = 15
_MIN_PREMIO = 11
_ESPACO_SIMPLES = 3_268_760
_MOLDURA = frozenset({1, 2, 3, 4, 5, 6, 10, 11, 15, 16, 20, 21, 22, 23, 24, 25})

_PESOS_OFICIAIS_ETAPA2 = {
    "cobertura_combinatoria": 0.30,
    "probabilidade_conjunta": 0.25,
    "diversificacao_sobreposicao": 0.20,
    "distribuicao_dezenas": 0.10,
    "custo_beneficio": 0.10,
    "diversidade_estrutural": 0.05,
}

_BITS_Z = tuple(1 << z for z in range(_UNIVERSO))
_C1 = tuple(math.comb(i, 1) for i in range(_UNIVERSO))
_C2 = tuple(math.comb(i, 2) for i in range(_UNIVERSO))
_C3 = tuple(math.comb(i, 3) for i in range(_UNIVERSO))
_C4 = tuple(math.comb(i, 4) for i in range(_UNIVERSO))

_TAM_COV1 = 25
_TAM_COV2 = 300
_TAM_COV3 = 2300
_TAM_COV4 = 12650

_DEZENA_INFO = tuple(
    (
        1 if d % 2 == 0 else 0,
        1 if d in _MOLDURA else 0,
        (d - 1) // 5 if d >= 1 else 0,
        (d - 1) % 5 if d >= 1 else 0,
    )
    for d in range(_UNIVERSO + 1)
)

_TODOS_PARES_Z: Tuple[Tuple[int, int], ...] = tuple(
    (a, b) for a in range(_UNIVERSO) for b in range(a + 1, _UNIVERSO)
)
_COMB2_C: Tuple[int, ...] = tuple(c * (c - 1) // 2 for c in range(16))


def exigir(cond: bool, msg: str) -> None:
    if not cond:
        raise RuntimeError(msg)


def validar_escala_p1(j: Any, contexto: str) -> int:
    if isinstance(j, bool) or not isinstance(j, int):
        raise RuntimeError(
            f"ESCALA_BLOQUEADA_PORTAO_P1 ({contexto}): tipo invalido {type(j).__name__}; exigido int em 1..{MAX_J_AUTORIZADO}."
        )
    if j < 1 or j > MAX_J_AUTORIZADO:
        raise RuntimeError(
            f"ESCALA_BLOQUEADA_PORTAO_P1 ({contexto}): J={j} excede teto fail-closed MAX_J_AUTORIZADO={MAX_J_AUTORIZADO}."
        )
    return j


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


def medir_memoria_processo_windows() -> Dict[str, Any]:
    """Mede Working Set, Peak Working Set e PrivateUsage via GetProcessMemoryInfo (64-bit safe)."""
    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        kernel32.GetCurrentProcess.argtypes = []
        kernel32.GetCurrentProcess.restype = ctypes.c_void_p
        psapi.GetProcessMemoryInfo.argtypes = [
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_ulong,
        ]
        psapi.GetProcessMemoryInfo.restype = ctypes.c_int
        h_proc = kernel32.GetCurrentProcess()
        pmc = _PROCESS_MEMORY_COUNTERS_EX()
        pmc.cb = ctypes.sizeof(pmc)
        ok = psapi.GetProcessMemoryInfo(h_proc, ctypes.byref(pmc), pmc.cb)
        if not ok:
            return {"disponivel": False, "erro": f"GetProcessMemoryInfo falhou (err={ctypes.get_last_error()})"}
        mb = 1024.0 * 1024.0
        return {
            "disponivel": True,
            "metodo": "Windows GetProcessMemoryInfo (PROCESS_MEMORY_COUNTERS_EX)",
            "working_set_mb": round(pmc.WorkingSetSize / mb, 3),
            "peak_working_set_mb": round(pmc.PeakWorkingSetSize / mb, 3),
            "private_usage_mb": round(pmc.PrivateUsage / mb, 3),
            "pagefile_usage_mb": round(pmc.PagefileUsage / mb, 3),
        }
    except Exception as exc:
        return {"disponivel": False, "erro": str(exc)}


def _construir_np2_simples_exato() -> Tuple[int, ...]:
    tabela = [0] * 16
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
        tabela[c] = fav
    return tuple(tabela)


_NP2_SIMPLES_EXATO: Tuple[int, ...] = _construir_np2_simples_exato()
_NP2_MAX_15_15: int = _NP2_SIMPLES_EXATO[15]
_P1_EXATO: Fraction = Fraction(_NP2_MAX_15_15, _ESPACO_SIMPLES)


def mascara_z(jg_z: Sequence[int]) -> int:
    m = 0
    bits = _BITS_Z
    for z in jg_z:
        m |= bits[z]
    return m


def tem_consecutivas_acima_de_6(mask: int) -> bool:
    m = mask & (mask >> 1)
    m &= (m >> 2)
    return (m & (m >> 2) & (mask >> 6)) != 0


def extrair_assinatura_linha_coluna(jg: Sequence[int]) -> Tuple[Tuple[int, int, int], List[int], List[int]]:
    pares = 0
    mold = 0
    soma = 0
    lin = [0, 0, 0, 0, 0]
    col = [0, 0, 0, 0, 0]
    info = _DEZENA_INFO
    for d in jg:
        ep, em, rl, rc = info[d]
        pares += ep
        mold += em
        soma += d
        lin[rl] += 1
        col[rc] += 1
    return (pares, mold, soma // 15), lin, col


def sha256_jogos_canonicos(jogos: Sequence[Sequence[int]]) -> str:
    ordenados = sorted(tuple(int(d) for d in jg) for jg in jogos)
    h = hashlib.sha256()
    for jg in ordenados:
        h.update(bytes(jg))
    return h.hexdigest()


def sha256_log_trocas(log_trocas: Sequence[Tuple[str, int, int, int, int, int]]) -> str:
    h = hashlib.sha256()
    h.update(struct.pack("<I", len(log_trocas)))
    for estagio, passo, idx_i, idx_j, zu, zv in log_trocas:
        eb = estagio.encode("ascii")
        h.update(struct.pack("<B", len(eb)))
        h.update(eb)
        h.update(struct.pack("<IiiBB", int(passo), int(idx_i), int(idx_j), int(zu), int(zv)))
    return h.hexdigest()


def sha256_prng_state_forense(rng: random.Random) -> str:
    """Hash exclusivamente forense de rng.getstate() (nao utilizado para retomada)."""
    ver, internal_state, gauss_next = rng.getstate()
    h = hashlib.sha256()
    h.update(struct.pack("<I", int(ver)))
    h.update(struct.pack("<I", len(internal_state)))
    for w in internal_state:
        h.update(struct.pack("<I", int(w) & 0xFFFFFFFF))
    if gauss_next is None:
        h.update(b"\x00")
    else:
        h.update(b"\x01" + struct.pack("<d", float(gauss_next)))
    return h.hexdigest()


def _array_u32_little_bytes(arr: array) -> bytes:
    if sys.byteorder == "little":
        return arr.tobytes()
    copia = array("I", arr)
    copia.byteswap()
    return copia.tobytes()


def _construir_prefix_meta_simples(j_max: int) -> List[Optional[Dict[str, Any]]]:
    metas: List[Optional[Dict[str, Any]]] = [None] * (j_max + 1)
    c2_15 = math.comb(15, 2)
    c3_15 = math.comb(15, 3)
    c4_15 = math.comb(15, 4)

    for k in range(1, j_max + 1):
        t1 = min(25, k * 15)
        t2 = min(300, k * c2_15)
        t3 = min(2300, k * c3_15)
        t4 = min(12650, k * c4_15)

        m_tot = k * 15
        mu = m_tot / 25.0
        _, r = divmod(m_tot, 25)
        ss_min = r * (1.0 - r / 25.0)
        ss_max = max(ss_min, (k * k) * 15 * 10 / 25.0)
        mu_ab = (k * 105) / 300.0

        if k <= 1:
            pares_k = 0
            s_i_min = 0
            i_min_med = 0.0
            s_i_max = 0
            np2_max_f = 0.0
            den_p2_f = 0.0
            pen_tab = (0.0,) * 16
        else:
            pares_k = k * (k - 1) // 2
            q_i, r_i = divmod(m_tot, 25)
            s_i_min = (25 - r_i) * (q_i * (q_i - 1) // 2) + r_i * ((q_i + 1) * q_i // 2)
            i_min_med = s_i_min / pares_k
            s_i_max = pares_k * 15
            np2_max_acc = pares_k * _NP2_MAX_15_15

            i_rac = Fraction(s_i_min, pares_k)
            c_low = i_rac.numerator // i_rac.denominator
            c_high = c_low + (1 if i_rac > c_low else 0)
            frac_c = i_rac - c_low
            pl = Fraction(_NP2_SIMPLES_EXATO[c_low], _ESPACO_SIMPLES)
            ph = Fraction(_NP2_SIMPLES_EXATO[c_high], _ESPACO_SIMPLES)
            termo_par = pl + frac_c * (ph - pl)
            soma_p2_ref_min_k = pares_k * termo_par
            np2_max_f = np2_max_acc / _ESPACO_SIMPLES
            den_p2_f = float(Fraction(np2_max_acc, _ESPACO_SIMPLES) - soma_p2_ref_min_k)

            denom_pico = max(1.0, 15.0 - i_min_med)
            pen_tab = tuple(
                ((max(0.0, c - i_min_med) / denom_pico) ** 2) if c >= 5 else 0.0
                for c in range(16)
            )

        metas[k] = {
            "t1": t1,
            "t2": t2,
            "t3": t3,
            "t4": t4,
            "mu": mu,
            "mu_ab": mu_ab,
            "ss_min": ss_min,
            "ss_max": ss_max,
            "pares_k": pares_k,
            "s_i_min": s_i_min,
            "i_min_med": i_min_med,
            "s_i_max": s_i_max,
            "np2_max_f": np2_max_f,
            "den_p2_f": den_p2_f,
            "pen_tab": pen_tab,
            "alvo_lc": (k * 15) / 5.0,
            "desvio_norm_max": max(1.0, 2.0 * (k * 15) * 0.8),
        }
    return metas


def validar_carteira_independente_fraction(jogos: Sequence[Sequence[int]]) -> Dict[str, Any]:
    """
    Validador independente em aritmetica Fraction exata para tripla validacao (M10)
    e comparacao sem arredondamento intermediario de S_div >= 1979/2000 (M09).
    """
    j = len(jogos)
    exigir(j >= 2, "Validador independente exige J >= 2")
    canon = tuple(sorted(tuple(sorted(int(d) for d in jg)) for jg in jogos))
    masks = [mascara_z(tuple(d - 1 for d in jg)) for jg in canon]
    exigir(len(set(masks)) == j, "Duplicatas encontradas no validador independente")

    max_seq_obs = 0
    u_d = [0] * _UNIVERSO
    u_ab = [[0] * _UNIVERSO for _ in range(_UNIVERSO)]
    sigs: set[Tuple[int, int, int]] = set()
    lin_tot = [0, 0, 0, 0, 0]
    col_tot = [0, 0, 0, 0, 0]

    cov1 = bytearray(_TAM_COV1)
    cov2 = bytearray(_TAM_COV2)
    cov3 = bytearray(_TAM_COV3)
    cov4 = bytearray(_TAM_COV4)
    c1, c2, c3, c4 = _C1, _C2, _C3, _C4

    for jg, mk in zip(canon, masks):
        exigir(len(jg) == _SORTEIO and min(jg) >= 1 and max(jg) <= _UNIVERSO, "Bilhete invalido")
        run = 1
        mseq = 1
        for i in range(1, _SORTEIO):
            if jg[i] == jg[i - 1] + 1:
                run += 1
                if run > mseq:
                    mseq = run
            else:
                run = 1
        if mseq > max_seq_obs:
            max_seq_obs = mseq

        jz = tuple(d - 1 for d in jg)
        for i in range(15):
            zi = jz[i]
            u_d[zi] += 1
            cov1[zi] = 1
            c1i = c1[zi]
            for j2 in range(i + 1, 15):
                zj = jz[j2]
                u_ab[zi][zj] += 1
                idx2 = c1i + c2[zj]
                cov2[idx2] = 1
                for l3 in range(j2 + 1, 15):
                    zl = jz[l3]
                    idx3 = idx2 + c3[zl]
                    cov3[idx3] = 1
                    for r4 in range(l3 + 1, 15):
                        cov4[idx3 + c4[jz[r4]]] = 1

        sig, lin, col = extrair_assinatura_linha_coluna(jg)
        sigs.add(sig)
        for r in range(5):
            lin_tot[r] += lin[r]
            col_tot[r] += col[r]

    hist = [0] * 16
    for i in range(j):
        mi = masks[i]
        for k in range(i + 1, j):
            hist[(mi & masks[k]).bit_count()] += 1

    n_pares = Fraction(j * (j - 1), 2)
    m_tot = j * 15
    q_i, r_i = divmod(m_tot, 25)
    s_i_min = Fraction((25 - r_i) * (q_i * (q_i - 1) // 2) + r_i * ((q_i + 1) * q_i // 2), 1)
    i_min_rac = s_i_min / n_pares
    s_i_max = 15 * n_pares
    soma_inter = Fraction(sum(c * hist[c] for c in range(5, 16)), 1)

    # S_prob exato em Fraction
    soma_p2_pares = sum(Fraction(hist[c] * _NP2_SIMPLES_EXATO[c], _ESPACO_SIMPLES) for c in range(5, 16))
    soma_p2_max = n_pares * _P1_EXATO
    c_low = i_min_rac.numerator // i_min_rac.denominator
    c_high = c_low + (1 if i_min_rac > c_low else 0)
    p_l = Fraction(_NP2_SIMPLES_EXATO[c_low], _ESPACO_SIMPLES)
    p_h = Fraction(_NP2_SIMPLES_EXATO[c_high], _ESPACO_SIMPLES)
    p2_ref = p_l + (i_min_rac - c_low) * (p_h - p_l)
    soma_p2_ref = n_pares * p2_ref
    s_prob_frac = (soma_p2_max - soma_p2_pares) / (soma_p2_max - soma_p2_ref)
    s_prob = min(1.0, max(0.0, float(s_prob_frac)))
    cov_p2_frac = soma_p2_pares - n_pares * (_P1_EXATO * _P1_EXATO)
    var_ind_frac = Fraction(j, 1) * _P1_EXATO * (1 - _P1_EXATO)
    var_dep_frac = var_ind_frac + 2 * cov_p2_frac

    # S_div exato em Fraction (sem arredondamento intermediario)
    ex_med_frac = max(Fraction(0, 1), (soma_inter - s_i_min) / (s_i_max - s_i_min))
    denom_pico_frac = max(Fraction(1, 1), Fraction(15, 1) - i_min_rac)
    e_pico_frac = sum(
        (Fraction(hist[c], 1) / n_pares) * ((max(Fraction(0, 1), Fraction(c, 1) - i_min_rac) / denom_pico_frac) ** 2)
        for c in range(5, 16)
        if hist[c] > 0
    )
    s_div_frac = max(Fraction(0, 1), min(Fraction(1, 1), Fraction(1, 1) - Fraction(1, 2) * (ex_med_frac + e_pico_frac)))
    s_div = float(s_div_frac)

    # S_cov
    u1, u2, u3, u4 = sum(cov1), sum(cov2), sum(cov3), sum(cov4)
    ef1 = min(1.0, u1 / min(25, j * 15))
    ef2 = min(1.0, u2 / min(300, j * 105))
    ef3 = min(1.0, u3 / min(2300, j * 455))
    ef4 = min(1.0, u4 / min(12650, j * 1365))
    s_cov = 0.15 * ef1 + 0.35 * ef2 + 0.35 * ef3 + 0.15 * ef4

    # S_dist
    mu = Fraction(m_tot, 25)
    ss_obs_frac = sum((Fraction(u, 1) - mu) ** 2 for u in u_d)
    ss_min_frac = Fraction(r_i, 1) * (1 - Fraction(r_i, 25))
    ss_max_frac = max(ss_min_frac, Fraction(j * j * 15 * 10, 25))
    s_dist = (
        1.0
        if ss_max_frac <= ss_min_frac
        else min(1.0, max(0.0, float(1 - (ss_obs_frac - ss_min_frac) / (ss_max_frac - ss_min_frac))))
    )

    # S_cb
    s_cb = 0.65 * 1.0 + 0.35 * ef2

    # S_div_est
    alvo_lc = Fraction(m_tot, 5)
    desv_lc = sum(abs(Fraction(lin_tot[r], 1) - alvo_lc) + abs(Fraction(col_tot[r], 1) - alvo_lc) for r in range(5))
    desv_max = max(Fraction(1, 1), Fraction(8 * m_tot, 5))
    eq_lc = min(1.0, max(0.0, float(1 - desv_lc / (2 * desv_max))))
    s_div_est = min(1.0, max(0.0, 0.60 * (len(sigs) / j) + 0.40 * eq_lc))

    f_val = (
        0.30 * s_cov
        + 0.25 * s_prob
        + 0.20 * s_div
        + 0.10 * s_dist
        + 0.10 * s_cb
        + 0.05 * s_div_est
    )

    # cv300 exato
    mu_ab = Fraction(j * 105, 300)
    vals_ab = [u_ab[a][b] for a in range(25) for b in range(a + 1, 25)]
    ss_ab = sum((Fraction(v, 1) - mu_ab) ** 2 for v in vals_ab)
    cv300_pct = 100.0 * math.sqrt(float(ss_ab / 300)) / float(mu_ab)

    return {
        "funcao_objetivo_F": f_val,
        "componentes": {
            "cobertura_combinatoria": s_cov,
            "probabilidade_conjunta": s_prob,
            "diversificacao_sobreposicao": s_div,
            "distribuicao_dezenas": s_dist,
            "custo_beneficio": s_cb,
            "diversidade_estrutural": s_div_est,
        },
        "s_div_fracao_exata": f"{s_div_frac.numerator}/{s_div_frac.denominator}",
        "s_div_aprovado_fraction_0_9895": bool(s_div_frac >= Fraction(1979, 2000)),
        "s_div_aprovado_float64_0_9895": bool(s_div >= 0.9895),
        "s_div_margem_0_9895": float(s_div_frac - Fraction(1979, 2000)),
        "cov_p2_float": float(cov_p2_frac),
        "cov_p2_negativo_fraction": bool(cov_p2_frac < 0),
        "var_dep_float": float(var_dep_frac),
        "var_ind_float": float(var_ind_frac),
        "ss_obs": float(ss_obs_frac),
        "cv300_pct": cv300_pct,
        "max_seq": max_seq_obs,
        "pares_13": hist[13],
        "pares_14": hist[14],
        "pares_15": hist[15],
        "assinaturas_distintas": len(sigs),
        "cobertura_unicos": {1: u1, 2: u2, 3: u3, 4: u4},
        "histograma": {str(c): hist[c] for c in range(5, 16) if hist[c] > 0},
    }


class MotorCiclo2J10000:
    """
    Motor Ciclo 2 isolado para o Portao P1 (trava fail-closed MAX_J_AUTORIZADO = 500).
    Implementa todas as 25 estruturas mutaveis, snapshot integral de 30 itens,
    invariante absoluto pares_14 == 0 e guarda-corpo preditivo O(1) exato.
    """

    def __init__(self, quantidade_jogos: int) -> None:
        self.j_alvo: int = validar_escala_p1(quantidade_jogos, "MotorCiclo2J10000.__init__")
        self.w_cov = _PESOS_OFICIAIS_ETAPA2["cobertura_combinatoria"]
        self.w_prob = _PESOS_OFICIAIS_ETAPA2["probabilidade_conjunta"]
        self.w_div = _PESOS_OFICIAIS_ETAPA2["diversificacao_sobreposicao"]
        self.w_dist = _PESOS_OFICIAIS_ETAPA2["distribuicao_dezenas"]
        self.w_cb = _PESOS_OFICIAIS_ETAPA2["custo_beneficio"]
        self.w_est = _PESOS_OFICIAIS_ETAPA2["diversidade_estrutural"]

        # Itens 1..25 do inventario fechado de estruturas mutaveis
        self.masks: List[int] = []
        self.jogos: List[Tuple[int, ...]] = []
        self.jogos_z: List[Tuple[int, ...]] = []
        self.jogos_set: set[int] = set()
        self.u_z: List[int] = [0] * _UNIVERSO
        self.u_mat: List[List[int]] = [[0] * _UNIVERSO for _ in range(_UNIVERSO)]
        self.soma_u_ab_sq: int = 0
        self.hist_global: List[int] = [0] * 16
        self.soma_inter: int = 0
        self.soma_np2: int = 0
        self.sig_dict: Dict[Tuple[int, int, int], int] = {}
        self.perfis_sig: List[Tuple[int, int, int]] = []
        self.perfis_lin: List[List[int]] = []
        self.perfis_col: List[List[int]] = []
        self.linhas_tot: List[int] = [0, 0, 0, 0, 0]
        self.colunas_tot: List[int] = [0, 0, 0, 0, 0]
        self.cov1: array = array("I", [0]) * _TAM_COV1
        self.cov2: array = array("I", [0]) * _TAM_COV2
        self.cov3: array = array("I", [0]) * _TAM_COV3
        self.cov4: array = array("I", [0]) * _TAM_COV4
        self.cov_unicos: List[int] = [0, 0, 0, 0, 0]
        self.pares14_jogo: List[int] = []
        self.pares13_jogo: List[int] = []
        self.tickets_por_z: List[set[int]] = [set() for _ in range(_UNIVERSO)]
        self.listas_por_z: List[List[int]] = [[] for _ in range(_UNIVERSO)]

        # Contador exato em O(1) de quadras com multiplicidade <= 2 (== 0 <=> min(cov4) >= 3)
        self.qtd_cov4_le_2: int = _TAM_COV4

        # Estado de execucao e auditoria (itens 26..30 do snapshot)
        self.prefix_meta = _construir_prefix_meta_simples(self.j_alvo)
        self.jogo_saturacao_t: Dict[int, Optional[int]] = {1: None, 2: None, 3: None, 4: None}
        self.log_trocas: List[Tuple[str, int, int, int, int, int]] = []
        self.contadores_fase2c: Dict[str, int] = {
            "tent_2c": 0,
            "verif_exatas_2c": 0,
            "trocas_2c": 0,
            "bloco_id": 0,
        }
        self.fase2c_encerrada_por_rollback: bool = False
        self.motivo_encerramento_2c: str = "NAO_INICIADA"

    def _atualizar_cov_jogo(self, jg_z: Tuple[int, ...], delta: int) -> None:
        m = len(jg_z)
        u1, u2, u3, u4 = self.cov_unicos[1], self.cov_unicos[2], self.cov_unicos[3], self.cov_unicos[4]
        c1, c2, c3, c4 = _C1, _C2, _C3, _C4
        cov1, cov2, cov3, cov4 = self.cov1, self.cov2, self.cov3, self.cov4
        q_le2 = self.qtd_cov4_le_2
        if delta > 0:
            for i in range(m):
                zi = jg_z[i]
                if cov1[zi] == 0:
                    u1 += 1
                cov1[zi] += 1
                c1i = c1[zi]
                for j in range(i + 1, m):
                    zj = jg_z[j]
                    idx2 = c1i + c2[zj]
                    if cov2[idx2] == 0:
                        u2 += 1
                    cov2[idx2] += 1
                    for l in range(j + 1, m):
                        zl = jg_z[l]
                        idx3 = idx2 + c3[zl]
                        if cov3[idx3] == 0:
                            u3 += 1
                        cov3[idx3] += 1
                        for r in range(l + 1, m):
                            idx4 = idx3 + c4[jg_z[r]]
                            ov = cov4[idx4]
                            if ov == 0:
                                u4 += 1
                            elif ov == 2:
                                q_le2 -= 1
                            cov4[idx4] = ov + 1
        else:
            for i in range(m):
                zi = jg_z[i]
                nv = cov1[zi] - 1
                cov1[zi] = nv
                if nv == 0:
                    u1 -= 1
                c1i = c1[zi]
                for j in range(i + 1, m):
                    zj = jg_z[j]
                    idx2 = c1i + c2[zj]
                    nv = cov2[idx2] - 1
                    cov2[idx2] = nv
                    if nv == 0:
                        u2 -= 1
                    for l in range(j + 1, m):
                        zl = jg_z[l]
                        idx3 = idx2 + c3[zl]
                        nv = cov3[idx3] - 1
                        cov3[idx3] = nv
                        if nv == 0:
                            u3 -= 1
                        for r in range(l + 1, m):
                            idx4 = idx3 + c4[jg_z[r]]
                            nv = cov4[idx4] - 1
                            cov4[idx4] = nv
                            if nv == 0:
                                u4 -= 1
                            elif nv == 2:
                                q_le2 += 1
        self.cov_unicos[1], self.cov_unicos[2], self.cov_unicos[3], self.cov_unicos[4] = u1, u2, u3, u4
        self.qtd_cov4_le_2 = q_le2

    def cv300_atual_pct(self) -> float:
        k = len(self.jogos)
        if k == 0:
            return 0.0
        mu_ab = (k * 105) / 300.0
        ss_ab = max(0.0, self.soma_u_ab_sq - 300.0 * mu_ab * mu_ab)
        return 100.0 * math.sqrt(ss_ab / 300.0) / mu_ab

    def chave_desempate_atual(self, aval: Optional[Dict[str, Any]] = None) -> Tuple[Any, ...]:
        """Mesma ordem lexicografica deterministica da Etapa 2 congelada."""
        av = self.avaliar_carteira_oficial() if aval is None else aval
        comp = av["componentes"]
        jogos_canon = tuple(sorted(self.jogos))
        return (
            round(float(av["funcao_objetivo_F"]), 12),
            round(float(comp["cobertura_combinatoria"]), 12),
            round(float(comp["probabilidade_conjunta"]), 12),
            -int(av["k_max"]),
            -round(float(av["ss_obs"]), 12),
            tuple(tuple(-d for d in jg) for jg in jogos_canon),
        )

    def chave_desempate_sha256(self, aval: Optional[Dict[str, Any]] = None) -> str:
        ch = self.chave_desempate_atual(aval)
        h = hashlib.sha256()
        h.update(struct.pack("<dddqd", ch[0], ch[1], ch[2], ch[3], ch[4]))
        for jg in ch[5]:
            h.update(struct.pack("<15b", *jg))
        return h.hexdigest()

    def avaliar_carteira_oficial(self) -> Dict[str, Any]:
        k = len(self.jogos)
        exigir(1 <= k <= len(self.prefix_meta) - 1, f"Tamanho de carteira fora de prefix_meta: {k}")
        pm = self.prefix_meta[k]
        exigir(pm is not None, f"prefix_meta[{k}] ausente")

        ef1 = min(1.0, self.cov_unicos[1] / pm["t1"]) if pm["t1"] > 0 else 1.0
        ef2 = min(1.0, self.cov_unicos[2] / pm["t2"]) if pm["t2"] > 0 else 1.0
        ef3 = min(1.0, self.cov_unicos[3] / pm["t3"]) if pm["t3"] > 0 else 1.0
        ef4 = min(1.0, self.cov_unicos[4] / pm["t4"]) if pm["t4"] > 0 else 1.0
        s_cov = min(1.0, max(0.0, 0.15 * ef1 + 0.35 * ef2 + 0.35 * ef3 + 0.15 * ef4))

        if k <= 1 or pm["den_p2_f"] <= 0.0:
            s_prob = 1.0
            s_div = 1.0
            cov_p2 = 0.0
        else:
            s_prob = min(
                1.0,
                max(0.0, (pm["np2_max_f"] - (self.soma_np2 / _ESPACO_SIMPLES)) / pm["den_p2_f"]),
            )
            ex_med = max(0.0, (self.soma_inter - pm["s_i_min"]) / (pm["s_i_max"] - pm["s_i_min"]))
            pen_tab = pm["pen_tab"]
            soma_penal = sum(self.hist_global[c] * pen_tab[c] for c in range(5, 16) if self.hist_global[c])
            e_pico = soma_penal / pm["pares_k"]
            s_div = min(1.0, max(0.0, 1.0 - (0.50 * ex_med + 0.50 * e_pico)))
            p1_f = float(_P1_EXATO)
            cov_p2 = (self.soma_np2 / _ESPACO_SIMPLES) - pm["pares_k"] * (p1_f * p1_f)

        mu = pm["mu"]
        ss_obs = sum((self.u_z[z] - mu) ** 2 for z in range(_UNIVERSO))
        if pm["ss_max"] <= pm["ss_min"] + 1e-12:
            s_dist = 1.0
        else:
            s_dist = min(1.0, max(0.0, 1.0 - (ss_obs - pm["ss_min"]) / (pm["ss_max"] - pm["ss_min"])))

        taxa_unic = len(self.jogos_set) / k if k > 0 else 1.0
        s_cb = min(1.0, max(0.0, 0.65 * taxa_unic + 0.35 * ef2))

        alvo = pm["alvo_lc"]
        desv = sum(abs(self.linhas_tot[r] - alvo) + abs(self.colunas_tot[r] - alvo) for r in range(5))
        eq_lc = min(1.0, max(0.0, 1.0 - desv / (2.0 * pm["desvio_norm_max"])))
        s_div_est = min(1.0, max(0.0, 0.60 * (len(self.sig_dict) / k) + 0.40 * eq_lc))

        f_val = (
            self.w_cov * s_cov
            + self.w_prob * s_prob
            + self.w_div * s_div
            + self.w_dist * s_dist
            + self.w_cb * s_cb
            + self.w_est * s_div_est
        )
        return {
            "funcao_objetivo_F": f_val,
            "componentes": {
                "cobertura_combinatoria": s_cov,
                "probabilidade_conjunta": s_prob,
                "diversificacao_sobreposicao": s_div,
                "distribuicao_dezenas": s_dist,
                "custo_beneficio": s_cb,
                "diversidade_estrutural": s_div_est,
            },
            "ss_obs": ss_obs,
            "cv300_pct": self.cv300_atual_pct(),
            "cov_p2": cov_p2,
            "k_max": max((c for c in range(16) if self.hist_global[c] > 0), default=0),
            "pares_13": self.hist_global[13],
            "pares_14": self.hist_global[14],
            "pares_15": self.hist_global[15],
            "assinaturas_distintas": len(self.sig_dict),
        }

    def sha256_estado_completo(self, f_snapshot: float, prng_state_sha256: str) -> str:
        """
        Calcula SHA-256 canonico deterministico sobre TODOS os 30 itens fechados do snapshot
        (25 estruturas mutaveis individuais + F_snapshot + versao + contadores + log + desempate/PRNG forense).
        """
        h = hashlib.sha256()
        # #27 Versao da serializacao (prefixo obrigatorio)
        ver_b = VERSAO_SERIALIZACAO_SNAPSHOT.encode("ascii")
        h.update(struct.pack("<I", len(ver_b)))
        h.update(ver_b)

        n = len(self.masks)
        # #1 masks
        h.update(struct.pack("<I", n))
        for mk in self.masks:
            h.update(struct.pack("<I", mk))
        # #2 jogos
        for jg in self.jogos:
            h.update(bytes(jg))
        # #3 jogos_z
        for jz in self.jogos_z:
            h.update(bytes(jz))
        # #4 jogos_set (ordenado)
        h.update(struct.pack("<I", len(self.jogos_set)))
        for mk in sorted(self.jogos_set):
            h.update(struct.pack("<I", mk))
        # #5 u_z
        h.update(struct.pack("<25I", *self.u_z))
        # #6 u_mat
        for row in self.u_mat:
            h.update(struct.pack("<25I", *row))
        # #7 soma_u_ab_sq
        h.update(struct.pack("<Q", self.soma_u_ab_sq))
        # #8 hist_global
        h.update(struct.pack("<16Q", *self.hist_global))
        # #9 soma_inter
        h.update(struct.pack("<Q", self.soma_inter))
        # #10 soma_np2 (inteiro arbitrario exato)
        nbytes = max(1, (self.soma_np2.bit_length() + 7) // 8)
        h.update(struct.pack("<I", nbytes))
        h.update(self.soma_np2.to_bytes(nbytes, "little", signed=False))
        # #11 sig_dict ordenado
        sigs_ord = sorted(self.sig_dict.items())
        h.update(struct.pack("<I", len(sigs_ord)))
        for (p, mo, fx), cnt in sigs_ord:
            h.update(struct.pack("<4I", p, mo, fx, cnt))
        # #12 perfis_sig
        for p, mo, fx in self.perfis_sig:
            h.update(struct.pack("<3H", p, mo, fx))
        # #13 perfis_lin e #14 perfis_col
        for lin in self.perfis_lin:
            h.update(bytes(lin))
        for col in self.perfis_col:
            h.update(bytes(col))
        # #15 linhas_tot e #16 colunas_tot
        h.update(struct.pack("<5I", *self.linhas_tot))
        h.update(struct.pack("<5I", *self.colunas_tot))
        # #17..#20 cov1..cov4
        h.update(_array_u32_little_bytes(self.cov1))
        h.update(_array_u32_little_bytes(self.cov2))
        h.update(_array_u32_little_bytes(self.cov3))
        h.update(_array_u32_little_bytes(self.cov4))
        # #21 cov_unicos
        h.update(struct.pack("<5I", *self.cov_unicos))
        # #22 pares14_jogo e #23 pares13_jogo
        for v in self.pares14_jogo:
            h.update(struct.pack("<I", v))
        for v in self.pares13_jogo:
            h.update(struct.pack("<I", v))
        # #24 tickets_por_z (ordenado)
        for z in range(_UNIVERSO):
            s_ord = sorted(self.tickets_por_z[z])
            h.update(struct.pack("<I", len(s_ord)))
            for idx in s_ord:
                h.update(struct.pack("<I", idx))
        # #25 listas_por_z
        for z in range(_UNIVERSO):
            lst = self.listas_por_z[z]
            h.update(struct.pack("<I", len(lst)))
            for idx in lst:
                h.update(struct.pack("<I", idx))
        # #26 F_snapshot
        h.update(struct.pack("<d", float(f_snapshot)))
        # #28 contadores_fase2c
        h.update(
            struct.pack(
                "<4I",
                self.contadores_fase2c["tent_2c"],
                self.contadores_fase2c["verif_exatas_2c"],
                self.contadores_fase2c["trocas_2c"],
                self.contadores_fase2c["bloco_id"],
            )
        )
        # #29 estado_log_trocas (comprimento + hash do prefixo)
        h.update(struct.pack("<I", len(self.log_trocas)))
        h.update(sha256_log_trocas(self.log_trocas).encode("ascii"))
        # #30 estado_desempate + prng_state_sha256 (estritamente forense)
        h.update(self.chave_desempate_sha256().encode("ascii"))
        h.update(prng_state_sha256.encode("ascii"))
        return h.hexdigest()

    def capturar_snapshot_30_itens(self, rng: random.Random) -> Dict[str, Any]:
        aval = self.avaliar_carteira_oficial()
        f_snap = float(aval["funcao_objetivo_F"])
        prng_hash = sha256_prng_state_forense(rng)
        log_len = len(self.log_trocas)
        log_hash = sha256_log_trocas(self.log_trocas)
        chave_hash = self.chave_desempate_sha256(aval)
        hash_integral = self.sha256_estado_completo(f_snap, prng_hash)

        return {
            "versao_serializacao_snapshot": VERSAO_SERIALIZACAO_SNAPSHOT,
            "total_itens_fechados": 30,
            "prng_estritamente_forense_sem_retomada": True,
            "hash_estado_integral": hash_integral,
            "F_snapshot": f_snap,
            "log_trocas_len": log_len,
            "log_trocas_sha256": log_hash,
            "chave_desempate_sha256": chave_hash,
            "prng_state_sha256_forense": prng_hash,
            "contadores_fase2c": dict(self.contadores_fase2c),
            "qtd_cov4_le_2": self.qtd_cov4_le_2,
            "dados": {
                "masks": list(self.masks),
                "jogos": list(self.jogos),
                "jogos_z": list(self.jogos_z),
                "jogos_set": set(self.jogos_set),
                "u_z": list(self.u_z),
                "u_mat": [list(r) for r in self.u_mat],
                "soma_u_ab_sq": self.soma_u_ab_sq,
                "hist_global": list(self.hist_global),
                "soma_inter": self.soma_inter,
                "soma_np2": self.soma_np2,
                "sig_dict": dict(self.sig_dict),
                "perfis_sig": list(self.perfis_sig),
                "perfis_lin": [list(r) for r in self.perfis_lin],
                "perfis_col": [list(r) for r in self.perfis_col],
                "linhas_tot": list(self.linhas_tot),
                "colunas_tot": list(self.colunas_tot),
                "cov1": array("I", self.cov1),
                "cov2": array("I", self.cov2),
                "cov3": array("I", self.cov3),
                "cov4": array("I", self.cov4),
                "cov_unicos": list(self.cov_unicos),
                "pares14_jogo": list(self.pares14_jogo),
                "pares13_jogo": list(self.pares13_jogo),
                "tickets_por_z": [set(s) for s in self.tickets_por_z],
                "listas_por_z": [list(lst) for lst in self.listas_por_z],
            },
        }

    def restaurar_snapshot_30_itens_e_encerrar_2c(
        self,
        snapshot: Dict[str, Any],
        motivo: str,
        *,
        corrupcao_teste: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Restaura atomicamente todos os 30 itens, trunca exatamente log_trocas,
        trava irreversivelmente a Fase 2C (sem retomada de PRNG) e valida integridade integral.
        `corrupcao_teste` existe exclusivamente para testes negativos de injecao deliberada de falha em P1.
        """
        d = snapshot["dados"]
        self.masks = list(d["masks"])
        self.jogos = list(d["jogos"])
        self.jogos_z = list(d["jogos_z"])
        self.jogos_set = set(d["jogos_set"])
        self.u_z = list(d["u_z"])
        self.u_mat = [list(r) for r in d["u_mat"]]
        self.soma_u_ab_sq = int(d["soma_u_ab_sq"])
        self.hist_global = list(d["hist_global"])
        self.soma_inter = int(d["soma_inter"])
        self.soma_np2 = int(d["soma_np2"])
        self.sig_dict = dict(d["sig_dict"])
        self.perfis_sig = list(d["perfis_sig"])
        self.perfis_lin = [list(r) for r in d["perfis_lin"]]
        self.perfis_col = [list(r) for r in d["perfis_col"]]
        self.linhas_tot = list(d["linhas_tot"])
        self.colunas_tot = list(d["colunas_tot"])
        self.cov1 = array("I", d["cov1"])
        self.cov2 = array("I", d["cov2"])
        self.cov3 = array("I", d["cov3"])
        self.cov4 = array("I", d["cov4"])
        self.cov_unicos = list(d["cov_unicos"])
        self.pares14_jogo = list(d["pares14_jogo"])
        self.pares13_jogo = list(d["pares13_jogo"])
        self.tickets_por_z = [set(s) for s in d["tickets_por_z"]]
        self.listas_por_z = [list(lst) for lst in d["listas_por_z"]]
        self.qtd_cov4_le_2 = int(snapshot["qtd_cov4_le_2"])
        self.contadores_fase2c = dict(snapshot["contadores_fase2c"])

        # Truncamento exato do historico de trocas
        alvo_len = int(snapshot["log_trocas_len"])
        if corrupcao_teste == "log_trocas_truncamento_errado":
            if len(self.log_trocas) > alvo_len:
                del self.log_trocas[alvo_len + 1:]
            else:
                self.log_trocas.append(("CORROMPIDO", 0, 0, 1, 0, 1))
        else:
            del self.log_trocas[alvo_len:]

        # Injecao deliberada controlada apenas para testes negativos P1
        if corrupcao_teste == "u_mat_auxiliar":
            self.u_mat[0][1] += 1
        elif corrupcao_teste == "sig_dict_auxiliar":
            primeira_chave = next(iter(self.sig_dict))
            self.sig_dict[primeira_chave] += 1

        # Trava irreversivel: proibicao total de retomada da Fase 2C pos-rollback
        self.fase2c_encerrada_por_rollback = True
        self.motivo_encerramento_2c = f"ROLLBACK_ATOMICO: {motivo}"

        # Auditoria obrigatoria pos-rollback
        f_snap = float(snapshot["F_snapshot"])
        prng_hash = str(snapshot["prng_state_sha256_forense"])
        hash_pos = self.sha256_estado_completo(f_snap, prng_hash)
        log_hash_pos = sha256_log_trocas(self.log_trocas)
        aval_pos = self.avaliar_carteira_oficial()
        j = len(self.masks)
        pares_esp = j * (j - 1) // 2

        checks = {
            "hash_integral_30_itens_igual": hash_pos == snapshot["hash_estado_integral"],
            "log_trocas_len_igual": len(self.log_trocas) == alvo_len,
            "log_trocas_sha256_igual": log_hash_pos == snapshot["log_trocas_sha256"],
            "soma_hist_global_ok": sum(self.hist_global) == pares_esp,
            "unicidade_ok": len(self.jogos_set) == j,
            "ss_obs_zero": abs(aval_pos["ss_obs"]) <= 1e-12,
            "pares_14_zero": self.hist_global[14] == 0 and self.hist_global[15] == 0,
            "F_igual_snapshot_1e12": abs(aval_pos["funcao_objetivo_F"] - f_snap) <= 1e-12,
        }
        todos_ok = all(checks.values())
        if not todos_ok:
            raise RuntimeError(
                f"REPROVADO_INTEGRIDADE_ROLLBACK: verificacoes pos-rollback falharam: {checks}"
            )
        return {
            "rollback_executado": True,
            "motivo": motivo,
            "fase2c_encerrada_irreversivelmente": self.fase2c_encerrada_por_rollback,
            "hash_snapshot": snapshot["hash_estado_integral"],
            "hash_pos_rollback": hash_pos,
            "log_trocas_len_restaurado": len(self.log_trocas),
            "log_trocas_sha256_restaurado": log_hash_pos,
            "prng_state_sha256_forense": prng_hash,
            "checks": checks,
        }

    def recomputar_e_auditar_estado_interno(self) -> Dict[str, Any]:
        """
        Recomputa do zero TODAS as estruturas incrementais a partir de `self.masks`
        e verifica igualdade exata contra o estado interno mantido pelo motor.
        """
        j = len(self.masks)
        erros: List[str] = []
        if len(self.jogos) != j or len(self.jogos_z) != j or len(self.jogos_set) != j:
            erros.append("cardinalidade_jogos_ou_set")
        if set(self.masks) != self.jogos_set:
            erros.append("jogos_set_divergente")

        u_z_ref = [0] * _UNIVERSO
        u_mat_ref = [[0] * _UNIVERSO for _ in range(_UNIVERSO)]
        sig_ref: Dict[Tuple[int, int, int], int] = {}
        lin_ref = [0, 0, 0, 0, 0]
        col_ref = [0, 0, 0, 0, 0]
        cov1_r = array("I", [0]) * _TAM_COV1
        cov2_r = array("I", [0]) * _TAM_COV2
        cov3_r = array("I", [0]) * _TAM_COV3
        cov4_r = array("I", [0]) * _TAM_COV4
        tk_ref: List[set[int]] = [set() for _ in range(_UNIVERSO)]
        c1, c2, c3, c4 = _C1, _C2, _C3, _C4

        for idx, mk in enumerate(self.masks):
            jz = tuple(z for z in range(_UNIVERSO) if mk & _BITS_Z[z])
            jg = tuple(z + 1 for z in jz)
            if jz != self.jogos_z[idx] or jg != self.jogos[idx]:
                erros.append(f"jogos_idx_{idx}")
                break
            if tem_consecutivas_acima_de_6(mk):
                erros.append(f"consecutivas_idx_{idx}")
                break
            for i in range(15):
                zi = jz[i]
                u_z_ref[zi] += 1
                tk_ref[zi].add(idx)
                cov1_r[zi] += 1
                c1i = c1[zi]
                for j2 in range(i + 1, 15):
                    zj = jz[j2]
                    u_mat_ref[zi][zj] += 1
                    u_mat_ref[zj][zi] += 1
                    idx2 = c1i + c2[zj]
                    cov2_r[idx2] += 1
                    for l3 in range(j2 + 1, 15):
                        zl = jz[l3]
                        idx3 = idx2 + c3[zl]
                        cov3_r[idx3] += 1
                        for r4 in range(l3 + 1, 15):
                            cov4_r[idx3 + c4[jz[r4]]] += 1
            sig, lin, col = extrair_assinatura_linha_coluna(jg)
            sig_ref[sig] = sig_ref.get(sig, 0) + 1
            if sig != self.perfis_sig[idx] or lin != self.perfis_lin[idx] or col != self.perfis_col[idx]:
                erros.append(f"perfil_idx_{idx}")
                break
            for r in range(5):
                lin_ref[r] += lin[r]
                col_ref[r] += col[r]

        soma_uab_sq_ref = sum(u_mat_ref[a][b] ** 2 for a in range(25) for b in range(a + 1, 25))
        hist_ref = [0] * 16
        p14_ref = [0] * j
        p13_ref = [0] * j
        for i in range(j):
            mi = self.masks[i]
            for k in range(i + 1, j):
                ov = (mi & self.masks[k]).bit_count()
                hist_ref[ov] += 1
                if ov == 14:
                    p14_ref[i] += 1
                    p14_ref[k] += 1
                elif ov == 13:
                    p13_ref[i] += 1
                    p13_ref[k] += 1

        soma_inter_ref = sum(c * hist_ref[c] for c in range(5, 16))
        soma_np2_ref = sum(_NP2_SIMPLES_EXATO[c] * hist_ref[c] for c in range(5, 16))
        cov_unicos_ref = [
            0,
            sum(1 for x in cov1_r if x > 0),
            sum(1 for x in cov2_r if x > 0),
            sum(1 for x in cov3_r if x > 0),
            sum(1 for x in cov4_r if x > 0),
        ]
        q_le2_ref = sum(1 for x in cov4_r if x <= 2)

        if u_z_ref != self.u_z:
            erros.append("u_z")
        if u_mat_ref != self.u_mat:
            erros.append("u_mat")
        if soma_uab_sq_ref != self.soma_u_ab_sq:
            erros.append("soma_u_ab_sq")
        if hist_ref != self.hist_global:
            erros.append("hist_global")
        if soma_inter_ref != self.soma_inter:
            erros.append("soma_inter")
        if soma_np2_ref != self.soma_np2:
            erros.append("soma_np2")
        if sig_ref != self.sig_dict:
            erros.append("sig_dict")
        if lin_ref != self.linhas_tot or col_ref != self.colunas_tot:
            erros.append("linhas_ou_colunas_tot")
        if cov1_r != self.cov1 or cov2_r != self.cov2 or cov3_r != self.cov3 or cov4_r != self.cov4:
            erros.append("cov1_a_cov4")
        if cov_unicos_ref != self.cov_unicos:
            erros.append("cov_unicos")
        if q_le2_ref != self.qtd_cov4_le_2:
            erros.append("qtd_cov4_le_2")
        if p14_ref != self.pares14_jogo:
            erros.append("pares14_jogo")
        if p13_ref != self.pares13_jogo:
            erros.append("pares13_jogo")
        if tk_ref != self.tickets_por_z:
            erros.append("tickets_por_z")
        if [sorted(s) for s in tk_ref] != self.listas_por_z:
            erros.append("listas_por_z")

        return {"estado_interno_ok": len(erros) == 0, "erros": erros}

    def _delta_cov_adicao(self, cand_z: Tuple[int, ...]) -> Tuple[int, int, int, int]:
        u1, u2, u3, u4 = self.cov_unicos[1], self.cov_unicos[2], self.cov_unicos[3], self.cov_unicos[4]
        if u4 == _TAM_COV4 and u3 == _TAM_COV3 and u2 == _TAM_COV2 and u1 == _TAM_COV1:
            return u1, u2, u3, u4
        precisa_1 = u1 < _TAM_COV1
        precisa_2 = u2 < _TAM_COV2
        precisa_3 = u3 < _TAM_COV3
        precisa_4 = u4 < _TAM_COV4
        c1, c2, c3, c4 = _C1, _C2, _C3, _C4
        cov1, cov2, cov3, cov4 = self.cov1, self.cov2, self.cov3, self.cov4
        for i in range(15):
            zi = cand_z[i]
            if precisa_1 and cov1[zi] == 0:
                u1 += 1
            if not (precisa_2 or precisa_3 or precisa_4):
                continue
            c1i = c1[zi]
            for j in range(i + 1, 15):
                zj = cand_z[j]
                idx2 = c1i + c2[zj]
                if precisa_2 and cov2[idx2] == 0:
                    u2 += 1
                if not (precisa_3 or precisa_4):
                    continue
                for l in range(j + 1, 15):
                    zl = cand_z[l]
                    idx3 = idx2 + c3[zl]
                    if precisa_3 and cov3[idx3] == 0:
                        u3 += 1
                    if not precisa_4:
                        continue
                    for r in range(l + 1, 15):
                        if cov4[idx3 + c4[cand_z[r]]] == 0:
                            u4 += 1
        return u1, u2, u3, u4

    def _adicionar_jogo_interno(
        self,
        cand_z: Tuple[int, ...],
        cand_mask: int,
        h_novo: Optional[List[int]] = None,
    ) -> None:
        validar_escala_p1(len(self.jogos) + 1, "_adicionar_jogo_interno")
        exigir(cand_mask not in self.jogos_set, "Duplicata rejeitada em _adicionar_jogo_interno")
        exigir(not tem_consecutivas_acima_de_6(cand_mask), "Consecutivas > 6 rejeitada em _adicionar_jogo_interno")

        idx_novo = len(self.jogos)
        p14_novo = 0
        p13_novo = 0
        if h_novo is None:
            h_novo = [0] * 16
            for k, om in enumerate(self.masks):
                ov = (cand_mask & om).bit_count()
                h_novo[ov] += 1
                if ov == 14:
                    p14_novo += 1
                elif ov == 13:
                    p13_novo += 1
        else:
            p14_novo = h_novo[14]
            p13_novo = h_novo[13]

        # Invariante absoluto M05: jamais aceitar n14 > 0 ou duplicata
        exigir(h_novo[14] == 0 and h_novo[15] == 0, "VIOLACAO_INVARIANTE_PARES_14_NA_INCLUSAO")

        # Atualizar pares13_jogo para os bilhetes existentes
        if p13_novo > 0:
            for k, om in enumerate(self.masks):
                if (cand_mask & om).bit_count() == 13:
                    self.pares13_jogo[k] += 1
        self.pares14_jogo.append(0)
        self.pares13_jogo.append(p13_novo)

        cand = tuple(z + 1 for z in cand_z)
        self._atualizar_cov_jogo(cand_z, 1)

        np2_tab = _NP2_SIMPLES_EXATO
        for c in range(5, 16):
            cnt = h_novo[c]
            if cnt:
                self.hist_global[c] += cnt
                self.soma_inter += c * cnt
                self.soma_np2 += np2_tab[c] * cnt

        self.jogos.append(cand)
        self.jogos_z.append(cand_z)
        self.masks.append(cand_mask)
        self.jogos_set.add(cand_mask)

        u_z = self.u_z
        u_mat = self.u_mat
        dsq = 0
        for i in range(15):
            zi = cand_z[i]
            u_z[zi] += 1
            self.tickets_por_z[zi].add(idx_novo)
            self.listas_por_z[zi].append(idx_novo)
            row_i = u_mat[zi]
            for j in range(i + 1, 15):
                zj = cand_z[j]
                ov = row_i[zj]
                dsq += 2 * ov + 1
                nv = ov + 1
                row_i[zj] = nv
                u_mat[zj][zi] = nv
        self.soma_u_ab_sq += dsq

        sig, lin, col = extrair_assinatura_linha_coluna(cand)
        self.perfis_sig.append(sig)
        self.perfis_lin.append(lin)
        self.perfis_col.append(col)
        self.sig_dict[sig] = self.sig_dict.get(sig, 0) + 1
        for r in range(5):
            self.linhas_tot[r] += lin[r]
            self.colunas_tot[r] += col[r]

        k_atual = len(self.jogos)
        for t, alvo_t in ((1, _TAM_COV1), (2, _TAM_COV2), (3, _TAM_COV3), (4, _TAM_COV4)):
            if self.jogo_saturacao_t[t] is None and self.cov_unicos[t] == alvo_t:
                self.jogo_saturacao_t[t] = k_atual

        # Conferencia explicita pos-inclusao do invariante pares_14 == 0
        exigir(self.hist_global[14] == 0 and self.hist_global[15] == 0, "POS_INCLUSAO_PARES_14_NAO_ZERO")

    def carregar_carteira_existente(self, jogos: Sequence[Sequence[int]]) -> None:
        validar_escala_p1(self.j_alvo, "carregar_carteira_existente.j_alvo")
        validar_escala_p1(len(self.jogos) + len(jogos), "carregar_carteira_existente.len")
        exigir(len(self.jogos) + len(jogos) <= self.j_alvo, "Carteira excede j_alvo do motor")
        for jg in jogos:
            t_z = tuple(sorted(int(d) - 1 for d in jg))
            self._adicionar_jogo_interno(t_z, mascara_z(t_z))

    def _gerar_candidato_par_balanceado(
        self,
        rng: random.Random,
        pares_deficit: Sequence[Tuple[int, int]],
        peso_u1: float,
        peso_u2: float,
    ) -> Optional[Tuple[Tuple[int, ...], int]]:
        a, b = pares_deficit[rng.randrange(len(pares_deficit))]
        bits = _BITS_Z
        u_z = self.u_z
        u_mat = self.u_mat

        mask = bits[a] | bits[b]
        escolhidos = [a, b]
        restantes = [z for z in range(_UNIVERSO) if z != a and z != b]
        row_a = u_mat[a]
        row_b = u_mat[b]
        soma_ab = [row_a[x] + row_b[x] for x in range(_UNIVERSO)]

        for _ in range(13):
            n_rest = len(restantes)
            k_torn = 5 if n_rest >= 5 else n_rest
            melhor_idx = -1
            melhor_custo = 1e30
            cand_idxs = range(n_rest) if k_torn == n_rest else rng.sample(range(n_rest), k_torn)
            for pos in cand_idxs:
                x = restantes[pos]
                nm = mask | bits[x]
                if tem_consecutivas_acima_de_6(nm):
                    continue
                custo = peso_u1 * u_z[x] + peso_u2 * soma_ab[x]
                if custo < melhor_custo:
                    melhor_custo = custo
                    melhor_idx = pos
            if melhor_idx < 0:
                for pos, x in enumerate(restantes):
                    nm = mask | bits[x]
                    if tem_consecutivas_acima_de_6(nm):
                        continue
                    custo = peso_u1 * u_z[x] + peso_u2 * soma_ab[x]
                    if custo < melhor_custo:
                        melhor_custo = custo
                        melhor_idx = pos
                if melhor_idx < 0:
                    return None
            x_esc = restantes.pop(melhor_idx)
            escolhidos.append(x_esc)
            mask |= bits[x_esc]
            row_x = u_mat[x_esc]
            for rem in restantes:
                soma_ab[rem] += row_x[rem]

        if mask in self.jogos_set or tem_consecutivas_acima_de_6(mask):
            return None
        escolhidos.sort()
        return tuple(escolhidos), mask

    def _avaliar_candidato_fase1(
        self,
        cz: Tuple[int, ...],
        cm: int,
        k_new: int,
        pm: Dict[str, Any],
        cov_saturado: bool,
        soma_pen_base: float,
        ss_base_mu: float,
    ) -> Tuple[Any, ...]:
        t1, t2, t3, t4 = pm["t1"], pm["t2"], pm["t3"], pm["t4"]
        if cov_saturado:
            s_cov = 1.0
        else:
            u1, u2, u3, u4 = self._delta_cov_adicao(cz)
            ef1 = min(1.0, u1 / t1) if t1 > 0 else 1.0
            ef2 = min(1.0, u2 / t2) if t2 > 0 else 1.0
            ef3 = min(1.0, u3 / t3) if t3 > 0 else 1.0
            ef4 = min(1.0, u4 / t4) if t4 > 0 else 1.0
            s_cov = 0.15 * ef1 + 0.35 * ef2 + 0.35 * ef3 + 0.15 * ef4

        h_c = [0] * 16
        np2_tab = _NP2_SIMPLES_EXATO
        comb2_c = _COMB2_C
        pen_tab = pm["pen_tab"]
        if k_new > 1:
            # Validacao exaustiva contra TODA a carteira atual masks[0..k-1]
            for om in self.masks:
                h_c[(cm & om).bit_count()] += 1
            d_inter = 0
            d_np2 = 0
            d_pen = 0.0
            soma_uab_cand = 0
            for c in range(5, 16):
                cnt = h_c[c]
                if cnt:
                    d_inter += c * cnt
                    d_np2 += np2_tab[c] * cnt
                    d_pen += pen_tab[c] * cnt
                    soma_uab_cand += comb2_c[c] * cnt

            den_p2_f = pm["den_p2_f"]
            s_prob = (
                1.0
                if den_p2_f <= 0.0
                else min(1.0, max(0.0, (pm["np2_max_f"] - ((self.soma_np2 + d_np2) / _ESPACO_SIMPLES)) / den_p2_f))
            )
            denom_si = pm["s_i_max"] - pm["s_i_min"]
            if denom_si <= 0:
                s_div = 1.0
            else:
                ex_med = max(0.0, (self.soma_inter + d_inter - pm["s_i_min"]) / denom_si)
                e_pico = (soma_pen_base + d_pen) / pm["pares_k"]
                s_div = min(1.0, max(0.0, 1.0 - (0.50 * ex_med + 0.50 * e_pico)))
        else:
            s_prob = 1.0
            s_div = 1.0
            soma_uab_cand = 0

        mu = pm["mu"]
        ss_obs_cand = ss_base_mu
        u_z = self.u_z
        for z in cz:
            ss_obs_cand += 2.0 * (u_z[z] - mu) + 1.0
        denom_ss = pm["ss_max"] - pm["ss_min"]
        s_dist = 1.0 if denom_ss <= 1e-12 else min(1.0, max(0.0, 1.0 - (ss_obs_cand - pm["ss_min"]) / denom_ss))
        return (cz, cm, h_c, s_cov, s_prob, s_div, s_dist, soma_uab_cand, ss_obs_cand)

    def executar_fase1_construtiva_auxiliar(
        self,
        *,
        semente: int,
        b_cand_total: int = 32,
        frac_par_balanceado: float = 0.65,
        peso_aux_prob: float = 0.45,
        peso_aux_div: float = 0.35,
        peso_aux_uab: float = 0.15,
        peso_aux_u1: float = 0.05,
        reamostragem_balanceada_max: int = 128,
        reamostragem_uniforme_v6_max: int = 128,
    ) -> Dict[str, Any]:
        validar_escala_p1(self.j_alvo, "executar_fase1_construtiva_auxiliar")
        exigir(len(self.jogos) == 0, "Fase 1 exige motor vazio")
        t0 = time.perf_counter()
        rng = random.Random(int(semente))
        bits = _BITS_Z
        todos_pares = _TODOS_PARES_Z
        b_par_alvo = max(4, int(round(b_cand_total * frac_par_balanceado)))

        avaliacoes = 0
        eventos_reamostragem = 0

        for k_new in range(1, self.j_alvo + 1):
            b_cand = min(16, b_cand_total) if k_new == 1 else b_cand_total
            pm = self.prefix_meta[k_new]
            exigir(pm is not None, f"prefix_meta[{k_new}] ausente")

            u_z = self.u_z
            u_mat = self.u_mat
            cands: List[Tuple[Tuple[int, ...], int]] = []
            vistos_mask: set[int] = set()

            pares_ord = sorted(todos_pares, key=lambda ab: (u_mat[ab[0]][ab[1]], ab))
            pares_deficit = pares_ord[:36]

            tent_p = 0
            max_tent_p = b_par_alvo * 3
            while len(cands) < min(b_par_alvo, b_cand) and tent_p < max_tent_p:
                tent_p += 1
                p1 = 0.25 if (tent_p & 1) else 0.70
                res_c = self._gerar_candidato_par_balanceado(rng, pares_deficit, p1, 1.0)
                if res_c is None:
                    continue
                cz, cm = res_c
                if cm in vistos_mask:
                    continue
                vistos_mask.add(cm)
                cands.append((cz, cm))

            min_u = min(u_z)
            pesos_base = [1.0 / (1.0 + (u_z[z] - min_u) * 0.6) for z in range(_UNIVERSO)]
            tent_local = 0
            max_tent_local = max(b_cand * 6, 32)
            while len(cands) < b_cand and tent_local < max_tent_local:
                tent_local += 1
                chaves = [rng.random() ** (1.0 / pesos_base[idx]) for idx in range(_UNIVERSO)]
                top15 = sorted(range(_UNIVERSO), key=chaves.__getitem__, reverse=True)[:15]
                top15.sort()
                cm = 0
                for z in top15:
                    cm |= bits[z]
                if cm in self.jogos_set or cm in vistos_mask or tem_consecutivas_acima_de_6(cm):
                    continue
                vistos_mask.add(cm)
                cands.append((tuple(top15), cm))

            pen_tab = pm["pen_tab"]
            soma_pen_base = (
                sum(self.hist_global[c] * pen_tab[c] for c in range(5, 16) if self.hist_global[c])
                if k_new > 1
                else 0.0
            )
            cov_saturado = (
                self.cov_unicos[4] == _TAM_COV4
                and self.cov_unicos[3] == _TAM_COV3
                and self.cov_unicos[2] == _TAM_COV2
                and self.cov_unicos[1] == _TAM_COV1
            )
            ss_base_mu = sum((u_z[z] - pm["mu"]) ** 2 for z in range(_UNIVERSO))

            # Avaliar candidatos e manter EXCLUSIVAMENTE n14 == 0
            aval_livres: List[Tuple[Any, ...]] = []
            for cz, cm in cands:
                avaliacoes += 1
                item = self._avaliar_candidato_fase1(cz, cm, k_new, pm, cov_saturado, soma_pen_base, ss_base_mu)
                h_c = item[2]
                if h_c[14] == 0 and h_c[15] == 0:
                    aval_livres.append(item)

            # Reamostragem focada se lote principal nao trouxer n14 == 0
            if not aval_livres:
                eventos_reamostragem += 1
                for t_extra in range(reamostragem_balanceada_max):
                    res_c = self._gerar_candidato_par_balanceado(rng, pares_deficit, 0.5, 1.0)
                    if res_c is None:
                        continue
                    cz, cm = res_c
                    if cm in vistos_mask:
                        continue
                    vistos_mask.add(cm)
                    avaliacoes += 1
                    item = self._avaliar_candidato_fase1(cz, cm, k_new, pm, cov_saturado, soma_pen_base, ss_base_mu)
                    if item[2][14] == 0 and item[2][15] == 0:
                        aval_livres.append(item)
                        if len(aval_livres) >= 4:
                            break
                if not aval_livres:
                    for _ in range(reamostragem_uniforme_v6_max):
                        top15 = sorted(rng.sample(range(_UNIVERSO), 15))
                        cm = mascara_z(top15)
                        if cm in self.jogos_set or cm in vistos_mask or tem_consecutivas_acima_de_6(cm):
                            continue
                        vistos_mask.add(cm)
                        avaliacoes += 1
                        item = self._avaliar_candidato_fase1(
                            tuple(top15), cm, k_new, pm, cov_saturado, soma_pen_base, ss_base_mu
                        )
                        if item[2][14] == 0 and item[2][15] == 0:
                            aval_livres.append(item)
                            break

            if not aval_livres:
                raise RuntimeError(
                    f"ABORTADO_SEM_CANDIDATO_N14_ZERO: passo k={k_new} sem candidato livre apos reamostragem."
                )

            n_c = len(aval_livres)
            if cov_saturado and n_c > 1 and k_new > 1:
                min_sp = min(x[4] for x in aval_livres)
                max_sp = max(x[4] for x in aval_livres)
                span_sp = max_sp - min_sp
                min_sd = min(x[5] for x in aval_livres)
                max_sd = max(x[5] for x in aval_livres)
                span_sd = max_sd - min_sd
                min_uab = min(x[7] for x in aval_livres)
                max_uab = max(x[7] for x in aval_livres)
                span_uab = max_uab - min_uab
                min_ss1 = min(x[8] for x in aval_livres)
                max_ss1 = max(x[8] for x in aval_livres)
                span_ss1 = max_ss1 - min_ss1

                melhor_chave = None
                melhor_item = None
                for item in aval_livres:
                    cz, _cm, h_c, _s_cov, sp, sd, _s_dist, suab, ss1 = item
                    n_sp = (sp - min_sp) / span_sp if span_sp > 1e-15 else 1.0
                    n_sd = (sd - min_sd) / span_sd if span_sd > 1e-15 else 1.0
                    n_uab = (max_uab - suab) / span_uab if span_uab > 0 else 1.0
                    n_ss1 = (max_ss1 - ss1) / span_ss1 if span_ss1 > 1e-12 else 1.0
                    j_aux = peso_aux_prob * n_sp + peso_aux_div * n_sd + peso_aux_uab * n_uab + peso_aux_u1 * n_ss1
                    chave = (round(j_aux, 12), -h_c[13], -suab, tuple(-z for z in cz))
                    if melhor_chave is None or chave > melhor_chave:
                        melhor_chave = chave
                        melhor_item = item
            else:
                melhor_chave = None
                melhor_item = None
                for item in aval_livres:
                    cz, _cm, _h_c, s_cov, sp, sd, s_dist, suab, _ss1 = item
                    score = 0.50 * s_cov + 0.20 * sp + 0.15 * sd + 0.15 * s_dist
                    chave = (round(score, 12), -suab, tuple(-z for z in cz))
                    if melhor_chave is None or chave > melhor_chave:
                        melhor_chave = chave
                        melhor_item = item

            exigir(melhor_item is not None, "melhor_item ausente na Fase 1")
            self._adicionar_jogo_interno(melhor_item[0], melhor_item[1], melhor_item[2])

        return {
            "tempo_fase1_s": round(time.perf_counter() - t0, 4),
            "avaliacoes_fase1": avaliacoes,
            "eventos_reamostragem_n14": eventos_reamostragem,
            "pares_14_pos_fase1": self.hist_global[14],
            "estado_pos_fase1": self.avaliar_carteira_oficial(),
        }

    def _aplicar_troca_simples(self, idx: int, zu: int, zv: int) -> None:
        old_z = self.jogos_z[idx]
        old_mask = self.masks[idx]
        bit_u = _BITS_Z[zu]
        bit_v = _BITS_Z[zv]
        new_mask = (old_mask ^ bit_u) | bit_v
        exigir(new_mask not in self.jogos_set, "Duplicata em _aplicar_troca_simples")
        exigir(not tem_consecutivas_acima_de_6(new_mask), "Consecutivas > 6 em _aplicar_troca_simples")

        new_z = tuple(sorted([*(z for z in old_z if z != zu), zv]))
        new_jg = tuple(z + 1 for z in new_z)

        self._atualizar_cov_jogo(old_z, -1)
        self._atualizar_cov_jogo(new_z, 1)

        xor_mask = bit_u | bit_v
        masks = self.masks
        np2_tab = _NP2_SIMPLES_EXATO
        hist = self.hist_global
        j = len(masks)
        for k in range(j):
            if k == idx:
                continue
            mk = masks[k]
            sel = mk & xor_mask
            if sel == 0 or sel == xor_mask:
                continue
            ov_old = (old_mask & mk).bit_count()
            ov_new = ov_old + (1 if sel == bit_v else -1)
            hist[ov_old] -= 1
            hist[ov_new] += 1
            self.soma_inter += ov_new - ov_old
            self.soma_np2 += np2_tab[ov_new] - np2_tab[ov_old]
            if ov_old == 14:
                self.pares14_jogo[idx] -= 1
                self.pares14_jogo[k] -= 1
            elif ov_old == 13:
                self.pares13_jogo[idx] -= 1
                self.pares13_jogo[k] -= 1
            if ov_new == 14:
                self.pares14_jogo[idx] += 1
                self.pares14_jogo[k] += 1
            elif ov_new == 13:
                self.pares13_jogo[idx] += 1
                self.pares13_jogo[k] += 1

        self.jogos_set.remove(old_mask)
        self.jogos_set.add(new_mask)
        self.jogos[idx] = new_jg
        self.jogos_z[idx] = new_z
        masks[idx] = new_mask

        self.u_z[zu] -= 1
        self.u_z[zv] += 1
        self.tickets_por_z[zu].remove(idx)
        self.tickets_por_z[zv].add(idx)
        # Determinismo estrito: listas_por_z sempre ordenadas
        self.listas_por_z[zu] = sorted(self.tickets_por_z[zu])
        self.listas_por_z[zv] = sorted(self.tickets_por_z[zv])

        u_mat = self.u_mat
        row_u = u_mat[zu]
        row_v = u_mat[zv]
        dsq = 0
        for x in old_z:
            if x == zu:
                continue
            ou = row_u[x]
            ov = row_v[x]
            dsq += (-2 * ou + 1) + (2 * ov + 1)
            row_u[x] = ou - 1
            u_mat[x][zu] = ou - 1
            row_v[x] = ov + 1
            u_mat[x][zv] = ov + 1
        self.soma_u_ab_sq += dsq

        sig_old = self.perfis_sig[idx]
        nv_s = self.sig_dict[sig_old] - 1
        if nv_s == 0:
            del self.sig_dict[sig_old]
        else:
            self.sig_dict[sig_old] = nv_s

        sig_new, lin_new, col_new = extrair_assinatura_linha_coluna(new_jg)
        self.sig_dict[sig_new] = self.sig_dict.get(sig_new, 0) + 1
        self.perfis_sig[idx] = sig_new

        lin_old = self.perfis_lin[idx]
        col_old = self.perfis_col[idx]
        for r in range(5):
            self.linhas_tot[r] += lin_new[r] - lin_old[r]
            self.colunas_tot[r] += col_new[r] - col_old[r]
        self.perfis_lin[idx] = lin_new
        self.perfis_col[idx] = col_new

    def avaliar_troca_acoplada_exata(
        self,
        idx_i: int,
        idx_j: int,
        zu: int,
        zv: int,
        pen_tab: Tuple[float, ...],
    ) -> Tuple[int, int, int, float, int]:
        masks = self.masks
        mi_old = masks[idx_i]
        mj_old = masks[idx_j]
        bit_u = _BITS_Z[zu]
        bit_v = _BITS_Z[zv]
        mi_new = (mi_old ^ bit_u) | bit_v
        mj_new = (mj_old ^ bit_v) | bit_u
        xor_mask = bit_u | bit_v
        np2_tab = _NP2_SIMPLES_EXATO

        d_h14 = 0
        d_h13 = 0
        d_np2 = 0
        d_pen = 0.0
        d_inter = 0

        ov_ij_old = (mi_old & mj_old).bit_count()
        ov_ij_new = (mi_new & mj_new).bit_count()
        if ov_ij_new != ov_ij_old:
            d_inter += ov_ij_new - ov_ij_old
            d_np2 += np2_tab[ov_ij_new] - np2_tab[ov_ij_old]
            d_pen += pen_tab[ov_ij_new] - pen_tab[ov_ij_old]
            if ov_ij_old == 14:
                d_h14 -= 1
            elif ov_ij_old == 13:
                d_h13 -= 1
            if ov_ij_new == 14:
                d_h14 += 1
            elif ov_ij_new == 13:
                d_h13 += 1

        j_len = len(masks)
        for k in range(j_len):
            if k == idx_i or k == idx_j:
                continue
            mk = masks[k]
            sel = mk & xor_mask
            if sel == 0 or sel == xor_mask:
                continue
            if sel == bit_v:
                ovi_old = (mi_old & mk).bit_count()
                ovi_new = ovi_old + 1
                ovj_old = (mj_old & mk).bit_count()
                ovj_new = ovj_old - 1
            else:
                ovi_old = (mi_old & mk).bit_count()
                ovi_new = ovi_old - 1
                ovj_old = (mj_old & mk).bit_count()
                ovj_new = ovj_old + 1

            d_np2 += (np2_tab[ovi_new] - np2_tab[ovi_old]) + (np2_tab[ovj_new] - np2_tab[ovj_old])
            d_pen += (pen_tab[ovi_new] - pen_tab[ovi_old]) + (pen_tab[ovj_new] - pen_tab[ovj_old])

            if ovi_old == 14:
                d_h14 -= 1
            elif ovi_old == 13:
                d_h13 -= 1
            if ovi_new == 14:
                d_h14 += 1
            elif ovi_new == 13:
                d_h13 += 1

            if ovj_old == 14:
                d_h14 -= 1
            elif ovj_old == 13:
                d_h13 -= 1
            if ovj_new == 14:
                d_h14 += 1
            elif ovj_new == 13:
                d_h13 += 1

        return d_h14, d_h13, d_np2, d_pen, d_inter

    def _calcular_delta_cov_troca_acoplada_exato(
        self,
        old_zi: Tuple[int, ...],
        old_zj: Tuple[int, ...],
        new_zi: Tuple[int, ...],
        new_zj: Tuple[int, ...],
    ) -> Tuple[int, int, int, int]:
        """Fallback exato quando qtd_cov4_le_2 > 0 (min_cov4 <= 2): simula delta de cov_unicos sem mutar estado."""
        c1, c2, c3, c4 = _C1, _C2, _C3, _C4
        d1: Dict[int, int] = {}
        d2: Dict[int, int] = {}
        d3: Dict[int, int] = {}
        d4: Dict[int, int] = {}

        for jz, sgn in ((old_zi, -1), (old_zj, -1), (new_zi, 1), (new_zj, 1)):
            for i in range(15):
                zi = jz[i]
                d1[zi] = d1.get(zi, 0) + sgn
                c1i = c1[zi]
                for j2 in range(i + 1, 15):
                    zj = jz[j2]
                    idx2 = c1i + c2[zj]
                    d2[idx2] = d2.get(idx2, 0) + sgn
                    for l3 in range(j2 + 1, 15):
                        zl = jz[l3]
                        idx3 = idx2 + c3[zl]
                        d3[idx3] = d3.get(idx3, 0) + sgn
                        for r4 in range(l3 + 1, 15):
                            idx4 = idx3 + c4[jz[r4]]
                            d4[idx4] = d4.get(idx4, 0) + sgn

        def contar_du(arr: array, dmap: Dict[int, int]) -> int:
            du = 0
            for idx, dv in dmap.items():
                if dv == 0:
                    continue
                cur = arr[idx]
                nxt = cur + dv
                if cur == 0 and nxt > 0:
                    du += 1
                elif cur > 0 and nxt == 0:
                    du -= 1
            return du

        return (
            contar_du(self.cov1, d1),
            contar_du(self.cov2, d2),
            contar_du(self.cov3, d3),
            contar_du(self.cov4, d4),
        )

    def prever_troca_acoplada_O1(
        self,
        idx_i: int,
        idx_j: int,
        zu: int,
        zv: int,
        *,
        perturbar_F_teste: float = 0.0,
    ) -> Dict[str, Any]:
        """
        Guarda-corpo preditivo O(1) exato para troca acoplada (idx_i: zu->zv, idx_j: zv->zu).
        Verifica todas as pre-condicoes, desativa automaticamente atalho de cobertura se min_cov4 <= 2
        e calcula exatamente delta de assinaturas |A| via micro-mapa conjunto.
        `perturbar_F_teste` existe exclusivamente para o teste de injecao deliberada de falha em P1.
        """
        j = len(self.jogos)
        pm = self.prefix_meta[j]
        exigir(pm is not None, "prefix_meta ausente em prever_troca_acoplada_O1")

        # 1) Pre-condicao obrigatoria SS_obs == 0
        mu = pm["mu"]
        ss_obs = sum((self.u_z[z] - mu) ** 2 for z in range(_UNIVERSO))
        if abs(ss_obs) > 1e-12:
            return {"valida": False, "motivo_rejeicao": "PRECONDICAO_SS_OBS_NAO_ZERO"}

        if idx_i == idx_j or zu == zv:
            return {"valida": False, "motivo_rejeicao": "INDICES_OU_DEZENAS_IGUAIS"}

        mi_old = self.masks[idx_i]
        mj_old = self.masks[idx_j]
        bit_u = _BITS_Z[zu]
        bit_v = _BITS_Z[zv]
        if not (mi_old & bit_u) or (mi_old & bit_v) or not (mj_old & bit_v) or (mj_old & bit_u):
            return {"valida": False, "motivo_rejeicao": "TROCA_INCOMPATIVEL_COM_MASCARAS"}

        mi_new = (mi_old ^ bit_u) | bit_v
        mj_new = (mj_old ^ bit_v) | bit_u
        if mi_new == mj_new or mi_new in self.jogos_set or mj_new in self.jogos_set:
            return {"valida": False, "motivo_rejeicao": "DUPLICATA"}
        if tem_consecutivas_acima_de_6(mi_new) or tem_consecutivas_acima_de_6(mj_new):
            return {"valida": False, "motivo_rejeicao": "CONSECUTIVAS_ACIMA_DE_6"}

        pen_tab = pm["pen_tab"]
        d_h14, d_h13, d_np2, d_pen, d_inter = self.avaliar_troca_acoplada_exata(idx_i, idx_j, zu, zv, pen_tab)
        if d_h14 != 0 or self.hist_global[14] + d_h14 > 0:
            return {"valida": False, "motivo_rejeicao": "VIOLACAO_INVARIANTE_PARES_14", "d_h14": d_h14}

        aval_atual = self.avaliar_carteira_oficial()
        comp_atual = aval_atual["componentes"]

        # 2) Deltas exatos de S_cov e S_cb (atalho O(1) ativo somente se qtd_cov4_le_2 == 0)
        old_zi = self.jogos_z[idx_i]
        old_zj = self.jogos_z[idx_j]
        new_zi = tuple(sorted([*(z for z in old_zi if z != zu), zv]))
        new_zj = tuple(sorted([*(z for z in old_zj if z != zv), zu]))
        new_jgi = tuple(z + 1 for z in new_zi)
        new_jgj = tuple(z + 1 for z in new_zj)

        atalho_cov_ativo = (
            self.qtd_cov4_le_2 == 0
            and self.cov_unicos[1] == _TAM_COV1
            and self.cov_unicos[2] == _TAM_COV2
            and self.cov_unicos[3] == _TAM_COV3
            and self.cov_unicos[4] == _TAM_COV4
        )
        if atalho_cov_ativo:
            d_cov = 0.0
            d_cb = 0.0
        else:
            du1, du2, du3, du4 = self._calcular_delta_cov_troca_acoplada_exato(old_zi, old_zj, new_zi, new_zj)
            ef1_n = min(1.0, (self.cov_unicos[1] + du1) / pm["t1"])
            ef2_n = min(1.0, (self.cov_unicos[2] + du2) / pm["t2"])
            ef3_n = min(1.0, (self.cov_unicos[3] + du3) / pm["t3"])
            ef4_n = min(1.0, (self.cov_unicos[4] + du4) / pm["t4"])
            s_cov_novo = min(1.0, max(0.0, 0.15 * ef1_n + 0.35 * ef2_n + 0.35 * ef3_n + 0.15 * ef4_n))
            s_cb_novo = min(1.0, max(0.0, 0.65 * 1.0 + 0.35 * ef2_n))
            d_cov = s_cov_novo - comp_atual["cobertura_combinatoria"]
            d_cb = s_cb_novo - comp_atual["custo_beneficio"]

        # 3) Deltas exatos de S_prob, S_div, S_dist e S_div_est
        s_prob_novo = min(
            1.0,
            max(0.0, (pm["np2_max_f"] - ((self.soma_np2 + d_np2) / _ESPACO_SIMPLES)) / pm["den_p2_f"]),
        )
        d_prob = s_prob_novo - comp_atual["probabilidade_conjunta"]

        d_div = -0.50 * (d_pen / pm["pares_k"])
        s_div_novo = min(1.0, max(0.0, comp_atual["diversificacao_sobreposicao"] + d_div))
        d_div = s_div_novo - comp_atual["diversificacao_sobreposicao"]

        d_dist = 0.0

        # Micro-mapa conjunto exato de assinaturas |A| (cobrindo colisoes e cancelamentos)
        sig_i_old = self.perfis_sig[idx_i]
        sig_j_old = self.perfis_sig[idx_j]
        sig_i_new, _, _ = extrair_assinatura_linha_coluna(new_jgi)
        sig_j_new, _, _ = extrair_assinatura_linha_coluna(new_jgj)
        delta_cnt: Dict[Tuple[int, int, int], int] = {}
        delta_cnt[sig_i_old] = delta_cnt.get(sig_i_old, 0) - 1
        delta_cnt[sig_j_old] = delta_cnt.get(sig_j_old, 0) - 1
        delta_cnt[sig_i_new] = delta_cnt.get(sig_i_new, 0) + 1
        delta_cnt[sig_j_new] = delta_cnt.get(sig_j_new, 0) + 1
        d_sigs = 0
        for sg, dv in delta_cnt.items():
            if dv == 0:
                continue
            cur = self.sig_dict.get(sg, 0)
            nxt = cur + dv
            if cur == 0 and nxt > 0:
                d_sigs += 1
            elif cur > 0 and nxt == 0:
                d_sigs -= 1
        d_est = 0.60 * (d_sigs / j)

        d_F = (
            self.w_cov * d_cov
            + self.w_prob * d_prob
            + self.w_div * d_div
            + self.w_dist * d_dist
            + self.w_cb * d_cb
            + self.w_est * d_est
            + perturbar_F_teste
        )
        f_previsto = aval_atual["funcao_objetivo_F"] + d_F

        return {
            "valida": True,
            "atalho_cov_O1_ativo": atalho_cov_ativo,
            "d_h14": d_h14,
            "d_h13": d_h13,
            "d_np2": d_np2,
            "d_pen": d_pen,
            "d_inter": d_inter,
            "d_sigs": d_sigs,
            "deltas_componentes": {
                "cobertura_combinatoria": d_cov,
                "probabilidade_conjunta": d_prob,
                "diversificacao_sobreposicao": d_div,
                "distribuicao_dezenas": d_dist,
                "custo_beneficio": d_cb,
                "diversidade_estrutural": d_est,
            },
            "d_F": d_F,
            "F_atual": aval_atual["funcao_objetivo_F"],
            "F_previsto": f_previsto,
            "S_div_previsto": s_div_novo,
            "S_prob_previsto": s_prob_novo,
            "cov_p2_previsto": aval_atual["cov_p2"] + (d_np2 / _ESPACO_SIMPLES),
        }

    def aplicar_troca_acoplada_confirmada(
        self,
        estagio: str,
        passo: int,
        idx_i: int,
        idx_j: int,
        zu: int,
        zv: int,
    ) -> None:
        self._aplicar_troca_simples(idx_i, zu, zv)
        self._aplicar_troca_simples(idx_j, zv, zu)
        self.log_trocas.append((estagio, int(passo), int(idx_i), int(idx_j), int(zu), int(zv)))
        exigir(self.hist_global[14] == 0 and self.hist_global[15] == 0, "POS_TROCA_ACOPLADA_PARES_14_NAO_ZERO")

    def executar_fase2a_equilibrio_ss0(self, *, semente: int, max_iter: int = 200) -> Dict[str, Any]:
        validar_escala_p1(self.j_alvo, "executar_fase2a_equilibrio_ss0.j_alvo")
        validar_escala_p1(len(self.jogos), "executar_fase2a_equilibrio_ss0.len")
        t0 = time.perf_counter()
        rng = random.Random(int(semente) + 104729)
        j = len(self.jogos)
        pm = self.prefix_meta[j]
        exigir(pm is not None, "prefix_meta ausente na Fase 2A")
        mu = pm["mu"]
        np2_tab = _NP2_SIMPLES_EXATO
        masks = self.masks

        trocas_2a = 0
        for passo in range(max_iter):
            exigir(self.hist_global[14] == 0 and self.hist_global[15] == 0, "REPROVADO_M05_INTEGRIDADE")
            ss_obs = sum((self.u_z[z] - mu) ** 2 for z in range(_UNIVERSO))
            if ss_obs <= pm["ss_min"] + 1e-12:
                break

            exc_z = [z for z in range(_UNIVERSO) if self.u_z[z] > mu]
            def_z = [z for z in range(_UNIVERSO) if self.u_z[z] < mu]
            mask_exc = mascara_z(exc_z)
            mask_def = mascara_z(def_z)
            vitimas = [i for i in range(j) if (masks[i] & mask_exc) and (~masks[i] & mask_def)]
            vitimas.sort(key=lambda i: (self.pares13_jogo[i], rng.random()), reverse=True)
            vitimas = vitimas[:100]

            melhor_mov = None
            melhor_sc = None
            for idx in vitimas:
                old_z = self.jogos_z[idx]
                old_mask = masks[idx]
                outs = sorted([z for z in old_z if self.u_z[z] > mu], key=lambda z: (-self.u_z[z], z))[:4]
                ins = sorted(
                    [z for z in range(_UNIVERSO) if not (old_mask & _BITS_Z[z]) and self.u_z[z] < mu],
                    key=lambda z: (self.u_z[z], z),
                )[:4]
                for zu in outs:
                    bu = _BITS_Z[zu]
                    row_u = self.u_mat[zu]
                    for zv in ins:
                        bv = _BITS_Z[zv]
                        nm = (old_mask ^ bu) | bv
                        if nm in self.jogos_set or tem_consecutivas_acima_de_6(nm):
                            continue
                        xor_m = bu | bv
                        d_h14 = 0
                        d_h13 = 0
                        d_np2 = 0
                        for k in range(j):
                            if k == idx:
                                continue
                            mk = masks[k]
                            sel = mk & xor_m
                            if sel == 0 or sel == xor_m:
                                continue
                            ovo = (old_mask & mk).bit_count()
                            ovn = ovo + (1 if sel == bv else -1)
                            d_np2 += np2_tab[ovn] - np2_tab[ovo]
                            if ovn == 14:
                                d_h14 += 1
                            if ovo == 13:
                                d_h13 -= 1
                            if ovn == 13:
                                d_h13 += 1
                        if d_h14 > 0:
                            continue
                        row_v = self.u_mat[zv]
                        d_ss_ab = 0
                        for x in old_z:
                            if x != zu:
                                d_ss_ab += 2 * (row_v[x] - row_u[x] + 1)
                        sc = (-d_ss_ab, -d_np2, -d_h13, -idx, -zu, -zv)
                        if melhor_sc is None or sc > melhor_sc:
                            melhor_sc = sc
                            melhor_mov = (idx, zu, zv)
                if melhor_mov is not None:
                    break

            if melhor_mov is None:
                break
            idx_m, zu_m, zv_m = melhor_mov
            self._aplicar_troca_simples(idx_m, zu_m, zv_m)
            self.log_trocas.append(("2A", passo, idx_m, -1, zu_m, zv_m))
            exigir(self.hist_global[14] == 0 and self.hist_global[15] == 0, "REPROVADO_M05_INTEGRIDADE")
            trocas_2a += 1

        est = self.avaliar_carteira_oficial()
        exigir(est["pares_14"] == 0 and est["pares_15"] == 0, "REPROVADO_M05_INTEGRIDADE")
        exigir(abs(est["ss_obs"]) <= pm["ss_min"] + 1e-12, f"REPROVADO_M04_POS_2A: SS_obs={est['ss_obs']}")
        return {
            "tempo_2a_s": round(time.perf_counter() - t0, 4),
            "trocas_2a": trocas_2a,
            "estado_pos_2a": est,
        }

    def executar_fase2_refinamento_ciclo2(
        self,
        *,
        semente: int,
        max_tentativas_2b: int = 8_000,
        max_verif_exatas_2b: int = 400,
        max_tentativas_2c: int = 8_000,
        max_verif_exatas_2c: int = 400,
        cv300_alvo_2b_pct: float = 0.50,
        piso_F_guardrail: float = 0.9650,
        bloco_snapshot_k: int = 50,
    ) -> Dict[str, Any]:
        validar_escala_p1(self.j_alvo, "executar_fase2_refinamento_ciclo2.j_alvo")
        validar_escala_p1(len(self.jogos), "executar_fase2_refinamento_ciclo2.len")
        exigir(not self.fase2c_encerrada_por_rollback, "FASE2C_BLOQUEADA_APOS_ROLLBACK")

        t0 = time.perf_counter()
        res_2a = self.executar_fase2a_equilibrio_ss0(semente=semente)
        rng = random.Random(int(semente) + 209713)
        j = len(self.jogos)
        masks = self.masks
        u_mat = self.u_mat
        todos_pares = _TODOS_PARES_Z

        # Estagio 2B (trocas acopladas comprimindo cv300 mantendo SS_obs=0 e pares_14=0)
        t_2b = time.perf_counter()
        tent_2b = 0
        verif_2b = 0
        trocas_2b = 0
        pares_baixos: List[Tuple[int, int]] = []
        pares_altos: List[Tuple[int, int]] = []

        while (
            tent_2b < max_tentativas_2b
            and verif_2b < max_verif_exatas_2b
            and self.cv300_atual_pct() > cv300_alvo_2b_pct
        ):
            if tent_2b % 80 == 0:
                pares_ord = sorted(todos_pares, key=lambda ab: (u_mat[ab[0]][ab[1]], ab))
                pares_baixos = pares_ord[:24]
                pares_altos = pares_ord[-24:]
            tent_2b += 1
            if (tent_2b & 1) == 0:
                a, b = pares_baixos[rng.randrange(len(pares_baixos))]
                li = self.listas_por_z[a]
                idx_i = li[rng.randrange(len(li))]
                mi = masks[idx_i]
                if mi & _BITS_Z[b]:
                    continue
                zv = b
                jz_i = self.jogos_z[idx_i]
                row_v = u_mat[zv]
                melhor_zu = -1
                melhor_g = -10**9
                for xc in jz_i:
                    if xc == a:
                        continue
                    nm_i = (mi ^ _BITS_Z[xc]) | _BITS_Z[zv]
                    if nm_i in self.jogos_set or tem_consecutivas_acima_de_6(nm_i):
                        continue
                    row_u = u_mat[xc]
                    g = sum(row_u[x] - row_v[x] for x in jz_i if x != xc)
                    if g > melhor_g:
                        melhor_g = g
                        melhor_zu = xc
                if melhor_zu < 0:
                    continue
                zu = melhor_zu
            else:
                a, b = pares_altos[rng.randrange(len(pares_altos))]
                li = self.listas_por_z[a]
                idx_i = li[rng.randrange(len(li))]
                mi = masks[idx_i]
                if not (mi & _BITS_Z[b]):
                    continue
                zu = a if rng.randrange(2) == 0 else b
                jz_i = self.jogos_z[idx_i]
                row_u = u_mat[zu]
                melhor_zv = -1
                melhor_g = -10**9
                for zvc in range(_UNIVERSO):
                    if mi & _BITS_Z[zvc]:
                        continue
                    nm_i = (mi ^ _BITS_Z[zu]) | _BITS_Z[zvc]
                    if nm_i in self.jogos_set or tem_consecutivas_acima_de_6(nm_i):
                        continue
                    row_v = u_mat[zvc]
                    g = sum(row_u[x] - row_v[x] for x in jz_i if x != zu)
                    if g > melhor_g:
                        melhor_g = g
                        melhor_zv = zvc
                if melhor_zv < 0:
                    continue
                zv = melhor_zv

            bu, bv = _BITS_Z[zu], _BITS_Z[zv]
            nm_i = (mi ^ bu) | bv
            mi_kept = mi ^ bu
            lj = self.listas_por_z[zv]
            row_u, row_v = u_mat[zu], u_mat[zv]
            melhor_j = -1
            melhor_dss = 0
            for _ in range(16):
                cj = lj[rng.randrange(len(lj))]
                if cj == idx_i:
                    continue
                mj = masks[cj]
                if mj & bu:
                    continue
                nm_j = (mj ^ bv) | bu
                if nm_j == nm_i or nm_j in self.jogos_set or tem_consecutivas_acima_de_6(nm_j):
                    continue
                mj_kept = mj ^ bv
                only_i = mi_kept & ~mj_kept
                only_j = mj_kept & ~mi_kept
                dss = 0
                mt = only_i
                while mt:
                    lsb = mt & -mt
                    x = lsb.bit_length() - 1
                    dss += row_v[x] - row_u[x] + 1
                    mt ^= lsb
                mt = only_j
                while mt:
                    lsb = mt & -mt
                    y = lsb.bit_length() - 1
                    dss += row_u[y] - row_v[y] + 1
                    mt ^= lsb
                dss *= 2
                if dss < melhor_dss:
                    melhor_dss = dss
                    melhor_j = cj
            if melhor_j < 0:
                continue

            verif_2b += 1
            prev = self.prever_troca_acoplada_O1(idx_i, melhor_j, zu, zv)
            if not prev["valida"]:
                continue
            d_sp = prev["deltas_componentes"]["probabilidade_conjunta"]
            d_sd = prev["deltas_componentes"]["diversificacao_sobreposicao"]
            if (0.55 * d_sp + 0.45 * d_sd) < -2e-8:
                continue
            self.aplicar_troca_acoplada_confirmada("2B", tent_2b, idx_i, melhor_j, zu, zv)
            trocas_2b += 1

        dt_2b = time.perf_counter() - t_2b
        est_pos_2b = self.avaliar_carteira_oficial()

        # Estagio 2C com guarda-corpo preditivo O(1), validacao de fronteira e snapshot 30 itens
        t_2c = time.perf_counter()
        self.contadores_fase2c = {"tent_2c": 0, "verif_exatas_2c": 0, "trocas_2c": 0, "bloco_id": 0}
        self.motivo_encerramento_2c = "ORCAMENTO_CONCLUIDO"
        f_inicio_2c = float(est_pos_2b["funcao_objetivo_F"])
        regime_acima_piso = f_inicio_2c >= piso_F_guardrail
        snapshot_atual = self.capturar_snapshot_30_itens(rng)
        rollback_info = None
        top_p13: List[int] = []

        while (
            not self.fase2c_encerrada_por_rollback
            and self.contadores_fase2c["tent_2c"] < max_tentativas_2c
            and self.contadores_fase2c["verif_exatas_2c"] < max_verif_exatas_2c
        ):
            if self.contadores_fase2c["tent_2c"] % 120 == 0:
                top_p13 = sorted(range(j), key=lambda i: (self.pares13_jogo[i], rng.random()), reverse=True)[
                    : min(160, j)
                ]
            self.contadores_fase2c["tent_2c"] += 1
            idx_i = top_p13[rng.randrange(len(top_p13))]
            mi = masks[idx_i]
            jz_i = self.jogos_z[idx_i]
            zu = jz_i[rng.randrange(15)]
            bu = _BITS_Z[zu]
            fora_i = [z for z in range(_UNIVERSO) if not (mi & _BITS_Z[z])]
            row_u = u_mat[zu]
            melhor_zv = -1
            melhor_g = -10**9
            for zvc in rng.sample(fora_i, min(5, len(fora_i))):
                nm_i = (mi ^ bu) | _BITS_Z[zvc]
                if nm_i in self.jogos_set or tem_consecutivas_acima_de_6(nm_i):
                    continue
                row_v = u_mat[zvc]
                g = sum(row_u[x] - row_v[x] for x in jz_i if x != zu)
                if g > melhor_g:
                    melhor_g = g
                    melhor_zv = zvc
            if melhor_zv < 0:
                continue
            zv = melhor_zv
            bv = _BITS_Z[zv]
            nm_i = (mi ^ bu) | bv
            mi_kept = mi ^ bu
            lj = self.listas_por_z[zv]
            row_v = u_mat[zv]
            melhor_j = -1
            melhor_dab = 12
            for _ in range(16):
                cj = lj[rng.randrange(len(lj))]
                if cj == idx_i:
                    continue
                mj = masks[cj]
                if mj & bu:
                    continue
                nm_j = (mj ^ bv) | bu
                if nm_j == nm_i or nm_j in self.jogos_set or tem_consecutivas_acima_de_6(nm_j):
                    continue
                mj_kept = mj ^ bv
                only_i = mi_kept & ~mj_kept
                only_j = mj_kept & ~mi_kept
                dss = 0
                mt = only_i
                while mt:
                    lsb = mt & -mt
                    x = lsb.bit_length() - 1
                    dss += row_v[x] - row_u[x] + 1
                    mt ^= lsb
                mt = only_j
                while mt:
                    lsb = mt & -mt
                    y = lsb.bit_length() - 1
                    dss += row_u[y] - row_v[y] + 1
                    mt ^= lsb
                dss *= 2
                if dss < melhor_dab:
                    melhor_dab = dss
                    melhor_j = cj
            if melhor_j < 0:
                continue

            self.contadores_fase2c["verif_exatas_2c"] += 1
            prev = self.prever_troca_acoplada_O1(idx_i, melhor_j, zu, zv)
            if not prev["valida"]:
                continue

            f_prev = float(prev["F_previsto"])
            f_atual = float(prev["F_atual"])
            if regime_acima_piso and f_prev < piso_F_guardrail + 1e-12:
                continue
            if (not regime_acima_piso) and f_prev < f_atual:
                continue

            d_sp = prev["deltas_componentes"]["probabilidade_conjunta"]
            d_sd = prev["deltas_componentes"]["diversificacao_sobreposicao"]
            ganho_core = 0.55 * d_sp + 0.45 * d_sd
            if not (ganho_core > 1e-10 or (prev["d_h13"] < 0 and ganho_core >= -1e-11)):
                continue

            # Guarda adicional na zona de fronteira [piso, piso + 0.0001)
            na_fronteira = regime_acima_piso and (piso_F_guardrail <= f_prev < piso_F_guardrail + 0.0001)
            snap_fronteira = self.capturar_snapshot_30_itens(rng) if na_fronteira else None

            self.aplicar_troca_acoplada_confirmada(
                "2C", self.contadores_fase2c["tent_2c"], idx_i, melhor_j, zu, zv
            )
            self.contadores_fase2c["trocas_2c"] += 1

            if na_fronteira and snap_fronteira is not None:
                f_ofic = float(self.avaliar_carteira_oficial()["funcao_objetivo_F"])
                if abs(f_ofic - f_prev) > 1e-12 or f_ofic < piso_F_guardrail:
                    rollback_info = self.restaurar_snapshot_30_itens_e_encerrar_2c(
                        snap_fronteira, "FRONT_DIVERGENCIA_OU_PISO"
                    )
                    break

            if self.contadores_fase2c["trocas_2c"] % bloco_snapshot_k == 0:
                av_bloco = self.avaliar_carteira_oficial()
                f_bloco = float(av_bloco["funcao_objetivo_F"])
                violou_bloco = (
                    (regime_acima_piso and f_bloco < piso_F_guardrail)
                    or av_bloco["pares_14"] > 0
                    or abs(av_bloco["ss_obs"]) > 1e-12
                    or abs(f_bloco - f_prev) > 1e-12
                )
                if violou_bloco:
                    rollback_info = self.restaurar_snapshot_30_itens_e_encerrar_2c(
                        snapshot_atual, "AUDITORIA_BLOCO_50_TROCAS"
                    )
                    break
                self.contadores_fase2c["bloco_id"] += 1
                snapshot_atual = self.capturar_snapshot_30_itens(rng)

        dt_2c = time.perf_counter() - t_2c
        est_pos_2c = self.avaliar_carteira_oficial()
        return {
            "tempo_fase2_total_s": round(time.perf_counter() - t0, 4),
            "estagio_2a": res_2a,
            "estagio_2b": {
                "tempo_s": round(dt_2b, 4),
                "tentativas": tent_2b,
                "verif_exatas": verif_2b,
                "trocas_aceitas": trocas_2b,
                "estado_pos_2b": est_pos_2b,
            },
            "estagio_2c": {
                "tempo_s": round(dt_2c, 4),
                "contadores": dict(self.contadores_fase2c),
                "motivo_encerramento_2c": self.motivo_encerramento_2c,
                "fase2c_encerrada_por_rollback": self.fase2c_encerrada_por_rollback,
                "rollback_info": rollback_info,
                "estado_pos_2c": est_pos_2c,
            },
            "estado_pos_fase2": est_pos_2c,
        }
