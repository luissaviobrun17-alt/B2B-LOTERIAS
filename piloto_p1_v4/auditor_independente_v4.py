# -*- coding: utf-8 -*-
"""
AUDITOR INDEPENDENTE V4 (AUDITOR_3 - PORTAO P1-V4, M10)
=======================================================
Arquivo fisicamente separado de IMPL_1 e IMPL_2:
  - Proibido importar motor_v4_p1, etapa1_regras_oficiais, etapa2_funcao_objetivo,
    leitor ou typing;
  - Proibido qualquer import dinamico, execucao dinamica, alias ou acesso indireto
    (__import__, importlib, runpy, exec, eval, compile, getattr, setattr, builtins);
  - Executado exclusivamente em subprocesso isolado: python -I -S -B;
  - Classificacao fail-closed de sys.modules com fronteira de diretorio via
    os.path.commonpath e excecao nominal fechada stdlib_canonical_alias restrita
    estritamente ao par ("os.path", "ntpath") sob 6 condicoes cumulativas (Adendo 1);
  - Recalculo integral do zero a partir do artefato persistido da carteira sem
    reuso de bitmask para max_seq ou para intersecoes pareadas.
"""

from fractions import Fraction
import hashlib
import itertools
import json
import math
import os
import platform
import struct
import sys
import sysconfig

VERSAO_AUDITOR_3 = "1.0.0-auditor-independente-v4"
REF_SYS_VERSION = "3.12.10 (tags/v3.12.10:0cc8128, Apr  8 2025, 12:21:36) [MSC v.1943 64 bit (AMD64)]"
REF_SYS_VERSION_INFO = (3, 12, 10, "final", 0)
REF_EXECUTABLE_SHA256 = "4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a"
NORM_1E_EXPECTED_BYTES = 1395
NORM_1E_EXPECTED_SHA256 = "d892cfecd3eec19179d907bebda7d273cfbbb7547c3176d1d47da723a9bf458f"
CERT_NUCLEO_V4_EXPECTED_BYTES = 925
CERT_NUCLEO_V4_EXPECTED_SHA256 = "f3e75783e43574c27cc395732a6f7310ef53716bc1609ebfbe0f0a2be5bf4200"

IMPORTS_ESTATICOS_DECLARADOS = (
    "fractions",
    "hashlib",
    "itertools",
    "json",
    "math",
    "os",
    "platform",
    "struct",
    "sys",
    "sysconfig",
)

ESPACO_SIMPLES = 3_268_760
MOLDURA_5X5 = frozenset({1, 2, 3, 4, 5, 6, 10, 11, 15, 16, 20, 21, 22, 23, 24, 25})
QUADRAS_RARAS_20 = (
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


def exigir(cond, msg):
    if not cond:
        raise RuntimeError(f"AUDITOR_3_FALHA: {msg}")


def _sha256_arquivo(caminho):
    h = hashlib.sha256()
    total = 0
    with open(caminho, "rb") as fh:
        while True:
            bloco = fh.read(65536)
            if not bloco:
                break
            total += len(bloco)
            h.update(bloco)
    return h.hexdigest(), total


def _contido_em_diretorio(caminho_alvo, diretorio_base):
    try:
        alvo_norm = os.path.normcase(os.path.realpath(caminho_alvo))
        base_norm = os.path.normcase(os.path.realpath(diretorio_base))
        return os.path.commonpath([alvo_norm, base_norm]) == base_norm
    except ValueError:
        return False


def coletar_cabecalho_ambiente_referencia():
    """Unica funcao autorizada a ler sys.flags.optimize (cabecalho de ambiente, sem ramificacao algoritmica)."""
    real_exe = os.path.realpath(sys.executable)
    exe_sha, exe_bytes = _sha256_arquivo(real_exe)
    flags = sys.flags
    return {
        "sys_version": sys.version,
        "sys_version_info": [
            flags_v for flags_v in (
                sys.version_info.major,
                sys.version_info.minor,
                sys.version_info.micro,
                sys.version_info.releaselevel,
                sys.version_info.serial,
            )
        ],
        "platform_platform": platform.platform(),
        "platform_machine": platform.machine(),
        "sys_byteorder": sys.byteorder,
        "sys_executable": sys.executable,
        "sys_executable_realpath": real_exe,
        "executable_bytes": exe_bytes,
        "executable_sha256": exe_sha,
        "executable_sha256_coincide_rev14": exe_sha == REF_EXECUTABLE_SHA256,
        "pythonhashseed_ambiente": os.environ.get("PYTHONHASHSEED"),
        "sys_flags": {
            "isolated": int(flags.isolated),
            "ignore_environment": int(flags.ignore_environment),
            "no_site": int(flags.no_site),
            "no_user_site": int(flags.no_user_site),
            "safe_path": bool(flags.safe_path),
            "dont_write_bytecode": int(flags.dont_write_bytecode),
            "optimize": int(flags.optimize),
            "hash_randomization": int(flags.hash_randomization),
        },
        "base_prefix_realpath": os.path.realpath(sys.base_prefix),
        "base_exec_prefix_realpath": os.path.realpath(sys.base_exec_prefix),
        "pai_executavel_realpath": os.path.dirname(real_exe),
    }


def verificar_independencia_dinamica_121():
    """
    Executa verificacao dinamica fail-closed de sys.modules, sys.path, .pth e Adendo 1
    no subprocesso isolado python -I -S -B.
    """
    cab = coletar_cabecalho_ambiente_referencia()
    sf = cab["sys_flags"]
    falhas = []

    if sf["isolated"] != 1 or sf["ignore_environment"] != 1 or sf["no_site"] != 1 or sf["no_user_site"] != 1 or not sf["safe_path"] or sf["dont_write_bytecode"] != 1:
        falhas.append("FLAGS_ISOLAMENTO_M10_NAO_CONFORMES")
    if cab["sys_version"] != REF_SYS_VERSION or tuple(cab["sys_version_info"]) != REF_SYS_VERSION_INFO:
        falhas.append("VERSAO_CPYTHON_DIVERGENTE")
    if not cab["executable_sha256_coincide_rev14"]:
        falhas.append("EXECUTABLE_SHA256_DIVERGENTE")

    pai_exe_norm = os.path.normcase(cab["pai_executavel_realpath"])
    if os.path.normcase(cab["base_prefix_realpath"]) != pai_exe_norm:
        falhas.append("BASE_PREFIX_DIVERGENTE_PAI_EXECUTAVEL")
    if os.path.normcase(cab["base_exec_prefix_realpath"]) != pai_exe_norm:
        falhas.append("BASE_EXEC_PREFIX_DIVERGENTE_PAI_EXECUTAVEL")

    site_carregado = "site" in sys.modules
    if site_carregado:
        falhas.append("SITE_CARREGADO_EM_SYS_MODULES")

    typing_presentes = [k for k in ("typing", "typing.io", "typing.re") if k in sys.modules]
    if typing_presentes:
        falhas.append(f"TYPING_PROIBIDO_PRESENTE_ADENDO1:{typing_presentes}")

    paths_cfg = sysconfig.get_paths()
    dir_stdlib = os.path.realpath(paths_cfg["stdlib"])
    dir_platstdlib = os.path.realpath(paths_cfg["platstdlib"])
    dir_purelib = os.path.realpath(paths_cfg["purelib"])
    dir_platlib = os.path.realpath(paths_cfg["platlib"])
    dir_dlls_bp = os.path.realpath(os.path.join(sys.base_prefix, "DLLs"))
    dir_dlls_bep = os.path.realpath(os.path.join(sys.base_exec_prefix, "DLLs"))

    site_packages_em_sys_path = []
    pth_encontrados = []
    for p in sys.path:
        if not p:
            continue
        p_real = os.path.realpath(p)
        p_low = os.path.normcase(p_real)
        partes = p_low.split(os.sep)
        if "site-packages" in partes or _contido_em_diretorio(p_real, dir_purelib) or _contido_em_diretorio(p_real, dir_platlib):
            site_packages_em_sys_path.append(p)
        if os.path.isdir(p_real):
            try:
                for nome_arq in sorted(os.listdir(p_real)):
                    if nome_arq.lower().endswith(".pth"):
                        pth_encontrados.append(os.path.join(p_real, nome_arq))
            except OSError:
                pass

    if site_packages_em_sys_path:
        falhas.append("SITE_PACKAGES_EM_SYS_PATH")
    if pth_encontrados:
        falhas.append("PTH_ENCONTRADO_EM_SYS_PATH")

    script_real = os.path.realpath(__file__)
    script_sha, script_bytes = _sha256_arquivo(script_real)
    script_norm = os.path.normcase(script_real)

    inventario = []
    modulos_origem_nao_stdlib = []
    modulos_sem_spec_ou_origin = []
    adendo1_os_path_evidencia = None

    # Pre-verificacao independente de ntpath para o Adendo 1
    ntpath_conforme = False
    if "ntpath" in sys.modules:
        nt_mod = sys.modules["ntpath"]
        try:
            nt_spec = nt_mod.__spec__
        except AttributeError:
            nt_spec = None
        if nt_spec is not None and nt_spec.origin == "frozen" and "ntpath" in sys.stdlib_module_names:
            ntpath_conforme = True

    for nome in sorted(sys.modules.keys()):
        mod = sys.modules[nome]
        if mod is None:
            modulos_sem_spec_ou_origin.append({"nome": nome, "motivo": "valor_none"})
            inventario.append({"nome": nome, "spec_origin": None, "classificacao": "NAO_CONFORME_VALOR_NONE"})
            continue

        try:
            spec = mod.__spec__
        except AttributeError:
            spec = None
        try:
            mod_file = mod.__file__
        except AttributeError:
            mod_file = None
        try:
            mod_name = mod.__name__
        except AttributeError:
            mod_name = None

        # Excecao normativa 1: __main__ (proprio script auditor_independente_v4.py)
        if nome == "__main__":
            if mod_file is not None and os.path.normcase(os.path.realpath(mod_file)) == script_norm:
                inventario.append(
                    {
                        "nome": nome,
                        "spec_origin": spec.origin if spec is not None else mod_file,
                        "real_origin": script_real,
                        "sha256": script_sha,
                        "bytes": script_bytes,
                        "classificacao": "main_script_auditor",
                    }
                )
            else:
                modulos_origem_nao_stdlib.append({"nome": nome, "origin": mod_file, "motivo": "main_divergente"})
                inventario.append({"nome": nome, "spec_origin": mod_file, "classificacao": "NAO_CONFORME_MAIN"})
            continue

        # Adendo 1: excecao nominal fechada estritamente para ("os.path", "ntpath")
        if nome == "os.path":
            c1 = ("ntpath" in sys.modules) and (sys.modules["os.path"] is sys.modules["ntpath"])
            c2 = ("ntpath" in sys.modules) and (os.path is sys.modules["ntpath"])
            c3 = c1 and (spec is not None) and (spec is sys.modules["ntpath"].__spec__)
            c4 = (mod_name == "ntpath") and (spec is not None) and (spec.name == "ntpath") and (spec.origin == "frozen")
            c5 = ntpath_conforme
            c6 = "os" in sys.stdlib_module_names
            todas_6 = c1 and c2 and c3 and c4 and c5 and c6
            adendo1_os_path_evidencia = {
                "cond_1_sys_modules_os_path_is_ntpath": c1,
                "cond_2_os_path_is_sys_modules_ntpath": c2,
                "cond_3_spec_identico": c3,
                "cond_4_name_e_origin_frozen": c4,
                "cond_5_ntpath_conforme_frozen": c5,
                "cond_6_raiz_os_em_stdlib": c6,
                "todas_6_condicoes_satisfeitas": todas_6,
            }
            if todas_6:
                inventario.append(
                    {
                        "nome": "os.path",
                        "spec_origin": "frozen",
                        "alvo_canonico": "ntpath",
                        "classificacao": "stdlib_canonical_alias",
                    }
                )
            else:
                modulos_origem_nao_stdlib.append({"nome": nome, "motivo": "adendo1_os_path_falhou"})
                inventario.append({"nome": nome, "spec_origin": spec.origin if spec is not None else None, "classificacao": "NAO_CONFORME_OS_PATH"})
            continue

        if spec is None or spec.origin is None:
            modulos_sem_spec_ou_origin.append({"nome": nome, "spec_origin": None})
            inventario.append({"nome": nome, "spec_origin": None, "classificacao": "NAO_CONFORME_SEM_SPEC_OU_ORIGIN"})
            continue

        origin = spec.origin
        if origin == "built-in":
            if nome in sys.builtin_module_names:
                inventario.append({"nome": nome, "spec_origin": "built-in", "classificacao": "builtin"})
            else:
                modulos_origem_nao_stdlib.append({"nome": nome, "origin": origin, "motivo": "builtin_fora_lista"})
                inventario.append({"nome": nome, "spec_origin": origin, "classificacao": "NAO_CONFORME_BUILTIN"})
            continue

        if origin == "frozen":
            if nome in sys.stdlib_module_names:
                inventario.append({"nome": nome, "spec_origin": "frozen", "classificacao": "frozen"})
            else:
                modulos_origem_nao_stdlib.append({"nome": nome, "origin": origin, "motivo": "frozen_fora_stdlib"})
                inventario.append({"nome": nome, "spec_origin": origin, "classificacao": "NAO_CONFORME_FROZEN"})
            continue

        raiz_nome = nome.split(".")[0]
        nome_em_stdlib = (nome in sys.stdlib_module_names) or (raiz_nome in sys.stdlib_module_names)
        real_origin = os.path.realpath(origin)
        low_parts = os.path.normcase(real_origin).split(os.sep)
        em_site_pkg = (
            "site-packages" in low_parts
            or _contido_em_diretorio(real_origin, dir_purelib)
            or _contido_em_diretorio(real_origin, dir_platlib)
        )

        if em_site_pkg or not nome_em_stdlib:
            modulos_origem_nao_stdlib.append({"nome": nome, "real_origin": real_origin, "motivo": "site_packages_ou_nome_fora_stdlib"})
            inventario.append({"nome": nome, "spec_origin": origin, "real_origin": real_origin, "classificacao": "NAO_CONFORME_ORIGEM"})
            continue

        if _contido_em_diretorio(real_origin, dir_stdlib) or _contido_em_diretorio(real_origin, dir_platstdlib):
            inventario.append({"nome": nome, "spec_origin": origin, "real_origin": real_origin, "classificacao": "stdlib_py"})
            continue

        dir_pai_orig = os.path.normcase(os.path.dirname(real_origin))
        em_dlls = (
            (dir_pai_orig == os.path.normcase(dir_dlls_bp) and _contido_em_diretorio(real_origin, dir_dlls_bp))
            or (dir_pai_orig == os.path.normcase(dir_dlls_bep) and _contido_em_diretorio(real_origin, dir_dlls_bep))
        )
        if em_dlls and real_origin.lower().endswith(".pyd") and (nome in sys.stdlib_module_names):
            inventario.append({"nome": nome, "spec_origin": origin, "real_origin": real_origin, "classificacao": "stdlib_extension_dlls"})
            continue

        modulos_origem_nao_stdlib.append({"nome": nome, "real_origin": real_origin, "motivo": "fora_fronteiras_stdlib_dlls"})
        inventario.append({"nome": nome, "spec_origin": origin, "real_origin": real_origin, "classificacao": "NAO_CONFORME_ORIGEM"})

    if modulos_origem_nao_stdlib:
        falhas.append("MODULOS_ORIGEM_NAO_STDLIB")
    if modulos_sem_spec_ou_origin:
        falhas.append("MODULOS_SEM_SPEC_OU_ORIGIN")

    arestas = [["auditor_independente_v4.py", mod_n] for mod_n in sorted(IMPORTS_ESTATICOS_DECLARADOS)]

    return {
        "cabecalho_ambiente": cab,
        "auditor_script_realpath": script_real,
        "auditor_script_sha256": script_sha,
        "auditor_script_bytes": script_bytes,
        "site_carregado": site_carregado,
        "typing_modulos_presentes": typing_presentes,
        "site_packages_em_sys_path": site_packages_em_sys_path,
        "pth_em_sys_path": pth_encontrados,
        "diretorios_oficiais": {
            "stdlib": dir_stdlib,
            "platstdlib": dir_platstdlib,
            "DLLs_base_prefix": dir_dlls_bp,
            "DLLs_base_exec_prefix": dir_dlls_bep,
            "purelib_proibido": dir_purelib,
            "platlib_proibido": dir_platlib,
        },
        "adendo1_os_path_ntpath": adendo1_os_path_evidencia,
        "grafo_dependencias": {"arestas": arestas},
        "total_sys_modules": len(inventario),
        "inventario_sys_modules": inventario,
        "modulos_origem_nao_stdlib": modulos_origem_nao_stdlib,
        "modulos_sem_spec_ou_origin": modulos_sem_spec_ou_origin,
        "falhas": falhas,
        "independencia_verificada_ok": (
            len(falhas) == 0
            and not site_carregado
            and len(typing_presentes) == 0
            and len(site_packages_em_sys_path) == 0
            and len(pth_encontrados) == 0
            and len(modulos_origem_nao_stdlib) == 0
            and len(modulos_sem_spec_ou_origin) == 0
        ),
    }


def _max_seq_corrida_direta(jg_ordenado):
    """Contagem direta de corrida consecutiva sem uso de bitmask."""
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


def _reconstruir_tabela_np2_exata():
    tab = {}
    for c in range(5, 16):
        n0 = c
        n1 = 15 - c
        n2 = 15 - c
        n3 = c - 5
        fav = 0
        for x0 in range(max(0, 7), min(n0, 15) + 1):
            c0 = math.comb(n0, x0)
            for x1 in range(max(0, 11 - x0), min(n1, 15 - x0) + 1):
                c01 = c0 * math.comb(n1, x1)
                for x2 in range(max(0, 11 - x0), min(n2, 15 - x0 - x1) + 1):
                    x3 = 15 - x0 - x1 - x2
                    if 0 <= x3 <= n3:
                        fav += c01 * math.comb(n2, x2) * math.comb(n3, x3)
        tab[c] = fav
    return tab


def _norm_1e_selecionar_independente(aval_livres, cov_saturado, k_new):
    if len(aval_livres) == 0:
        raise RuntimeError("ABORTADO_SEM_CANDIDATO_N14_ZERO")
    for item in aval_livres:
        _cz, _hc, s_cov, sp, sd, s_dist, _suab, ss1 = item
        for v in (s_cov, sp, sd, s_dist, ss1):
            if not math.isfinite(v):
                raise RuntimeError("FLOAT_NAO_FINITO_NA_NORMALIZACAO_1E")
    if cov_saturado and len(aval_livres) >= 2 and k_new >= 2:
        min_sp = min(x[3] for x in aval_livres)
        max_sp = max(x[3] for x in aval_livres)
        span_sp = max_sp - min_sp
        min_sd = min(x[4] for x in aval_livres)
        max_sd = max(x[4] for x in aval_livres)
        span_sd = max_sd - min_sd
        min_uab = min(x[6] for x in aval_livres)
        max_uab = max(x[6] for x in aval_livres)
        span_uab = max_uab - min_uab
        min_ss1 = min(x[7] for x in aval_livres)
        max_ss1 = max(x[7] for x in aval_livres)
        span_ss1 = max_ss1 - min_ss1
        melhor_k = None
        melhor_i = None
        for item in aval_livres:
            cz, hc, _sc, sp, sd, _sdist, suab, ss1 = item
            n_sp = (sp - min_sp) / span_sp if span_sp > 1e-15 else 1.0
            n_sd = (sd - min_sd) / span_sd if span_sd > 1e-15 else 1.0
            n_uab = (max_uab - suab) / span_uab if span_uab > 0 else 1.0
            n_ss1 = (max_ss1 - ss1) / span_ss1 if span_ss1 > 1e-12 else 1.0
            j_aux = (((0.45 * n_sp) + (0.35 * n_sd)) + (0.15 * n_uab)) + (0.05 * n_ss1)
            if not math.isfinite(j_aux):
                raise RuntimeError("FLOAT_NAO_FINITO_NA_NORMALIZACAO_1E")
            ch = (round(j_aux, 12), -hc[13], -suab, tuple(-z for z in cz))
            if melhor_k is None or ch > melhor_k:
                melhor_k = ch
                melhor_i = item
        return melhor_i
    melhor_k = None
    melhor_i = None
    for item in aval_livres:
        cz, _hc, s_cov, sp, sd, s_dist, suab, _ss1 = item
        score = (((0.50 * s_cov) + (0.20 * sp)) + (0.15 * sd)) + (0.15 * s_dist)
        if not math.isfinite(score):
            raise RuntimeError("FLOAT_NAO_FINITO_NA_NORMALIZACAO_1E")
        ch = (round(score, 12), -suab, tuple(-z for z in cz))
        if melhor_k is None or ch > melhor_k:
            melhor_k = ch
            melhor_i = item
    return melhor_i


def auditar_norm_1e_independente():
    spec_obj = {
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
        "versao_norm_1e": "NORM_1E_V2_V4_REV1",
    }
    raw = json.dumps(spec_obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    sha = hashlib.sha256(raw).hexdigest()
    hash_ok = (len(raw) == NORM_1E_EXPECTED_BYTES) and (sha == NORM_1E_EXPECTED_SHA256)

    # Caso degenerado: todas amplitudes zero -> todos n_* = 1.0, j_aux = 1.0, desempate por -h_c[13], -suab, tuple(-z)
    hc_a = [0] * 16
    hc_b = [0] * 16
    hc_a[13] = 2
    hc_b[13] = 1
    cand_a = (0, 1, 2, 3, 5, 6, 7, 8, 10, 11, 12, 13, 15, 16, 17)
    cand_b = (0, 1, 2, 3, 5, 6, 7, 8, 10, 11, 12, 13, 15, 16, 18)
    lote_deg = [
        (cand_a, hc_a, 1.0, 0.985, 0.989, 1.0, 500, 0.0),
        (cand_b, hc_b, 1.0, 0.985, 0.989, 1.0, 500, 0.0),
    ]
    v_deg = _norm_1e_selecionar_independente(lote_deg, True, 10)
    deg_ok = v_deg[0] == cand_b

    # Caso degenerado com empate exato em j_aux, h_c[13] e suab -> vence lexicograficamente menor tuple(cand_z) (maior tuple(-z))
    hc_c = [0] * 16
    hc_c[13] = 1
    lote_tie = [
        (cand_b, hc_c, 1.0, 0.985, 0.989, 1.0, 500, 0.0),
        (cand_a, hc_c, 1.0, 0.985, 0.989, 1.0, 500, 0.0),
    ]
    v_tie = _norm_1e_selecionar_independente(lote_tie, True, 10)
    tie_ok = v_tie[0] == cand_a

    # Casos nao finitos: NaN, +Inf, -Inf devem disparar FLOAT_NAO_FINITO_NA_NORMALIZACAO_1E
    nao_finitos_ok = {}
    for rotulo, val_bad in (("nan", float("nan")), ("pos_inf", float("inf")), ("neg_inf", float("-inf"))):
        lote_bad = [
            (cand_a, hc_c, 1.0, val_bad, 0.989, 1.0, 500, 0.0),
            (cand_b, hc_c, 1.0, 0.985, 0.989, 1.0, 500, 0.0),
        ]
        bloq = False
        try:
            _norm_1e_selecionar_independente(lote_bad, True, 10)
        except RuntimeError as exc:
            bloq = "FLOAT_NAO_FINITO_NA_NORMALIZACAO_1E" in str(exc)
        nao_finitos_ok[rotulo] = bloq

    lote_vazio_ok = False
    try:
        _norm_1e_selecionar_independente([], True, 10)
    except RuntimeError as exc:
        lote_vazio_ok = "ABORTADO_SEM_CANDIDATO_N14_ZERO" in str(exc)

    return {
        "versao_norm_1e": "NORM_1E_V2_V4_REV1",
        "bytes": len(raw),
        "norm_1e_spec_sha256": sha,
        "hash_e_bytes_ok": hash_ok,
        "caso_degenerado_amplitude_zero_ok": deg_ok and tie_ok,
        "casos_nao_finitos_bloqueados": nao_finitos_ok,
        "lote_vazio_bloqueado_ok": lote_vazio_ok,
        "todos_ok": hash_ok and deg_ok and tie_ok and all(nao_finitos_ok.values()) and lote_vazio_ok,
    }


def auditar_nucleo_v4_e_vdom_independente(residuo_gs_r=17):
    """
    Reconstrucao independente integral sobre todas as C(25,15)=3.268.760 combinacoes
    usando exclusivamente contagem direta de corrida consecutiva (sem bitmask):
      - Certificado dos 53 graus nao nulos de G_14[V_4] e nucleo V_4^(<=128) (925 B, f3e75783...);
      - Vetor canonico V_dom para ESTR_ESPECTRAL (N_D = 1.365.276) e C_r inter V_4.
    """
    hist = {}
    total_comb = 0
    total_v4 = 0
    nucleo_cnt = 0
    excl_cnt = 0
    soma_graus = 0
    g_min = 10**9
    g_max = -1
    g_max_nuc = -1

    h_esp_chunks = []
    h_gs_chunks = []
    n_gs = 0
    prev_esp = None
    prev_gs = None

    for c in itertools.combinations(range(25), 15):
        total_comb += 1
        # Contagem direta em tupla estritamente crescente (sem bitmask):
        # 5 consecutivas <=> c[i+4] - c[i] == 4 para algum i em 0..10
        if (
            c[4] - c[0] == 4
            or c[5] - c[1] == 4
            or c[6] - c[2] == 4
            or c[7] - c[3] == 4
            or c[8] - c[4] == 4
            or c[9] - c[5] == 4
            or c[10] - c[6] == 4
            or c[11] - c[7] == 4
            or c[12] - c[8] == 4
            or c[13] - c[9] == 4
            or c[14] - c[10] == 4
        ):
            continue
        total_v4 += 1

        # Calcular grau de c em G_14[V_4] sem bitmask via lacunas entre corridas de 1s
        # Como c e estritamente crescente em 0..24, encontramos os 10 ausentes e seus comprimentos L e R
        deg = 0
        # Construcao de corridas por varredura direta em c
        # Para cada v ausente: L = corrida imediatamente antes de v, R = corrida imediatamente apos v
        presente = [False] * 25
        for z in c:
            presente[z] = True
        for v in range(25):
            if presente[v]:
                continue
            left = 0
            p = v - 1
            while p >= 0 and presente[p]:
                left += 1
                p -= 1
            right = 0
            p = v + 1
            while p < 25 and presente[p]:
                right += 1
                p += 1
            lr = left + right
            if lr <= 3:
                deg += 15
            else:
                deg += 8 - lr

        hist[deg] = hist.get(deg, 0) + 1
        soma_graus += deg
        if deg < g_min:
            g_min = deg
        if deg > g_max:
            g_max = deg
        if deg <= 128:
            nucleo_cnt += 1
            if deg > g_max_nuc:
                g_max_nuc = deg
            if prev_esp is not None:
                exigir(prev_esp < c, "V_DOM_ESPECTRAL_NAO_CRESCENTE")
            prev_esp = c
            h_esp_chunks.append(bytes(c))
        else:
            excl_cnt += 1

        if ((sum(c) + 15) % 25) == residuo_gs_r:
            n_gs += 1
            if prev_gs is not None:
                exigir(prev_gs < c, "V_DOM_GS_NAO_CRESCENTE")
            prev_gs = c
            h_gs_chunks.append(bytes(c))

    exigir(total_comb == ESPACO_SIMPLES, f"TOTAL_COMB_DIVERGENTE: {total_comb}")
    exigir(total_v4 == 1_401_444, f"TOTAL_V4_DIVERGENTE: {total_v4}")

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
        "vertices_excluidos_grau_ge_136": excl_cnt,
        "vertices_nucleo_d_le_128": nucleo_cnt,
    }
    raw_cert = json.dumps(cert_obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    sha_cert = hashlib.sha256(raw_cert).hexdigest()

    h_esp = hashlib.sha256()
    h_esp.update(struct.pack("<I", nucleo_cnt))
    for ch in h_esp_chunks:
        h_esp.update(ch)

    h_gs = hashlib.sha256()
    h_gs.update(struct.pack("<I", n_gs))
    for ch in h_gs_chunks:
        h_gs.update(ch)

    return {
        "total_combinacoes_verificadas": total_comb,
        "total_vertices_V4": total_v4,
        "certificado_nucleo_v4": {
            "bytes": len(raw_cert),
            "sha256_certificado": sha_cert,
            "coincide_rev14": (
                len(raw_cert) == CERT_NUCLEO_V4_EXPECTED_BYTES
                and sha_cert == CERT_NUCLEO_V4_EXPECTED_SHA256
            ),
            "qtd_graus_distintos_nao_nulos": len(hist_ord),
            "vertices_nucleo_d_le_128": nucleo_cnt,
            "vertices_excluidos_grau_ge_136": excl_cnt,
            "arestas_E": soma_graus // 2,
            "soma_graus_2E": soma_graus,
        },
        "v_dom_espectral": {
            "configuracao": "ESTR_ESPECTRAL",
            "N_D": nucleo_cnt,
            "sha256_v_dom": h_esp.hexdigest(),
            "ordenacao_lexicografica_estrita_ok": True,
        },
        "v_dom_gs": {
            "configuracao": "ESTR_GS_PURO",
            "residuo_r": residuo_gs_r,
            "N_D": n_gs,
            "sha256_v_dom": h_gs.hexdigest(),
            "ordenacao_lexicografica_estrita_ok": True,
        },
    }


def _norm_float_chave(x):
    fx = float(x)
    exigir(math.isfinite(fx), f"FLOAT_NAO_FINITO_CHAVE: {x!r}")
    return 0.0 if fx == 0.0 else fx


def auditar_carteira_do_zero(jogos_raw, np2_tab):
    """
    Recalcula integralmente todas as metricas de uma carteira a partir de `jogos_raw`,
    usando contagem direta de consecutivas e intersecoes via frozenset (sem bitmask).
    """
    exigir(isinstance(jogos_raw, list) and len(jogos_raw) >= 2, "CARTEIRA_INVALIDA_OU_J_MENOR_2")
    j = len(jogos_raw)
    jogos_validos = []
    for idx, jg in enumerate(jogos_raw):
        exigir(isinstance(jg, list) and len(jg) == 15, f"BILHETE_TAMANHO_INVALIDO_{idx}")
        for d in jg:
            exigir(type(d) is int and 1 <= d <= 25, f"DEZENA_INVALIDA_{idx}")
        t = tuple(sorted(set(jg)))
        exigir(len(t) == 15, f"DEZENA_DUPLICADA_{idx}")
        jogos_validos.append(t)

    jogos_canon = tuple(sorted(jogos_validos))
    unicos_set = set(jogos_canon)
    duplicatas = j - len(unicos_set)

    # 1) max_seq por contagem direta de corrida consecutiva
    max_seq_obs = 0
    jogos_seq_ge_5 = 0
    jogos_seq_ge_7 = 0
    for jg in jogos_canon:
        ms = _max_seq_corrida_direta(jg)
        if ms > max_seq_obs:
            max_seq_obs = ms
        if ms >= 5:
            jogos_seq_ge_5 += 1
        if ms >= 7:
            jogos_seq_ge_7 += 1

    # 2) Cobertura t=1..4, frequencias marginais u_d, pares u_ab, quadras raras e perfis estruturais
    u_d = [0] * 25
    u_ab = [[0] * 25 for _ in range(25)]
    cov1 = set()
    cov2 = set()
    cov3 = set()
    cov4_contagem = {}
    sigs = set()
    lin_tot = [0, 0, 0, 0, 0]
    col_tot = [0, 0, 0, 0, 0]

    for jg in jogos_canon:
        pares = 0
        mold = 0
        soma = 0
        for d in jg:
            z = d - 1
            u_d[z] += 1
            cov1.add(d)
            if d % 2 == 0:
                pares += 1
            if d in MOLDURA_5X5:
                mold += 1
            soma += d
            lin_tot[z // 5] += 1
            col_tot[z % 5] += 1
        sigs.add((pares, mold, soma // 15))

        for i in range(15):
            di = jg[i]
            zi = di - 1
            for k2 in range(i + 1, 15):
                dk = jg[k2]
                zk = dk - 1
                u_ab[zi][zk] += 1
                cov2.add((di, dk))
                for l3 in range(k2 + 1, 15):
                    dl = jg[l3]
                    cov3.add((di, dk, dl))
                    for r4 in range(l3 + 1, 15):
                        q = (di, dk, dl, jg[r4])
                        cov4_contagem[q] = cov4_contagem.get(q, 0) + 1

    quadras_raras = {}
    for q in QUADRAS_RARAS_20:
        quadras_raras[f"{q[0]:02d}-{q[1]:02d}-{q[2]:02d}-{q[3]:02d}"] = int(cov4_contagem.get(q, 0))

    # 3) Histograma de intersecoes pareadas via frozenset (independente de bitmask)
    fsets = [frozenset(jg) for jg in jogos_canon]
    hist = [0] * 16
    for i in range(j):
        si = fsets[i]
        for k in range(i + 1, j):
            hist[len(si & fsets[k])] += 1

    pares_totais = j * (j - 1) // 2
    soma_inter = sum(c * hist[c] for c in range(16))
    soma_c2 = sum((c * (c - 1) // 2) * hist[c] for c in range(16))
    soma_u_d_sq = sum(u * u for u in u_d)
    soma_u_ab_sq = sum(u_ab[a][b] ** 2 for a in range(25) for b in range(a + 1, 25))
    soma_c2_u_d = sum(u * (u - 1) // 2 for u in u_d)
    soma_c2_u_ab = sum(u_ab[a][b] * (u_ab[a][b] - 1) // 2 for a in range(25) for b in range(a + 1, 25))
    fubini_1_ok = soma_inter == soma_c2_u_d
    fubini_2_ok = soma_c2 == soma_c2_u_ab

    # 4) Grandezas racionais exatas (Categoria 2) e float64 (Categoria 3)
    m_tot = 15 * j
    if j % 5 == 0:
        alvo_u = (3 * j) // 5
        ss_obs_int = sum((u - alvo_u) ** 2 for u in u_d)
        ss_obs_frac = Fraction(ss_obs_int, 1)
    else:
        ss_obs_int = None
        mu_f = Fraction(m_tot, 25)
        ss_obs_frac = sum((Fraction(u, 1) - mu_f) ** 2 for u in u_d)

    soma_u_ab = 105 * j
    cv300_sq_frac = Fraction(300 * soma_u_ab_sq - soma_u_ab * soma_u_ab, 300 * soma_u_ab * soma_u_ab)
    var_u_ab_frac = Fraction(300 * soma_u_ab_sq - soma_u_ab * soma_u_ab, 300 * 300)
    cv300_pct = 100.0 * math.sqrt(float(cv300_sq_frac)) if cv300_sq_frac > 0 else 0.0

    soma_np2 = sum(np2_tab[c] * hist[c] for c in range(5, 16))
    p1_frac = Fraction(np2_tab[15], ESPACO_SIMPLES)
    n_pares_frac = Fraction(pares_totais, 1)
    soma_p2_frac = Fraction(soma_np2, ESPACO_SIMPLES)
    cov_p2_frac = soma_p2_frac - n_pares_frac * (p1_frac * p1_frac)
    var_ind_frac = Fraction(j, 1) * p1_frac * (1 - p1_frac)
    var_dep_frac = var_ind_frac + 2 * cov_p2_frac

    q_i, r_i = divmod(m_tot, 25)
    s_i_min_int = (25 - r_i) * (q_i * (q_i - 1) // 2) + r_i * ((q_i + 1) * q_i // 2)
    s_i_min_frac = Fraction(s_i_min_int, 1)
    i_min_rac = s_i_min_frac / n_pares_frac
    s_i_max_frac = 15 * n_pares_frac

    c_low = i_min_rac.numerator // i_min_rac.denominator
    c_high = c_low + (1 if i_min_rac > c_low else 0)
    p_l = Fraction(np2_tab[c_low], ESPACO_SIMPLES)
    p_h = Fraction(np2_tab[c_high], ESPACO_SIMPLES)
    p2_ref = p_l + (i_min_rac - c_low) * (p_h - p_l)
    soma_p2_max = n_pares_frac * p1_frac
    soma_p2_ref = n_pares_frac * p2_ref
    s_prob_frac = (soma_p2_max - soma_p2_frac) / (soma_p2_max - soma_p2_ref)
    s_prob = min(1.0, max(0.0, float(s_prob_frac)))

    ex_med_frac = max(Fraction(0, 1), (Fraction(soma_inter, 1) - s_i_min_frac) / (s_i_max_frac - s_i_min_frac))
    denom_pico_frac = max(Fraction(1, 1), Fraction(15, 1) - i_min_rac)
    e_pico_frac = sum(
        (Fraction(hist[c], 1) / n_pares_frac)
        * ((max(Fraction(0, 1), Fraction(c, 1) - i_min_rac) / denom_pico_frac) ** 2)
        for c in range(5, 16)
        if hist[c] > 0
    )
    s_div_frac = max(
        Fraction(0, 1),
        min(Fraction(1, 1), Fraction(1, 1) - Fraction(1, 2) * (ex_med_frac + e_pico_frac)),
    )
    s_div = float(s_div_frac)

    u1, u2, u3, u4 = len(cov1), len(cov2), len(cov3), len(cov4_contagem)
    ef1 = min(1.0, u1 / min(25, j * 15))
    ef2 = min(1.0, u2 / min(300, j * 105))
    ef3 = min(1.0, u3 / min(2300, j * 455))
    ef4 = min(1.0, u4 / min(12650, j * 1365))
    s_cov = 0.15 * ef1 + 0.35 * ef2 + 0.35 * ef3 + 0.15 * ef4

    ss_min_frac = Fraction(r_i, 1) * (1 - Fraction(r_i, 25))
    ss_max_frac = max(ss_min_frac, Fraction(j * j * 15 * 10, 25))
    if ss_max_frac <= ss_min_frac:
        s_dist_frac = Fraction(1, 1)
    else:
        s_dist_frac = max(Fraction(0, 1), min(Fraction(1, 1), Fraction(1, 1) - (ss_obs_frac - ss_min_frac) / (ss_max_frac - ss_min_frac)))
    s_dist = float(s_dist_frac)

    taxa_unic = len(unicos_set) / j
    s_cb = min(1.0, max(0.0, 0.65 * taxa_unic + 0.35 * ef2))

    alvo_lc = Fraction(m_tot, 5)
    desv_lc = sum(abs(Fraction(lin_tot[r], 1) - alvo_lc) + abs(Fraction(col_tot[r], 1) - alvo_lc) for r in range(5))
    desv_max = max(Fraction(1, 1), Fraction(8 * m_tot, 5))
    eq_lc_frac = max(Fraction(0, 1), min(Fraction(1, 1), Fraction(1, 1) - desv_lc / (2 * desv_max)))
    s_div_est_frac = max(Fraction(0, 1), min(Fraction(1, 1), Fraction(3, 5) * Fraction(len(sigs), j) + Fraction(2, 5) * eq_lc_frac))
    s_div_est = float(s_div_est_frac)

    f_val = 0.30 * s_cov + 0.25 * s_prob + 0.20 * s_div + 0.10 * s_dist + 0.10 * s_cb + 0.05 * s_div_est
    pares_ge_13 = hist[13] + hist[14] + hist[15]
    prop_ge_13_frac = Fraction(pares_ge_13, pares_totais)
    k_max = max((c for c in range(16) if hist[c] > 0), default=0)

    # Hashes canonicos
    h_jogos = hashlib.sha256()
    for jg in jogos_canon:
        h_jogos.update(bytes(jg))
    sha_jogos = h_jogos.hexdigest()

    h_ch = hashlib.sha256()
    h_ch.update(
        struct.pack(
            "<dddqd",
            _norm_float_chave(round(f_val, 12)),
            _norm_float_chave(round(s_cov, 12)),
            _norm_float_chave(round(s_prob, 12)),
            -int(k_max),
            _norm_float_chave(-float(round(float(ss_obs_frac), 12))),
        )
    )
    h_ch.update(struct.pack("<I", j))
    for jg in jogos_canon:
        h_ch.update(struct.pack("<15b", *(-d for d in jg)))
    chave_sha = h_ch.hexdigest()

    return {
        "J": j,
        "jogos_unicos": len(unicos_set),
        "duplicatas": duplicatas,
        "max_seq": max_seq_obs,
        "jogos_seq_ge_5": jogos_seq_ge_5,
        "jogos_seq_ge_7": jogos_seq_ge_7,
        "sha256_jogos_canonicos": sha_jogos,
        "chave_desempate_sha256": chave_sha,
        "categoria_1_inteiros": {
            "J": j,
            "jogos_unicos": len(unicos_set),
            "duplicatas": duplicatas,
            "max_seq": max_seq_obs,
            "jogos_seq_ge_5": jogos_seq_ge_5,
            "cobertura_t1": u1,
            "cobertura_t2": u2,
            "cobertura_t3": u3,
            "cobertura_t4": u4,
            "k_max": k_max,
            "pares_13": hist[13],
            "pares_14": hist[14],
            "pares_15": hist[15],
            "pares_ge_13": pares_ge_13,
            "assinaturas_distintas": len(sigs),
            "SS_obs": ss_obs_int,
            "soma_u_d_sq": soma_u_d_sq,
            "soma_u_ab_sq": soma_u_ab_sq,
            "soma_inter": soma_inter,
            "soma_c2": soma_c2,
            "soma_np2": soma_np2,
            "hist_global": hist,
            "u_d_min": min(u_d),
            "u_d_max": max(u_d),
            "u_ab_min": min(u_ab[a][b] for a in range(25) for b in range(a + 1, 25)),
            "u_ab_max": max(u_ab[a][b] for a in range(25) for b in range(a + 1, 25)),
        },
        "categoria_2_fraction": {
            "SS_obs_frac": f"{ss_obs_frac.numerator}/{ss_obs_frac.denominator}",
            "var_u_ab_frac": f"{var_u_ab_frac.numerator}/{var_u_ab_frac.denominator}",
            "cv300_quadrado_frac": f"{cv300_sq_frac.numerator}/{cv300_sq_frac.denominator}",
            "cv300_quadrado_float": float(cv300_sq_frac),
            "cv300_quadrado_hex": float(cv300_sq_frac).hex(),
            "prop_pares_ge_13_frac": f"{prop_ge_13_frac.numerator}/{prop_ge_13_frac.denominator}",
            "prop_pares_ge_13_float": float(prop_ge_13_frac),
            "prop_pares_ge_13_hex": float(prop_ge_13_frac).hex(),
            "cov_p2_frac": f"{cov_p2_frac.numerator}/{cov_p2_frac.denominator}",
            "cov_p2_float": float(cov_p2_frac),
            "cov_p2_hex": float(cov_p2_frac).hex(),
            "Var_dep_frac": f"{var_dep_frac.numerator}/{var_dep_frac.denominator}",
            "Var_dep_float": float(var_dep_frac),
            "Var_dep_hex": float(var_dep_frac).hex(),
            "S_prob_exato_frac": f"{s_prob_frac.numerator}/{s_prob_frac.denominator}",
            "S_prob_exato_float": float(s_prob_frac),
            "S_prob_exato_hex": float(s_prob_frac).hex(),
            "S_div_exato_frac": f"{s_div_frac.numerator}/{s_div_frac.denominator}",
            "S_div_exato_float": float(s_div_frac),
            "S_div_exato_hex": float(s_div_frac).hex(),
            "S_div_est_exato_frac": f"{s_div_est_frac.numerator}/{s_div_est_frac.denominator}",
            "S_div_est_exato_float": float(s_div_est_frac),
            "S_div_est_exato_hex": float(s_div_est_frac).hex(),
        },
        "categoria_3_float64": {
            "cv300_pct": cv300_pct,
            "cv300_pct_hex": float(cv300_pct).hex(),
            "F_MODO4": f_val,
            "F_MODO4_hex": float(f_val).hex(),
            "F_exato_from_float_frac": f"{Fraction.from_float(f_val).numerator}/{Fraction.from_float(f_val).denominator}",
            "componentes": {
                "cobertura_combinatoria": s_cov,
                "probabilidade_conjunta": s_prob,
                "diversificacao_sobreposicao": s_div,
                "distribuicao_dezenas": s_dist,
                "custo_beneficio": s_cb,
                "diversidade_estrutural": s_div_est,
            },
            "componentes_hex": {
                "cobertura_combinatoria": float(s_cov).hex(),
                "probabilidade_conjunta": float(s_prob).hex(),
                "diversificacao_sobreposicao": float(s_div).hex(),
                "distribuicao_dezenas": float(s_dist).hex(),
                "custo_beneficio": float(s_cb).hex(),
                "diversidade_estrutural": float(s_div_est).hex(),
            },
        },
        "quadras_raras_20": quadras_raras,
        "reconciliacao_intermediarios": {
            "soma_u_d_sq": soma_u_d_sq,
            "soma_u_ab_sq": soma_u_ab_sq,
            "soma_inter": soma_inter,
            "soma_c2": soma_c2,
            "soma_c2_u_d": soma_c2_u_d,
            "soma_c2_u_ab": soma_c2_u_ab,
            "fubini_ordem1_ok": fubini_1_ok,
            "fubini_ordem2_ok": fubini_2_ok,
            "hist_global": hist,
            "soma_np2": soma_np2,
            "assinaturas_distintas": len(sigs),
            "linhas_tot": lin_tot,
            "colunas_tot": col_tot,
        },
        "formulas_declaradas": [
            "max_seq: contagem direta de corrida consecutiva em tupla ordenada (sem bitmask)",
            "Fubini ordem 1: sum_c c*h_c == sum_d C(u_d, 2)",
            "Fubini ordem 2: sum_c C(c, 2)*h_c == sum_{a<b} C(u_ab, 2)",
            "SS_obs = sum_{d=1..25} (u_d - 3J/5)^2 (Cat. 1 int em 5|J)",
            "cv300_quadrado = (300*soma_u_ab_sq - soma_u_ab^2) / (300*soma_u_ab^2)",
            "prop_pares_ge_13 = (h_13 + h_14 + h_15) / C(J, 2)",
            "cov_p2 = (soma_np2 / 3268760) - C(J, 2) * p1^2; Var_dep = J*p1*(1-p1) + 2*cov_p2",
            "S_prob = clip_[0,1]((soma_p2_max - soma_p2) / (soma_p2_max - soma_p2_ref))",
            "S_div = clip_[0,1](1 - 0.5*E_medio - 0.5*E_pico)",
            "S_div_est = clip_[0,1](0.60*(A/J) + 0.40*equilibrio_5x5)",
            "F_MODO4 = 0.30*S_cov + 0.25*S_prob + 0.20*S_div + 0.10*S_dist + 0.10*S_cb + 0.05*S_div_est",
        ],
    }


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    exigir(len(args) >= 1, "USO: auditor_independente_v4.py <carteira.json> [--verificar-nucleo-e-vdom] | --lote-json <lote.json>")

    indep = verificar_independencia_dinamica_121()
    exigir(indep["independencia_verificada_ok"], f"INDEPENDENCIA_DINAMICA_121_FALHOU: {indep['falhas']}")

    np2_tab = _reconstruir_tabela_np2_exata()
    exigir(np2_tab[15] == 346126 and Fraction(np2_tab[15], ESPACO_SIMPLES) == Fraction(15733, 148580), "TABELA_NP2_INCONSISTENTE")

    if args[0] == "--lote-json":
        exigir(len(args) == 2, "USO: --lote-json <lote.json>")
        arq_lote = args[1]
        with open(arq_lote, "r", encoding="utf-8") as fh:
            dados_lote = json.load(fh)
        itens = dados_lote["carteiras"]
        resultados = []
        for entry in itens:
            av = auditar_carteira_do_zero(entry["jogos"], np2_tab)
            resultados.append(
                {
                    "passo_id": entry["passo_id"],
                    "J": av["J"],
                    "max_seq": av["max_seq"],
                    "duplicatas": av["duplicatas"],
                    "sha256_jogos_canonicos": av["sha256_jogos_canonicos"],
                    "chave_desempate_sha256": av["chave_desempate_sha256"],
                    "categoria_1_inteiros": av["categoria_1_inteiros"],
                    "categoria_2_fraction": av["categoria_2_fraction"],
                    "categoria_3_float64": av["categoria_3_float64"],
                    "fubini_ordem1_ok": av["reconciliacao_intermediarios"]["fubini_ordem1_ok"],
                    "fubini_ordem2_ok": av["reconciliacao_intermediarios"]["fubini_ordem2_ok"],
                }
            )
        saida = {
            "versao_auditor": VERSAO_AUDITOR_3,
            "modo": "lote_m10",
            "independencia_dinamica_121": {
                "independencia_verificada_ok": indep["independencia_verificada_ok"],
                "site_carregado": indep["site_carregado"],
                "typing_modulos_presentes": indep["typing_modulos_presentes"],
                "site_packages_em_sys_path": indep["site_packages_em_sys_path"],
                "pth_em_sys_path": indep["pth_em_sys_path"],
                "modulos_origem_nao_stdlib": indep["modulos_origem_nao_stdlib"],
                "modulos_sem_spec_ou_origin": indep["modulos_sem_spec_ou_origin"],
                "adendo1_os_path_ntpath": indep["adendo1_os_path_ntpath"],
                "total_sys_modules": indep["total_sys_modules"],
                "auditor_script_sha256": indep["auditor_script_sha256"],
            },
            "total_carteiras_auditadas": len(resultados),
            "resultados": resultados,
        }
        print(json.dumps(saida, ensure_ascii=True))
        return 0

    arq_carteira = args[0]
    verificar_nucleo = "--verificar-nucleo-e-vdom" in args[1:]
    exigir(os.path.isfile(arq_carteira), f"CARTEIRA_AUSENTE: {arq_carteira}")
    sha_arq, bytes_arq = _sha256_arquivo(arq_carteira)
    with open(arq_carteira, "r", encoding="utf-8") as fh:
        payload = json.load(fh)
    jogos_raw = payload["jogos"] if isinstance(payload, dict) else payload

    aud_cart = auditar_carteira_do_zero(jogos_raw, np2_tab)
    aud_norm1e = auditar_norm_1e_independente()
    aud_nucleo = auditar_nucleo_v4_e_vdom_independente() if verificar_nucleo else None

    saida = {
        "versao_auditor": VERSAO_AUDITOR_3,
        "modo": "carteira_individual",
        "arquivo_auditado": {
            "caminho": os.path.realpath(arq_carteira),
            "bytes": bytes_arq,
            "sha256": sha_arq,
        },
        "independencia_dinamica_121": indep,
        "auditoria_carteira": aud_cart,
        "auditoria_norm_1e": aud_norm1e,
        "auditoria_nucleo_v4_e_vdom": aud_nucleo,
        "np2_tabela_reconstruida": {str(c): np2_tab[c] for c in range(5, 16)},
        "delimitacao_m10": (
            "Comprova conformidade verificavel com as regras estaticas e dinamicas especificadas "
            "na Secao 1.2.1 e no Adendo 1; nao constitui sandbox de seguranca nem prova matematica "
            "absoluta de impossibilidade de execucao dinamica."
        ),
    }
    print(json.dumps(saida, indent=2, sort_keys=True, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
