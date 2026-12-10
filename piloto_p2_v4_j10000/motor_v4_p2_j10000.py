# -*- coding: utf-8 -*-
"""
MOTOR ISOLADO V4 (PORTAO P2-V4 - J = 10.000 E MODO DE PARIDADE J IN {250, 500})
===============================================================================
Escopo estritamente restrito a C:\\Users\\Luis Brun\\.gemini\\antigravity\\scratch\\piloto_p2_v4_j10000\\:
  - Modulo fisicamente independente de P1-V4 (zero imports de piloto_p1_v4 ou B2B LOTERIAS);
  - Trava dedicada de escala fail-closed:
      * modo="piloto"   -> exclusivamente J == 10.000;
      * modo="paridade" -> exclusivamente J in {250, 500};
      * qualquer outra escala ou tipo e rejeitado fail-closed em construtor, mutacao,
        carregamento de carteira e CLI;
  - Invariante universal V4: max_seq <= 4 (jogos_seq_ge_5 == 0) e zero duplicatas;
  - Invariante pares_14 == 0 desde o passo 1 e protecao ativa de cobertura M03 (t=1..4);
  - Inventario fechado em 5 categorias explicitas (44 atributos em vars(self)):
      1) transacional_canonico (28 atributos da Rev14 Secao 2.2.1 -> snapshot 30 itens);
      2) controle_seguranca_rev14 (6 flags de seguranca da Rev14);
      3) transacional_auxiliar (0 atributos - frozenset vazio por desenho);
      4) telemetria_monotonica (0 atributos - monitor externo MonitorExecucaoP2);
      5) constante_imutavel (10 constantes: 9 da Rev14 + modo_execucao);
  - Exatamente 9 operacoes de topo sob self._log_lock.acquire(blocking=False);
  - Auxiliares internos *_sem_trava sem reentrancia e sem chamada a operacoes de topo;
  - Snapshot canonico binario little-endian de 30 itens (SNAP_CICLO2_V4_V2) bit a bit
    identico a Rev14 e protocolo fail-closed de rollback em duas etapas (9/9);
  - Contagem exata de intersecoes pareadas via somador bit-sliced de 11 full-adders em
    inteiros Python puros (100% matematicamente identica a contagem direta);
  - MonitorExecucaoP2 externo a MotorV4P2 com tetos individuais nao transferiveis,
    teto por passagem (990 s), corte operacional global (3.510 s), amostragem discreta
    Win32 GetProcessMemoryInfo (alerta 1.536 MiB / corte 2.048 MiB) e checkpoints
    estritamente diagnosticos (sem retomada);
  - Zero instrucoes assert, zero __debug__, zero acesso a __doc__, zero leitura de
    sys.flags.optimize e zero imports fora da biblioteca padrao Python.
"""

from array import array
import bisect
import ctypes
from fractions import Fraction
import hashlib
import itertools
import json
import math
import os
from pathlib import Path
import random
import re
import struct
import sys
import threading
import time

VERSAO_MOTOR_P2_V4 = "4.0.0-p2-v4-isolado-j10000"
VERSAO_SERIALIZACAO_SNAPSHOT = "SNAP_CICLO2_V4_V2"
VERSAO_NORM_1E = "NORM_1E_V2_V4_REV1"

ESCALA_PILOTO_AUTORIZADA = 10_000
ESCALAS_PARIDADE_AUTORIZADAS = (250, 500)
MODOS_EXECUCAO_AUTORIZADOS = ("piloto", "paridade")

T_INIT_SUBPROC_S = 30.0
T_FASE1_S = 520.0
T_FASE2A_S = 50.0
T_FASE2B_S = 195.0
T_FASE2C_S = 195.0
T_PASSAGEM_S = 990.0
T_CORTE_OPERACIONAL_S = 3510.0
T_RESERVA_CUSTODIA_S = 90.0
T_GLOBAL_S = 3600.0

MEM_ALERTA_MIB = 1536.0
MEM_CORTE_MIB = 2048.0

_UNIVERSO = 25
_SORTEIO = 15
_MIN_PREMIO = 11
_ESPACO_SIMPLES = 3_268_760
_MOLDURA = frozenset({1, 2, 3, 4, 5, 6, 10, 11, 15, 16, 20, 21, 22, 23, 24, 25})
_MASK_25_BITS = (1 << _UNIVERSO) - 1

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

_TODOS_PARES_Z = tuple(
    (a, b) for a in range(_UNIVERSO) for b in range(a + 1, _UNIVERSO)
)
_COMB2_C = tuple(c * (c - 1) // 2 for c in range(16))

_RE_SHA256_HEX = re.compile(r"^[0-9a-f]{64}$")

CONFIGURACOES_V4_PERMITIDAS = ("ESTR_ESPECTRAL", "ESTR_GS_PURO", "ESTR_GS_HIBRIDA")

NORM_1E_SPEC_EXPECTED_BYTES = 1395
NORM_1E_SPEC_EXPECTED_SHA256 = "d892cfecd3eec19179d907bebda7d273cfbbb7547c3176d1d47da723a9bf458f"
CERT_NUCLEO_V4_EXPECTED_BYTES = 925
CERT_NUCLEO_V4_EXPECTED_SHA256 = "f3e75783e43574c27cc395732a6f7310ef53716bc1609ebfbe0f0a2be5bf4200"

QUADRAS_RARAS_20_V4 = (
    (2, 3, 4, 5),
    (21, 22, 23, 24),
    (3, 4, 5, 6),
    (20, 21, 22, 23),
    (4, 5, 6, 7),
    (19, 20, 21, 22),
    (5, 6, 7, 8),
    (18, 19, 20, 21),
    (7, 8, 9, 10),
    (16, 17, 18, 19),
    (8, 9, 10, 11),
    (15, 16, 17, 18),
    (9, 10, 11, 12),
    (14, 15, 16, 17),
    (10, 11, 12, 13),
    (13, 14, 15, 16),
    (11, 12, 13, 14),
    (12, 13, 14, 15),
    (6, 7, 8, 9),
    (17, 18, 19, 20),
)

# Inventario fechado de atributos de MotorV4P2 em 5 categorias mutuamente exclusivas
ATRIBUTOS_TRANSACIONAIS_CANONICOS_28 = frozenset(
    {
        "masks",
        "jogos",
        "jogos_z",
        "jogos_set",
        "u_z",
        "u_mat",
        "soma_u_ab_sq",
        "hist_global",
        "soma_inter",
        "soma_np2",
        "sig_dict",
        "perfis_sig",
        "perfis_lin",
        "perfis_col",
        "linhas_tot",
        "colunas_tot",
        "cov1",
        "cov2",
        "cov3",
        "cov4",
        "cov_unicos",
        "qtd_cov4_le_2",
        "pares14_jogo",
        "pares13_jogo",
        "tickets_por_z",
        "listas_por_z",
        "contadores_fase2c",
        "log_trocas",
    }
)

ATRIBUTOS_CONTROLE_SEGURANCA_6 = frozenset(
    {
        "jogo_saturacao_t",
        "fase2c_encerrada_por_rollback",
        "motivo_encerramento_2c",
        "estado_valido",
        "rollback_em_andamento",
        "rollback_falhou",
    }
)

ATRIBUTOS_TRANSACIONAIS_AUXILIARES = frozenset()
ATRIBUTOS_TELEMETRIA_MONOTONICA = frozenset()

ATRIBUTOS_CONSTANTES_IMUTAVEIS_10 = frozenset(
    {
        "j_alvo",
        "modo_execucao",
        "prefix_meta",
        "w_cov",
        "w_prob",
        "w_div",
        "w_dist",
        "w_cb",
        "w_est",
        "_log_lock",
    }
)

INVENTARIO_5_CATEGORIAS_MOTOR_P2 = {
    "transacional_canonico": tuple(sorted(ATRIBUTOS_TRANSACIONAIS_CANONICOS_28)),
    "controle_seguranca_rev14": tuple(sorted(ATRIBUTOS_CONTROLE_SEGURANCA_6)),
    "transacional_auxiliar": tuple(sorted(ATRIBUTOS_TRANSACIONAIS_AUXILIARES)),
    "telemetria_monotonica": tuple(sorted(ATRIBUTOS_TELEMETRIA_MONOTONICA)),
    "constante_imutavel": tuple(sorted(ATRIBUTOS_CONSTANTES_IMUTAVEIS_10)),
}

ATRIBUTOS_FECHADOS_44 = (
    ATRIBUTOS_TRANSACIONAIS_CANONICOS_28
    | ATRIBUTOS_CONTROLE_SEGURANCA_6
    | ATRIBUTOS_TRANSACIONAIS_AUXILIARES
    | ATRIBUTOS_TELEMETRIA_MONOTONICA
    | ATRIBUTOS_CONSTANTES_IMUTAVEIS_10
)

OPERACOES_TOPO_9 = (
    "aplicar_insercao_fase1",
    "aplicar_troca_aceita",
    "atualizar_contadores_ou_log",
    "capturar_snapshot",
    "executar_rollback",
    "auditar_estado_interno",
    "obter_metricas",
    "exportar_carteira",
    "persistir_carteira",
)


class ErroTravaLogConcorrencia(RuntimeError):
    pass


class ErroTimeoutOperacionalP2(RuntimeError):
    def __init__(self, msg, detalhes):
        super().__init__(msg)
        self.detalhes = dict(detalhes)


class ErroLimiteMemoriaP2(RuntimeError):
    def __init__(self, msg, detalhes):
        super().__init__(msg)
        self.detalhes = dict(detalhes)


def exigir(cond, msg):
    if not cond:
        raise RuntimeError(msg)


def validar_escala_p2_v4(j, modo, contexto):
    exigir(
        type(modo) is str and modo in MODOS_EXECUCAO_AUTORIZADOS,
        f"ESCALA_NAO_AUTORIZADA_P2_V4 ({contexto}): modo invalido {modo!r}; permitido {MODOS_EXECUCAO_AUTORIZADOS}.",
    )
    exigir(
        type(j) is int,
        f"ESCALA_NAO_AUTORIZADA_P2_V4 ({contexto}): tipo invalido {type(j).__name__} ({j!r}); permitido int estrito.",
    )
    if modo == "piloto":
        exigir(
            j == ESCALA_PILOTO_AUTORIZADA,
            f"ESCALA_NAO_AUTORIZADA_P2_V4 ({contexto}): modo=piloto exige estritamente J=={ESCALA_PILOTO_AUTORIZADA}, recebido {j}.",
        )
    else:
        exigir(
            j in ESCALAS_PARIDADE_AUTORIZADAS,
            f"ESCALA_NAO_AUTORIZADA_P2_V4 ({contexto}): modo=paridade exige estritamente J in {ESCALAS_PARIDADE_AUTORIZADAS}, recebido {j}.",
        )
    return j


def _normalizar_float_snapshot(x, contexto="snapshot"):
    exigir(
        isinstance(x, (int, float)) and not isinstance(x, bool),
        f"FLOAT_NAO_FINITO_NO_SNAPSHOT ({contexto}): tipo invalido",
    )
    fx = float(x)
    if not math.isfinite(fx):
        raise RuntimeError(f"FLOAT_NAO_FINITO_NO_SNAPSHOT ({contexto}): valor={x!r}")
    return 0.0 if fx == 0.0 else fx


def construir_norm_1e_spec_obj():
    return {
        "chave_desempate_direto": ["round(score,12)", "-suab", "tuple(-z for z in cand_z)"],
        "chave_desempate_norm": ["round(j_aux,12)", "-h_c[13]", "-suab", "tuple(-z for z in cand_z)"],
        "criterio_selecao": "estrito_maior_chave_gt_melhor_chave",
        "lote_vazio_excecao": "ABORTADO_SEM_CANDIDATO_N14_ZERO",
        "politica_nao_finito": "fail_closed_FLOAT_NAO_FINITO_NA_NORMALIZACAO_1E",
        "ramo_direto_arredondamento_casas": 12,
        "ramo_direto_condicao": "not cov_saturado or len(aval_livres) == 1 or k_new == 1",
        "ramo_direto_ordem_soma": "(((0.50*s_cov)+(0.20*sp))+(0.15*sd))+(0.15*s_dist)",
        "ramo_direto_pesos": {"s_cov": 0.5, "s_dist": 0.15, "sd": 0.15, "sp": 0.2},
        "ramo_norm_arredondamento_casas": 12,
        "ramo_norm_condicao": "cov_saturado and len(aval_livres) >= 2 and k_new >= 2",
        "ramo_norm_formulas": {
            "n_sd": "(sd-min_sd)/span_sd if span_sd>1e-15 else 1.0",
            "n_sp": "(sp-min_sp)/span_sp if span_sp>1e-15 else 1.0",
            "n_ss1": "(max_ss1-ss1)/span_ss1 if span_ss1>1e-12 else 1.0",
            "n_uab": "(max_uab-suab)/span_uab if span_uab>0 else 1.0",
        },
        "ramo_norm_limiares": {
            "span_sd_gt": 1e-15,
            "span_sp_gt": 1e-15,
            "span_ss1_gt": 1e-12,
            "span_uab_gt": 0,
        },
        "ramo_norm_ordem_soma": "(((0.45*n_sp)+(0.35*n_sd))+(0.15*n_uab))+(0.05*n_ss1)",
        "ramo_norm_pesos": {"n_sd": 0.35, "n_sp": 0.45, "n_ss1": 0.05, "n_uab": 0.15},
        "ramo_norm_valor_degenerado": 1.0,
        "tipo_numerico": "IEEE-754 binary64 (CPython float; suab e span_uab int promovidos na divisao)",
        "versao_norm_1e": VERSAO_NORM_1E,
    }


def validar_norm_1e_spec():
    obj = construir_norm_1e_spec_obj()
    payload = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    sha = hashlib.sha256(payload).hexdigest()
    exigir(
        len(payload) == NORM_1E_SPEC_EXPECTED_BYTES and sha == NORM_1E_SPEC_EXPECTED_SHA256,
        f"NORM_1E_SPEC_DIVERGENTE: bytes={len(payload)}, sha256={sha}",
    )
    return {
        "versao_norm_1e": VERSAO_NORM_1E,
        "len_payload_bytes": len(payload),
        "norm_1e_spec_sha256": sha,
    }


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


def _formatar_grandeza_memoria(n_bytes):
    n_int = int(n_bytes)
    return {
        "bytes": n_int,
        "MiB": n_int / 1_048_576.0,
        "MB_decimais": n_int / 1_000_000.0,
    }


def medir_memoria_processo_windows():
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
            return {
                "disponivel": False,
                "erro": f"GetProcessMemoryInfo falhou (err={ctypes.get_last_error()})",
            }
        return {
            "disponivel": True,
            "metodo": "Windows GetProcessMemoryInfo (PROCESS_MEMORY_COUNTERS_EX)",
            "PeakWorkingSetSize": _formatar_grandeza_memoria(pmc.PeakWorkingSetSize),
            "WorkingSetSize": _formatar_grandeza_memoria(pmc.WorkingSetSize),
            "PrivateUsage": _formatar_grandeza_memoria(pmc.PrivateUsage),
        }
    except Exception as exc:
        return {"disponivel": False, "erro": str(exc)}


class MonitorExecucaoP2:
    """
    Monitor operacional externo a MotorV4P2 (fora de vars(motor)):
      - Controla tetos individuais nao transferiveis por fase, teto da passagem (990 s)
        e teto de corte operacional global (3.510 s via orcamento restante recebido);
      - Executa amostragem discreta de memoria Win32 (alerta 1.536 MiB / corte 2.048 MiB);
      - Registra checkpoints exclusivamente diagnosticos (sem retomada de execucao).
    """

    def __init__(
        self,
        *,
        t_passagem_inicio=None,
        orcamento_global_restante_s=T_CORTE_OPERACIONAL_S,
        teto_passagem_s=T_PASSAGEM_S,
        tetos_fase=None,
        mem_alerta_mib=MEM_ALERTA_MIB,
        mem_corte_mib=MEM_CORTE_MIB,
    ):
        agora = time.perf_counter() if t_passagem_inicio is None else float(t_passagem_inicio)
        self.t_passagem_inicio = agora
        self.teto_passagem_s = float(teto_passagem_s)
        self.orcamento_global_restante_s = float(orcamento_global_restante_s)
        self.tetos_fase = dict(
            tetos_fase
            or {
                "init_subproc": T_INIT_SUBPROC_S,
                "fase1": T_FASE1_S,
                "fase2a": T_FASE2A_S,
                "fase2b": T_FASE2B_S,
                "fase2c": T_FASE2C_S,
            }
        )
        self.mem_alerta_mib = float(mem_alerta_mib)
        self.mem_corte_mib = float(mem_corte_mib)
        self.inicio_por_fase = {}
        self.duracao_por_fase_s = {}
        self.amostras_memoria = []
        self.alertas_memoria_1536_mib = []
        self.checkpoints_diagnosticos = []
        self.max_peak_ws_mib = 0.0
        self.max_private_mib = 0.0

    def iniciar_fase(self, nome_fase):
        agora = time.perf_counter()
        self.inicio_por_fase[nome_fase] = agora
        self.verificar_limites(nome_fase, f"inicio_{nome_fase}", amostra_memoria=False)

    def encerrar_fase(self, nome_fase, resumo_checkpoint=None):
        agora = time.perf_counter()
        t_ini = self.inicio_por_fase.get(nome_fase, agora)
        dt_fase = agora - t_ini
        self.duracao_por_fase_s[nome_fase] = round(dt_fase, 4)
        self.verificar_limites(nome_fase, f"fim_{nome_fase}", amostra_memoria=True)
        if resumo_checkpoint is not None:
            self.registrar_checkpoint(nome_fase, f"fim_{nome_fase}", resumo_checkpoint)

    def amostrar_memoria(self, nome_fase, evento):
        mem = medir_memoria_processo_windows()
        exigir(mem.get("disponivel") is True, f"WIN32_MEMORIA_INDISPONIVEL em {nome_fase}/{evento}: {mem}")
        peak_mib = float(mem["PeakWorkingSetSize"]["MiB"])
        ws_mib = float(mem["WorkingSetSize"]["MiB"])
        priv_mib = float(mem["PrivateUsage"]["MiB"])
        t_pass = round(time.perf_counter() - self.t_passagem_inicio, 4)
        if peak_mib > self.max_peak_ws_mib:
            self.max_peak_ws_mib = peak_mib
        if priv_mib > self.max_private_mib:
            self.max_private_mib = priv_mib
        reg = {
            "fase": nome_fase,
            "evento": evento,
            "t_passagem_s": t_pass,
            "PeakWorkingSetSize_MiB": round(peak_mib, 4),
            "WorkingSetSize_MiB": round(ws_mib, 4),
            "PrivateUsage_MiB": round(priv_mib, 4),
            "PeakWorkingSetSize_bytes": mem["PeakWorkingSetSize"]["bytes"],
            "PrivateUsage_bytes": mem["PrivateUsage"]["bytes"],
        }
        self.amostras_memoria.append(reg)
        if peak_mib >= self.mem_alerta_mib or priv_mib >= self.mem_alerta_mib:
            self.alertas_memoria_1536_mib.append(dict(reg))
        if peak_mib >= self.mem_corte_mib or priv_mib >= self.mem_corte_mib:
            raise ErroLimiteMemoriaP2(
                f"LIMITE_MEMORIA_EXCEDIDO em {nome_fase}/{evento}: peak={peak_mib:.2f} MiB, private={priv_mib:.2f} MiB >= {self.mem_corte_mib:.2f} MiB",
                {
                    "motivo_memoria": "LIMITE_MEMORIA_EXCEDIDO",
                    "fase": nome_fase,
                    "evento": evento,
                    "limite_corte_mib": self.mem_corte_mib,
                    "amostra_win32": reg,
                },
            )
        return reg

    def verificar_limites(self, nome_fase, evento, *, amostra_memoria=False):
        agora = time.perf_counter()
        dt_passagem = agora - self.t_passagem_inicio
        t_ini_f = self.inicio_por_fase.get(nome_fase, self.t_passagem_inicio)
        dt_fase = agora - t_ini_f
        teto_fase = self.tetos_fase.get(nome_fase)

        if amostra_memoria:
            self.amostrar_memoria(nome_fase, evento)

        if dt_passagem > self.orcamento_global_restante_s:
            raise ErroTimeoutOperacionalP2(
                f"TIMEOUT_CORTE_OPERACIONAL_GLOBAL em {nome_fase}/{evento}: dt_pass={dt_passagem:.3f}s > rest_global={self.orcamento_global_restante_s:.3f}s",
                {
                    "motivo_timeout": "T_CORTE_OPERACIONAL_3510S_EXCEDIDO",
                    "fase": nome_fase,
                    "evento": evento,
                    "decorrido_fase_s": round(dt_fase, 4),
                    "teto_fase_s": teto_fase,
                    "decorrido_passagem_s": round(dt_passagem, 4),
                    "teto_passagem_s": self.teto_passagem_s,
                    "orcamento_global_restante_s": round(self.orcamento_global_restante_s, 4),
                },
            )

        if dt_passagem > self.teto_passagem_s:
            raise ErroTimeoutOperacionalP2(
                f"TIMEOUT_PASSAGEM em {nome_fase}/{evento}: dt_pass={dt_passagem:.3f}s > teto_pass={self.teto_passagem_s:.3f}s",
                {
                    "motivo_timeout": "T_PASSAGEM_990S_EXCEDIDO",
                    "fase": nome_fase,
                    "evento": evento,
                    "decorrido_fase_s": round(dt_fase, 4),
                    "teto_fase_s": teto_fase,
                    "decorrido_passagem_s": round(dt_passagem, 4),
                    "teto_passagem_s": self.teto_passagem_s,
                    "orcamento_global_restante_s": round(self.orcamento_global_restante_s, 4),
                },
            )

        if teto_fase is not None and dt_fase > teto_fase:
            raise ErroTimeoutOperacionalP2(
                f"TIMEOUT_FASE_{nome_fase.upper()} em {evento}: dt_fase={dt_fase:.3f}s > teto_fase={teto_fase:.3f}s",
                {
                    "motivo_timeout": f"T_FASE_{nome_fase.upper()}_EXCEDIDO",
                    "fase": nome_fase,
                    "evento": evento,
                    "decorrido_fase_s": round(dt_fase, 4),
                    "teto_fase_s": teto_fase,
                    "decorrido_passagem_s": round(dt_passagem, 4),
                    "teto_passagem_s": self.teto_passagem_s,
                    "orcamento_global_restante_s": round(self.orcamento_global_restante_s, 4),
                },
            )

    def registrar_checkpoint(self, nome_fase, marco, resumo_dict):
        self.checkpoints_diagnosticos.append(
            {
                "somente_diagnostico_sem_retomada": True,
                "fase": nome_fase,
                "marco": marco,
                "t_passagem_s": round(time.perf_counter() - self.t_passagem_inicio, 4),
                "dados": dict(resumo_dict),
            }
        )

    def exportar_relatorio(self):
        return {
            "somente_diagnostico_sem_retomada": True,
            "tetos_configurados_s": {
                "teto_passagem_s": self.teto_passagem_s,
                "orcamento_global_restante_s": round(self.orcamento_global_restante_s, 4),
                "tetos_fase_s": dict(self.tetos_fase),
            },
            "duracao_observada_fases_s": dict(self.duracao_por_fase_s),
            "tempo_passagem_observado_s": round(time.perf_counter() - self.t_passagem_inicio, 4),
            "limites_memoria_mib": {
                "alerta_nao_bloqueante_mib": self.mem_alerta_mib,
                "corte_fail_closed_mib": self.mem_corte_mib,
            },
            "pico_memoria_observado_mib": {
                "max_PeakWorkingSetSize_MiB": round(self.max_peak_ws_mib, 4),
                "max_PrivateUsage_MiB": round(self.max_private_mib, 4),
            },
            "total_amostras_memoria": len(self.amostras_memoria),
            "alertas_memoria_1536_mib": list(self.alertas_memoria_1536_mib),
            "amostras_memoria": list(self.amostras_memoria),
            "checkpoints_diagnosticos": list(self.checkpoints_diagnosticos),
        }


def _construir_np2_simples_exato():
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


_NP2_SIMPLES_EXATO = _construir_np2_simples_exato()
_NP2_MAX_15_15 = _NP2_SIMPLES_EXATO[15]
_P1_EXATO = Fraction(_NP2_MAX_15_15, _ESPACO_SIMPLES)


def mascara_z(jg_z):
    m = 0
    bits = _BITS_Z
    for z in jg_z:
        m |= bits[z]
    return m


def tem_consecutivas_acima_de_4(mask):
    return (mask & (mask >> 1) & (mask >> 2) & (mask >> 3) & (mask >> 4)) != 0


def max_seq_corrida_direta(jg_ordenado):
    run = 1
    melhor = 1
    for i in range(1, len(jg_ordenado)):
        if jg_ordenado[i] == jg_ordenado[i - 1] + 1:
            run += 1
            if run > melhor:
                melhor = run
        else:
            run = 1
    return melhor


def _contar_intersecoes_bitsliced_15(cz, bitboard_z, mask_valid):
    """
    Somador paralelo exato de 15 bits (arvore Wallace de 11 full-adders) sobre planos
    de bits de comprimento k: computa exatamente h_c[0..15] e mascaras de sobreposicao
    13, 14 e 15 em O(k / word_bits) operacoes bitwise CPython, 100% identico ao laco direto.
    """
    x0 = bitboard_z[cz[0]]
    x1 = bitboard_z[cz[1]]
    x2 = bitboard_z[cz[2]]
    x3 = bitboard_z[cz[3]]
    x4 = bitboard_z[cz[4]]
    x5 = bitboard_z[cz[5]]
    x6 = bitboard_z[cz[6]]
    x7 = bitboard_z[cz[7]]
    x8 = bitboard_z[cz[8]]
    x9 = bitboard_z[cz[9]]
    x10 = bitboard_z[cz[10]]
    x11 = bitboard_z[cz[11]]
    x12 = bitboard_z[cz[12]]
    x13 = bitboard_z[cz[13]]
    x14 = bitboard_z[cz[14]]

    # Primeiro bloco de 7 bits (x0..x6) -> (a0, a1, a2)
    t1 = x0 ^ x1
    s1 = t1 ^ x2
    c1 = (x0 & x1) | (t1 & x2)

    t2 = x3 ^ x4
    s2 = t2 ^ x5
    c2 = (x3 & x4) | (t2 & x5)

    t3 = s1 ^ s2
    a0 = t3 ^ x6
    c3 = (s1 & s2) | (t3 & x6)

    t4 = c1 ^ c2
    a1 = t4 ^ c3
    a2 = (c1 & c2) | (t4 & c3)

    # Segundo bloco de 7 bits (x7..x13) -> (b0, b1, b2)
    t5 = x7 ^ x8
    s3 = t5 ^ x9
    c4 = (x7 & x8) | (t5 & x9)

    t6 = x10 ^ x11
    s4 = t6 ^ x12
    c5 = (x10 & x11) | (t6 & x12)

    t7 = s3 ^ s4
    b0 = t7 ^ x13
    c6 = (s3 & s4) | (t7 & x13)

    t8 = c4 ^ c5
    b1 = t8 ^ c6
    b2 = (c4 & c5) | (t8 & c6)

    # Soma final (a0,a1,a2) + (b0,b1,b2) + x14 -> (r0, r1, r2, r3)
    t9 = a0 ^ b0
    r0 = (t9 ^ x14) & mask_valid
    k1 = (a0 & b0) | (t9 & x14)

    t10 = a1 ^ b1
    r1 = (t10 ^ k1) & mask_valid
    k2 = (a1 & b1) | (t10 & k1)

    t11 = a2 ^ b2
    r2 = (t11 ^ k2) & mask_valid
    r3 = ((a2 & b2) | (t11 & k2)) & mask_valid

    nr0 = mask_valid ^ r0
    nr1 = mask_valid ^ r1
    nr2 = mask_valid ^ r2
    nr3 = mask_valid ^ r3

    lo0 = nr1 & nr0
    lo1 = nr1 & r0
    lo2 = r1 & nr0
    lo3 = r1 & r0

    hi1 = nr3 & r2
    hi2 = r3 & nr2
    hi3 = r3 & r2

    m13 = hi3 & lo1
    m14 = hi3 & lo2
    m15 = hi3 & lo3

    h_c = [
        0,
        0,
        0,
        0,
        0,
        (hi1 & lo1).bit_count(),
        (hi1 & lo2).bit_count(),
        (hi1 & lo3).bit_count(),
        (hi2 & lo0).bit_count(),
        (hi2 & lo1).bit_count(),
        (hi2 & lo2).bit_count(),
        (hi2 & lo3).bit_count(),
        (hi3 & lo0).bit_count(),
        m13.bit_count(),
        m14.bit_count(),
        m15.bit_count(),
    ]
    return h_c, m13, m14, m15


def grau_g14_v4(mask):
    """Calcula grau exato de B em G_14[V_4] via w(L, R) = 15 se L+R<=3 senao 8-(L+R)."""
    deg = 0
    absent = (~mask) & _MASK_25_BITS
    while absent:
        lsb = absent & -absent
        v = lsb.bit_length() - 1
        absent ^= lsb
        left = 0
        p = v - 1
        while p >= 0 and (mask & (1 << p)):
            left += 1
            p -= 1
        right = 0
        p = v + 1
        while p < 25 and (mask & (1 << p)):
            right += 1
            p += 1
        lr = left + right
        if lr <= 3:
            deg += 15
        else:
            deg += 8 - lr
    return deg


def pertence_nucleo_v4_le_128(mask):
    """Equivalencia exata V4^(<=128) = {B in V4 : z_bloq(B) >= 2}."""
    z_bloq = 0
    absent = (~mask) & _MASK_25_BITS
    while absent:
        lsb = absent & -absent
        v = lsb.bit_length() - 1
        absent ^= lsb
        left = 0
        p = v - 1
        while p >= 0 and (mask & (1 << p)):
            left += 1
            p -= 1
        right = 0
        p = v + 1
        while p < 25 and (mask & (1 << p)):
            right += 1
            p += 1
        if left + right >= 4:
            z_bloq += 1
            if z_bloq >= 2:
                return True
    return False


def pertence_dominio_estr(cand_z, mask, configuracao, residuo_r=0):
    if configuracao == "ESTR_ESPECTRAL":
        return pertence_nucleo_v4_le_128(mask)
    if configuracao in ("ESTR_GS_PURO", "ESTR_GS_HIBRIDA"):
        return ((sum(cand_z) + 15) % 25) == residuo_r
    raise RuntimeError(f"CONFIGURACAO_V4_INVALIDA: {configuracao!r}")


def construir_certificado_nucleo_v4():
    """Enumera todas as C(25,15)=3.268.760 mascaras por Gosper e gera o certificado do nucleo V4^(<=128)."""
    hist = {}
    total_v4 = 0
    nucleo = 0
    excl = 0
    soma_graus = 0
    g_min = 10**9
    g_max = -1
    g_max_nuc = -1

    mask = (1 << 15) - 1
    limit = 1 << 25
    while mask < limit:
        if (mask & (mask >> 1) & (mask >> 2) & (mask >> 3) & (mask >> 4)) == 0:
            total_v4 += 1
            d = grau_g14_v4(mask)
            hist[d] = hist.get(d, 0) + 1
            soma_graus += d
            if d < g_min:
                g_min = d
            if d > g_max:
                g_max = d
            if d <= 128:
                nucleo += 1
                if d > g_max_nuc:
                    g_max_nuc = d
            else:
                excl += 1
        c = mask & -mask
        r = mask + c
        mask = (((r ^ mask) >> 2) // c) | r

    hist_ord = [[int(k), int(hist[k])] for k in sorted(hist.keys()) if hist[k] > 0]
    cert_obj = {
        "arestas_E": soma_graus // 2,
        "d_cut_nucleo": 128,
        "grau_maximo_V4": g_max,
        "grau_maximo_nucleo_cota_induzida": g_max_nuc,
        "grau_minimo_V4": g_min,
        "histograma_graus_ordenado": hist_ord,
        "max_seq": 4,
        "qtd_graus_distintos_nao_nulos": len(hist_ord),
        "soma_graus_2E": soma_graus,
        "total_vertices_V4": total_v4,
        "universo": "C(25,15)",
        "vertices_excluidos_grau_ge_136": excl,
        "vertices_nucleo_d_le_128": nucleo,
    }
    raw = json.dumps(cert_obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    sha = hashlib.sha256(raw).hexdigest()
    exigir(
        len(raw) == CERT_NUCLEO_V4_EXPECTED_BYTES and sha == CERT_NUCLEO_V4_EXPECTED_SHA256,
        f"CERTIFICADO_NUCLEO_V4_DIVERGENTE: bytes={len(raw)}, sha256={sha}",
    )
    return {
        "cert_obj": cert_obj,
        "bytes": len(raw),
        "sha256_certificado": sha,
    }


def construir_vetor_canonico_v_dom(configuracao, residuo_r=0, *, materializar_lista=True):
    """
    Constroi o vetor canonico V_dom em ordem lexicografica estrita crescente
    percorrendo todas as 3.268.760 combinacoes de itertools.combinations(range(25), 15).
    """
    exigir(configuracao in CONFIGURACOES_V4_PERMITIDAS, f"CONFIGURACAO_INVALIDA: {configuracao!r}")
    exigir(type(residuo_r) is int and 0 <= residuo_r < 25, f"RESIDUO_R_INVALIDO: {residuo_r!r}")

    bits = _BITS_Z
    eh_espectral = configuracao == "ESTR_ESPECTRAL"
    v_dom = [] if materializar_lista else None
    n_d = 0
    buf_hash = bytearray() if not materializar_lista else None
    n_total = 0
    n_v4 = 0

    for cand_z in itertools.combinations(range(25), 15):
        n_total += 1
        mk = (
            bits[cand_z[0]] | bits[cand_z[1]] | bits[cand_z[2]] | bits[cand_z[3]] | bits[cand_z[4]]
            | bits[cand_z[5]] | bits[cand_z[6]] | bits[cand_z[7]] | bits[cand_z[8]] | bits[cand_z[9]]
            | bits[cand_z[10]] | bits[cand_z[11]] | bits[cand_z[12]] | bits[cand_z[13]] | bits[cand_z[14]]
        )
        if (mk & (mk >> 1) & (mk >> 2) & (mk >> 3) & (mk >> 4)) != 0:
            continue
        n_v4 += 1
        if eh_espectral:
            if not pertence_nucleo_v4_le_128(mk):
                continue
        else:
            if ((sum(cand_z) + 15) % 25) != residuo_r:
                continue
        n_d += 1
        if materializar_lista:
            v_dom.append((cand_z, mk))
        else:
            buf_hash.extend(cand_z)

    exigir(n_total == _ESPACO_SIMPLES, f"C_25_15_INVALIDO: {n_total}")
    exigir(n_v4 == 1_401_444, f"CARDINALIDADE_V4_INVALIDA: {n_v4}")

    h = hashlib.sha256()
    h.update(struct.pack("<I", n_d))
    if materializar_lista:
        for idx in range(n_d):
            cz = v_dom[idx][0]
            if idx > 0:
                exigir(v_dom[idx - 1][0] < cz, "V_DOM_NAO_ESTRITAMENTE_CRESCENTE")
            h.update(bytes(cz))
    else:
        h.update(buf_hash)

    return {
        "configuracao": configuracao,
        "residuo_r": residuo_r if not eh_espectral else None,
        "N_D": n_d,
        "sha256_v_dom": h.hexdigest(),
        "v_dom": v_dom,
    }


def extrair_assinatura_linha_coluna(jg):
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


def sha256_jogos_canonicos(jogos):
    ordenados = sorted(tuple(int(d) for d in jg) for jg in jogos)
    h = hashlib.sha256()
    for jg in ordenados:
        h.update(bytes(jg))
    return h.hexdigest()


def serializar_log_trocas_bytes(log_trocas, j_limite):
    """
    Serializacao binaria canonica deterministica #29 com validacao fail-closed de tipos exatos.
    Retorna bytes imutaveis log_prefixo_bytes_snap.
    """
    exigir(isinstance(log_trocas, (list, tuple)), "LOG_TROCAS_TIPO_INVALIDO")
    n = len(log_trocas)
    exigir(0 <= n < (1 << 32), "LOG_TROCAS_LEN_FORA_FAIXA")
    partes = [struct.pack("<I", n)]
    for pos, entrada in enumerate(log_trocas):
        exigir(type(entrada) is tuple and len(entrada) == 6, f"LOG_TROCAS_ENTRADA_INVALIDA pos={pos}")
        estagio, passo, idx_i, idx_j, zu, zv = entrada
        exigir(type(estagio) is str, f"LOG_TROCAS_ESTAGIO_NAO_STR pos={pos}")
        exigir(type(passo) is int, f"LOG_TROCAS_PASSO_NAO_INT_ESTRITO pos={pos}")
        exigir(type(idx_i) is int, f"LOG_TROCAS_IDX_I_NAO_INT_ESTRITO pos={pos}")
        exigir(type(idx_j) is int, f"LOG_TROCAS_IDX_J_NAO_INT_ESTRITO pos={pos}")
        exigir(type(zu) is int, f"LOG_TROCAS_ZU_NAO_INT_ESTRITO pos={pos}")
        exigir(type(zv) is int, f"LOG_TROCAS_ZV_NAO_INT_ESTRITO pos={pos}")
        try:
            est_b = estagio.encode("ascii", errors="strict")
        except UnicodeEncodeError as exc:
            raise RuntimeError(f"LOG_TROCAS_ESTAGIO_NAO_ASCII pos={pos}") from exc
        exigir(1 <= len(est_b) <= 255, f"LOG_TROCAS_ESTAGIO_LEN_INVALIDO pos={pos}")
        exigir(0 <= passo < (1 << 32), f"LOG_TROCAS_PASSO_FORA_FAIXA pos={pos}")
        exigir(0 <= idx_i <= j_limite - 1, f"LOG_TROCAS_IDX_I_FORA_FAIXA pos={pos}")
        exigir(-1 <= idx_j <= j_limite - 1, f"LOG_TROCAS_IDX_J_FORA_FAIXA pos={pos}")
        exigir(0 <= zu <= 24 and 0 <= zv <= 24, f"LOG_TROCAS_ZU_ZV_FORA_FAIXA pos={pos}")
        partes.append(struct.pack("<B", len(est_b)))
        partes.append(est_b)
        partes.append(struct.pack("<IiiBB", passo, idx_i, idx_j, zu, zv))
    return b"".join(partes)


def desserializar_log_trocas_bytes(raw_bytes, j_limite):
    """Desserializa independentemente log_prefixo_bytes_snap com validacao fail-closed."""
    exigir(type(raw_bytes) is bytes and len(raw_bytes) >= 4, "LOG_BYTES_INVALIDOS")
    (n,) = struct.unpack_from("<I", raw_bytes, 0)
    offset = 4
    total_len = len(raw_bytes)
    saida = []
    for pos in range(n):
        exigir(offset + 1 <= total_len, f"LOG_BYTES_TRUNCADO_LEN_EST pos={pos}")
        (est_len,) = struct.unpack_from("<B", raw_bytes, offset)
        offset += 1
        exigir(1 <= est_len <= 255 and offset + est_len + 14 <= total_len, f"LOG_BYTES_TRUNCADO_CORPO pos={pos}")
        est_b = raw_bytes[offset : offset + est_len]
        offset += est_len
        try:
            estagio = est_b.decode("ascii", errors="strict")
        except UnicodeDecodeError as exc:
            raise RuntimeError(f"LOG_BYTES_ESTAGIO_NAO_ASCII pos={pos}") from exc
        passo, idx_i, idx_j, zu, zv = struct.unpack_from("<IiiBB", raw_bytes, offset)
        offset += 14
        exigir(0 <= idx_i <= j_limite - 1, f"LOG_BYTES_IDX_I_FORA_FAIXA pos={pos}")
        exigir(-1 <= idx_j <= j_limite - 1, f"LOG_BYTES_IDX_J_FORA_FAIXA pos={pos}")
        exigir(0 <= zu <= 24 and 0 <= zv <= 24, f"LOG_BYTES_ZU_ZV_FORA_FAIXA pos={pos}")
        saida.append((estagio, int(passo), int(idx_i), int(idx_j), int(zu), int(zv)))
    exigir(offset == total_len, f"LOG_BYTES_SOBRA_NAO_CONSUMIDA offset={offset} total={total_len}")
    return saida


def sha256_log_trocas(log_trocas, j_limite=ESCALA_PILOTO_AUTORIZADA):
    raw = serializar_log_trocas_bytes(log_trocas, j_limite)
    return hashlib.sha256(raw).hexdigest()


def sha256_prng_state_forense(rng):
    """Hash exclusivamente forense de rng.getstate() coerente com MT19937 CPython 3.12.10."""
    st = rng.getstate()
    exigir(isinstance(st, tuple) and len(st) == 3, "PRNG_STATE_INVALIDO")
    ver, internal_state, gauss_next = st
    exigir(type(ver) is int and ver == 3, f"PRNG_VERSION_INVALIDA: {ver!r}")
    exigir(isinstance(internal_state, tuple) and len(internal_state) == 625, "PRNG_MT19937_LEN_INVALIDA")
    for k in range(624):
        wk = internal_state[k]
        exigir(type(wk) is int and 0 <= wk < (1 << 32), f"PRNG_WORD_FORA_FAIXA k={k}")
    w624 = internal_state[624]
    exigir(type(w624) is int and 0 <= w624 <= 624, f"PRNG_INDEX_FORA_FAIXA: {w624!r}")
    h = hashlib.sha256()
    h.update(struct.pack("<II", ver, len(internal_state)))
    h.update(struct.pack(f"<{len(internal_state)}I", *internal_state))
    if gauss_next is None:
        h.update(b"\x00")
    else:
        g_norm = _normalizar_float_snapshot(gauss_next, "prng_gauss_next")
        h.update(b"\x01" + struct.pack("<d", g_norm))
    return h.hexdigest()


def _array_u32_little_bytes(arr):
    if sys.byteorder == "little":
        return arr.tobytes()
    copia = array("I", arr)
    copia.byteswap()
    return copia.tobytes()


def _construir_prefix_meta_simples(j_max):
    metas = [None] * (j_max + 1)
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


def selecionar_candidato_etapa_1e(aval_livres, cov_saturado, k_new):
    """
    Executa exatamente a Etapa 1E (NORM_1E_V2_V4_REV1).
    Valida math.isfinite fail-closed antes de extremos e pontuacoes.
    """
    if len(aval_livres) == 0:
        raise RuntimeError("ABORTADO_SEM_CANDIDATO_N14_ZERO")

    for item in aval_livres:
        _cz, _cm, _hc, s_cov, sp, sd, s_dist, _suab, ss1 = item
        for val in (s_cov, sp, sd, s_dist, ss1):
            if not math.isfinite(val):
                raise RuntimeError("FLOAT_NAO_FINITO_NA_NORMALIZACAO_1E")

    if cov_saturado and len(aval_livres) >= 2 and k_new >= 2:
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
            j_aux = (((0.45 * n_sp) + (0.35 * n_sd)) + (0.15 * n_uab)) + (0.05 * n_ss1)
            if not math.isfinite(j_aux):
                raise RuntimeError("FLOAT_NAO_FINITO_NA_NORMALIZACAO_1E")
            chave = (round(j_aux, 12), -h_c[13], -suab, tuple(-z for z in cz))
            if melhor_chave is None or chave > melhor_chave:
                melhor_chave = chave
                melhor_item = item
        return melhor_item

    melhor_chave = None
    melhor_item = None
    for item in aval_livres:
        cz, _cm, _h_c, s_cov, sp, sd, s_dist, suab, _ss1 = item
        score = (((0.50 * s_cov) + (0.20 * sp)) + (0.15 * sd)) + (0.15 * s_dist)
        if not math.isfinite(score):
            raise RuntimeError("FLOAT_NAO_FINITO_NA_NORMALIZACAO_1E")
        chave = (round(score, 12), -suab, tuple(-z for z in cz))
        if melhor_chave is None or chave > melhor_chave:
            melhor_chave = chave
            melhor_item = item
    return melhor_item


def delta_ss_ab_2x2_geral(u_mat, old_zi, old_zj, new_zi, new_zj):
    """Formula geral exata de variacao de soma_u_ab_sq para troca acoplada 2-por-2."""
    d_pares = {}
    for jz, sgn in ((old_zi, -1), (old_zj, -1), (new_zi, 1), (new_zj, 1)):
        for p1 in range(15):
            a = jz[p1]
            for p2 in range(p1 + 1, 15):
                b = jz[p2]
                par = (a, b) if a < b else (b, a)
                d_pares[par] = d_pares.get(par, 0) + sgn
    total = 0
    for (a, b), du in d_pares.items():
        if du != 0:
            total += du * (2 * u_mat[a][b] + du)
    return total


def delta_ss_ab_2x2_reduzida(u_mat, mi_old, mj_old, zu1, zu2, zv1, zv2):
    """Formula fechada reduzida exata de delta_ss_ab_2x2 sobre A_i e A_j."""
    bu = _BITS_Z[zu1] | _BITS_Z[zu2]
    bv = _BITS_Z[zv1] | _BITS_Z[zv2]
    ki = mi_old ^ bu
    kj = mj_old ^ bv
    ai = ki & ~kj
    aj = kj & ~ki
    ru1, ru2 = u_mat[zu1], u_mat[zu2]
    rv1, rv2 = u_mat[zv1], u_mat[zv2]
    s = 0
    mt = ai
    while mt:
        lsb = mt & -mt
        x = lsb.bit_length() - 1
        s += rv1[x] + rv2[x] - ru1[x] - ru2[x] + 2
        mt ^= lsb
    mt = aj
    while mt:
        lsb = mt & -mt
        y = lsb.bit_length() - 1
        s += ru1[y] + ru2[y] - rv1[y] - rv2[y] + 2
        mt ^= lsb
    return 2 * s


class _MetaTravaEscalaP2V4(type):
    _CAMPOS_BLOQUEADOS = frozenset(
        {"ESCALA_PILOTO_AUTORIZADA", "ESCALAS_PARIDADE_AUTORIZADAS", "MODOS_EXECUCAO_AUTORIZADOS"}
    )

    def __setattr__(cls, name, value):
        if name in cls._CAMPOS_BLOQUEADOS:
            raise RuntimeError(f"ESCALA_NAO_AUTORIZADA_P2_V4: mutacao de {name} proibida")
        super().__setattr__(name, value)


class MotorV4P2(metaclass=_MetaTravaEscalaP2V4):
    """
    Motor V4 isolado (Portao P2-V4: modo='piloto' J==10.000; modo='paridade' J in {250, 500}).
    Inventario fechado de 44 atributos em 5 categorias explicitas e 9 operacoes de topo sob self._log_lock.
    """

    ESCALA_PILOTO_AUTORIZADA = ESCALA_PILOTO_AUTORIZADA
    ESCALAS_PARIDADE_AUTORIZADAS = ESCALAS_PARIDADE_AUTORIZADAS
    MODOS_EXECUCAO_AUTORIZADOS = MODOS_EXECUCAO_AUTORIZADOS

    def __init__(self, quantidade_jogos, *, modo="piloto"):
        j_ok = validar_escala_p2_v4(quantidade_jogos, modo, "MotorV4P2.__init__")

        # Categoria 5: 10 constantes imutaveis (9 da Rev14 + modo_execucao)
        object.__setattr__(self, "j_alvo", j_ok)
        object.__setattr__(self, "modo_execucao", modo)
        object.__setattr__(self, "prefix_meta", _construir_prefix_meta_simples(j_ok))
        object.__setattr__(self, "w_cov", _PESOS_OFICIAIS_ETAPA2["cobertura_combinatoria"])
        object.__setattr__(self, "w_prob", _PESOS_OFICIAIS_ETAPA2["probabilidade_conjunta"])
        object.__setattr__(self, "w_div", _PESOS_OFICIAIS_ETAPA2["diversificacao_sobreposicao"])
        object.__setattr__(self, "w_dist", _PESOS_OFICIAIS_ETAPA2["distribuicao_dezenas"])
        object.__setattr__(self, "w_cb", _PESOS_OFICIAIS_ETAPA2["custo_beneficio"])
        object.__setattr__(self, "w_est", _PESOS_OFICIAIS_ETAPA2["diversidade_estrutural"])
        object.__setattr__(self, "_log_lock", threading.Lock())

        # Categoria 1: 28 atributos transacionais canonicos revertidos pelo snapshot
        object.__setattr__(self, "masks", [])
        object.__setattr__(self, "jogos", [])
        object.__setattr__(self, "jogos_z", [])
        object.__setattr__(self, "jogos_set", set())
        object.__setattr__(self, "u_z", [0] * _UNIVERSO)
        object.__setattr__(self, "u_mat", [[0] * _UNIVERSO for _ in range(_UNIVERSO)])
        object.__setattr__(self, "soma_u_ab_sq", 0)
        object.__setattr__(self, "hist_global", [0] * 16)
        object.__setattr__(self, "soma_inter", 0)
        object.__setattr__(self, "soma_np2", 0)
        object.__setattr__(self, "sig_dict", {})
        object.__setattr__(self, "perfis_sig", [])
        object.__setattr__(self, "perfis_lin", [])
        object.__setattr__(self, "perfis_col", [])
        object.__setattr__(self, "linhas_tot", [0, 0, 0, 0, 0])
        object.__setattr__(self, "colunas_tot", [0, 0, 0, 0, 0])
        object.__setattr__(self, "cov1", array("I", [0]) * _TAM_COV1)
        object.__setattr__(self, "cov2", array("I", [0]) * _TAM_COV2)
        object.__setattr__(self, "cov3", array("I", [0]) * _TAM_COV3)
        object.__setattr__(self, "cov4", array("I", [0]) * _TAM_COV4)
        object.__setattr__(self, "cov_unicos", [0, 0, 0, 0, 0])
        object.__setattr__(self, "qtd_cov4_le_2", _TAM_COV4)
        object.__setattr__(self, "pares14_jogo", [])
        object.__setattr__(self, "pares13_jogo", [])
        object.__setattr__(self, "tickets_por_z", [set() for _ in range(_UNIVERSO)])
        object.__setattr__(self, "listas_por_z", [[] for _ in range(_UNIVERSO)])
        object.__setattr__(
            self,
            "contadores_fase2c",
            {"tent_2c": 0, "verif_exatas_2c": 0, "trocas_2c": 0, "bloco_id": 0},
        )
        object.__setattr__(self, "log_trocas", [])

        # Categoria 2: 6 metadados/flags de controle de seguranca Rev14
        object.__setattr__(self, "jogo_saturacao_t", {1: None, 2: None, 3: None, 4: None})
        object.__setattr__(self, "fase2c_encerrada_por_rollback", False)
        object.__setattr__(self, "motivo_encerramento_2c", "NAO_INICIADA")
        object.__setattr__(self, "estado_valido", True)
        object.__setattr__(self, "rollback_em_andamento", False)
        object.__setattr__(self, "rollback_falhou", False)

        # Categorias 3 (transacional_auxiliar) e 4 (telemetria_monotonica): 0 atributos em vars(self)
        self._verificar_inventario_atributos_sem_trava()

    def __setattr__(self, name, value):
        if name in ("ESCALA_PILOTO_AUTORIZADA", "ESCALAS_PARIDADE_AUTORIZADAS", "MODOS_EXECUCAO_AUTORIZADOS"):
            raise RuntimeError(f"ESCALA_NAO_AUTORIZADA_P2_V4: mutacao de {name} proibida")
        if name == "j_alvo":
            if "j_alvo" in self.__dict__:
                raise RuntimeError("ESCALA_NAO_AUTORIZADA_P2_V4: j_alvo imutavel apos __init__")
            validar_escala_p2_v4(value, self.__dict__.get("modo_execucao", "piloto"), "MotorV4P2.__setattr__.j_alvo")
        if name == "modo_execucao" and "modo_execucao" in self.__dict__:
            raise RuntimeError("ESCALA_NAO_AUTORIZADA_P2_V4: modo_execucao imutavel apos __init__")
        if name in ATRIBUTOS_CONSTANTES_IMUTAVEIS_10 and name in self.__dict__:
            raise RuntimeError(f"ATRIBUTO_CONSTANTE_IMUTAVEL: {name}")
        if name not in ATRIBUTOS_FECHADOS_44:
            raise RuntimeError(f"ATRIBUTO_FORA_INVENTARIO_5_CATEGORIAS: {name}")
        object.__setattr__(self, name, value)

    # =========================================================================
    # AUXILIARES INTERNOS (*_sem_trava): invocados EXCLUSIVAMENTE sob _log_lock
    # Proibido chamar operacoes de topo ou _log_lock.acquire
    # =========================================================================

    def _verificar_inventario_atributos_sem_trava(self):
        chaves = set(vars(self).keys())
        extras = sorted(chaves - ATRIBUTOS_FECHADOS_44)
        faltantes = sorted(ATRIBUTOS_FECHADOS_44 - chaves)
        exigir(
            len(extras) == 0 and len(faltantes) == 0 and len(chaves) == 44,
            f"INVENTARIO_5_CATEGORIAS_VIOLADO: qtd={len(chaves)}, extras={extras}, faltantes={faltantes}",
        )
        return True

    def _anexar_log_trocas_sem_trava(self, entrada):
        exigir(type(entrada) is tuple and len(entrada) == 6, "LOG_TROCAS_ENTRADA_INVALIDA")
        estagio, passo, idx_i, idx_j, zu, zv = entrada
        exigir(type(estagio) is str, "LOG_TROCAS_ESTAGIO_NAO_STR")
        est_b = estagio.encode("ascii", errors="strict")
        exigir(1 <= len(est_b) <= 255, "LOG_TROCAS_ESTAGIO_LEN_INVALIDO")
        exigir(type(passo) is int and 0 <= passo < (1 << 32), "LOG_TROCAS_PASSO_INVALIDO")
        exigir(type(idx_i) is int and 0 <= idx_i <= self.j_alvo - 1, "LOG_TROCAS_IDX_I_INVALIDO")
        exigir(type(idx_j) is int and -1 <= idx_j <= self.j_alvo - 1, "LOG_TROCAS_IDX_J_INVALIDO")
        exigir(type(zu) is int and 0 <= zu <= 24, "LOG_TROCAS_ZU_INVALIDO")
        exigir(type(zv) is int and 0 <= zv <= 24, "LOG_TROCAS_ZV_INVALIDO")
        self.log_trocas.append(entrada)

    def _atualizar_cov_jogo_sem_trava(self, jg_z, delta):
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

    def _contar_quadras_raras_sem_trava(self):
        c1, c2, c3, c4 = _C1, _C2, _C3, _C4
        cov4 = self.cov4
        out = {}
        for q in QUADRAS_RARAS_20_V4:
            a, b, c, d = q[0] - 1, q[1] - 1, q[2] - 1, q[3] - 1
            idx4 = c1[a] + c2[b] + c3[c] + c4[d]
            out[f"{q[0]:02d}-{q[1]:02d}-{q[2]:02d}-{q[3]:02d}"] = int(cov4[idx4])
        return out

    def _avaliar_estado_atual_sem_trava(self):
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
            cov_p2_frac = Fraction(0, 1)
            var_dep_frac = Fraction(k, 1) * _P1_EXATO * (1 - _P1_EXATO)
            s_div_frac = Fraction(1, 1)
            prop_ge_13_frac = Fraction(0, 1)
        else:
            pares_k = pm["pares_k"]
            s_prob = min(
                1.0,
                max(0.0, (pm["np2_max_f"] - (self.soma_np2 / _ESPACO_SIMPLES)) / pm["den_p2_f"]),
            )
            ex_med = max(0.0, (self.soma_inter - pm["s_i_min"]) / (pm["s_i_max"] - pm["s_i_min"]))
            pen_tab = pm["pen_tab"]
            soma_penal = sum(self.hist_global[c] * pen_tab[c] for c in range(5, 16) if self.hist_global[c])
            e_pico = soma_penal / pares_k
            s_div = min(1.0, max(0.0, 1.0 - (0.50 * ex_med + 0.50 * e_pico)))

            soma_p2_frac = Fraction(self.soma_np2, _ESPACO_SIMPLES)
            cov_p2_frac = soma_p2_frac - Fraction(pares_k, 1) * (_P1_EXATO * _P1_EXATO)
            cov_p2 = float(cov_p2_frac)
            var_ind_frac = Fraction(k, 1) * _P1_EXATO * (1 - _P1_EXATO)
            var_dep_frac = var_ind_frac + 2 * cov_p2_frac

            n_pares_f = Fraction(pares_k, 1)
            s_i_min_f = Fraction(pm["s_i_min"], 1)
            s_i_max_f = Fraction(pm["s_i_max"], 1)
            i_min_rac = s_i_min_f / n_pares_f
            ex_med_f = max(Fraction(0, 1), (Fraction(self.soma_inter, 1) - s_i_min_f) / (s_i_max_f - s_i_min_f))
            denom_pico_f = max(Fraction(1, 1), Fraction(15, 1) - i_min_rac)
            e_pico_f = sum(
                (Fraction(self.hist_global[c], 1) / n_pares_f)
                * ((max(Fraction(0, 1), Fraction(c, 1) - i_min_rac) / denom_pico_f) ** 2)
                for c in range(5, 16)
                if self.hist_global[c] > 0
            )
            s_div_frac = max(
                Fraction(0, 1),
                min(Fraction(1, 1), Fraction(1, 1) - Fraction(1, 2) * (ex_med_f + e_pico_f)),
            )
            pares_ge_13 = self.hist_global[13] + self.hist_global[14] + self.hist_global[15]
            prop_ge_13_frac = Fraction(pares_ge_13, pares_k)

        mu = pm["mu"]
        if k % 5 == 0:
            alvo_u = (3 * k) // 5
            ss_obs_int = sum((self.u_z[z] - alvo_u) ** 2 for z in range(_UNIVERSO))
            ss_obs = float(ss_obs_int)
        else:
            ss_obs_int = None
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

        soma_u_ab = 105 * k
        cv300_sq_frac = Fraction(300 * self.soma_u_ab_sq - soma_u_ab * soma_u_ab, 300 * soma_u_ab * soma_u_ab)
        cv300_pct = 100.0 * math.sqrt(float(cv300_sq_frac)) if cv300_sq_frac > 0 else 0.0

        k_max = max((c for c in range(16) if self.hist_global[c] > 0), default=0)
        return {
            "J": k,
            "funcao_objetivo_F": f_val,
            "funcao_objetivo_F_hex": float(f_val).hex(),
            "componentes": {
                "cobertura_combinatoria": s_cov,
                "probabilidade_conjunta": s_prob,
                "diversificacao_sobreposicao": s_div,
                "distribuicao_dezenas": s_dist,
                "custo_beneficio": s_cb,
                "diversidade_estrutural": s_div_est,
            },
            "ss_obs": ss_obs,
            "ss_obs_int": ss_obs_int,
            "cv300_quadrado_frac": f"{cv300_sq_frac.numerator}/{cv300_sq_frac.denominator}",
            "cv300_quadrado_float": float(cv300_sq_frac),
            "cv300_quadrado_hex": float(cv300_sq_frac).hex(),
            "cv300_pct": cv300_pct,
            "cv300_pct_hex": float(cv300_pct).hex(),
            "cov_p2": cov_p2,
            "cov_p2_frac": f"{cov_p2_frac.numerator}/{cov_p2_frac.denominator}",
            "cov_p2_hex": float(cov_p2_frac).hex(),
            "var_dep_frac": f"{var_dep_frac.numerator}/{var_dep_frac.denominator}",
            "var_dep_float": float(var_dep_frac),
            "var_dep_hex": float(var_dep_frac).hex(),
            "s_div_frac": f"{s_div_frac.numerator}/{s_div_frac.denominator}",
            "s_div_frac_float": float(s_div_frac),
            "s_div_frac_hex": float(s_div_frac).hex(),
            "prop_pares_ge_13_frac": f"{prop_ge_13_frac.numerator}/{prop_ge_13_frac.denominator}",
            "prop_pares_ge_13_float": float(prop_ge_13_frac),
            "prop_pares_ge_13_hex": float(prop_ge_13_frac).hex(),
            "k_max": k_max,
            "pares_13": self.hist_global[13],
            "pares_14": self.hist_global[14],
            "pares_15": self.hist_global[15],
            "pares_ge_13": self.hist_global[13] + self.hist_global[14] + self.hist_global[15],
            "assinaturas_distintas": len(self.sig_dict),
            "cobertura_unicos": {
                "1": self.cov_unicos[1],
                "2": self.cov_unicos[2],
                "3": self.cov_unicos[3],
                "4": self.cov_unicos[4],
            },
            "qtd_cov4_le_2": self.qtd_cov4_le_2,
            "quadras_raras_20": self._contar_quadras_raras_sem_trava(),
            "soma_u_d_sq": sum(u * u for u in self.u_z),
            "soma_u_ab_sq": self.soma_u_ab_sq,
            "soma_inter": self.soma_inter,
            "soma_np2": self.soma_np2,
            "hist_global": list(self.hist_global),
            "log_trocas_len": len(self.log_trocas),
            "contadores_fase2c": dict(self.contadores_fase2c),
            "jogo_saturacao_t": dict(self.jogo_saturacao_t),
            "fase2c_encerrada_por_rollback": self.fase2c_encerrada_por_rollback,
            "motivo_encerramento_2c": self.motivo_encerramento_2c,
        }

    def _chave_desempate_sha256_sem_trava(self, aval=None):
        av = self._avaliar_estado_atual_sem_trava() if aval is None else aval
        comp = av["componentes"]
        f_norm = _normalizar_float_snapshot(round(float(av["funcao_objetivo_F"]), 12), "chave_F")
        scov_norm = _normalizar_float_snapshot(round(float(comp["cobertura_combinatoria"]), 12), "chave_Scov")
        sprob_norm = _normalizar_float_snapshot(round(float(comp["probabilidade_conjunta"]), 12), "chave_Sprob")
        k_max_neg = -int(av["k_max"])
        exigir(-15 <= k_max_neg <= 0, f"CHAVE_KMAX_FORA_FAIXA: {k_max_neg}")
        ss_neg = _normalizar_float_snapshot(-float(round(float(av["ss_obs"]), 12)), "chave_SSobs")
        jogos_ord = sorted(self.jogos)
        n = len(jogos_ord)
        h = hashlib.sha256()
        h.update(struct.pack("<dddqd", f_norm, scov_norm, sprob_norm, k_max_neg, ss_neg))
        h.update(struct.pack("<I", n))
        buf_jg = bytearray()
        for jg in jogos_ord:
            for d in jg:
                nd = -int(d)
                exigir(-25 <= nd <= -1, f"CHAVE_DEZENA_FORA_FAIXA: {nd}")
                buf_jg.append(nd & 0xFF)
        h.update(buf_jg)
        return h.hexdigest()

    def _sha256_estado_completo_sem_trava(self, f_snapshot, prng_state_sha256, log_len, log_sha256, chave_sha256):
        exigir(_RE_SHA256_HEX.match(log_sha256) is not None, "LOG_SHA256_FORMATO_INVALIDO")
        exigir(_RE_SHA256_HEX.match(chave_sha256) is not None, "CHAVE_SHA256_FORMATO_INVALIDO")
        exigir(_RE_SHA256_HEX.match(prng_state_sha256) is not None, "PRNG_SHA256_FORMATO_INVALIDO")
        f_norm = _normalizar_float_snapshot(f_snapshot, "F_snapshot")
        exigir(0.0 <= f_norm <= 1.0, f"F_SNAPSHOT_FORA_0_1: {f_norm}")

        h = hashlib.sha256()
        # 1) #27 versao_serializacao_snapshot
        ver_b = VERSAO_SERIALIZACAO_SNAPSHOT.encode("ascii", errors="strict")
        h.update(struct.pack("<I", len(ver_b)))
        h.update(ver_b)

        n = len(self.masks)
        # 2) #1 masks
        h.update(struct.pack("<I", n))
        h.update(_array_u32_little_bytes(array("I", self.masks)))
        # 3) #2 jogos
        buf_j = bytearray()
        for jg in self.jogos:
            buf_j.extend(jg)
        h.update(buf_j)
        # 4) #3 jogos_z
        buf_jz = bytearray()
        for jz in self.jogos_z:
            buf_jz.extend(jz)
        h.update(buf_jz)
        # 5) #4 jogos_set
        h.update(struct.pack("<I", len(self.jogos_set)))
        h.update(_array_u32_little_bytes(array("I", sorted(self.jogos_set))))
        # 6) #5 u_z
        h.update(struct.pack("<25I", *self.u_z))
        # 7) #6 u_mat
        for row in self.u_mat:
            h.update(struct.pack("<25I", *row))
        # 8) #7 soma_u_ab_sq
        h.update(struct.pack("<Q", self.soma_u_ab_sq))
        # 9) #8 hist_global
        h.update(struct.pack("<16Q", *self.hist_global))
        # 10) #9 soma_inter
        h.update(struct.pack("<Q", self.soma_inter))
        # 11) #10 soma_np2
        exigir(self.soma_np2 >= 0, "SOMA_NP2_NEGATIVA")
        if self.soma_np2 == 0:
            h.update(struct.pack("<I", 1))
            h.update(b"\x00")
        else:
            nbytes = (self.soma_np2.bit_length() + 7) // 8
            h.update(struct.pack("<I", nbytes))
            h.update(self.soma_np2.to_bytes(nbytes, "little", signed=False))
        # 12) #11 sig_dict
        sigs_ord = sorted(self.sig_dict.items())
        h.update(struct.pack("<I", len(sigs_ord)))
        for (p, mo, fx), cnt in sigs_ord:
            h.update(struct.pack("<4I", p, mo, fx, cnt))
        # 13) #12 perfis_sig
        buf_sig = bytearray()
        pack_3h = struct.Struct("<3H").pack
        for p, mo, fx in self.perfis_sig:
            buf_sig.extend(pack_3h(p, mo, fx))
        h.update(buf_sig)
        # 14) #13 perfis_lin
        buf_lin = bytearray()
        for lin in self.perfis_lin:
            buf_lin.extend(lin)
        h.update(buf_lin)
        # 15) #14 perfis_col
        buf_col = bytearray()
        for col in self.perfis_col:
            buf_col.extend(col)
        h.update(buf_col)
        # 16) #15 linhas_tot
        h.update(struct.pack("<5I", *self.linhas_tot))
        # 17) #16 colunas_tot
        h.update(struct.pack("<5I", *self.colunas_tot))
        # 18..21) #17..#20 cov1..cov4
        h.update(_array_u32_little_bytes(self.cov1))
        h.update(_array_u32_little_bytes(self.cov2))
        h.update(_array_u32_little_bytes(self.cov3))
        h.update(_array_u32_little_bytes(self.cov4))
        # 22) #21 cov_unicos + qtd_cov4_le_2
        h.update(struct.pack("<5I", *self.cov_unicos))
        h.update(struct.pack("<I", self.qtd_cov4_le_2))
        # 23) #22 pares14_jogo
        h.update(_array_u32_little_bytes(array("I", self.pares14_jogo)))
        # 24) #23 pares13_jogo
        h.update(_array_u32_little_bytes(array("I", self.pares13_jogo)))
        # 25) #24 tickets_por_z
        for z in range(_UNIVERSO):
            s_ord = sorted(self.tickets_por_z[z])
            h.update(struct.pack("<I", len(s_ord)))
            h.update(_array_u32_little_bytes(array("I", s_ord)))
        # 26) #25 listas_por_z
        for z in range(_UNIVERSO):
            lst = self.listas_por_z[z]
            h.update(struct.pack("<I", len(lst)))
            h.update(_array_u32_little_bytes(array("I", lst)))
        # 27) #26 F_snapshot
        h.update(struct.pack("<d", f_norm))
        # 28) #28 contadores_fase2c
        h.update(
            struct.pack(
                "<4I",
                self.contadores_fase2c["tent_2c"],
                self.contadores_fase2c["verif_exatas_2c"],
                self.contadores_fase2c["trocas_2c"],
                self.contadores_fase2c["bloco_id"],
            )
        )
        # 29) #29 estado_log_trocas
        h.update(struct.pack("<I", log_len))
        h.update(log_sha256.encode("ascii", errors="strict"))
        # 30) #30 estado_desempate_e_prng_forense
        h.update(chave_sha256.encode("ascii", errors="strict"))
        h.update(prng_state_sha256.encode("ascii", errors="strict"))
        return h.hexdigest()

    def _recomputar_e_auditar_estado_interno_sem_trava(self):
        j = len(self.masks)
        erros = []
        if len(self.jogos) != j or len(self.jogos_z) != j or len(self.jogos_set) != j:
            erros.append("cardinalidade_jogos_ou_set")
        if set(self.masks) != self.jogos_set:
            erros.append("jogos_set_divergente")

        u_z_ref = [0] * _UNIVERSO
        u_mat_ref = [[0] * _UNIVERSO for _ in range(_UNIVERSO)]
        sig_ref = {}
        lin_ref = [0, 0, 0, 0, 0]
        col_ref = [0, 0, 0, 0, 0]
        cov1_r = array("I", [0]) * _TAM_COV1
        cov2_r = array("I", [0]) * _TAM_COV2
        cov3_r = array("I", [0]) * _TAM_COV3
        cov4_r = array("I", [0]) * _TAM_COV4
        tk_ref = [set() for _ in range(_UNIVERSO)]
        bb_z = [0] * _UNIVERSO
        c1, c2, c3, c4 = _C1, _C2, _C3, _C4

        for idx, mk in enumerate(self.masks):
            jz = tuple(z for z in range(_UNIVERSO) if mk & _BITS_Z[z])
            jg = tuple(z + 1 for z in jz)
            if len(jz) != 15 or jz != self.jogos_z[idx] or jg != self.jogos[idx]:
                erros.append(f"jogos_idx_{idx}")
                break
            if tem_consecutivas_acima_de_4(mk):
                erros.append(f"consecutivas_v4_idx_{idx}")
                break
            bit_idx = 1 << idx
            for i in range(15):
                zi = jz[i]
                u_z_ref[zi] += 1
                tk_ref[zi].add(idx)
                bb_z[zi] |= bit_idx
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
        mask_todos = (1 << j) - 1
        for i in range(j - 1):
            mask_gt_i = mask_todos ^ ((1 << (i + 1)) - 1)
            hc_i, m13_i, m14_i, _m15_i = _contar_intersecoes_bitsliced_15(self.jogos_z[i], bb_z, mask_gt_i)
            for c in range(5, 16):
                hist_ref[c] += hc_i[c]
            if m14_i:
                mt = m14_i
                while mt:
                    lsb = mt & -mt
                    k_idx = lsb.bit_length() - 1
                    p14_ref[i] += 1
                    p14_ref[k_idx] += 1
                    mt ^= lsb
            if m13_i:
                mt = m13_i
                while mt:
                    lsb = mt & -mt
                    k_idx = lsb.bit_length() - 1
                    p13_ref[i] += 1
                    p13_ref[k_idx] += 1
                    mt ^= lsb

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

    def _delta_cov_adicao_sem_trava(self, cand_z):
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

    def _simular_delta_cov_trocas_sem_trava(self, removidos, inseridos):
        """
        Simula exatamente a variacao de cobertura (t=1..4) para 1 ou 2 bilhetes substituidos.
        Retorna (du1, du2, du3, du4, perdeu_cobertura_existente).
        """
        c1, c2, c3, c4 = _C1, _C2, _C3, _C4
        d1 = {}
        d2 = {}
        d3 = {}
        d4 = {}

        for jz in removidos:
            for i in range(15):
                zi = jz[i]
                d1[zi] = d1.get(zi, 0) - 1
                c1i = c1[zi]
                for j2 in range(i + 1, 15):
                    zj = jz[j2]
                    idx2 = c1i + c2[zj]
                    d2[idx2] = d2.get(idx2, 0) - 1
                    for l3 in range(j2 + 1, 15):
                        zl = jz[l3]
                        idx3 = idx2 + c3[zl]
                        d3[idx3] = d3.get(idx3, 0) - 1
                        for r4 in range(l3 + 1, 15):
                            idx4 = idx3 + c4[jz[r4]]
                            d4[idx4] = d4.get(idx4, 0) - 1

        for jz in inseridos:
            for i in range(15):
                zi = jz[i]
                d1[zi] = d1.get(zi, 0) + 1
                c1i = c1[zi]
                for j2 in range(i + 1, 15):
                    zj = jz[j2]
                    idx2 = c1i + c2[zj]
                    d2[idx2] = d2.get(idx2, 0) + 1
                    for l3 in range(j2 + 1, 15):
                        zl = jz[l3]
                        idx3 = idx2 + c3[zl]
                        d3[idx3] = d3.get(idx3, 0) + 1
                        for r4 in range(l3 + 1, 15):
                            idx4 = idx3 + c4[jz[r4]]
                            d4[idx4] = d4.get(idx4, 0) + 1

        perdeu = False

        def contar(arr, dmap):
            nonlocal perdeu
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
                    perdeu = True
            return du

        du1 = contar(self.cov1, d1)
        du2 = contar(self.cov2, d2)
        du3 = contar(self.cov3, d3)
        du4 = contar(self.cov4, d4)
        return du1, du2, du3, du4, perdeu

    def _adicionar_jogo_sem_trava(self, cand_z, cand_mask, h_novo=None, mask_13_novo=None):
        validar_escala_p2_v4(self.j_alvo, self.modo_execucao, "_adicionar_jogo_sem_trava.j_alvo")
        exigir(1 <= len(self.jogos) + 1 <= self.j_alvo, "ESCALA_NAO_AUTORIZADA_P2_V4: CARTEIRA_EXCEDE_J_ALVO")
        exigir(len(cand_z) == 15 and cand_mask.bit_count() == 15, "BILHETE_CARDINALIDADE_INVALIDA")
        exigir(cand_z == tuple(sorted(set(cand_z))) and cand_z[0] >= 0 and cand_z[-1] <= 24, "BILHETE_DOMINIO_INVALIDO")
        exigir(mascara_z(cand_z) == cand_mask, "BILHETE_MASCARA_DIVERGENTE")
        exigir(cand_mask not in self.jogos_set, "DUPLICATA_REJEITADA_M01")
        exigir(not tem_consecutivas_acima_de_4(cand_mask), "CONSECUTIVAS_ACIMA_DE_4_REJEITADA_M02")

        idx_novo = len(self.jogos)
        if h_novo is None:
            h_novo = [0] * 16
            for om in self.masks:
                h_novo[(cand_mask & om).bit_count()] += 1
        p13_novo = h_novo[13]

        exigir(h_novo[14] == 0 and h_novo[15] == 0, "VIOLACAO_INVARIANTE_PARES_14_NA_INCLUSAO")

        if p13_novo > 0:
            if mask_13_novo is not None:
                mt = mask_13_novo
                while mt:
                    lsb = mt & -mt
                    k = lsb.bit_length() - 1
                    self.pares13_jogo[k] += 1
                    mt ^= lsb
            else:
                for k, om in enumerate(self.masks):
                    if (cand_mask & om).bit_count() == 13:
                        self.pares13_jogo[k] += 1
        self.pares14_jogo.append(0)
        self.pares13_jogo.append(p13_novo)

        cand = tuple(z + 1 for z in cand_z)
        self._atualizar_cov_jogo_sem_trava(cand_z, 1)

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

        exigir(self.hist_global[14] == 0 and self.hist_global[15] == 0, "POS_INCLUSAO_PARES_14_NAO_ZERO")

    def _substituir_bilhete_sem_trava(self, idx, new_z, new_mask, *, verificar_pares14=True):
        """Substitui um bilhete in-place (suporta 1-por-1 e 2-por-2 GS) mantendo todas as estruturas."""
        old_z = self.jogos_z[idx]
        old_mask = self.masks[idx]
        exigir(new_mask.bit_count() == 15, "BILHETE_NOVO_CARDINALIDADE_INVALIDA")
        exigir(new_mask not in self.jogos_set, "DUPLICATA_EM_SUBSTITUICAO_M01")
        exigir(not tem_consecutivas_acima_de_4(new_mask), "CONSECUTIVAS_ACIMA_DE_4_EM_SUBSTITUICAO_M02")

        new_jg = tuple(z + 1 for z in new_z)
        self._atualizar_cov_jogo_sem_trava(old_z, -1)
        self._atualizar_cov_jogo_sem_trava(new_z, 1)

        masks = self.masks
        np2_tab = _NP2_SIMPLES_EXATO
        hist = self.hist_global
        j = len(masks)
        xor_mask = old_mask ^ new_mask
        out_bits = old_mask & ~new_mask
        in_bits = new_mask & ~old_mask
        eh_1_por_1 = out_bits.bit_count() == 1

        p14_j = self.pares14_jogo
        p13_j = self.pares13_jogo
        d_inter_acc = 0
        d_np2_acc = 0
        d_p14_idx = 0
        d_p13_idx = 0

        if eh_1_por_1:
            for k in range(j):
                if k == idx:
                    continue
                mk = masks[k]
                t = mk & xor_mask
                if t == 0 or t == xor_mask:
                    continue
                ov_old = (old_mask & mk).bit_count()
                ov_new = (ov_old - 1) if t == out_bits else (ov_old + 1)
                hist[ov_old] -= 1
                hist[ov_new] += 1
                d_inter_acc += ov_new - ov_old
                d_np2_acc += np2_tab[ov_new] - np2_tab[ov_old]
                if ov_old == 14:
                    d_p14_idx -= 1
                    p14_j[k] -= 1
                elif ov_old == 13:
                    d_p13_idx -= 1
                    p13_j[k] -= 1
                if ov_new == 14:
                    d_p14_idx += 1
                    p14_j[k] += 1
                elif ov_new == 13:
                    d_p13_idx += 1
                    p13_j[k] += 1
        else:
            for k in range(j):
                if k == idx:
                    continue
                mk = masks[k]
                t = mk & xor_mask
                if t == 0 or t == xor_mask:
                    continue
                ov_old = (old_mask & mk).bit_count()
                ov_new = (new_mask & mk).bit_count()
                if ov_old == ov_new:
                    continue
                hist[ov_old] -= 1
                hist[ov_new] += 1
                d_inter_acc += ov_new - ov_old
                d_np2_acc += np2_tab[ov_new] - np2_tab[ov_old]
                if ov_old == 14:
                    d_p14_idx -= 1
                    p14_j[k] -= 1
                elif ov_old == 13:
                    d_p13_idx -= 1
                    p13_j[k] -= 1
                if ov_new == 14:
                    d_p14_idx += 1
                    p14_j[k] += 1
                elif ov_new == 13:
                    d_p13_idx += 1
                    p13_j[k] += 1

        self.soma_inter += d_inter_acc
        self.soma_np2 += d_np2_acc
        p14_j[idx] += d_p14_idx
        p13_j[idx] += d_p13_idx

        self.jogos_set.remove(old_mask)
        self.jogos_set.add(new_mask)
        self.jogos[idx] = new_jg
        self.jogos_z[idx] = new_z
        masks[idx] = new_mask

        outs = [z for z in old_z if not (new_mask & _BITS_Z[z])]
        ins = [z for z in new_z if not (old_mask & _BITS_Z[z])]
        for zu in outs:
            self.u_z[zu] -= 1
            self.tickets_por_z[zu].remove(idx)
            lst_u = self.listas_por_z[zu]
            pos_u = bisect.bisect_left(lst_u, idx)
            exigir(pos_u < len(lst_u) and lst_u[pos_u] == idx, "LISTAS_POR_Z_DESSINCRONIZADA_REM")
            del lst_u[pos_u]
        for zv in ins:
            self.u_z[zv] += 1
            self.tickets_por_z[zv].add(idx)
            bisect.insort(self.listas_por_z[zv], idx)

        u_mat = self.u_mat
        dsq = 0
        for p1 in range(15):
            a = old_z[p1]
            ra = u_mat[a]
            for p2 in range(p1 + 1, 15):
                b = old_z[p2]
                ov = ra[b]
                dsq += -2 * ov + 1
                nv = ov - 1
                ra[b] = nv
                u_mat[b][a] = nv
        for p1 in range(15):
            a = new_z[p1]
            ra = u_mat[a]
            for p2 in range(p1 + 1, 15):
                b = new_z[p2]
                ov = ra[b]
                dsq += 2 * ov + 1
                nv = ov + 1
                ra[b] = nv
                u_mat[b][a] = nv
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

        if verificar_pares14:
            exigir(self.hist_global[14] == 0 and self.hist_global[15] == 0, "POS_TROCA_PARES_14_NAO_ZERO")

    def _avaliar_troca_acoplada_exata_sem_trava(self, idx_i, idx_j, mi_new, mj_new, pen_tab):
        masks = self.masks
        mi_old = masks[idx_i]
        mj_old = masks[idx_j]
        xor_i = mi_old ^ mi_new
        xor_j = mj_old ^ mj_new
        xor_mask = xor_i | xor_j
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
        bu = mi_old & ~mi_new
        eh_1_por_1 = (xor_i == xor_j) and (bu.bit_count() == 1)

        if eh_1_por_1:
            for k in range(j_len):
                if k == idx_i or k == idx_j:
                    continue
                mk = masks[k]
                t = mk & xor_mask
                if t == 0 or t == xor_mask:
                    continue
                ovi_old = (mi_old & mk).bit_count()
                ovj_old = (mj_old & mk).bit_count()
                if t == bu:
                    ovi_new = ovi_old - 1
                    ovj_new = ovj_old + 1
                else:
                    ovi_new = ovi_old + 1
                    ovj_new = ovj_old - 1
                d_inter += (ovi_new - ovi_old) + (ovj_new - ovj_old)
                d_np2 += (np2_tab[ovi_new] - np2_tab[ovi_old]) + (np2_tab[ovj_new] - np2_tab[ovj_old])
                # Preservar ordem exata de soma float64 (ovi primeiro, depois ovj) para paridade 0-ULP
                d_pen += pen_tab[ovi_new] - pen_tab[ovi_old]
                d_pen += pen_tab[ovj_new] - pen_tab[ovj_old]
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
        else:
            for k in range(j_len):
                if k == idx_i or k == idx_j:
                    continue
                mk = masks[k]
                t = mk & xor_mask
                if t == 0 or (xor_i == xor_j and t == xor_mask):
                    continue
                ovi_old = (mi_old & mk).bit_count()
                ovi_new = (mi_new & mk).bit_count()
                ovj_old = (mj_old & mk).bit_count()
                ovj_new = (mj_new & mk).bit_count()
                if ovi_new != ovi_old:
                    d_inter += ovi_new - ovi_old
                    d_np2 += np2_tab[ovi_new] - np2_tab[ovi_old]
                    d_pen += pen_tab[ovi_new] - pen_tab[ovi_old]
                    if ovi_old == 14:
                        d_h14 -= 1
                    elif ovi_old == 13:
                        d_h13 -= 1
                    if ovi_new == 14:
                        d_h14 += 1
                    elif ovi_new == 13:
                        d_h13 += 1
                if ovj_new != ovj_old:
                    d_inter += ovj_new - ovj_old
                    d_np2 += np2_tab[ovj_new] - np2_tab[ovj_old]
                    d_pen += pen_tab[ovj_new] - pen_tab[ovj_old]
                    if ovj_old == 14:
                        d_h14 -= 1
                    elif ovj_old == 13:
                        d_h13 -= 1
                    if ovj_new == 14:
                        d_h14 += 1
                    elif ovj_new == 13:
                        d_h13 += 1

        return d_h14, d_h13, d_np2, d_pen, d_inter

    def _prever_troca_simples_O1_sem_trava(self, idx, new_z, new_mask):
        if idx < 0 or idx >= len(self.jogos):
            return {"valida": False, "motivo_rejeicao": "INDICE_INVALIDO"}
        old_z = self.jogos_z[idx]
        old_mask = self.masks[idx]
        if new_mask == old_mask or new_mask.bit_count() != 15:
            return {"valida": False, "motivo_rejeicao": "MASCARA_INVALIDA"}
        if new_mask in self.jogos_set:
            return {"valida": False, "motivo_rejeicao": "DUPLICATA"}
        if tem_consecutivas_acima_de_4(new_mask):
            return {"valida": False, "motivo_rejeicao": "CONSECUTIVAS_ACIMA_DE_4"}

        np2_tab = _NP2_SIMPLES_EXATO
        d_h14 = 0
        d_h13 = 0
        d_np2 = 0
        xor_m = old_mask ^ new_mask
        out_bits = old_mask & ~new_mask
        eh_1_por_1 = out_bits.bit_count() == 1
        for k, mk in enumerate(self.masks):
            if k == idx:
                continue
            t = mk & xor_m
            if t == 0 or t == xor_m:
                continue
            ovo = (old_mask & mk).bit_count()
            ovn = ((ovo - 1) if t == out_bits else (ovo + 1)) if eh_1_por_1 else (new_mask & mk).bit_count()
            if ovo != ovn:
                d_np2 += np2_tab[ovn] - np2_tab[ovo]
                if ovo == 14:
                    d_h14 -= 1
                elif ovo == 13:
                    d_h13 -= 1
                if ovn == 14:
                    d_h14 += 1
                elif ovn == 13:
                    d_h13 += 1
        if d_h14 != 0 or self.hist_global[14] + d_h14 > 0:
            return {"valida": False, "motivo_rejeicao": "VIOLACAO_INVARIANTE_PARES_14", "d_h14": d_h14}

        atalho_cov_ativo = (
            self.qtd_cov4_le_2 == 0
            and self.cov_unicos[1] == _TAM_COV1
            and self.cov_unicos[2] == _TAM_COV2
            and self.cov_unicos[3] == _TAM_COV3
            and self.cov_unicos[4] == _TAM_COV4
        )
        if not atalho_cov_ativo:
            du1, du2, du3, du4, perdeu = self._simular_delta_cov_trocas_sem_trava((old_z,), (new_z,))
            if perdeu or du1 < 0 or du2 < 0 or du3 < 0 or du4 < 0:
                return {
                    "valida": False,
                    "motivo_rejeicao": "VIOLACAO_COBERTURA_T1_A_T4",
                    "atalho_cov_O1_ativo": False,
                    "delta_cov_unicos": (du1, du2, du3, du4),
                }
        return {
            "valida": True,
            "atalho_cov_O1_ativo": atalho_cov_ativo,
            "d_h14": d_h14,
            "d_h13": d_h13,
            "d_np2": d_np2,
        }

    def _prever_troca_acoplada_O1_sem_trava(
        self,
        idx_i,
        idx_j,
        zu,
        zv,
        *,
        modo_gs=False,
        u_par=None,
        v_par=None,
        residuo_r=None,
        perturbar_F_teste=0.0,
    ):
        j = len(self.jogos)
        pm = self.prefix_meta[j]
        exigir(pm is not None, "prefix_meta ausente em _prever_troca_acoplada_O1_sem_trava")

        mu = pm["mu"]
        ss_obs = sum((self.u_z[z] - mu) ** 2 for z in range(_UNIVERSO))
        if abs(ss_obs) > 1e-12:
            return {"valida": False, "motivo_rejeicao": "PRECONDICAO_SS_OBS_NAO_ZERO"}

        if idx_i == idx_j:
            return {"valida": False, "motivo_rejeicao": "INDICES_IGUAIS"}

        mi_old = self.masks[idx_i]
        mj_old = self.masks[idx_j]
        old_zi = self.jogos_z[idx_i]
        old_zj = self.jogos_z[idx_j]

        if not modo_gs:
            if zu == zv:
                return {"valida": False, "motivo_rejeicao": "DEZENAS_IGUAIS"}
            bit_u = _BITS_Z[zu]
            bit_v = _BITS_Z[zv]
            if not (mi_old & bit_u) or (mi_old & bit_v) or not (mj_old & bit_v) or (mj_old & bit_u):
                return {"valida": False, "motivo_rejeicao": "TROCA_INCOMPATIVEL_COM_MASCARAS"}
            mi_new = (mi_old ^ bit_u) | bit_v
            mj_new = (mj_old ^ bit_v) | bit_u
            new_zi = tuple(sorted([*(z for z in old_zi if z != zu), zv]))
            new_zj = tuple(sorted([*(z for z in old_zj if z != zv), zu]))
        else:
            exigir(u_par is not None and v_par is not None, "GS_PARES_AUSENTES")
            zu1, zu2 = u_par
            zv1, zv2 = v_par
            if zu1 >= zu2 or zv1 >= zv2 or ({zu1, zu2} & {zv1, zv2}):
                return {"valida": False, "motivo_rejeicao": "GS_PARES_INVALIDOS"}
            bu = _BITS_Z[zu1] | _BITS_Z[zu2]
            bv = _BITS_Z[zv1] | _BITS_Z[zv2]
            if (mi_old & bu) != bu or (mi_old & bv) != 0 or (mj_old & bv) != bv or (mj_old & bu) != 0:
                return {"valida": False, "motivo_rejeicao": "TROCA_INCOMPATIVEL_COM_MASCARAS"}
            mi_new = (mi_old ^ bu) | bv
            mj_new = (mj_old ^ bv) | bu
            new_zi = tuple(sorted([*(z for z in old_zi if z != zu1 and z != zu2), zv1, zv2]))
            new_zj = tuple(sorted([*(z for z in old_zj if z != zv1 and z != zv2), zu1, zu2]))
            if residuo_r is not None:
                if ((sum(new_zi) + 15) % 25) != residuo_r or ((sum(new_zj) + 15) % 25) != residuo_r:
                    return {"valida": False, "motivo_rejeicao": "VIOLACAO_CLASSE_MODULAR_GS"}

        if mi_new.bit_count() != 15 or mj_new.bit_count() != 15:
            return {"valida": False, "motivo_rejeicao": "CARDINALIDADE_INVALIDA"}
        if mi_new == mj_new or mi_new in self.jogos_set or mj_new in self.jogos_set:
            return {"valida": False, "motivo_rejeicao": "DUPLICATA"}
        if tem_consecutivas_acima_de_4(mi_new) or tem_consecutivas_acima_de_4(mj_new):
            return {"valida": False, "motivo_rejeicao": "CONSECUTIVAS_ACIMA_DE_4"}

        pen_tab = pm["pen_tab"]
        d_h14, d_h13, d_np2, d_pen, d_inter = self._avaliar_troca_acoplada_exata_sem_trava(
            idx_i, idx_j, mi_new, mj_new, pen_tab
        )
        if d_h14 != 0 or self.hist_global[14] + d_h14 > 0:
            return {"valida": False, "motivo_rejeicao": "VIOLACAO_INVARIANTE_PARES_14", "d_h14": d_h14}

        atalho_cov_ativo = (
            self.qtd_cov4_le_2 == 0
            and self.cov_unicos[1] == _TAM_COV1
            and self.cov_unicos[2] == _TAM_COV2
            and self.cov_unicos[3] == _TAM_COV3
            and self.cov_unicos[4] == _TAM_COV4
        )
        if atalho_cov_ativo:
            du1, du2, du3, du4 = 0, 0, 0, 0
        else:
            du1, du2, du3, du4, perdeu = self._simular_delta_cov_trocas_sem_trava(
                (old_zi, old_zj), (new_zi, new_zj)
            )
            if perdeu or du1 < 0 or du2 < 0 or du3 < 0 or du4 < 0:
                return {
                    "valida": False,
                    "motivo_rejeicao": "VIOLACAO_COBERTURA_T1_A_T4",
                    "atalho_cov_O1_ativo": False,
                    "delta_cov_unicos": (du1, du2, du3, du4),
                }

        aval_atual = self._avaliar_estado_atual_sem_trava()
        comp_atual = aval_atual["componentes"]

        if atalho_cov_ativo:
            d_cov = 0.0
            d_cb = 0.0
        else:
            ef1_n = min(1.0, (self.cov_unicos[1] + du1) / pm["t1"])
            ef2_n = min(1.0, (self.cov_unicos[2] + du2) / pm["t2"])
            ef3_n = min(1.0, (self.cov_unicos[3] + du3) / pm["t3"])
            ef4_n = min(1.0, (self.cov_unicos[4] + du4) / pm["t4"])
            s_cov_novo = min(1.0, max(0.0, 0.15 * ef1_n + 0.35 * ef2_n + 0.35 * ef3_n + 0.15 * ef4_n))
            s_cb_novo = min(1.0, max(0.0, 0.65 * 1.0 + 0.35 * ef2_n))
            d_cov = s_cov_novo - comp_atual["cobertura_combinatoria"]
            d_cb = s_cb_novo - comp_atual["custo_beneficio"]

        s_prob_novo = min(
            1.0,
            max(0.0, (pm["np2_max_f"] - ((self.soma_np2 + d_np2) / _ESPACO_SIMPLES)) / pm["den_p2_f"]),
        )
        d_prob = s_prob_novo - comp_atual["probabilidade_conjunta"]

        d_div = -0.50 * (d_pen / pm["pares_k"])
        s_div_novo = min(1.0, max(0.0, comp_atual["diversificacao_sobreposicao"] + d_div))
        d_div = s_div_novo - comp_atual["diversificacao_sobreposicao"]
        d_dist = 0.0

        new_jgi = tuple(z + 1 for z in new_zi)
        new_jgj = tuple(z + 1 for z in new_zj)
        sig_i_old = self.perfis_sig[idx_i]
        sig_j_old = self.perfis_sig[idx_j]
        sig_i_new, _, _ = extrair_assinatura_linha_coluna(new_jgi)
        sig_j_new, _, _ = extrair_assinatura_linha_coluna(new_jgj)
        delta_cnt = {}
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

    def _avaliar_candidato_fase1_sem_trava(
        self, cz, cm, k_new, pm, cov_saturado, soma_pen_base, ss_base_mu, bitboard_z=None, mask_valid=0
    ):
        t1, t2, t3, t4 = pm["t1"], pm["t2"], pm["t3"], pm["t4"]
        if cov_saturado:
            s_cov = 1.0
        else:
            u1, u2, u3, u4 = self._delta_cov_adicao_sem_trava(cz)
            ef1 = min(1.0, u1 / t1) if t1 > 0 else 1.0
            ef2 = min(1.0, u2 / t2) if t2 > 0 else 1.0
            ef3 = min(1.0, u3 / t3) if t3 > 0 else 1.0
            ef4 = min(1.0, u4 / t4) if t4 > 0 else 1.0
            s_cov = 0.15 * ef1 + 0.35 * ef2 + 0.35 * ef3 + 0.15 * ef4

        np2_tab = _NP2_SIMPLES_EXATO
        comb2_c = _COMB2_C
        pen_tab = pm["pen_tab"]
        mask_13 = 0
        if k_new > 1:
            if bitboard_z is not None:
                h_c, mask_13, _m14, _m15 = _contar_intersecoes_bitsliced_15(cz, bitboard_z, mask_valid)
            else:
                h_c = [0] * 16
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
            h_c = [0] * 16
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
        return (cz, cm, h_c, s_cov, s_prob, s_div, s_dist, soma_uab_cand, ss_obs_cand), mask_13

    def _gerar_candidato_par_balanceado_sem_trava(self, rng_f1, pares_deficit, peso_u1, peso_u2):
        a, b = pares_deficit[rng_f1.randrange(len(pares_deficit))]
        bits = _BITS_Z
        u_z = self.u_z
        u_mat = self.u_mat

        mask = bits[a] | bits[b]
        escolhidos = [a, b]
        restantes = [z for z in range(_UNIVERSO) if z != a and z != b]
        row_a = u_mat[a]
        row_b = u_mat[b]
        soma_ab = [row_a[x] + row_b[x] for x in range(_UNIVERSO)]

        for _step in range(13):
            n_rest = len(restantes)
            melhor_pos = -1
            melhor_custo = 1e30
            if n_rest <= 5:
                cand_idxs = range(n_rest)
            else:
                cand_idxs = rng_f1.sample(range(n_rest), 5)
            for pos in cand_idxs:
                x = restantes[pos]
                nm = mask | bits[x]
                if tem_consecutivas_acima_de_4(nm):
                    continue
                custo = float(peso_u1 * u_z[x] + peso_u2 * soma_ab[x])
                if custo < melhor_custo:
                    melhor_custo = custo
                    melhor_pos = pos
            if melhor_pos < 0:
                for pos, x in enumerate(restantes):
                    nm = mask | bits[x]
                    if tem_consecutivas_acima_de_4(nm):
                        continue
                    custo = float(peso_u1 * u_z[x] + peso_u2 * soma_ab[x])
                    if custo < melhor_custo:
                        melhor_custo = custo
                        melhor_pos = pos
                if melhor_pos < 0:
                    return None
            x_esc = restantes.pop(melhor_pos)
            escolhidos.append(x_esc)
            mask |= bits[x_esc]
            row_x = u_mat[x_esc]
            for rem in restantes:
                soma_ab[rem] += row_x[rem]

        escolhidos.sort()
        return tuple(escolhidos), mask

    def _executar_passo_fase1_sem_trava(self, ctx):
        rng_f1 = ctx["rng_f1"]
        configuracao = ctx["configuracao"]
        residuo_r = ctx["residuo_r"]
        b_cand_total = ctx["b_cand_total"]
        telem = ctx["telemetria"]
        bitboard_z = ctx.get("bitboard_z")

        k_atual = len(self.jogos)
        k_new = k_atual + 1
        if bitboard_z is not None:
            exigir(ctx.get("bitboard_len") == k_atual, "BITBOARD_FASE1_DESSINCRONIZADO")
            mask_valid = (1 << k_atual) - 1
        else:
            mask_valid = 0

        b_cand = min(16, b_cand_total) if k_new == 1 else b_cand_total
        b_par_alvo = max(4, int(round(b_cand_total * 0.65)))
        pm = self.prefix_meta[k_new]
        exigir(pm is not None, f"prefix_meta[{k_new}] ausente")

        u_z = self.u_z
        u_mat = self.u_mat
        bits = _BITS_Z
        cands = []
        vistos_mask = set()

        pares_ord = sorted(_TODOS_PARES_Z, key=lambda ab: (u_mat[ab[0]][ab[1]], ab))
        pares_deficit = pares_ord[:36]

        # Etapa 1A
        tent_p = 0
        max_tent_p = 3 * b_par_alvo
        while len(cands) < min(b_par_alvo, b_cand) and tent_p < max_tent_p:
            tent_p += 1
            p1 = 0.25 if (tent_p & 1) == 1 else 0.70
            res_c = self._gerar_candidato_par_balanceado_sem_trava(rng_f1, pares_deficit, p1, 1.0)
            if res_c is None:
                telem["rejeitados_fase1"]["max_seq_ge_5"] += 1
                continue
            cz, cm = res_c
            if cm in self.jogos_set:
                telem["rejeitados_fase1"]["duplicata"] += 1
                continue
            if cm in vistos_mask:
                continue
            if tem_consecutivas_acima_de_4(cm):
                telem["rejeitados_fase1"]["max_seq_ge_5"] += 1
                continue
            if not pertence_dominio_estr(cz, cm, configuracao, residuo_r):
                telem["rejeitados_fase1"]["fora_dominio_D_estr"] += 1
                continue
            vistos_mask.add(cm)
            cands.append((cz, cm))

        # Etapa 1B
        min_u = min(u_z)
        pesos_base = [1.0 / (1.0 + (u_z[idx] - min_u) * 0.6) for idx in range(_UNIVERSO)]
        tent_local = 0
        max_tent_local = max(6 * b_cand, 32)
        while len(cands) < b_cand and tent_local < max_tent_local:
            tent_local += 1
            chaves = [rng_f1.random() ** (1.0 / pesos_base[idx]) for idx in range(_UNIVERSO)]
            top15 = sorted(range(_UNIVERSO), key=lambda i: (-chaves[i], i))[:15]
            top15.sort()
            cz = tuple(top15)
            cm = 0
            for z in cz:
                cm |= bits[z]
            if cm in self.jogos_set:
                telem["rejeitados_fase1"]["duplicata"] += 1
                continue
            if cm in vistos_mask:
                continue
            if tem_consecutivas_acima_de_4(cm):
                telem["rejeitados_fase1"]["max_seq_ge_5"] += 1
                continue
            if not pertence_dominio_estr(cz, cm, configuracao, residuo_r):
                telem["rejeitados_fase1"]["fora_dominio_D_estr"] += 1
                continue
            vistos_mask.add(cm)
            cands.append((cz, cm))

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

        # Etapa 1C
        aval_livres = []
        masks13_por_cm = {}
        for cz, cm in cands:
            telem["avaliados_fase1"] += 1
            item, m13_c = self._avaliar_candidato_fase1_sem_trava(
                cz, cm, k_new, pm, cov_saturado, soma_pen_base, ss_base_mu, bitboard_z, mask_valid
            )
            if item[2][14] == 0 and item[2][15] == 0:
                aval_livres.append(item)
                if bitboard_z is not None:
                    masks13_por_cm[cm] = m13_c
            else:
                telem["rejeitados_fase1"]["intersecao_14"] += 1

        # Etapa 1D: Fallbacks 1 -> 2 -> 3
        if not aval_livres:
            telem["fallbacks"]["fb1_acionamentos"] += 1
            for _t_fb1 in range(128):
                res_c = self._gerar_candidato_par_balanceado_sem_trava(rng_f1, pares_deficit, 0.50, 1.0)
                if res_c is None:
                    telem["rejeitados_fase1"]["max_seq_ge_5"] += 1
                    continue
                cz, cm = res_c
                if cm in self.jogos_set:
                    telem["rejeitados_fase1"]["duplicata"] += 1
                    continue
                if cm in vistos_mask:
                    continue
                if tem_consecutivas_acima_de_4(cm):
                    telem["rejeitados_fase1"]["max_seq_ge_5"] += 1
                    continue
                if not pertence_dominio_estr(cz, cm, configuracao, residuo_r):
                    telem["rejeitados_fase1"]["fora_dominio_D_estr"] += 1
                    continue
                vistos_mask.add(cm)
                telem["avaliados_fase1"] += 1
                item, m13_c = self._avaliar_candidato_fase1_sem_trava(
                    cz, cm, k_new, pm, cov_saturado, soma_pen_base, ss_base_mu, bitboard_z, mask_valid
                )
                if item[2][14] == 0 and item[2][15] == 0:
                    aval_livres.append(item)
                    if bitboard_z is not None:
                        masks13_por_cm[cm] = m13_c
                    if len(aval_livres) >= 4:
                        break
                else:
                    telem["rejeitados_fase1"]["intersecao_14"] += 1

        if not aval_livres:
            telem["fallbacks"]["fb2_acionamentos"] += 1
            for _t_fb2 in range(128):
                cz = tuple(sorted(rng_f1.sample(range(_UNIVERSO), 15)))
                cm = mascara_z(cz)
                if cm in self.jogos_set:
                    telem["rejeitados_fase1"]["duplicata"] += 1
                    continue
                if cm in vistos_mask:
                    continue
                if tem_consecutivas_acima_de_4(cm):
                    telem["rejeitados_fase1"]["max_seq_ge_5"] += 1
                    continue
                if not pertence_dominio_estr(cz, cm, configuracao, residuo_r):
                    telem["rejeitados_fase1"]["fora_dominio_D_estr"] += 1
                    continue
                vistos_mask.add(cm)
                telem["avaliados_fase1"] += 1
                item, m13_c = self._avaliar_candidato_fase1_sem_trava(
                    cz, cm, k_new, pm, cov_saturado, soma_pen_base, ss_base_mu, bitboard_z, mask_valid
                )
                if item[2][14] == 0 and item[2][15] == 0:
                    aval_livres.append(item)
                    if bitboard_z is not None:
                        masks13_por_cm[cm] = m13_c
                    break
                else:
                    telem["rejeitados_fase1"]["intersecao_14"] += 1

        if not aval_livres:
            telem["fallbacks"]["fb3_acionamentos"] += 1
            if ctx.get("v_dom_cache") is None:
                ctx["v_dom_cache"] = construir_vetor_canonico_v_dom(
                    configuracao, residuo_r, materializar_lista=True
                )
            v_dom_info = ctx["v_dom_cache"]
            v_dom = v_dom_info["v_dom"]
            n_d = v_dom_info["N_D"]
            start_idx = rng_f1.randrange(n_d)
            for offset in range(n_d):
                pos = (start_idx + offset) % n_d
                cz, cm = v_dom[pos]
                if cm in self.jogos_set:
                    continue
                if bitboard_z is not None and k_atual > 0:
                    hc_fb, m13_fb, m14_fb, m15_fb = _contar_intersecoes_bitsliced_15(cz, bitboard_z, mask_valid)
                    if m14_fb != 0 or m15_fb != 0:
                        telem["rejeitados_fase1"]["intersecao_14"] += 1
                        continue
                    telem["avaliados_fase1"] += 1
                    item, m13_c = self._avaliar_candidato_fase1_sem_trava(
                        cz, cm, k_new, pm, cov_saturado, soma_pen_base, ss_base_mu, bitboard_z, mask_valid
                    )
                    aval_livres.append(item)
                    masks13_por_cm[cm] = m13_c
                    break
                admissivel = True
                for om in self.masks:
                    if (cm & om).bit_count() >= 14:
                        admissivel = False
                        break
                if not admissivel:
                    telem["rejeitados_fase1"]["intersecao_14"] += 1
                    continue
                telem["avaliados_fase1"] += 1
                item, m13_c = self._avaliar_candidato_fase1_sem_trava(
                    cz, cm, k_new, pm, cov_saturado, soma_pen_base, ss_base_mu, bitboard_z, mask_valid
                )
                aval_livres.append(item)
                if bitboard_z is not None:
                    masks13_por_cm[cm] = m13_c
                break

        if not aval_livres:
            raise RuntimeError("ABORTADO_SEM_CANDIDATO_N14_ZERO")

        # Etapa 1E (NORM_1E_V2_V4_REV1)
        vencedor = selecionar_candidato_etapa_1e(aval_livres, cov_saturado, k_new)
        m13_venc = masks13_por_cm.get(vencedor[1]) if bitboard_z is not None else None
        self._adicionar_jogo_sem_trava(vencedor[0], vencedor[1], vencedor[2], mask_13_novo=m13_venc)
        if bitboard_z is not None:
            bit_novo = 1 << k_atual
            for z in vencedor[0]:
                bitboard_z[z] |= bit_novo
            ctx["bitboard_len"] = k_new
        return {"k_new": k_new, "n_aval_livres": len(aval_livres)}

    def _propor_passo_2a_sem_trava(self, rng_2a, *, modo_gs=False, residuo_r=0):
        j = len(self.jogos)
        pm = self.prefix_meta[j]
        mu = pm["mu"]
        ss_obs = sum((self.u_z[z] - mu) ** 2 for z in range(_UNIVERSO))
        if ss_obs <= pm["ss_min"] + 1e-12:
            return {"terminar": True, "motivo": "SS_OBS_ZERO"}

        exc_z = [z for z in range(_UNIVERSO) if self.u_z[z] > mu]
        def_z = [z for z in range(_UNIVERSO) if self.u_z[z] < mu]
        mask_exc = mascara_z(exc_z)
        mask_def = mascara_z(def_z)
        masks = self.masks
        vitimas = [i for i in range(j) if (masks[i] & mask_exc) and (~masks[i] & mask_def)]
        if len(vitimas) == 0:
            return {
                "terminar": True,
                "motivo": "SEM_VITIMAS_ELEGIVEIS_GS" if modo_gs else "SEM_VITIMAS_ELEGIVEIS",
            }
        r_vals = {i: rng_2a.random() for i in vitimas}
        vitimas.sort(key=lambda i: (-self.pares13_jogo[i], -r_vals[i], i))
        vitimas = vitimas[:100]

        melhor_mov = None
        melhor_sc = None
        u_mat = self.u_mat

        if not modo_gs:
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
                    row_u = u_mat[zu]
                    for zv in ins:
                        bv = _BITS_Z[zv]
                        nm = (old_mask ^ bu) | bv
                        if nm in self.jogos_set or tem_consecutivas_acima_de_4(nm):
                            continue
                        new_z = tuple(sorted([*(z for z in old_z if z != zu), zv]))
                        prev = self._prever_troca_simples_O1_sem_trava(idx, new_z, nm)
                        if not prev["valida"]:
                            continue
                        row_v = u_mat[zv]
                        d_ss_ab = 0
                        for x in old_z:
                            if x != zu:
                                d_ss_ab += 2 * (row_v[x] - row_u[x] + 1)
                        sc = (-d_ss_ab, -prev["d_np2"], -prev["d_h13"], -idx, -zu, -zv)
                        if melhor_sc is None or sc > melhor_sc:
                            melhor_sc = sc
                            melhor_mov = (idx, zu, zv, new_z, nm)
                if melhor_mov is not None:
                    break
            if melhor_mov is None:
                return {"terminar": True, "motivo": "SEM_MOVIMENTO_VALIDO_2A"}
            return {"terminar": False, "mov": melhor_mov}

        for idx in vitimas:
            old_z = self.jogos_z[idx]
            old_mask = masks[idx]
            fora_i = [z for z in range(_UNIVERSO) if not (old_mask & _BITS_Z[z])]
            pares_fora_por_mod = {}
            for p1 in range(len(fora_i)):
                zv1 = fora_i[p1]
                for p2 in range(p1 + 1, len(fora_i)):
                    zv2 = fora_i[p2]
                    sm = (zv1 + zv2) % 25
                    pares_fora_por_mod.setdefault(sm, []).append((zv1, zv2))

            for p1 in range(15):
                zu1 = old_z[p1]
                for p2 in range(p1 + 1, 15):
                    zu2 = old_z[p2]
                    s_mod = (zu1 + zu2) % 25
                    cands_v = pares_fora_por_mod.get(s_mod)
                    if not cands_v:
                        continue
                    bu = _BITS_Z[zu1] | _BITS_Z[zu2]
                    for zv1, zv2 in cands_v:
                        d_ss_1 = 2 * (self.u_z[zv1] + self.u_z[zv2] - self.u_z[zu1] - self.u_z[zu2]) + 4
                        if d_ss_1 >= 0:
                            continue
                        bv = _BITS_Z[zv1] | _BITS_Z[zv2]
                        nm = (old_mask ^ bu) | bv
                        if nm in self.jogos_set or tem_consecutivas_acima_de_4(nm):
                            continue
                        new_z = tuple(sorted([*(z for z in old_z if z != zu1 and z != zu2), zv1, zv2]))
                        if ((sum(new_z) + 15) % 25) != residuo_r:
                            continue
                        prev = self._prever_troca_simples_O1_sem_trava(idx, new_z, nm)
                        if not prev["valida"]:
                            continue
                        d_pares = {}
                        for jz_s, sgn in ((old_z, -1), (new_z, 1)):
                            for a_i in range(15):
                                a = jz_s[a_i]
                                for b_i in range(a_i + 1, 15):
                                    b = jz_s[b_i]
                                    par = (a, b) if a < b else (b, a)
                                    d_pares[par] = d_pares.get(par, 0) + sgn
                        d_ss_ab = 0
                        for (a, b), du in d_pares.items():
                            if du != 0:
                                d_ss_ab += du * (2 * u_mat[a][b] + du)
                        sc = (-d_ss_1, -d_ss_ab, -prev["d_np2"], -prev["d_h13"], -idx, -zu1, -zu2, -zv1, -zv2)
                        if melhor_sc is None or sc > melhor_sc:
                            melhor_sc = sc
                            melhor_mov = (idx, (zu1, zu2), (zv1, zv2), new_z, nm)
            if melhor_mov is not None:
                break

        if melhor_mov is None:
            return {"terminar": True, "motivo": "SEM_MOVIMENTO_VALIDO_GS"}
        return {"terminar": False, "mov": melhor_mov}

    def _propor_tentativa_2b_sem_trava(self, ctx, rng_2bc, *, modo_gs=False, residuo_r=0):
        masks = self.masks
        u_mat = self.u_mat
        j = len(masks)

        if not modo_gs:
            tent_antes = ctx["tent_2b"]
            if tent_antes % 80 == 0:
                pares_ord = sorted(_TODOS_PARES_Z, key=lambda ab: (u_mat[ab[0]][ab[1]], ab))
                ctx["pares_baixos"] = pares_ord[:24]
                ctx["pares_altos"] = pares_ord[-24:]
            ctx["tent_2b"] = tent_antes + 1
            tent_2b = ctx["tent_2b"]

            if (tent_2b & 1) == 0:
                pares_baixos = ctx["pares_baixos"]
                if len(pares_baixos) == 0:
                    return {"descarte": "LISTA_PARES_BAIXOS_VAZIA"}
                a, b = pares_baixos[rng_2bc.randrange(len(pares_baixos))]
                li = self.listas_por_z[a]
                if len(li) == 0:
                    return {"descarte": "LISTA_LI_VAZIA_2B"}
                idx_i = li[rng_2bc.randrange(len(li))]
                mi = masks[idx_i]
                if mi & _BITS_Z[b]:
                    return {"descarte": "PAR_JA_PRESENTE_EM_I"}
                zv = b
                jz_i = self.jogos_z[idx_i]
                row_v = u_mat[zv]
                melhor_zu = -1
                melhor_g = -10**9
                for xc in jz_i:
                    if xc == a:
                        continue
                    nm_i = (mi ^ _BITS_Z[xc]) | _BITS_Z[zv]
                    if nm_i in self.jogos_set or tem_consecutivas_acima_de_4(nm_i):
                        continue
                    row_u = u_mat[xc]
                    g = sum(row_u[x] - row_v[x] for x in jz_i if x != xc)
                    if g > melhor_g:
                        melhor_g = g
                        melhor_zu = xc
                if melhor_zu < 0:
                    return {"descarte": "SEM_ZU_VALIDO_2B"}
                zu = melhor_zu
            else:
                pares_altos = ctx["pares_altos"]
                if len(pares_altos) == 0:
                    return {"descarte": "LISTA_PARES_ALTOS_VAZIA"}
                a, b = pares_altos[rng_2bc.randrange(len(pares_altos))]
                li = self.listas_por_z[a]
                if len(li) == 0:
                    return {"descarte": "LISTA_LI_VAZIA_2B"}
                idx_i = li[rng_2bc.randrange(len(li))]
                mi = masks[idx_i]
                if not (mi & _BITS_Z[b]):
                    return {"descarte": "PAR_AUSENTE_EM_I"}
                zu = a if rng_2bc.randrange(2) == 0 else b
                jz_i = self.jogos_z[idx_i]
                row_u = u_mat[zu]
                melhor_zv = -1
                melhor_g = -10**9
                for zvc in range(_UNIVERSO):
                    if mi & _BITS_Z[zvc]:
                        continue
                    nm_i = (mi ^ _BITS_Z[zu]) | _BITS_Z[zvc]
                    if nm_i in self.jogos_set or tem_consecutivas_acima_de_4(nm_i):
                        continue
                    row_v = u_mat[zvc]
                    g = sum(row_u[x] - row_v[x] for x in jz_i if x != zu)
                    if g > melhor_g:
                        melhor_g = g
                        melhor_zv = zvc
                if melhor_zv < 0:
                    return {"descarte": "SEM_ZV_VALIDO_2B"}
                zv = melhor_zv

            bu, bv = _BITS_Z[zu], _BITS_Z[zv]
            nm_i = (mi ^ bu) | bv
            mi_kept = mi ^ bu
            lj = self.listas_por_z[zv]
            if len(lj) == 0:
                return {"descarte": "LISTA_LJ_VAZIA_2B"}
            row_u, row_v = u_mat[zu], u_mat[zv]
            melhor_j = -1
            melhor_delta_ss_ab = 0
            for _ in range(16):
                cj = lj[rng_2bc.randrange(len(lj))]
                if cj == idx_i:
                    continue
                mj = masks[cj]
                if not (mj & bv) or (mj & bu):
                    continue
                nm_j = (mj ^ bv) | bu
                if nm_j.bit_count() != 15 or nm_j == nm_i or nm_j in self.jogos_set or tem_consecutivas_acima_de_4(nm_j):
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
                delta_ss_ab = 2 * dss
                if delta_ss_ab < melhor_delta_ss_ab:
                    melhor_delta_ss_ab = delta_ss_ab
                    melhor_j = cj
            if melhor_j < 0:
                return {"descarte": "SEM_PARCEIRO_J_VALIDO_2B"}

            prev = self._prever_troca_acoplada_O1_sem_trava(idx_i, melhor_j, zu, zv)
            if not prev["valida"]:
                return {"descarte": None, "verif": True, "aceitar": False, "motivo_rejeicao": prev["motivo_rejeicao"]}
            d_sp = prev["deltas_componentes"]["probabilidade_conjunta"]
            d_sd = prev["deltas_componentes"]["diversificacao_sobreposicao"]
            if (0.55 * d_sp + 0.45 * d_sd) < -2e-8:
                return {"descarte": None, "verif": True, "aceitar": False, "motivo_rejeicao": "GANHO_2B_INSUFICIENTE"}
            return {
                "descarte": None,
                "verif": True,
                "aceitar": True,
                "mov": (idx_i, melhor_j, zu, zv),
                "prev": prev,
            }

        ctx["tent_2b"] += 1
        idx_i = rng_2bc.randrange(j)
        mi = masks[idx_i]
        jz_i = self.jogos_z[idx_i]
        fora_i = [z for z in range(_UNIVERSO) if not (mi & _BITS_Z[z])]
        pares_fora_por_mod = {}
        for p1 in range(len(fora_i)):
            zv1 = fora_i[p1]
            for p2 in range(p1 + 1, len(fora_i)):
                zv2 = fora_i[p2]
                pares_fora_por_mod.setdefault((zv1 + zv2) % 25, []).append((zv1, zv2))

        melhor_q = None
        melhor_key = None
        for p1 in range(15):
            zu1 = jz_i[p1]
            for p2 in range(p1 + 1, 15):
                zu2 = jz_i[p2]
                cands_v = pares_fora_por_mod.get((zu1 + zu2) % 25)
                if not cands_v:
                    continue
                bu = _BITS_Z[zu1] | _BITS_Z[zu2]
                ru1, ru2 = u_mat[zu1], u_mat[zu2]
                for zv1, zv2 in cands_v:
                    bv = _BITS_Z[zv1] | _BITS_Z[zv2]
                    nm_i = (mi ^ bu) | bv
                    if nm_i in self.jogos_set or tem_consecutivas_acima_de_4(nm_i):
                        continue
                    rv1, rv2 = u_mat[zv1], u_mat[zv2]
                    g_i = sum(ru1[x] + ru2[x] - rv1[x] - rv2[x] for x in jz_i if x != zu1 and x != zu2)
                    key = (g_i, -zu1, -zu2, -zv1, -zv2)
                    if melhor_key is None or key > melhor_key:
                        melhor_key = key
                        melhor_q = (zu1, zu2, zv1, zv2, nm_i)
        if melhor_q is None:
            return {"descarte": "SEM_QUADRUPLO_GS_VALIDO_EM_I"}
        zu1, zu2, zv1, zv2, nm_i = melhor_q
        lj = sorted(self.tickets_por_z[zv1] & self.tickets_por_z[zv2])
        if len(lj) == 0:
            return {"descarte": "LISTA_LJ_PAR_GS_VAZIA"}

        bu = _BITS_Z[zu1] | _BITS_Z[zu2]
        bv = _BITS_Z[zv1] | _BITS_Z[zv2]
        melhor_j = -1
        melhor_tup = None
        for _ in range(16):
            cj = lj[rng_2bc.randrange(len(lj))]
            if cj == idx_i:
                continue
            mj = masks[cj]
            if (mj & bu) != 0:
                continue
            nm_j = (mj ^ bv) | bu
            if nm_j.bit_count() != 15 or nm_j == nm_i or nm_j in self.jogos_set or tem_consecutivas_acima_de_4(nm_j):
                continue
            new_zj = tuple(sorted([*(z for z in self.jogos_z[cj] if z != zv1 and z != zv2), zu1, zu2]))
            if ((sum(new_zj) + 15) % 25) != residuo_r:
                continue
            delta_ss_ab = delta_ss_ab_2x2_reduzida(u_mat, mi, mj, zu1, zu2, zv1, zv2)
            if delta_ss_ab < 0:
                tup = (delta_ss_ab, cj)
                if melhor_tup is None or tup < melhor_tup:
                    melhor_tup = tup
                    melhor_j = cj
        if melhor_j < 0:
            return {"descarte": "SEM_PARCEIRO_J_GS_VALIDO"}

        prev = self._prever_troca_acoplada_O1_sem_trava(
            idx_i,
            melhor_j,
            zu1,
            zv1,
            modo_gs=True,
            u_par=(zu1, zu2),
            v_par=(zv1, zv2),
            residuo_r=residuo_r,
        )
        if not prev["valida"]:
            return {"descarte": None, "verif": True, "aceitar": False, "motivo_rejeicao": prev["motivo_rejeicao"]}
        d_sp = prev["deltas_componentes"]["probabilidade_conjunta"]
        d_sd = prev["deltas_componentes"]["diversificacao_sobreposicao"]
        if (0.55 * d_sp + 0.45 * d_sd) < -2e-8:
            return {"descarte": None, "verif": True, "aceitar": False, "motivo_rejeicao": "GANHO_2B_GS_INSUFICIENTE"}
        return {
            "descarte": None,
            "verif": True,
            "aceitar": True,
            "mov": (idx_i, melhor_j, (zu1, zu2), (zv1, zv2)),
            "prev": prev,
        }

    def _propor_tentativa_2c_sem_trava(
        self,
        ctx,
        rng_2bc,
        *,
        piso_F_frac,
        regime_acima_piso,
        modo_gs=False,
        residuo_r=0,
    ):
        masks = self.masks
        u_mat = self.u_mat
        j = len(masks)
        tent_antes = self.contadores_fase2c["tent_2c"]

        if tent_antes % 120 == 0:
            r_vals = [rng_2bc.random() for _ in range(j)]
            ctx["top_p13"] = sorted(range(j), key=lambda i: (-self.pares13_jogo[i], -r_vals[i], i))[: min(160, j)]

        top_p13 = ctx["top_p13"]
        if len(top_p13) == 0:
            return {
                "descarte": "LISTA_TOP_P13_VAZIA_2C_GS" if modo_gs else "LISTA_TOP_P13_VAZIA_2C",
                "verif": False,
                "aceitar": False,
            }

        if not modo_gs:
            idx_i = top_p13[rng_2bc.randrange(len(top_p13))]
            mi = masks[idx_i]
            jz_i = self.jogos_z[idx_i]
            zu = jz_i[rng_2bc.randrange(15)]
            bu = _BITS_Z[zu]
            fora_i = [z for z in range(_UNIVERSO) if not (mi & _BITS_Z[z])]
            if len(fora_i) == 0:
                return {"descarte": "LISTA_FORA_I_VAZIA_2C", "verif": False, "aceitar": False}
            amostra_zv = rng_2bc.sample(fora_i, min(5, len(fora_i)))
            row_u = u_mat[zu]
            melhor_zv = -1
            melhor_g = -10**9
            for zvc in amostra_zv:
                nm_i = (mi ^ bu) | _BITS_Z[zvc]
                if nm_i in self.jogos_set or tem_consecutivas_acima_de_4(nm_i):
                    continue
                row_v = u_mat[zvc]
                g = sum(row_u[x] - row_v[x] for x in jz_i if x != zu)
                if g > melhor_g:
                    melhor_g = g
                    melhor_zv = zvc
            if melhor_zv < 0:
                return {"descarte": "SEM_ZV_VALIDO_2C", "verif": False, "aceitar": False}
            zv = melhor_zv
            bv = _BITS_Z[zv]
            nm_i = (mi ^ bu) | bv
            mi_kept = mi ^ bu
            lj = self.listas_por_z[zv]
            if len(lj) == 0:
                return {"descarte": "LISTA_LJ_VAZIA_2C", "verif": False, "aceitar": False}
            row_v = u_mat[zv]
            melhor_j = -1
            melhor_delta_ss_ab = 12
            for _ in range(16):
                cj = lj[rng_2bc.randrange(len(lj))]
                if cj == idx_i:
                    continue
                mj = masks[cj]
                if not (mj & bv) or (mj & bu):
                    continue
                nm_j = (mj ^ bv) | bu
                if nm_j.bit_count() != 15 or nm_j == nm_i or nm_j in self.jogos_set or tem_consecutivas_acima_de_4(nm_j):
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
                delta_ss_ab = 2 * dss
                if delta_ss_ab < melhor_delta_ss_ab:
                    melhor_delta_ss_ab = delta_ss_ab
                    melhor_j = cj
            if melhor_j < 0:
                return {"descarte": "SEM_PARCEIRO_J_VALIDO_2C", "verif": False, "aceitar": False}

            prev = self._prever_troca_acoplada_O1_sem_trava(idx_i, melhor_j, zu, zv)
            mov = (idx_i, melhor_j, zu, zv)
        else:
            idx_i = top_p13[rng_2bc.randrange(len(top_p13))]
            mi = masks[idx_i]
            jz_i = self.jogos_z[idx_i]
            fora_i = [z for z in range(_UNIVERSO) if not (mi & _BITS_Z[z])]
            pares_fora_por_mod = {}
            for p1 in range(len(fora_i)):
                zv1 = fora_i[p1]
                for p2 in range(p1 + 1, len(fora_i)):
                    zv2 = fora_i[p2]
                    pares_fora_por_mod.setdefault((zv1 + zv2) % 25, []).append((zv1, zv2))

            melhor_q = None
            melhor_key = None
            for p1 in range(15):
                zu1 = jz_i[p1]
                for p2 in range(p1 + 1, 15):
                    zu2 = jz_i[p2]
                    cands_v = pares_fora_por_mod.get((zu1 + zu2) % 25)
                    if not cands_v:
                        continue
                    bu = _BITS_Z[zu1] | _BITS_Z[zu2]
                    ru1, ru2 = u_mat[zu1], u_mat[zu2]
                    for zv1, zv2 in cands_v:
                        bv = _BITS_Z[zv1] | _BITS_Z[zv2]
                        nm_i = (mi ^ bu) | bv
                        if nm_i in self.jogos_set or tem_consecutivas_acima_de_4(nm_i):
                            continue
                        rv1, rv2 = u_mat[zv1], u_mat[zv2]
                        g_i = sum(ru1[x] + ru2[x] - rv1[x] - rv2[x] for x in jz_i if x != zu1 and x != zu2)
                        key = (g_i, -zu1, -zu2, -zv1, -zv2)
                        if melhor_key is None or key > melhor_key:
                            melhor_key = key
                            melhor_q = (zu1, zu2, zv1, zv2, nm_i)
            if melhor_q is None:
                return {"descarte": "SEM_QUADRUPLO_GS_VALIDO_EM_I", "verif": False, "aceitar": False}
            zu1, zu2, zv1, zv2, nm_i = melhor_q
            lj = sorted(self.tickets_por_z[zv1] & self.tickets_por_z[zv2])
            if len(lj) == 0:
                return {"descarte": "LISTA_LJ_PAR_GS_VAZIA", "verif": False, "aceitar": False}

            bu = _BITS_Z[zu1] | _BITS_Z[zu2]
            bv = _BITS_Z[zv1] | _BITS_Z[zv2]
            melhor_j = -1
            melhor_tup = None
            for _ in range(16):
                cj = lj[rng_2bc.randrange(len(lj))]
                if cj == idx_i:
                    continue
                mj = masks[cj]
                if (mj & bu) != 0:
                    continue
                nm_j = (mj ^ bv) | bu
                if nm_j.bit_count() != 15 or nm_j == nm_i or nm_j in self.jogos_set or tem_consecutivas_acima_de_4(nm_j):
                    continue
                new_zj = tuple(sorted([*(z for z in self.jogos_z[cj] if z != zv1 and z != zv2), zu1, zu2]))
                if ((sum(new_zj) + 15) % 25) != residuo_r:
                    continue
                delta_ss_ab = delta_ss_ab_2x2_reduzida(u_mat, mi, mj, zu1, zu2, zv1, zv2)
                if delta_ss_ab < 12:
                    tup = (delta_ss_ab, cj)
                    if melhor_tup is None or tup < melhor_tup:
                        melhor_tup = tup
                        melhor_j = cj
            if melhor_j < 0:
                return {"descarte": "SEM_PARCEIRO_J_GS_VALIDO", "verif": False, "aceitar": False}

            prev = self._prever_troca_acoplada_O1_sem_trava(
                idx_i,
                melhor_j,
                zu1,
                zv1,
                modo_gs=True,
                u_par=(zu1, zu2),
                v_par=(zv1, zv2),
                residuo_r=residuo_r,
            )
            mov = (idx_i, melhor_j, (zu1, zu2), (zv1, zv2))

        if not prev["valida"]:
            return {"descarte": None, "verif": True, "aceitar": False, "motivo_rejeicao": prev["motivo_rejeicao"]}

        f_prev = float(prev["F_previsto"])
        f_atual = float(prev["F_atual"])
        f_prev_frac = Fraction.from_float(f_prev)
        if regime_acima_piso and f_prev_frac < piso_F_frac + Fraction(1, 10**12):
            return {"descarte": None, "verif": True, "aceitar": False, "motivo_rejeicao": "GUARDRAIL_M08_2C"}
        if (not regime_acima_piso) and f_prev < f_atual:
            return {"descarte": None, "verif": True, "aceitar": False, "motivo_rejeicao": "REGRESSAO_F_ABAIXO_PISO"}

        d_sp = prev["deltas_componentes"]["probabilidade_conjunta"]
        d_sd = prev["deltas_componentes"]["diversificacao_sobreposicao"]
        ganho_core = 0.55 * d_sp + 0.45 * d_sd
        if not (ganho_core > 1e-10 or (prev["d_h13"] < 0 and ganho_core >= -1e-11)):
            return {"descarte": None, "verif": True, "aceitar": False, "motivo_rejeicao": "GANHO_2C_INSUFICIENTE"}

        na_fronteira = regime_acima_piso and (piso_F_frac <= f_prev_frac < piso_F_frac + Fraction(1, 10000))
        return {
            "descarte": None,
            "verif": True,
            "aceitar": True,
            "mov": mov,
            "f_prev": f_prev,
            "na_fronteira": na_fronteira,
            "prev": prev,
        }

    # =========================================================================
    # INVENTARIO FECHADO E EXAUSTIVO DAS 9 OPERACOES DE TOPO (SOB _log_lock)
    # =========================================================================

    def aplicar_insercao_fase1(self, cand_z=None, cand_mask=None, h_novo=None, *, passo_fase1_ctx=None):
        adquirida = self._log_lock.acquire(blocking=False)
        if not adquirida:
            raise ErroTravaLogConcorrencia("LOG_LOCK_CONCORRENCIA_OU_REENTRANCIA")
        try:
            exigir(
                self.estado_valido and not self.rollback_em_andamento and not self.rollback_falhou,
                "ESTADO_CORROMPIDO_ROLLBACK_INCOMPLETO",
            )
            if passo_fase1_ctx is not None:
                return self._executar_passo_fase1_sem_trava(passo_fase1_ctx)
            exigir(cand_z is not None, "CAND_Z_OBRIGATORIO")
            cz = tuple(int(z) for z in cand_z)
            cm = mascara_z(cz) if cand_mask is None else int(cand_mask)
            self._adicionar_jogo_sem_trava(cz, cm, h_novo)
            return {"k_atual": len(self.jogos)}
        finally:
            self._log_lock.release()

    def aplicar_troca_aceita(
        self,
        estagio,
        passo,
        idx_i,
        idx_j,
        zu,
        zv,
        *,
        modo_gs=False,
        u_par=None,
        v_par=None,
        atualizar_trocas_2c=False,
        _hook_interno=None,
    ):
        adquirida = self._log_lock.acquire(blocking=False)
        if not adquirida:
            raise ErroTravaLogConcorrencia("LOG_LOCK_CONCORRENCIA_OU_REENTRANCIA")
        try:
            exigir(
                self.estado_valido and not self.rollback_em_andamento and not self.rollback_falhou,
                "ESTADO_CORROMPIDO_ROLLBACK_INCOMPLETO",
            )
            if _hook_interno is not None:
                _hook_interno(self)

            if idx_j == -1:
                old_z = self.jogos_z[idx_i]
                if not modo_gs:
                    new_z = tuple(sorted([*(z for z in old_z if z != zu), zv]))
                else:
                    zu1, zu2 = u_par
                    zv1, zv2 = v_par
                    new_z = tuple(sorted([*(z for z in old_z if z != zu1 and z != zu2), zv1, zv2]))
                new_mask = mascara_z(new_z)
                self._substituir_bilhete_sem_trava(idx_i, new_z, new_mask, verificar_pares14=True)
                self._anexar_log_trocas_sem_trava((estagio, int(passo), int(idx_i), -1, int(zu), int(zv)))
            else:
                old_zi = self.jogos_z[idx_i]
                old_zj = self.jogos_z[idx_j]
                if not modo_gs:
                    new_zi = tuple(sorted([*(z for z in old_zi if z != zu), zv]))
                    new_zj = tuple(sorted([*(z for z in old_zj if z != zv), zu]))
                    zu_log, zv_log = int(zu), int(zv)
                else:
                    zu1, zu2 = u_par
                    zv1, zv2 = v_par
                    new_zi = tuple(sorted([*(z for z in old_zi if z != zu1 and z != zu2), zv1, zv2]))
                    new_zj = tuple(sorted([*(z for z in old_zj if z != zv1 and z != zv2), zu1, zu2]))
                    zu_log, zv_log = int(zu1), int(zv1)
                new_mi = mascara_z(new_zi)
                new_mj = mascara_z(new_zj)
                self._substituir_bilhete_sem_trava(idx_i, new_zi, new_mi, verificar_pares14=False)
                self._substituir_bilhete_sem_trava(idx_j, new_zj, new_mj, verificar_pares14=True)
                self._anexar_log_trocas_sem_trava((estagio, int(passo), int(idx_i), int(idx_j), zu_log, zv_log))

            if atualizar_trocas_2c:
                self.contadores_fase2c["trocas_2c"] += 1
            return {"log_trocas_len": len(self.log_trocas), "contadores_fase2c": dict(self.contadores_fase2c)}
        except ErroTravaLogConcorrencia:
            self.estado_valido = False
            raise
        finally:
            self._log_lock.release()

    def atualizar_contadores_ou_log(
        self,
        *,
        contadores_delta=None,
        contadores_set=None,
        motivo_2c=None,
        entrada_log=None,
    ):
        adquirida = self._log_lock.acquire(blocking=False)
        if not adquirida:
            raise ErroTravaLogConcorrencia("LOG_LOCK_CONCORRENCIA_OU_REENTRANCIA")
        try:
            exigir(
                self.estado_valido and not self.rollback_em_andamento and not self.rollback_falhou,
                "ESTADO_CORROMPIDO_ROLLBACK_INCOMPLETO",
            )
            if contadores_set is not None:
                exigir(
                    set(contadores_set.keys()) == {"tent_2c", "verif_exatas_2c", "trocas_2c", "bloco_id"},
                    "CONTADORES_FASE2C_CHAVES_INVALIDAS",
                )
                self.contadores_fase2c = {k: int(v) for k, v in contadores_set.items()}
            if contadores_delta is not None:
                for k, dv in contadores_delta.items():
                    exigir(k in self.contadores_fase2c, f"CONTADOR_FASE2C_DESCONHECIDO: {k}")
                    self.contadores_fase2c[k] += int(dv)
            if motivo_2c is not None:
                exigir(type(motivo_2c) is str, "MOTIVO_2C_NAO_STR")
                self.motivo_encerramento_2c = motivo_2c
            if entrada_log is not None:
                self._anexar_log_trocas_sem_trava(entrada_log)
            return {
                "contadores_fase2c": dict(self.contadores_fase2c),
                "motivo_encerramento_2c": self.motivo_encerramento_2c,
                "log_trocas_len": len(self.log_trocas),
            }
        finally:
            self._log_lock.release()

    def capturar_snapshot(self, rng):
        adquirida = self._log_lock.acquire(blocking=False)
        if not adquirida:
            raise ErroTravaLogConcorrencia("LOG_LOCK_CONCORRENCIA_OU_REENTRANCIA")
        try:
            exigir(
                self.estado_valido and not self.rollback_em_andamento and not self.rollback_falhou,
                "ESTADO_CORROMPIDO_ROLLBACK_INCOMPLETO",
            )
            self._verificar_inventario_atributos_sem_trava()
            aval = self._avaliar_estado_atual_sem_trava()
            f_snap = _normalizar_float_snapshot(aval["funcao_objetivo_F"], "capturar_snapshot.F")
            prng_hash = sha256_prng_state_forense(rng)
            log_prefixo_bytes_snap = serializar_log_trocas_bytes(self.log_trocas, self.j_alvo)
            log_len = len(self.log_trocas)
            log_hash = hashlib.sha256(log_prefixo_bytes_snap).hexdigest()
            chave_hash = self._chave_desempate_sha256_sem_trava(aval)
            hash_integral = self._sha256_estado_completo_sem_trava(
                f_snap, prng_hash, log_len, log_hash, chave_hash
            )
            return {
                "versao_serializacao_snapshot": VERSAO_SERIALIZACAO_SNAPSHOT,
                "total_itens_fechados": 30,
                "prng_estritamente_forense_sem_retomada": True,
                "hash_estado_integral": hash_integral,
                "F_snapshot": f_snap,
                "F_snapshot_bytes_le": struct.pack("<d", f_snap),
                "log_trocas_len": log_len,
                "log_trocas_sha256": log_hash,
                "log_prefixo_bytes_snap": log_prefixo_bytes_snap,
                "chave_desempate_sha256": chave_hash,
                "prng_state_sha256_forense": prng_hash,
                "contadores_fase2c": dict(self.contadores_fase2c),
                "qtd_cov4_le_2": int(self.qtd_cov4_le_2),
                "dados": {
                    "masks": list(self.masks),
                    "jogos": list(self.jogos),
                    "jogos_z": list(self.jogos_z),
                    "jogos_set": set(self.jogos_set),
                    "u_z": list(self.u_z),
                    "u_mat": [list(r) for r in self.u_mat],
                    "soma_u_ab_sq": int(self.soma_u_ab_sq),
                    "hist_global": list(self.hist_global),
                    "soma_inter": int(self.soma_inter),
                    "soma_np2": int(self.soma_np2),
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
        finally:
            self._log_lock.release()

    def executar_rollback(
        self,
        snapshot,
        motivo,
        *,
        _hook_pos_preparo=None,
        _hook_meio_commit=None,
        _corrupcao_teste=None,
    ):
        """
        Protocolo fail-closed em duas etapas de restauracao atomica (9/9) sob aquisicao
        externa unica nao bloqueante de self._log_lock.
        """
        adquirida = self._log_lock.acquire(blocking=False)
        if not adquirida:
            raise ErroTravaLogConcorrencia("LOG_LOCK_CONCORRENCIA_OU_REENTRANCIA")
        try:
            # --- ETAPA 1: Preparacao isolada fora de self.* ---
            try:
                exigir(isinstance(snapshot, dict), "SNAPSHOT_INVALIDO")
                exigir(
                    snapshot.get("versao_serializacao_snapshot") == VERSAO_SERIALIZACAO_SNAPSHOT,
                    "SNAPSHOT_VERSAO_INVALIDA",
                )
                l_snap = int(snapshot["log_trocas_len"])
                log_prefixo_bytes_snap = snapshot["log_prefixo_bytes_snap"]
                sha_log_snap = str(snapshot["log_trocas_sha256"])
                exigir(_RE_SHA256_HEX.match(sha_log_snap) is not None, "SNAPSHOT_LOG_SHA256_INVALIDO")
                exigir(type(log_prefixo_bytes_snap) is bytes, "SNAPSHOT_LOG_BYTES_NAO_BYTES")

                d = snapshot["dados"]
                novo_masks = list(d["masks"])
                novo_jogos = list(d["jogos"])
                novo_jogos_z = list(d["jogos_z"])
                novo_jogos_set = set(d["jogos_set"])
                novo_u_z = list(d["u_z"])
                novo_u_mat = [list(r) for r in d["u_mat"]]
                novo_soma_u_ab_sq = int(d["soma_u_ab_sq"])
                novo_hist_global = list(d["hist_global"])
                novo_soma_inter = int(d["soma_inter"])
                novo_soma_np2 = int(d["soma_np2"])
                novo_sig_dict = dict(d["sig_dict"])
                novo_perfis_sig = list(d["perfis_sig"])
                novo_perfis_lin = [list(r) for r in d["perfis_lin"]]
                novo_perfis_col = [list(r) for r in d["perfis_col"]]
                novo_linhas_tot = list(d["linhas_tot"])
                novo_colunas_tot = list(d["colunas_tot"])
                novo_cov1 = array("I", d["cov1"])
                novo_cov2 = array("I", d["cov2"])
                novo_cov3 = array("I", d["cov3"])
                novo_cov4 = array("I", d["cov4"])
                novo_cov_unicos = list(d["cov_unicos"])
                novo_qtd_cov4_le_2 = int(snapshot["qtd_cov4_le_2"])
                novo_pares14 = list(d["pares14_jogo"])
                novo_pares13 = list(d["pares13_jogo"])
                novo_tickets_por_z = [set(s) for s in d["tickets_por_z"]]
                novo_listas_por_z = [list(lst) for lst in d["listas_por_z"]]
                novo_contadores_2c = dict(snapshot["contadores_fase2c"])

                novo_log = desserializar_log_trocas_bytes(log_prefixo_bytes_snap, self.j_alvo)
                bytes_novo_log = serializar_log_trocas_bytes(novo_log, self.j_alvo)
                exigir(len(self.log_trocas) >= l_snap, "LOG_VIVO_MENOR_QUE_L_SNAP")
                bytes_prefixo_vivo = serializar_log_trocas_bytes(self.log_trocas[:l_snap], self.j_alvo)
                exigir(len(novo_log) == l_snap, "NOVO_LOG_LEN_DIVERGENTE")
                exigir(bytes_novo_log == log_prefixo_bytes_snap, "NOVO_LOG_BYTES_DIVERGENTES")
                exigir(bytes_prefixo_vivo == log_prefixo_bytes_snap, "PREFIXO_VIVO_BYTES_DIVERGENTES")
                exigir(
                    hashlib.sha256(bytes_novo_log).hexdigest() == sha_log_snap,
                    "NOVO_LOG_SHA256_DIVERGENTE",
                )

                l_pre_rb = len(self.log_trocas)
                if _hook_pos_preparo is not None:
                    _hook_pos_preparo(self)
            except ErroTravaLogConcorrencia:
                self.estado_valido = False
                self.rollback_falhou = True
                raise
            except Exception as exc:
                self.estado_valido = False
                self.rollback_falhou = True
                raise RuntimeError(f"ROLLBACK_FALHA_PREPARACAO: {exc}") from exc

            # --- ETAPA 2: Invalidacao previa, commit dos 28 atributos canonicos e validacao 9/9 ---
            try:
                self.estado_valido = False
                self.rollback_em_andamento = True
                self.fase2c_encerrada_por_rollback = True

                self.masks = novo_masks
                self.jogos = novo_jogos
                self.jogos_z = novo_jogos_z
                self.jogos_set = novo_jogos_set
                self.u_z = novo_u_z
                self.u_mat = novo_u_mat
                self.soma_u_ab_sq = novo_soma_u_ab_sq
                self.hist_global = novo_hist_global
                self.soma_inter = novo_soma_inter
                self.soma_np2 = novo_soma_np2
                self.sig_dict = novo_sig_dict
                self.perfis_sig = novo_perfis_sig
                self.perfis_lin = novo_perfis_lin
                self.perfis_col = novo_perfis_col
                self.linhas_tot = novo_linhas_tot
                self.colunas_tot = novo_colunas_tot
                self.cov1 = novo_cov1
                self.cov2 = novo_cov2
                self.cov3 = novo_cov3
                self.cov4 = novo_cov4
                self.cov_unicos = novo_cov_unicos
                self.qtd_cov4_le_2 = novo_qtd_cov4_le_2
                self.pares14_jogo = novo_pares14
                self.pares13_jogo = novo_pares13
                self.tickets_por_z = novo_tickets_por_z
                self.listas_por_z = novo_listas_por_z
                self.contadores_fase2c = novo_contadores_2c
                self.log_trocas = novo_log

                if _hook_meio_commit is not None:
                    _hook_meio_commit(self)

                if _corrupcao_teste == "u_mat_auxiliar":
                    self.u_mat[0][1] += 1
                elif _corrupcao_teste == "sig_dict_auxiliar":
                    primeira_chave = next(iter(self.sig_dict))
                    self.sig_dict[primeira_chave] += 1
                elif _corrupcao_teste == "log_trocas_truncamento_errado":
                    self._anexar_log_trocas_sem_trava(("CORROMPIDO", 0, 0, 1, 0, 1))

                self.motivo_encerramento_2c = f"ROLLBACK_ATOMICO: {motivo}"

                ver_ok = snapshot["versao_serializacao_snapshot"] == VERSAO_SERIALIZACAO_SNAPSHOT
                f_snap = _normalizar_float_snapshot(snapshot["F_snapshot"], "rollback.F_snapshot")
                prng_hash = str(snapshot["prng_state_sha256_forense"])
                prng_hash_ok = _RE_SHA256_HEX.match(prng_hash) is not None

                aval_pos = self._avaliar_estado_atual_sem_trava()
                f_pos = _normalizar_float_snapshot(aval_pos["funcao_objetivo_F"], "rollback.F_pos")
                f_bytes_igual = struct.pack("<d", f_pos) == struct.pack("<d", f_snap)
                chave_pos = self._chave_desempate_sha256_sem_trava(aval_pos)
                chave_igual = chave_pos == snapshot["chave_desempate_sha256"]

                bytes_pos_log = serializar_log_trocas_bytes(self.log_trocas, self.j_alvo)
                log_bytes_igual = bytes_pos_log == log_prefixo_bytes_snap
                log_hash_pos = hashlib.sha256(bytes_pos_log).hexdigest()
                log_sha_igual = log_hash_pos == sha_log_snap

                hash_pos = self._sha256_estado_completo_sem_trava(
                    f_pos, prng_hash, len(self.log_trocas), log_hash_pos, chave_pos
                )
                j = len(self.masks)
                pares_esp = j * (j - 1) // 2
                pm = self.prefix_meta[j]

                checks = {
                    "hash_integral_30_itens_igual": (
                        ver_ok
                        and f_bytes_igual
                        and chave_igual
                        and prng_hash_ok
                        and (hash_pos == snapshot["hash_estado_integral"])
                    ),
                    "log_trocas_len_igual": len(self.log_trocas) == l_snap,
                    "log_trocas_sha256_igual": log_bytes_igual and log_sha_igual,
                    "soma_hist_global_ok": sum(self.hist_global) == pares_esp,
                    "unicidade_ok": len(self.jogos_set) == j and len(self.masks) == j,
                    "ss_obs_zero": (
                        (aval_pos["ss_obs_int"] == 0)
                        if aval_pos["ss_obs_int"] is not None
                        else (abs(aval_pos["ss_obs"] - pm["ss_min"]) <= 1e-12)
                    ),
                    "pares_14_zero": self.hist_global[14] == 0 and self.hist_global[15] == 0,
                    "F_igual_snapshot_1e12": abs(f_pos - f_snap) <= 1e-12,
                    "cov4_12650_ok": (
                        self.cov_unicos[1] == _TAM_COV1
                        and self.cov_unicos[2] == _TAM_COV2
                        and self.cov_unicos[3] == _TAM_COV3
                        and self.cov_unicos[4] == _TAM_COV4
                    ),
                }

                self._verificar_inventario_atributos_sem_trava()
                aud_pos = self._recomputar_e_auditar_estado_interno_sem_trava()

                if not (all(checks.values()) and aud_pos["estado_interno_ok"]):
                    raise RuntimeError(
                        f"REPROVADO_INTEGRIDADE_ROLLBACK: checks={checks}, erros_internos={aud_pos['erros']}"
                    )

                self.rollback_em_andamento = False
                self.estado_valido = True
                return {
                    "rollback_executado": True,
                    "motivo": motivo,
                    "fase2c_encerrada_irreversivelmente": self.fase2c_encerrada_por_rollback,
                    "L_snap": l_snap,
                    "L_pre_rb": l_pre_rb,
                    "L_pos_rb": len(self.log_trocas),
                    "revertidas_rollback": l_pre_rb - l_snap,
                    "hash_snapshot": snapshot["hash_estado_integral"],
                    "hash_pos_rollback": hash_pos,
                    "log_trocas_len_restaurado": len(self.log_trocas),
                    "log_trocas_bytes_iguais": log_bytes_igual,
                    "log_trocas_sha256_restaurado": log_hash_pos,
                    "chave_desempate_sha256_igual": chave_igual,
                    "F_snapshot_bytes_le_igual": f_bytes_igual,
                    "prng_state_sha256_forense": prng_hash,
                    "checks_9_de_9": checks,
                    "auditoria_interna_pos_rollback": aud_pos,
                }
            except Exception:
                self.estado_valido = False
                self.rollback_falhou = True
                self.rollback_em_andamento = False
                raise
        finally:
            self._log_lock.release()

    def auditar_estado_interno(self):
        adquirida = self._log_lock.acquire(blocking=False)
        if not adquirida:
            raise ErroTravaLogConcorrencia("LOG_LOCK_CONCORRENCIA_OU_REENTRANCIA")
        try:
            self._verificar_inventario_atributos_sem_trava()
            aud = self._recomputar_e_auditar_estado_interno_sem_trava()
            aud["inventario_5_categorias_ok"] = True
            aud["total_atributos_vars_self"] = len(vars(self))
            aud["estado_valido"] = self.estado_valido
            aud["rollback_em_andamento"] = self.rollback_em_andamento
            aud["rollback_falhou"] = self.rollback_falhou
            return aud
        finally:
            self._log_lock.release()

    def obter_metricas(self, *, previsao_troca=None, proposta_passo=None, incluir_chave_desempate=False, rng_hash_estado=None):
        adquirida = self._log_lock.acquire(blocking=False)
        if not adquirida:
            raise ErroTravaLogConcorrencia("LOG_LOCK_CONCORRENCIA_OU_REENTRANCIA")
        try:
            exigir(
                self.estado_valido and not self.rollback_em_andamento and not self.rollback_falhou,
                "ESTADO_CORROMPIDO_ROLLBACK_INCOMPLETO",
            )
            if previsao_troca is not None:
                tipo = previsao_troca.get("tipo", "acoplada")
                if tipo == "simples":
                    return self._prever_troca_simples_O1_sem_trava(
                        previsao_troca["idx"],
                        previsao_troca["new_z"],
                        previsao_troca["new_mask"],
                    )
                return self._prever_troca_acoplada_O1_sem_trava(
                    previsao_troca["idx_i"],
                    previsao_troca["idx_j"],
                    previsao_troca.get("zu", 0),
                    previsao_troca.get("zv", 0),
                    modo_gs=bool(previsao_troca.get("modo_gs", False)),
                    u_par=previsao_troca.get("u_par"),
                    v_par=previsao_troca.get("v_par"),
                    residuo_r=previsao_troca.get("residuo_r"),
                    perturbar_F_teste=float(previsao_troca.get("perturbar_F_teste", 0.0)),
                )

            if proposta_passo is not None:
                fase = proposta_passo["fase"]
                if fase == "2A":
                    return self._propor_passo_2a_sem_trava(
                        proposta_passo["rng"],
                        modo_gs=bool(proposta_passo.get("modo_gs", False)),
                        residuo_r=int(proposta_passo.get("residuo_r", 0)),
                    )
                if fase == "2B":
                    return self._propor_tentativa_2b_sem_trava(
                        proposta_passo["ctx"],
                        proposta_passo["rng"],
                        modo_gs=bool(proposta_passo.get("modo_gs", False)),
                        residuo_r=int(proposta_passo.get("residuo_r", 0)),
                    )
                if fase == "2C":
                    return self._propor_tentativa_2c_sem_trava(
                        proposta_passo["ctx"],
                        proposta_passo["rng"],
                        piso_F_frac=proposta_passo["piso_F_frac"],
                        regime_acima_piso=bool(proposta_passo["regime_acima_piso"]),
                        modo_gs=bool(proposta_passo.get("modo_gs", False)),
                        residuo_r=int(proposta_passo.get("residuo_r", 0)),
                    )
                raise RuntimeError(f"FASE_PROPOSTA_INVALIDA: {fase!r}")

            if len(self.jogos) == 0:
                return {
                    "J": 0,
                    "estado_valido": self.estado_valido,
                    "log_trocas_len": len(self.log_trocas),
                    "fase2c_encerrada_por_rollback": self.fase2c_encerrada_por_rollback,
                }
            res = self._avaliar_estado_atual_sem_trava()
            if incluir_chave_desempate:
                res["chave_desempate_sha256"] = self._chave_desempate_sha256_sem_trava(res)
                raw_log = serializar_log_trocas_bytes(self.log_trocas, self.j_alvo)
                res["log_trocas_sha256"] = hashlib.sha256(raw_log).hexdigest()
                if rng_hash_estado is not None:
                    prng_h = sha256_prng_state_forense(rng_hash_estado)
                    res["prng_state_sha256_forense"] = prng_h
                    res["hash_estado_integral"] = self._sha256_estado_completo_sem_trava(
                        res["funcao_objetivo_F"],
                        prng_h,
                        len(self.log_trocas),
                        res["log_trocas_sha256"],
                        res["chave_desempate_sha256"],
                    )
            return res
        finally:
            self._log_lock.release()

    def exportar_carteira(self):
        adquirida = self._log_lock.acquire(blocking=False)
        if not adquirida:
            raise ErroTravaLogConcorrencia("LOG_LOCK_CONCORRENCIA_OU_REENTRANCIA")
        try:
            exigir(
                self.estado_valido and not self.rollback_em_andamento and not self.rollback_falhou,
                "ESTADO_CORROMPIDO_ROLLBACK_INCOMPLETO",
            )
            jogos_ord = [list(jg) for jg in sorted(self.jogos)]
            raw_log = serializar_log_trocas_bytes(self.log_trocas, self.j_alvo)
            max_seq_obs = max((max_seq_corrida_direta(jg) for jg in jogos_ord), default=0)
            return {
                "quantidade_jogos": len(jogos_ord),
                "max_seq": max_seq_obs,
                "jogos_ordem_insercao": [list(jg) for jg in self.jogos],
                "jogos": jogos_ord,
                "sha256_jogos_canonicos": sha256_jogos_canonicos(jogos_ord),
                "log_trocas_len": len(self.log_trocas),
                "log_trocas_sha256": hashlib.sha256(raw_log).hexdigest(),
                "log_trocas": [list(e) for e in self.log_trocas],
            }
        finally:
            self._log_lock.release()

    def persistir_carteira(self, caminho_destino, *, metadados=None):
        adquirida = self._log_lock.acquire(blocking=False)
        if not adquirida:
            raise ErroTravaLogConcorrencia("LOG_LOCK_CONCORRENCIA_OU_REENTRANCIA")
        try:
            exigir(
                self.estado_valido and not self.rollback_em_andamento and not self.rollback_falhou,
                "ESTADO_CORROMPIDO_ROLLBACK_INCOMPLETO",
            )
            destino = Path(caminho_destino)
            exigir(not destino.exists(), f"SOBRESCRITA_SILENCIOSA_PROIBIDA: {destino}")
            jogos_ord = [list(jg) for jg in sorted(self.jogos)]
            aval = self._avaliar_estado_atual_sem_trava()
            chave_sha = self._chave_desempate_sha256_sem_trava(aval)
            raw_log = serializar_log_trocas_bytes(self.log_trocas, self.j_alvo)
            max_seq_obs = max((max_seq_corrida_direta(jg) for jg in jogos_ord), default=0)
            payload = {
                "versao_motor": VERSAO_MOTOR_P2_V4,
                "modo_execucao": self.modo_execucao,
                "regime": "V4_MAX_SEQ_LE_4",
                "escala_piloto_autorizada": ESCALA_PILOTO_AUTORIZADA,
                "quantidade_jogos": len(jogos_ord),
                "max_seq": max_seq_obs,
                "sha256_jogos_canonicos": sha256_jogos_canonicos(jogos_ord),
                "chave_desempate_sha256": chave_sha,
                "log_trocas_len": len(self.log_trocas),
                "log_trocas_sha256": hashlib.sha256(raw_log).hexdigest(),
                "metricas_impl1": aval,
                "metadados": dict(metadados or {}),
                "jogos": jogos_ord,
            }
            raw_bytes = (json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + "\n").encode("utf-8")
            tmp_path = destino.with_name(f".{destino.name}.tmp")
            exigir(not tmp_path.exists(), f"RESIDUO_TEMPORARIO_DETECTADO: {tmp_path}")
            destino.parent.mkdir(parents=True, exist_ok=True)
            with open(tmp_path, "wb") as fh:
                fh.write(raw_bytes)
                fh.flush()
                os.fsync(fh.fileno())
            relido = tmp_path.read_bytes()
            exigir(relido == raw_bytes, "FALHA_RELEITURA_TEMPORARIO_CARTEIRA")
            os.rename(tmp_path, destino)
            return {
                "caminho": str(destino),
                "bytes": len(raw_bytes),
                "sha256_arquivo": hashlib.sha256(raw_bytes).hexdigest(),
                "sha256_jogos_canonicos": payload["sha256_jogos_canonicos"],
            }
        finally:
            self._log_lock.release()


# =============================================================================
# ORQUESTRADORES EXTERNOS A CLASSE (INTERAGEM EXCLUSIVAMENTE PELAS 9 OPERACOES)
# =============================================================================


def carregar_carteira_v4(motor, jogos):
    validar_escala_p2_v4(motor.j_alvo, motor.modo_execucao, "carregar_carteira_v4.j_alvo")
    exigir(
        isinstance(jogos, (list, tuple)) and 1 <= len(jogos) <= motor.j_alvo,
        f"ESCALA_NAO_AUTORIZADA_P2_V4 (carregar_carteira_v4.len): recebido {len(jogos) if isinstance(jogos, (list, tuple)) else type(jogos).__name__}, j_alvo={motor.j_alvo}",
    )
    for idx, jg in enumerate(jogos):
        exigir(isinstance(jg, (list, tuple)) and len(jg) == 15, f"BILHETE_INVALIDO_IDX_{idx}")
        for d in jg:
            exigir(type(d) is int and 1 <= d <= 25, f"DEZENA_INVALIDA_IDX_{idx}")
        t_z = tuple(sorted(set(d - 1 for d in jg)))
        exigir(len(t_z) == 15, f"DEZENA_DUPLICADA_BILHETE_{idx}")
        motor.aplicar_insercao_fase1(t_z, mascara_z(t_z))


def executar_fase1_v4(
    motor,
    *,
    semente,
    configuracao="ESTR_ESPECTRAL",
    residuo_r=0,
    b_cand_total=32,
    v_dom_cache=None,
    monitor=None,
):
    validar_escala_p2_v4(motor.j_alvo, motor.modo_execucao, "executar_fase1_v4.j_alvo")
    exigir(configuracao in CONFIGURACOES_V4_PERMITIDAS, f"CONFIGURACAO_INVALIDA: {configuracao!r}")
    exigir(type(residuo_r) is int and 0 <= residuo_r < 25, f"RESIDUO_R_INVALIDO: {residuo_r!r}")
    est0 = motor.obter_metricas()
    exigir(est0["J"] == 0, "FASE1_EXIGE_MOTOR_VAZIO")

    norm_info = validar_norm_1e_spec()
    if monitor is not None:
        monitor.iniciar_fase("fase1")
    t0 = time.perf_counter()
    rng_f1 = random.Random()
    rng_f1.seed(int(semente), version=2)

    telem = {
        "avaliados_fase1": 0,
        "rejeitados_fase1": {
            "max_seq_ge_5": 0,
            "fora_dominio_D_estr": 0,
            "duplicata": 0,
            "intersecao_14": 0,
        },
        "fallbacks": {
            "fb1_acionamentos": 0,
            "fb2_acionamentos": 0,
            "fb3_acionamentos": 0,
        },
    }
    ctx = {
        "rng_f1": rng_f1,
        "configuracao": configuracao,
        "residuo_r": residuo_r,
        "b_cand_total": int(b_cand_total),
        "telemetria": telem,
        "v_dom_cache": v_dom_cache,
        "bitboard_z": [0] * _UNIVERSO,
        "bitboard_len": 0,
    }
    for k_idx in range(1, motor.j_alvo + 1):
        motor.aplicar_insercao_fase1(passo_fase1_ctx=ctx)
        if monitor is not None:
            if k_idx % 1000 == 0:
                monitor.verificar_limites("fase1", f"jogo_{k_idx}", amostra_memoria=True)
                est_cp = motor.obter_metricas()
                monitor.registrar_checkpoint(
                    "fase1",
                    f"jogo_{k_idx}",
                    {
                        "J_atual": k_idx,
                        "F_atual": round(float(est_cp["funcao_objetivo_F"]), 8),
                        "cv300_pct": round(float(est_cp["cv300_pct"]), 6),
                        "pares_13": est_cp["pares_13"],
                        "pares_14": est_cp["pares_14"],
                        "cov4": est_cp["cobertura_unicos"]["4"],
                        "avaliados_fase1": telem["avaliados_fase1"],
                        "fallbacks": dict(telem["fallbacks"]),
                    },
                )
            elif k_idx % 100 == 0:
                monitor.verificar_limites("fase1", f"jogo_{k_idx}", amostra_memoria=False)

    dt = time.perf_counter() - t0
    est_fim = motor.obter_metricas(incluir_chave_desempate=True, rng_hash_estado=rng_f1)
    if monitor is not None:
        monitor.encerrar_fase(
            "fase1",
            {
                "J": est_fim["J"],
                "tempo_fase1_s": round(dt, 4),
                "F_pos_fase1": round(float(est_fim["funcao_objetivo_F"]), 12),
                "cv300_pct": round(float(est_fim["cv300_pct"]), 6),
                "ss_obs": est_fim["ss_obs"],
                "pares_13": est_fim["pares_13"],
                "pares_14": est_fim["pares_14"],
                "cov4": est_fim["cobertura_unicos"]["4"],
                "assinaturas_distintas": est_fim["assinaturas_distintas"],
                "fallbacks": dict(telem["fallbacks"]),
            },
        )
    return {
        "tempo_fase1_s": round(dt, 4),
        "configuracao": configuracao,
        "residuo_r": residuo_r if configuracao != "ESTR_ESPECTRAL" else None,
        "norm_1e": norm_info,
        "telemetria": telem,
        "quadras_raras_20_pos_fase1": est_fim["quadras_raras_20"],
        "estado_pos_fase1": est_fim,
        "prng_f1_state_sha256_final": sha256_prng_state_forense(rng_f1),
        "v_dom_cache_usado": ctx["v_dom_cache"] is not None,
    }


def executar_fase2_v4(
    motor,
    *,
    semente,
    configuracao="ESTR_ESPECTRAL",
    residuo_r=0,
    max_iter_2a=1000,
    max_tentativas_2b=80_000,
    max_verif_exatas_2b=4_000,
    max_tentativas_2c=80_000,
    max_verif_exatas_2c=4_000,
    cv300_alvo_2b_pct=0.25,
    piso_F_frac=None,
    bloco_snapshot_k=50,
    avaliador_impl2=None,
    monitor=None,
):
    validar_escala_p2_v4(motor.j_alvo, motor.modo_execucao, "executar_fase2_v4.j_alvo")
    exigir(configuracao in CONFIGURACOES_V4_PERMITIDAS, f"CONFIGURACAO_INVALIDA: {configuracao!r}")
    est_ini = motor.obter_metricas()
    j = est_ini["J"]
    validar_escala_p2_v4(j, motor.modo_execucao, "executar_fase2_v4.len")
    exigir(not est_ini["fase2c_encerrada_por_rollback"], "FASE2C_BLOQUEADA_APOS_ROLLBACK")

    if piso_F_frac is None:
        piso_F_frac = Fraction(489, 500) if j in (250, 500) else Fraction(193, 200)

    modo_gs = configuracao == "ESTR_GS_PURO"
    t_total_0 = time.perf_counter()
    l_0 = est_ini["log_trocas_len"]
    quadras_raras_ini = dict(est_ini["quadras_raras_20"])

    # --- Fase 2A / 2A-GS ---
    if monitor is not None:
        monitor.iniciar_fase("fase2a")
    t_2a = time.perf_counter()
    rng_2a = random.Random()
    rng_2a.seed(int(semente) + 104729, version=2)
    aceitas_brutas_2a = 0
    motivo_2a = "ORCAMENTO_CONCLUIDO"

    for passo in range(max_iter_2a):
        prop = motor.obter_metricas(
            proposta_passo={"fase": "2A", "rng": rng_2a, "modo_gs": modo_gs, "residuo_r": residuo_r}
        )
        if prop["terminar"]:
            motivo_2a = prop["motivo"]
            break
        if not modo_gs:
            idx_m, zu_m, zv_m, _nz, _nm = prop["mov"]
            motor.aplicar_troca_aceita("2A", passo, idx_m, -1, zu_m, zv_m)
        else:
            idx_m, u_par, v_par, _nz, _nm = prop["mov"]
            motor.aplicar_troca_aceita(
                "2A-GS", passo, idx_m, -1, u_par[0], v_par[0], modo_gs=True, u_par=u_par, v_par=v_par
            )
        aceitas_brutas_2a += 1
        if monitor is not None and ((passo + 1) % 100 == 0):
            monitor.verificar_limites("fase2a", f"passo_{passo + 1}", amostra_memoria=True)

    dt_2a = time.perf_counter() - t_2a
    est_pos_2a = motor.obter_metricas()
    l_2a_fim = est_pos_2a["log_trocas_len"]
    exigir(l_2a_fim == l_0 + aceitas_brutas_2a, "CONTABILIDADE_LOG_2A_INCONSISTENTE")
    if monitor is not None:
        monitor.encerrar_fase(
            "fase2a",
            {
                "tempo_2a_s": round(dt_2a, 4),
                "motivo_2a": motivo_2a,
                "aceitas_brutas_2a": aceitas_brutas_2a,
                "ss_obs_int": est_pos_2a["ss_obs_int"],
                "cv300_pct": round(float(est_pos_2a["cv300_pct"]), 6),
                "F_pos_2a": round(float(est_pos_2a["funcao_objetivo_F"]), 12),
            },
        )

    # --- Fase 2B / 2B-GS ---
    if monitor is not None:
        monitor.iniciar_fase("fase2b")
    t_2b = time.perf_counter()
    rng_2bc = random.Random()
    rng_2bc.seed(int(semente) + 209713, version=2)
    ctx_2b = {"tent_2b": 0, "pares_baixos": [], "pares_altos": []}
    verif_2b = 0
    aceitas_brutas_2b = 0
    rejeitadas_pos_2b = 0
    descartes_2b = {}
    est_corrente = est_pos_2a
    pode_2b = (est_corrente["ss_obs_int"] == 0) if est_corrente["ss_obs_int"] is not None else (abs(est_corrente["ss_obs"]) <= 1e-12)

    while (
        pode_2b
        and ctx_2b["tent_2b"] < max_tentativas_2b
        and verif_2b < max_verif_exatas_2b
        and est_corrente["cv300_pct"] > cv300_alvo_2b_pct
    ):
        prop = motor.obter_metricas(
            proposta_passo={
                "fase": "2B",
                "ctx": ctx_2b,
                "rng": rng_2bc,
                "modo_gs": modo_gs,
                "residuo_r": residuo_r,
            }
        )
        desc = prop.get("descarte")
        if desc is not None:
            descartes_2b[desc] = descartes_2b.get(desc, 0) + 1
            if monitor is not None and (ctx_2b["tent_2b"] % 500 == 0):
                monitor.verificar_limites("fase2b", f"tent_{ctx_2b['tent_2b']}", amostra_memoria=True)
            continue
        verif_2b += 1
        if not prop.get("aceitar"):
            rejeitadas_pos_2b += 1
            if monitor is not None and (ctx_2b["tent_2b"] % 500 == 0):
                monitor.verificar_limites("fase2b", f"tent_{ctx_2b['tent_2b']}", amostra_memoria=True)
            continue
        if not modo_gs:
            idx_i, idx_j, zu, zv = prop["mov"]
            motor.aplicar_troca_aceita("2B", ctx_2b["tent_2b"], idx_i, idx_j, zu, zv)
        else:
            idx_i, idx_j, u_par, v_par = prop["mov"]
            motor.aplicar_troca_aceita(
                "2B-GS",
                ctx_2b["tent_2b"],
                idx_i,
                idx_j,
                u_par[0],
                v_par[0],
                modo_gs=True,
                u_par=u_par,
                v_par=v_par,
            )
        aceitas_brutas_2b += 1
        est_corrente = motor.obter_metricas()
        if monitor is not None and (ctx_2b["tent_2b"] % 500 == 0):
            monitor.verificar_limites("fase2b", f"tent_{ctx_2b['tent_2b']}", amostra_memoria=True)

    dt_2b = time.perf_counter() - t_2b
    est_pos_2b = motor.obter_metricas()
    l_2b_fim = est_pos_2b["log_trocas_len"]
    exigir(l_2b_fim == l_2a_fim + aceitas_brutas_2b, "CONTABILIDADE_LOG_2B_INCONSISTENTE")
    exigir(
        ctx_2b["tent_2b"] == verif_2b + sum(descartes_2b.values()),
        "RECONCILIACAO_TENT_2B_FALHOU",
    )
    exigir(verif_2b == aceitas_brutas_2b + rejeitadas_pos_2b, "RECONCILIACAO_VERIF_2B_FALHOU")
    if monitor is not None:
        monitor.encerrar_fase(
            "fase2b",
            {
                "tempo_2b_s": round(dt_2b, 4),
                "tent_2b": ctx_2b["tent_2b"],
                "verif_exatas_2b": verif_2b,
                "aceitas_brutas_2b": aceitas_brutas_2b,
                "cv300_pct": round(float(est_pos_2b["cv300_pct"]), 6),
                "cv300_quadrado_frac": est_pos_2b["cv300_quadrado_frac"],
                "F_pos_2b": round(float(est_pos_2b["funcao_objetivo_F"]), 12),
                "pares_13": est_pos_2b["pares_13"],
            },
        )

    # --- Fase 2C / 2C-GS ---
    if monitor is not None:
        monitor.iniciar_fase("fase2c")
    t_2c = time.perf_counter()
    l_2c_ini = l_2b_fim
    motor.atualizar_contadores_ou_log(
        contadores_set={"tent_2c": 0, "verif_exatas_2c": 0, "trocas_2c": 0, "bloco_id": 0},
        motivo_2c="ORCAMENTO_CONCLUIDO",
    )
    f_ini_2c = float(est_pos_2b["funcao_objetivo_F"])
    regime_acima_piso = Fraction.from_float(f_ini_2c) >= piso_F_frac
    cov4_completa_ini_2c = (
        est_pos_2b["cobertura_unicos"]["4"] == _TAM_COV4
        and est_pos_2b["cobertura_unicos"]["3"] == _TAM_COV3
        and est_pos_2b["cobertura_unicos"]["2"] == _TAM_COV2
        and est_pos_2b["cobertura_unicos"]["1"] == _TAM_COV1
    )
    snapshot_atual = motor.capturar_snapshot(rng_2bc)
    l_snap = snapshot_atual["log_trocas_len"]
    l_pre_rb = None
    l_pos_rb = None
    rollback_info = None

    ctx_2c = {"top_p13": []}
    tent_2c_local = 0
    verif_2c_local = 0
    aceitas_brutas_2c = 0
    rejeitadas_pos_2c = 0
    descartes_2c = {}
    pode_2c = (est_pos_2b["ss_obs_int"] == 0) if est_pos_2b["ss_obs_int"] is not None else (abs(est_pos_2b["ss_obs"]) <= 1e-12)

    while (
        pode_2c
        and rollback_info is None
        and tent_2c_local < max_tentativas_2c
        and verif_2c_local < max_verif_exatas_2c
    ):
        prop = motor.obter_metricas(
            proposta_passo={
                "fase": "2C",
                "ctx": ctx_2c,
                "rng": rng_2bc,
                "piso_F_frac": piso_F_frac,
                "regime_acima_piso": regime_acima_piso,
                "modo_gs": modo_gs,
                "residuo_r": residuo_r,
            }
        )
        tent_2c_local += 1
        desc = prop.get("descarte")
        if desc is not None:
            descartes_2c[desc] = descartes_2c.get(desc, 0) + 1
            motor.atualizar_contadores_ou_log(contadores_delta={"tent_2c": 1})
            if monitor is not None and (tent_2c_local % 500 == 0):
                monitor.verificar_limites("fase2c", f"tent_{tent_2c_local}", amostra_memoria=True)
            continue

        verif_2c_local += 1
        if not prop.get("aceitar"):
            rejeitadas_pos_2c += 1
            motor.atualizar_contadores_ou_log(contadores_delta={"tent_2c": 1, "verif_exatas_2c": 1})
            if monitor is not None and (tent_2c_local % 500 == 0):
                monitor.verificar_limites("fase2c", f"tent_{tent_2c_local}", amostra_memoria=True)
            continue

        motor.atualizar_contadores_ou_log(contadores_delta={"tent_2c": 1, "verif_exatas_2c": 1})
        na_fronteira = bool(prop["na_fronteira"])
        snap_fronteira = motor.capturar_snapshot(rng_2bc) if na_fronteira else None

        if not modo_gs:
            idx_i, idx_j, zu, zv = prop["mov"]
            res_ap = motor.aplicar_troca_aceita(
                "2C", tent_2c_local, idx_i, idx_j, zu, zv, atualizar_trocas_2c=True
            )
        else:
            idx_i, idx_j, u_par, v_par = prop["mov"]
            res_ap = motor.aplicar_troca_aceita(
                "2C-GS",
                tent_2c_local,
                idx_i,
                idx_j,
                u_par[0],
                v_par[0],
                modo_gs=True,
                u_par=u_par,
                v_par=v_par,
                atualizar_trocas_2c=True,
            )
        aceitas_brutas_2c += 1
        f_prev = float(prop["f_prev"])

        if na_fronteira and snap_fronteira is not None:
            av_fr = motor.obter_metricas()
            f_ofic = float(av_fr["funcao_objetivo_F"])
            if avaliador_impl2 is not None:
                exp = motor.exportar_carteira()
                f_ofic = float(avaliador_impl2(exp["jogos"])["funcao_objetivo_F"])
            viol_cov = cov4_completa_ini_2c and av_fr["cobertura_unicos"]["4"] < _TAM_COV4
            if abs(f_ofic - f_prev) > 1e-12 or Fraction.from_float(f_ofic) < piso_F_frac or viol_cov:
                l_snap = snap_fronteira["log_trocas_len"]
                l_pre_rb = av_fr["log_trocas_len"]
                rollback_info = motor.executar_rollback(snap_fronteira, "FRONT_DIVERGENCIA_OU_PISO")
                l_pos_rb = rollback_info["L_pos_rb"]
                break

        if res_ap["contadores_fase2c"]["trocas_2c"] % bloco_snapshot_k == 0:
            av_bl = motor.obter_metricas()
            f_bl = float(av_bl["funcao_objetivo_F"])
            if avaliador_impl2 is not None:
                exp = motor.exportar_carteira()
                f_bl = float(avaliador_impl2(exp["jogos"])["funcao_objetivo_F"])
            viol_cov = cov4_completa_ini_2c and av_bl["cobertura_unicos"]["4"] < _TAM_COV4
            ss_ok = (av_bl["ss_obs_int"] == 0) if av_bl["ss_obs_int"] is not None else (abs(av_bl["ss_obs"]) <= 1e-12)
            violou_bloco = (
                (regime_acima_piso and Fraction.from_float(f_bl) < piso_F_frac)
                or av_bl["pares_14"] > 0
                or (not ss_ok)
                or viol_cov
                or abs(f_bl - f_prev) > 1e-12
            )
            if violou_bloco:
                l_snap = snapshot_atual["log_trocas_len"]
                l_pre_rb = av_bl["log_trocas_len"]
                rollback_info = motor.executar_rollback(snapshot_atual, "AUDITORIA_BLOCO_50_TROCAS")
                l_pos_rb = rollback_info["L_pos_rb"]
                break
            motor.atualizar_contadores_ou_log(contadores_delta={"bloco_id": 1})
            snapshot_atual = motor.capturar_snapshot(rng_2bc)
            l_snap = snapshot_atual["log_trocas_len"]

        if monitor is not None and (tent_2c_local % 500 == 0):
            monitor.verificar_limites("fase2c", f"tent_{tent_2c_local}", amostra_memoria=True)

    dt_2c = time.perf_counter() - t_2c
    est_pos_2c = motor.obter_metricas(incluir_chave_desempate=True, rng_hash_estado=rng_2bc)
    l_final = est_pos_2c["log_trocas_len"]
    revertidas_2c = (l_pre_rb - l_snap) if rollback_info is not None else 0
    aceitas_liq_2c = aceitas_brutas_2c - revertidas_2c
    total_aceitas_brutas = aceitas_brutas_2a + aceitas_brutas_2b + aceitas_brutas_2c
    total_aceitas_liq = total_aceitas_brutas - revertidas_2c

    exigir(tent_2c_local == verif_2c_local + sum(descartes_2c.values()), "RECONCILIACAO_TENT_2C_FALHOU")
    exigir(verif_2c_local == aceitas_brutas_2c + rejeitadas_pos_2c, "RECONCILIACAO_VERIF_2C_FALHOU")
    exigir(0 <= revertidas_2c <= aceitas_brutas_2c, "REVERTIDAS_2C_FORA_FAIXA")
    exigir(total_aceitas_liq == l_final - l_0, "RECONCILIACAO_GLOBAL_LOG_FALHOU")

    if monitor is not None:
        monitor.encerrar_fase(
            "fase2c",
            {
                "tempo_2c_s": round(dt_2c, 4),
                "tent_2c": tent_2c_local,
                "verif_exatas_2c": verif_2c_local,
                "aceitas_brutas_2c": aceitas_brutas_2c,
                "revertidas_rollback": revertidas_2c,
                "cv300_pct": round(float(est_pos_2c["cv300_pct"]), 6),
                "F_pos_2c": round(float(est_pos_2c["funcao_objetivo_F"]), 12),
                "pares_13": est_pos_2c["pares_13"],
                "pares_14": est_pos_2c["pares_14"],
                "assinaturas_distintas": est_pos_2c["assinaturas_distintas"],
            },
        )

    return {
        "tempo_fase2_total_s": round(time.perf_counter() - t_total_0, 4),
        "configuracao": configuracao,
        "residuo_r": residuo_r if configuracao != "ESTR_ESPECTRAL" else None,
        "comprimentos_log_trocas": {
            "L_0": l_0,
            "L_2a_fim": l_2a_fim,
            "L_2b_fim": l_2b_fim,
            "L_2c_ini": l_2c_ini,
            "L_snap": l_snap,
            "L_pre_rb": l_pre_rb,
            "L_pos_rb": l_pos_rb,
            "L_final": l_final,
        },
        "reconciliacao_global_movimentos": {
            "total_aceitas_brutas": total_aceitas_brutas,
            "total_revertidas_rollback": revertidas_2c,
            "total_aceitas_liquidas": total_aceitas_liq,
            "L_final_menos_L_0": l_final - l_0,
            "identidade_fechada_ok": total_aceitas_liq == (l_final - l_0),
        },
        "estagio_2a": {
            "tempo_s": round(dt_2a, 4),
            "motivo_encerramento": motivo_2a,
            "aceitas_brutas": aceitas_brutas_2a,
            "revertidas_rollback": 0,
            "aceitas_liquidas": aceitas_brutas_2a,
            "estado_pos_2a": est_pos_2a,
        },
        "estagio_2b": {
            "tempo_s": round(dt_2b, 4),
            "tent_fase": ctx_2b["tent_2b"],
            "verif_exatas": verif_2b,
            "tentativas_descartadas_por_motivo": descartes_2b,
            "aceitas_brutas": aceitas_brutas_2b,
            "rejeitadas_pos_verificacao": rejeitadas_pos_2b,
            "revertidas_rollback": 0,
            "aceitas_liquidas": aceitas_brutas_2b,
            "estado_pos_2b": est_pos_2b,
        },
        "estagio_2c": {
            "tempo_s": round(dt_2c, 4),
            "tent_fase": tent_2c_local,
            "verif_exatas": verif_2c_local,
            "tentativas_descartadas_por_motivo": descartes_2c,
            "aceitas_brutas": aceitas_brutas_2c,
            "rejeitadas_pos_verificacao": rejeitadas_pos_2c,
            "revertidas_rollback": revertidas_2c,
            "aceitas_liquidas": aceitas_liq_2c,
            "contadores": dict(est_pos_2c["contadores_fase2c"]),
            "motivo_encerramento_2c": est_pos_2c["motivo_encerramento_2c"],
            "fase2c_encerrada_por_rollback": est_pos_2c["fase2c_encerrada_por_rollback"],
            "rollback_info": rollback_info,
            "estado_pos_2c": est_pos_2c,
        },
        "quadras_raras_20_inicio_fase2": quadras_raras_ini,
        "quadras_raras_20_fim_fase2": dict(est_pos_2c["quadras_raras_20"]),
        "estado_pos_fase2": est_pos_2c,
    }


def _main_cli(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) in (2, 3) and args[0] == "--teste-escala":
        raw_j = args[1]
        modo = args[2] if len(args) == 3 else "piloto"
        try:
            j_val = int(raw_j)
        except ValueError as exc:
            raise RuntimeError(f"ESCALA_NAO_AUTORIZADA_P2_V4 (CLI): valor nao inteiro {raw_j!r}") from exc
        validar_escala_p2_v4(j_val, modo, "motor_v4_p2_j10000.CLI")
        print(json.dumps({"ok": True, "J": j_val, "modo": modo}, ensure_ascii=True))
        return 0
    raise RuntimeError("USO_CLI_MOTOR_V4_P2: --teste-escala <J> [piloto|paridade]")


if __name__ == "__main__":
    raise SystemExit(_main_cli())
