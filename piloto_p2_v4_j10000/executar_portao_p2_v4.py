# -*- coding: utf-8 -*-
"""
ORQUESTRADOR E BATERIA INTEGRAL DO PORTAO P2-V4 (J = 10.000, REGIME V4)
=======================================================================
Escopo exclusivo: C:\\Users\\Luis Brun\\.gemini\\antigravity\\scratch\\piloto_p2_v4_j10000\\
Cumpre integralmente a Carta Operacional Consolidada P2-V4 (Versao 4) e os Contratos Rev14
(origin/docs/especificacao-v2-v4-selada @ 890f6419f7ff9f9d6df4f01eaa951f738016642e):
  1) Verificacao previa fisica e de isolamento (disjunto de B2B LOTERIAS, escala_j10000 e piloto_p1_v4);
  2) Pre-custodia dos 54 arquivos de B2B LOTERIAS/lotofacil_modo4/ e das 10 entradas de MANIFEST_P1_V4.sha256;
  3) Guardas AST: 4 contagens separadas (Adendo 4), zero imports de P1-V4/B2B, independencia
     de AUDITOR_3 (Secao 1.2.1 + Adendo 1) e trava/grafo intra-classe de MotorV4P2;
  4) Testes dinamicos de travas de escala, inventario fechado em 5 categorias (44 atributos),
     rollback 9/9, fault injections e bateria dos 7 testes de self._log_lock;
  5) Barreira fisica obrigatoria de paridade bit a bit (P2-V4 vs artefatos congelados P1-V4)
     em J=250 e J=500 sob python e python -O (5 eixos, 34 campos nominais, 0 divergencia, 0 ULP)
     ANTES de qualquer alocacao J=10.000;
  6) Execucao J=10.000 em 3 subprocessos isolados M11 (EXEC_A, EXEC_B, EXEC_C sob -S -B -s -P
     [e -O em EXEC_C], allowlist PYTHON*, sonda 4 literais, testes negativos sob -O, tetos
     individuais nao transferiveis, T_passagem=990 s, corte operacional 3.510 s, amostragem
     discreta Win32 1.536/2.048 MiB e checkpoints diagnosticos sem retomada);
  7) Tripla validacao final M10 (IMPL_1 vs IMPL_2 via carregador v11 com Ressalvas R-A/R-B
     vs AUDITOR_3 em python -I -S -B), avaliacao Camada A (11/11 em 100% Fraction), D_comb,
     indicadores de excelencia E01-E04 e taxonomia formal (Prioridades 1 a 5);
  8) Janela protegida de encerramento e pos-custodia (90 s dentro de T_global = 3.600 s),
     publicacao em duas fases (UTF-8 sem BOM, LF) e emissao verificada de MANIFEST_P2_V4.sha256.
"""

import ast
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import random
import struct
import subprocess
import sys
import sysconfig
import threading
import time

DIR_PILOTO = Path(__file__).resolve().parent
DIR_PAI_ESPERADO = Path(r"C:\Users\Luis Brun\.gemini\antigravity\scratch")
DIR_REPO_B2B = Path(r"C:\Users\Luis Brun\Desktop\GitHub\B2B LOTERIAS")
DIR_ESCALA_J10K = DIR_PAI_ESPERADO / "escala_j10000"
DIR_PILOTO_P1 = DIR_PAI_ESPERADO / "piloto_p1_v4"

PYTHON_REF = r"C:\Users\Luis Brun\AppData\Local\Programs\Python\Python312\python.exe"
REF_EXECUTABLE_SHA256 = "4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a"
COMMIT_B2B_REF = "d1babf16e6bea3aa31fdf5e2d8f9e5be20f5d039"
COMMIT_REV14_REF = "890f6419f7ff9f9d6df4f01eaa951f738016642e"
ANCORA_EXTERNA_V2 = "c1396fdab736e0a06913813b6253c4d20001d198ee97eeeb593cd99d96299a25"

LITERAIS_SONDA_HASHSEED = (
    "P2_V4_M11_HASHSEED_SONDA_01",
    "P2_V4_M11_HASHSEED_SONDA_02",
    "P2_V4_M11_HASHSEED_SONDA_03",
    "P2_V4_M11_HASHSEED_SONDA_04",
)

T_PARIDADE_E_PRE_S = 120.0
T_PASSAGEM_S = 990.0
T_AUDITORIA_FINAL_S = 390.0
T_OVERHEAD_ORQ_S = 30.0
T_CORTE_OPERACIONAL_S = 3510.0
T_RESERVA_CUSTODIA_S = 90.0
T_GLOBAL_S = 3600.0

ARQ_MOTOR = DIR_PILOTO / "motor_v4_p2_j10000.py"
ARQ_AUDITOR = DIR_PILOTO / "auditor_independente_v4_p2.py"
ARQ_CARREGADOR = DIR_PILOTO / "carregador_controlado_v11_p2.py"
ARQ_ORQUESTRADOR = DIR_PILOTO / "executar_portao_p2_v4.py"

OUT_CARTEIRA_J10K = DIR_PILOTO / "carteira_piloto_p2_v4_j10000.json"
OUT_STAGING_J10K = DIR_PILOTO / ".staging_carteira_p2_v4_j10000.json"
OUT_AUDITOR_J10K = DIR_PILOTO / "relatorio_auditor_independente_p2_j10000.json"
OUT_MANIFESTO_AST = DIR_PILOTO / "manifesto_dependencias_ast_p2_v4.json"
OUT_RELATORIO = DIR_PILOTO / "relatorio_portao_p2_v4.json"
OUT_SHA256 = DIR_PILOTO / "MANIFEST_P2_V4.sha256"

if str(DIR_PILOTO) not in sys.path:
    sys.path.insert(0, str(DIR_PILOTO))

import motor_v4_p2_j10000 as mmod  # noqa: E402
import carregador_controlado_v11_p2 as cmod  # noqa: E402

POOL_25 = tuple(range(1, 26))
TOL_1E12 = 1e-12

# Lista fechada dos 34 campos nominais do Eixo 2 (Versao 4 Secao 3.3)
CAMPOS_EIXO2_CAT1_19 = (
    "J",
    "max_seq",
    "ss_obs_int",
    "k_max",
    "pares_13",
    "pares_14",
    "pares_15",
    "pares_ge_13",
    "assinaturas_distintas",
    "qtd_cov4_le_2",
    "cobertura_unicos",
    "hist_global",
    "jogo_saturacao_t",
    "quadras_raras_20",
    "contadores_fase2c",
    "soma_u_d_sq",
    "soma_u_ab_sq",
    "soma_inter",
    "soma_np2",
)

CAMPOS_EIXO2_CAT2_5 = (
    "cv300_quadrado_frac",
    "cov_p2_frac",
    "var_dep_frac",
    "s_div_frac",
    "prop_pares_ge_13_frac",
)

CAMPOS_EIXO2_CAT3_10 = (
    "funcao_objetivo_F",
    "componentes.cobertura_combinatoria",
    "componentes.probabilidade_conjunta",
    "componentes.diversificacao_sobreposicao",
    "componentes.distribuicao_dezenas",
    "componentes.custo_beneficio",
    "componentes.diversidade_estrutural",
    "cv300_pct",
    "cov_p2",
    "ss_obs",
)

REF_VDOM_ESPECTRAL_ND = 1_365_276
REF_VDOM_ESPECTRAL_SHA256 = "4a8365a566df2947318cfbea092d40811d4897efb3aad38791134b59bb549264"
REF_VDOM_GS17_ND = 56_051
REF_VDOM_GS17_SHA256 = "fa370b6a7ab2da36a6cae36adfd42a635d4151582985ea8297bf2669c96256aa"


def exigir(cond, msg):
    if not cond:
        raise RuntimeError(f"PORTAO_P2_V4_FALHOU: {msg}")


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_arquivo(path):
    raw = Path(path).read_bytes()
    return sha256_bytes(raw), len(raw)


def _contido_em(alvo, base):
    try:
        a = os.path.normcase(os.path.realpath(str(alvo)))
        b = os.path.normcase(os.path.realpath(str(base)))
        return os.path.commonpath([a, b]) == b
    except ValueError:
        return False


def _restante_corte_operacional_s(t_global_inicio):
    return max(0.0, T_CORTE_OPERACIONAL_S - (time.perf_counter() - t_global_inicio))


def _publicar_duas_fases(destino, raw_bytes):
    """Publicacao fail-closed em duas fases (sem sobrescrita silenciosa, LF, UTF-8 sem BOM)."""
    exigir(not raw_bytes.startswith(b"\xef\xbb\xbf"), f"BOM_PROIBIDO: {destino.name}")
    exigir(b"\r\n" not in raw_bytes, f"CRLF_PROIBIDO: {destino.name}")
    exigir(_contido_em(destino, DIR_PILOTO), f"ESCRITA_FORA_DIRETORIO_AUTORIZADO: {destino}")
    exigir(not destino.exists(), f"SOBRESCRITA_SILENCIOSA_PROIBIDA: {destino}")
    tmp = destino.with_name(f".{destino.name}.tmp")
    exigir(not tmp.exists(), f"RESIDUO_TMP_ENCONTRADO: {tmp}")
    with open(tmp, "wb") as fh:
        fh.write(raw_bytes)
        fh.flush()
        os.fsync(fh.fileno())
    relido = tmp.read_bytes()
    exigir(relido == raw_bytes, f"FALHA_RELEITURA_TMP: {destino.name}")
    os.rename(tmp, destino)
    return {
        "arquivo": destino.name,
        "caminho": str(destino),
        "bytes": len(raw_bytes),
        "sha256": sha256_bytes(raw_bytes),
    }


def _construir_env_m11(pythonhashseed_val):
    """Remove integralmente qualquer variavel PYTHON* e aplica a allowlist fechada (Adendo 4)."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("PYTHON")}
    env["PYTHONHASHSEED"] = str(pythonhashseed_val)
    return env


def coletar_cabecalho_ambiente_referencia():
    """Unica funcao autorizada a ler sys.flags.optimize (cabecalho de ambiente, sem ramificacao algoritmica)."""
    real_exe = os.path.realpath(sys.executable)
    exe_sha, exe_bytes = sha256_arquivo(real_exe)
    flags = sys.flags
    python_env = {k: v for k, v in sorted(os.environ.items()) if k.upper().startswith("PYTHON")}
    return {
        "sys_version": sys.version,
        "sys_version_info": [
            sys.version_info.major,
            sys.version_info.minor,
            sys.version_info.micro,
            sys.version_info.releaselevel,
            sys.version_info.serial,
        ],
        "platform_platform": platform.platform(),
        "platform_machine": platform.machine(),
        "sys_byteorder": sys.byteorder,
        "sys_executable": sys.executable,
        "sys_executable_realpath": real_exe,
        "executable_bytes": exe_bytes,
        "executable_sha256": exe_sha,
        "executable_sha256_coincide_rev14": exe_sha == REF_EXECUTABLE_SHA256,
        "python_env_vars": python_env,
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
        "site_carregado": "site" in sys.modules,
        "sys_path": list(sys.path),
    }


def verificar_isolamento_diretorio_p2():
    pai_existe = DIR_PAI_ESPERADO.is_dir()
    alvo_em_pai = _contido_em(DIR_PILOTO, DIR_PAI_ESPERADO)
    alvo_em_repo = _contido_em(DIR_PILOTO, DIR_REPO_B2B)
    alvo_em_escala = _contido_em(DIR_PILOTO, DIR_ESCALA_J10K)
    alvo_em_p1 = _contido_em(DIR_PILOTO, DIR_PILOTO_P1)
    residuos_saida = [
        p.name
        for p in (
            OUT_CARTEIRA_J10K,
            OUT_STAGING_J10K,
            OUT_AUDITOR_J10K,
            OUT_MANIFESTO_AST,
            OUT_RELATORIO,
            OUT_SHA256,
        )
        if p.exists()
    ]
    residuos_extra = sorted(
        p.name
        for p in DIR_PILOTO.iterdir()
        if p.name == "__pycache__" or p.name.endswith(".tmp") or p.name.endswith(".pyc")
    )
    exigir(pai_existe, f"DIRETORIO_PAI_AUSENTE: {DIR_PAI_ESPERADO}")
    exigir(alvo_em_pai, f"ALVO_FORA_DIRETORIO_PAI: {DIR_PILOTO}")
    exigir(not alvo_em_repo, f"ALVO_DENTRO_REPOSITORIO_PROIBIDO: {DIR_PILOTO}")
    exigir(not alvo_em_escala, f"ALVO_DENTRO_ESCALA_J10000_PROIBIDO: {DIR_PILOTO}")
    exigir(not alvo_em_p1, f"ALVO_DENTRO_PILOTO_P1_PROIBIDO: {DIR_PILOTO}")
    exigir(len(residuos_saida) == 0, f"ESTADO_PARCIAL_NAO_AUTORIZADO_DETECTADO: {residuos_saida}")
    exigir(len(residuos_extra) == 0, f"RESIDUOS_TMP_OU_PYCACHE_PREEXISTENTES: {residuos_extra}")
    return {
        "diretorio_pai": str(DIR_PAI_ESPERADO),
        "diretorio_piloto_p2": str(DIR_PILOTO),
        "pai_existe": pai_existe,
        "alvo_dentro_pai": alvo_em_pai,
        "alvo_dentro_repo_b2b": alvo_em_repo,
        "alvo_dentro_escala_j10000": alvo_em_escala,
        "alvo_dentro_piloto_p1": alvo_em_p1,
        "residuos_saida_preexistentes": residuos_saida,
        "residuos_tmp_pycache_preexistentes": residuos_extra,
        "isolamento_ok": True,
    }


# =============================================================================
# GUARDAS ESTATICAS AST (ADENDO 1, ADENDO 4, ISOLAMENTO P1, SECAO 1.2.1 E 2.2)
# =============================================================================


def _analisar_ast_4_contagens_arquivo(path):
    """
    Aplica a guarda AST de 4 contagens separadas (Adendo 4) e verifica UTF-8 sem BOM + LF:
      1) ast_assert_count
      2) ast_debug_name_count
      3) ast_optimize_flag_read_count (autorizadas_cabecalho_ambiente vs em_ramificacao_algoritmica)
      4) ast_doc_dependency_count
    """
    raw = path.read_bytes()
    exigir(not raw.startswith(b"\xef\xbb\xbf"), f"BOM_PROIBIDO em {path.name}")
    exigir(b"\r\n" not in raw, f"CRLF_PROIBIDO em {path.name}")
    txt = raw.decode("utf-8")
    tree = ast.parse(txt, filename=str(path))

    assert_lines = []
    debug_lines = []
    opt_autorizadas = []
    opt_algoritmicas = []
    doc_dep_lines = []

    sys_aliases = {"sys"}
    flags_aliases = set()
    builtins_aliases = {"builtins", "__builtins__"}

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for al in node.names:
                as_n = al.asname or al.name
                if al.name == "sys":
                    sys_aliases.add(as_n)
                elif al.name == "builtins":
                    builtins_aliases.add(as_n)
        elif isinstance(node, ast.ImportFrom):
            if node.module == "sys":
                for al in node.names:
                    if al.name == "flags":
                        flags_aliases.add(al.asname or al.name)
            elif node.module == "builtins":
                for al in node.names:
                    builtins_aliases.add(al.asname or al.name)
        elif isinstance(node, ast.Assign):
            val = node.value
            is_sys = isinstance(val, ast.Name) and val.id in sys_aliases
            is_flags = (
                isinstance(val, ast.Attribute)
                and val.attr == "flags"
                and isinstance(val.value, ast.Name)
                and val.value.id in sys_aliases
            ) or (isinstance(val, ast.Name) and val.id in flags_aliases)
            for tgt in node.targets:
                if isinstance(tgt, ast.Name):
                    if is_sys:
                        sys_aliases.add(tgt.id)
                    if is_flags:
                        flags_aliases.add(tgt.id)

    def _eh_expr_flags(expr):
        if isinstance(expr, ast.Name) and expr.id in flags_aliases:
            return True
        if isinstance(expr, ast.Attribute) and expr.attr == "flags":
            if isinstance(expr.value, ast.Name) and expr.value.id in sys_aliases:
                return True
        return False

    doc_token = "_" + "_doc_" + "_"
    opt_token = "optimize"
    funcoes_introspeccao = {"getattr", "hasattr", "setattr", "delattr"}

    def _visitar(node, func_atual):
        lineno = int(getattr(node, "lineno", -1))
        if isinstance(node, ast.Assert):
            assert_lines.append(lineno)
        elif isinstance(node, ast.Name) and node.id == "__debug__":
            debug_lines.append(lineno)
        elif isinstance(node, ast.Name) and node.id == doc_token:
            doc_dep_lines.append(lineno)
        elif isinstance(node, ast.Attribute) and node.attr == doc_token:
            doc_dep_lines.append(lineno)
        elif isinstance(node, ast.Attribute) and node.attr == opt_token:
            if _eh_expr_flags(node.value):
                if func_atual == "coletar_cabecalho_ambiente_referencia":
                    opt_autorizadas.append(lineno)
                else:
                    opt_algoritmicas.append(lineno)
        elif isinstance(node, ast.Subscript):
            sl = node.slice
            if isinstance(sl, ast.Constant) and sl.value == doc_token:
                doc_dep_lines.append(lineno)
            elif isinstance(sl, ast.Constant) and sl.value == opt_token and _eh_expr_flags(node.value):
                if func_atual == "coletar_cabecalho_ambiente_referencia":
                    opt_autorizadas.append(lineno)
                else:
                    opt_algoritmicas.append(lineno)
            elif isinstance(sl, ast.Constant) and isinstance(sl.value, int) and _eh_expr_flags(node.value):
                if func_atual == "coletar_cabecalho_ambiente_referencia":
                    opt_autorizadas.append(lineno)
                else:
                    opt_algoritmicas.append(lineno)
        elif isinstance(node, ast.Call):
            fn_nome = None
            if isinstance(node.func, ast.Name):
                fn_nome = node.func.id
            elif isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and node.func.value.id in builtins_aliases:
                fn_nome = node.func.attr
            if fn_nome in funcoes_introspeccao and len(node.args) >= 2:
                arg1 = node.args[1]
                if isinstance(arg1, ast.Constant) and arg1.value == doc_token:
                    doc_dep_lines.append(lineno)
                if isinstance(arg1, ast.Constant) and arg1.value == opt_token and _eh_expr_flags(node.args[0]):
                    if func_atual == "coletar_cabecalho_ambiente_referencia":
                        opt_autorizadas.append(lineno)
                    else:
                        opt_algoritmicas.append(lineno)

        proximo_func = func_atual
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            proximo_func = node.name
        for child in ast.iter_child_nodes(node):
            _visitar(child, proximo_func)

    _visitar(tree, None)
    return {
        "arquivo": path.name,
        "sha256": sha256_bytes(raw),
        "bytes": len(raw),
        "ast_assert_count": len(assert_lines),
        "ast_assert_linhas": assert_lines,
        "ast_debug_name_count": len(debug_lines),
        "ast_debug_name_linhas": debug_lines,
        "ast_optimize_flag_read_count": {
            "total": len(opt_autorizadas) + len(opt_algoritmicas),
            "autorizadas_cabecalho_ambiente": len(opt_autorizadas),
            "autorizadas_linhas": opt_autorizadas,
            "em_ramificacao_algoritmica": len(opt_algoritmicas),
            "em_ramificacao_linhas": opt_algoritmicas,
        },
        "ast_doc_dependency_count": len(doc_dep_lines),
        "ast_doc_dependency_linhas": doc_dep_lines,
        "conforme_adendo4": (
            len(assert_lines) == 0
            and len(debug_lines) == 0
            and len(opt_algoritmicas) == 0
            and len(doc_dep_lines) == 0
        ),
    }


def auditar_ast_zero_imports_p1_e_b2b(arquivos_p2):
    """Confirma estaticamente que nenhum arquivo Python de P2-V4 importa modulos de P1-V4 ou B2B LOTERIAS."""
    proibidos = {
        "motor_v4_p1",
        "auditor_independente_v4",
        "carregador_controlado_v11",
        "testar_portao_p1_v4",
        "piloto_p1_v4",
        "lotofacil_modo4",
        "etapa1_regras_oficiais",
        "etapa2_funcao_objetivo",
        "catalogo_lotofacil_10000",
        "leitor",
    }
    violacoes = []
    imports_por_arquivo = {}
    for arq in arquivos_p2:
        tree = ast.parse(arq.read_text(encoding="utf-8"), filename=str(arq))
        raizes = set()
        for node in ast.walk(tree):
            ln = int(getattr(node, "lineno", -1))
            if isinstance(node, ast.Import):
                for al in node.names:
                    r = al.name.split(".")[0]
                    raizes.add(r)
                    if r in proibidos or al.name in proibidos:
                        violacoes.append({"arquivo": arq.name, "linha": ln, "import": al.name})
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    r = node.module.split(".")[0]
                    raizes.add(r)
                    if r in proibidos or node.module in proibidos:
                        violacoes.append({"arquivo": arq.name, "linha": ln, "import_from": node.module})
        imports_por_arquivo[arq.name] = sorted(raizes)
    return {
        "imports_raizes_por_arquivo": imports_por_arquivo,
        "violacoes_imports_p1_ou_b2b": violacoes,
        "zero_imports_p1_e_b2b_ok": len(violacoes) == 0,
    }


def auditar_ast_independencia_auditor3(path_auditor):
    txt = path_auditor.read_text(encoding="utf-8")
    tree = ast.parse(txt, filename=str(path_auditor))
    proibidos_dinamicos = {
        "__import__",
        "importlib",
        "runpy",
        "exec",
        "eval",
        "compile",
        "getattr",
        "setattr",
        "builtins",
        "__builtins__",
    }
    modulos_projeto_proibidos = {
        "motor_v4_p2_j10000",
        "carregador_controlado_v11_p2",
        "executar_portao_p2_v4",
        "motor_v4_p1",
        "auditor_independente_v4",
        "carregador_controlado_v11",
        "testar_portao_p1_v4",
        "lotofacil_modo4",
        "etapa1_regras_oficiais",
        "etapa2_funcao_objetivo",
        "catalogo_lotofacil_10000",
        "leitor",
    }

    imports_raizes = set()
    typing_imports = []
    imports_relativos = []
    dinamicos_detectados = []

    for node in ast.walk(tree):
        lineno = int(getattr(node, "lineno", -1))
        if isinstance(node, ast.Import):
            for al in node.names:
                raiz = al.name.split(".")[0]
                imports_raizes.add(raiz)
                if raiz == "typing":
                    typing_imports.append({"linha": lineno, "nome": al.name})
                if raiz in proibidos_dinamicos:
                    dinamicos_detectados.append({"linha": lineno, "tipo": "Import", "nome": al.name})
        elif isinstance(node, ast.ImportFrom):
            if node.level != 0 or node.module is None:
                imports_relativos.append({"linha": lineno, "module": node.module, "level": node.level})
            else:
                raiz = node.module.split(".")[0]
                imports_raizes.add(raiz)
                if raiz == "typing":
                    typing_imports.append({"linha": lineno, "nome": node.module})
                if raiz in proibidos_dinamicos:
                    dinamicos_detectados.append({"linha": lineno, "tipo": "ImportFrom", "nome": node.module})
                for al in node.names:
                    if al.name in proibidos_dinamicos:
                        dinamicos_detectados.append({"linha": lineno, "tipo": "ImportFromAlias", "nome": al.name})
        elif isinstance(node, ast.Name):
            if node.id in proibidos_dinamicos:
                dinamicos_detectados.append({"linha": lineno, "tipo": "Name", "nome": node.id})
        elif isinstance(node, ast.Attribute):
            if node.attr in proibidos_dinamicos:
                dinamicos_detectados.append({"linha": lineno, "tipo": "Attribute", "nome": node.attr})
        elif isinstance(node, ast.Subscript):
            if isinstance(node.slice, ast.Constant) and node.slice.value in proibidos_dinamicos:
                dinamicos_detectados.append({"linha": lineno, "tipo": "Subscript", "nome": node.slice.value})

    intersecao_motor = sorted(imports_raizes & modulos_projeto_proibidos)
    fora_stdlib = sorted(m for m in imports_raizes if m not in sys.stdlib_module_names)

    return {
        "arquivo": path_auditor.name,
        "imports_raizes_ast": sorted(imports_raizes),
        "intersecao_com_motor_ou_projeto": intersecao_motor,
        "modulos_fora_stdlib_ast": fora_stdlib,
        "typing_imports_ast": typing_imports,
        "imports_relativos_ast": imports_relativos,
        "imports_ou_execucao_dinamicos_ast": dinamicos_detectados,
        "ast_independencia_ok": (
            len(intersecao_motor) == 0
            and len(fora_stdlib) == 0
            and len(typing_imports) == 0
            and len(imports_relativos) == 0
            and len(dinamicos_detectados) == 0
        ),
        "delimitacao_garantia_ast": (
            "Comprova conformidade verificavel com as regras estaticas especificadas; "
            "nao constitui sandbox de seguranca nem prova matematica absoluta."
        ),
    }


def auditar_ast_trava_e_grafo_chamadas_motor(path_motor):
    txt = path_motor.read_text(encoding="utf-8")
    tree = ast.parse(txt, filename=str(path_motor))

    cls_motor = None
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == "MotorV4P2":
            cls_motor = node
            break
    exigir(cls_motor is not None, "CLASSE_MOTORV4P2_NAO_ENCONTRADA_NO_AST")

    metodos = {}
    for item in cls_motor.body:
        if isinstance(item, ast.FunctionDef):
            metodos[item.name] = item

    topo_set = set(mmod.OPERACOES_TOPO_9)
    publicos_nao_dunder = sorted(n for n in metodos if not n.startswith("_"))
    exigir(set(publicos_nao_dunder) == topo_set, f"METODOS_PUBLICOS_MOTOR_DIVERGENTES: {publicos_nao_dunder}")

    with_lock_violacoes = []
    acquire_bloqueante_violacoes = []
    acquire_por_metodo = {}
    mutacoes_log_trocas_ilegais = []
    grafo_chamadas = {}

    metodos_autorizados_log_trocas = {"__init__", "_anexar_log_trocas_sem_trava", "executar_rollback"}

    def _eh_self_attr(expr, attr_nome):
        return (
            isinstance(expr, ast.Attribute)
            and expr.attr == attr_nome
            and isinstance(expr.value, ast.Name)
            and expr.value.id == "self"
        )

    for nome_m, fn_node in metodos.items():
        chamados = set()
        acquires = []
        for sub in ast.walk(fn_node):
            ln = int(getattr(sub, "lineno", -1))
            if isinstance(sub, ast.With):
                for witem in sub.items:
                    if _eh_self_attr(witem.context_expr, "_log_lock"):
                        with_lock_violacoes.append({"metodo": nome_m, "linha": ln})
            elif isinstance(sub, ast.Call):
                if isinstance(sub.func, ast.Attribute) and isinstance(sub.func.value, ast.Name) and sub.func.value.id == "self":
                    chamados.add(sub.func.attr)
                if isinstance(sub.func, ast.Attribute) and sub.func.attr == "acquire" and _eh_self_attr(sub.func.value, "_log_lock"):
                    acquires.append(ln)
                    kw_bloq = [kw for kw in sub.keywords if kw.arg == "blocking"]
                    ok_nonblock = (
                        len(sub.args) == 0
                        and len(kw_bloq) == 1
                        and isinstance(kw_bloq[0].value, ast.Constant)
                        and kw_bloq[0].value.value is False
                    )
                    if not ok_nonblock:
                        acquire_bloqueante_violacoes.append({"metodo": nome_m, "linha": ln})
                if isinstance(sub.func, ast.Attribute) and _eh_self_attr(sub.func.value, "log_trocas"):
                    if sub.func.attr in {"append", "extend", "insert", "pop", "remove", "clear", "reverse", "sort"}:
                        if nome_m not in metodos_autorizados_log_trocas:
                            mutacoes_log_trocas_ilegais.append({"metodo": nome_m, "linha": ln, "op": sub.func.attr})
            elif isinstance(sub, ast.Assign):
                for tgt in sub.targets:
                    if _eh_self_attr(tgt, "log_trocas") and nome_m not in metodos_autorizados_log_trocas:
                        mutacoes_log_trocas_ilegais.append({"metodo": nome_m, "linha": ln, "op": "assign"})
                    if isinstance(tgt, ast.Subscript) and _eh_self_attr(tgt.value, "log_trocas") and nome_m not in metodos_autorizados_log_trocas:
                        mutacoes_log_trocas_ilegais.append({"metodo": nome_m, "linha": ln, "op": "subscript_assign"})
            elif isinstance(sub, ast.Delete):
                for tgt in sub.targets:
                    if _eh_self_attr(tgt, "log_trocas") or (isinstance(tgt, ast.Subscript) and _eh_self_attr(tgt.value, "log_trocas")):
                        if nome_m not in metodos_autorizados_log_trocas:
                            mutacoes_log_trocas_ilegais.append({"metodo": nome_m, "linha": ln, "op": "delete"})

        grafo_chamadas[nome_m] = sorted(c for c in chamados if c in metodos)
        if acquires:
            acquire_por_metodo[nome_m] = acquires

    adquirentes_fora_topo = sorted(set(acquire_por_metodo.keys()) - topo_set)
    topo_sem_acquire = sorted(topo_set - set(acquire_por_metodo.keys()))
    topo_multi_acquire = {m: lns for m, lns in acquire_por_metodo.items() if m in topo_set and len(lns) != 1}

    sem_trava_metodos = sorted(m for m in metodos if m.endswith("_sem_trava"))
    violacoes_sem_trava = []
    for m_st in sem_trava_metodos:
        visitados = set()
        fila = [m_st]
        while fila:
            cur = fila.pop()
            if cur in visitados:
                continue
            visitados.add(cur)
            if cur in acquire_por_metodo or cur in topo_set:
                violacoes_sem_trava.append({"origem_sem_trava": m_st, "alcanca_proibido": cur})
            for nxt in grafo_chamadas.get(cur, []):
                if nxt not in visitados:
                    fila.append(nxt)

    internos_fora_padrao = sorted(
        m for m in metodos if m.startswith("_") and not (m.startswith("__") and m.endswith("__")) and not m.endswith("_sem_trava")
    )

    ok_geral = (
        len(with_lock_violacoes) == 0
        and len(acquire_bloqueante_violacoes) == 0
        and len(adquirentes_fora_topo) == 0
        and len(topo_sem_acquire) == 0
        and len(topo_multi_acquire) == 0
        and len(mutacoes_log_trocas_ilegais) == 0
        and len(violacoes_sem_trava) == 0
        and len(internos_fora_padrao) == 0
    )
    return {
        "classe_auditada": "MotorV4P2",
        "operacoes_topo_9_confirmadas": publicos_nao_dunder,
        "metodos_sem_trava_auditados": sem_trava_metodos,
        "internos_fora_padrao_sem_trava": internos_fora_padrao,
        "with_lock_violacoes": with_lock_violacoes,
        "acquire_bloqueante_violacoes": acquire_bloqueante_violacoes,
        "adquirentes_fora_topo": adquirentes_fora_topo,
        "topo_sem_acquire": topo_sem_acquire,
        "topo_multi_acquire": topo_multi_acquire,
        "mutacoes_log_trocas_ilegais": mutacoes_log_trocas_ilegais,
        "violacoes_transitivas_sem_trava": violacoes_sem_trava,
        "guarda_ast_trava_ok": ok_geral,
        "delimitacao_guarda_ast": (
            "Verifica exclusivamente os padroes sintaticos e caminhos de chamada intra-classe "
            "cobertos; nao constitui prova formal universal contra mutacao indireta por aliasing "
            "dinamico, setattr, vars(self) ou acessos externos."
        ),
    }


def _verificar_ast_reentrancia_fixture_negativa():
    codigo_fixture = (
        "class MotorFixture:\n"
        "    def aplicar_troca_aceita(self):\n"
        "        self._log_lock.acquire(blocking=False)\n"
        "    def _aux_b_sem_trava(self):\n"
        "        return self.aplicar_troca_aceita()\n"
        "    def _aux_a_sem_trava(self):\n"
        "        return self._aux_b_sem_trava()\n"
    )
    tree = ast.parse(codigo_fixture)
    cls = tree.body[0]
    metodos = {n.name: n for n in cls.body if isinstance(n, ast.FunctionDef)}
    grafo = {}
    for nm, fn in metodos.items():
        ch = set()
        for sub in ast.walk(fn):
            if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Attribute) and isinstance(sub.func.value, ast.Name) and sub.func.value.id == "self":
                ch.add(sub.func.attr)
        grafo[nm] = ch
    vis = set()
    fila = ["_aux_a_sem_trava"]
    alcancou_topo = False
    while fila:
        c = fila.pop()
        if c in vis:
            continue
        vis.add(c)
        if c == "aplicar_troca_aceita":
            alcancou_topo = True
        for nx in grafo.get(c, ()):
            fila.append(nx)
    return alcancou_topo


# =============================================================================
# TESTES NEGATIVOS DINAMICOS (EXECUTADOS EM python E NOVAMENTE EM python -O)
# =============================================================================


def executar_testes_negativos_travas_p2(*, usar_flag_o_cli=False):
    res = {}

    # 1) Trava dedicada de escala fail-closed (piloto == 10.000; paridade in {250, 500})
    escala_piloto_ok = {}
    for j_inv in (1, 250, 500, 501, 1000, 2000, 5000, 9999, 10001, 0, -1, True, 10000.0, "10000"):
        bloq = False
        try:
            mmod.MotorV4P2(j_inv, modo="piloto")
        except RuntimeError as exc:
            bloq = "ESCALA_NAO_AUTORIZADA_P2_V4" in str(exc)
        escala_piloto_ok[f"piloto_{type(j_inv).__name__}_{j_inv}"] = bloq
        exigir(bloq, f"Construtor piloto nao bloqueou {j_inv!r}")

    escala_paridade_ok = {}
    for j_inv in (1, 249, 251, 499, 501, 1000, 5000, 10000, 0, -1, True, 500.0, "500"):
        bloq = False
        try:
            mmod.MotorV4P2(j_inv, modo="paridade")
        except RuntimeError as exc:
            bloq = "ESCALA_NAO_AUTORIZADA_P2_V4" in str(exc)
        escala_paridade_ok[f"paridade_{type(j_inv).__name__}_{j_inv}"] = bloq
        exigir(bloq, f"Construtor paridade nao bloqueou {j_inv!r}")

    modos_inv_ok = {}
    for m_inv in ("producao", "", None, 123):
        bloq = False
        try:
            mmod.MotorV4P2(10000, modo=m_inv)
        except RuntimeError as exc:
            bloq = "ESCALA_NAO_AUTORIZADA_P2_V4" in str(exc)
        modos_inv_ok[f"modo_{type(m_inv).__name__}_{m_inv}"] = bloq
        exigir(bloq, f"Construtor nao bloqueou modo {m_inv!r}")

    # Mutacao pos-construcao (instancia e classe)
    m_mut = mmod.MotorV4P2(250, modo="paridade")
    mut_res = {}
    for rot_m, fn_m, esperado in (
        ("mutacao_j_alvo", lambda: setattr(m_mut, "j_alvo", 5000), "ESCALA_NAO_AUTORIZADA_P2_V4"),
        ("mutacao_modo_execucao", lambda: setattr(m_mut, "modo_execucao", "piloto"), "ESCALA_NAO_AUTORIZADA_P2_V4"),
        ("mutacao_const_instancia", lambda: setattr(m_mut, "ESCALA_PILOTO_AUTORIZADA", 5000), "ESCALA_NAO_AUTORIZADA_P2_V4"),
        ("mutacao_const_classe", lambda: setattr(mmod.MotorV4P2, "ESCALA_PILOTO_AUTORIZADA", 5000), "ESCALA_NAO_AUTORIZADA_P2_V4"),
        ("mutacao_attr_fora_inventario", lambda: setattr(m_mut, "attr_desconhecido", 1), "ATRIBUTO_FORA_INVENTARIO_5_CATEGORIAS"),
    ):
        bloq = False
        try:
            fn_m()
        except RuntimeError as exc:
            bloq = esperado in str(exc)
        exigir(bloq, f"{rot_m} nao bloqueada")
        mut_res[rot_m] = bloq

    # Carregamento excedendo j_alvo
    bloq_load_251 = False
    try:
        mmod.carregar_carteira_v4(
            mmod.MotorV4P2(250, modo="paridade"),
            [[1, 2, 3, 4, 6, 7, 8, 9, 11, 12, 13, 14, 16, 17, 18]] * 251,
        )
    except RuntimeError as exc:
        bloq_load_251 = "ESCALA_NAO_AUTORIZADA_P2_V4" in str(exc)
    exigir(bloq_load_251, "carregar_carteira_v4 nao bloqueou 251 jogos em J=250")
    mut_res["carregamento_excedente_251"] = bloq_load_251

    # CLI
    cli_ok = {}
    env_cli = _construir_env_m11("1")
    for j_cli, modo_cli in (
        ("500", "piloto"),
        ("501", "piloto"),
        ("1000", "piloto"),
        ("2000", "piloto"),
        ("5000", "piloto"),
        ("9999", "piloto"),
        ("10001", "piloto"),
        ("0", "piloto"),
        ("-1", "piloto"),
        ("10000", "paridade"),
    ):
        cmd = [PYTHON_REF, "-S", "-B", "-s", "-P"]
        if usar_flag_o_cli:
            cmd.append("-O")
        cmd.extend([str(ARQ_MOTOR), "--teste-escala", j_cli, modo_cli])
        p = subprocess.run(cmd, env=env_cli, capture_output=True, text=True, check=False)
        ok_c = (p.returncode != 0) and ("ESCALA_NAO_AUTORIZADA_P2_V4" in (p.stdout + p.stderr))
        exigir(ok_c, f"CLI nao bloqueou J={j_cli} modo={modo_cli}: rc={p.returncode}")
        cli_ok[f"{modo_cli}_J_{j_cli}"] = ok_c

    res["escala_fail_closed"] = {
        "piloto_bloqueios": escala_piloto_ok,
        "paridade_bloqueios": escala_paridade_ok,
        "modos_invalidos_bloqueios": modos_inv_ok,
        "mutacoes_e_carga": mut_res,
        "cli": cli_ok,
        "todos_ok": True,
    }

    # 2) max_seq >= 5 e duplicata + positivos <= 4
    m_v4 = mmod.MotorV4P2(250, modo="paridade")
    negativos_seq = {
        "seq_5_meio_12_16": (0, 2, 4, 6, 8, 11, 12, 13, 14, 15, 17, 19, 21, 23, 24),
        "seq_5_20_24": (0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 19, 20, 21, 22, 23),
        "seq_5_borda_01_05": (0, 1, 2, 3, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24),
        "seq_5_borda_21_25": (0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 21, 22, 23, 24),
        "seq_6": (0, 1, 2, 3, 4, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23),
        "seq_7": (0, 1, 2, 3, 4, 5, 6, 8, 10, 12, 14, 16, 18, 20, 22),
    }
    seq_res = {}
    for nome_c, cz in negativos_seq.items():
        bloq = False
        try:
            m_v4.aplicar_insercao_fase1(cz, mmod.mascara_z(cz))
        except RuntimeError as exc:
            bloq = "CONSECUTIVAS_ACIMA_DE_4" in str(exc)
        exigir(bloq, f"Nao rejeitou {nome_c}")
        seq_res[nome_c] = bloq

    pos_1 = (0, 2, 3, 4, 7, 8, 9, 10, 12, 14, 16, 18, 20, 22, 24)
    pos_2 = (1, 2, 3, 4, 6, 7, 8, 11, 12, 13, 14, 16, 18, 21, 23)
    m_v4.aplicar_insercao_fase1(pos_1, mmod.mascara_z(pos_1))
    m_v4.aplicar_insercao_fase1(pos_2, mmod.mascara_z(pos_2))

    bloq_dup = False
    try:
        m_v4.aplicar_insercao_fase1(pos_1, mmod.mascara_z(pos_1))
    except RuntimeError as exc:
        bloq_dup = "DUPLICATA_REJEITADA_M01" in str(exc)
    exigir(bloq_dup, "Nao rejeitou duplicata")
    res["m01_m02_travas"] = {
        "negativos_seq_ge_5_bloqueados": seq_res,
        "positivos_seq_le_4_aceitos": True,
        "duplicata_bloqueada": bloq_dup,
        "todos_ok": True,
    }

    # 3) float64 nao finito em NORM_1E e snapshot
    hc = [0] * 16
    nf_1e = {}
    for rot, vbad in (("nan", float("nan")), ("pos_inf", float("inf")), ("neg_inf", float("-inf"))):
        lote = [
            (pos_1, mmod.mascara_z(pos_1), hc, 1.0, vbad, 0.989, 1.0, 500, 0.0),
            (pos_2, mmod.mascara_z(pos_2), hc, 1.0, 0.985, 0.989, 1.0, 500, 0.0),
        ]
        bloq = False
        try:
            mmod.selecionar_candidato_etapa_1e(lote, True, 5)
        except RuntimeError as exc:
            bloq = "FLOAT_NAO_FINITO_NA_NORMALIZACAO_1E" in str(exc)
        exigir(bloq, f"NORM_1E nao bloqueou {rot}")
        nf_1e[rot] = bloq

    nf_snap = {}
    for rot, vbad in (("nan", float("nan")), ("pos_inf", float("inf")), ("neg_inf", float("-inf"))):
        bloq = False
        try:
            mmod._normalizar_float_snapshot(vbad, f"teste_{rot}")
        except RuntimeError as exc:
            bloq = "FLOAT_NAO_FINITO_NO_SNAPSHOT" in str(exc)
        exigir(bloq, f"Snapshot nao bloqueou {rot}")
        nf_snap[rot] = bloq
    res["float64_nao_finito"] = {"norm_1e": nf_1e, "snapshot": nf_snap, "todos_ok": True}

    # 4) self._log_lock reentrancia imediata
    bloq_lock = False
    m_lk = mmod.MotorV4P2(250, modo="paridade")
    m_lk.aplicar_insercao_fase1(pos_1, mmod.mascara_z(pos_1))
    try:
        m_lk.aplicar_troca_aceita(
            "TESTE",
            1,
            0,
            -1,
            0,
            1,
            _hook_interno=lambda s: s.obter_metricas(),
        )
    except mmod.ErroTravaLogConcorrencia as exc:
        bloq_lock = "LOG_LOCK_CONCORRENCIA_OU_REENTRANCIA" in str(exc)
    exigir(bloq_lock and (not m_lk._log_lock.locked()) and (not m_lk.estado_valido), "Trava _log_lock falhou")
    res["log_lock_negativo"] = {
        "reentrancia_bloqueada": bloq_lock,
        "trava_liberada": not m_lk._log_lock.locked(),
        "todos_ok": True,
    }
    return res


def teste_rollback_5_categorias_e_7_lock_p2():
    """Valida inventario fechado em 5 categorias (44 atributos), rollback 9/9, fault injections e 7 testes _log_lock."""
    inv = mmod.INVENTARIO_5_CATEGORIAS_MOTOR_P2
    conjuntos = [set(v) for v in inv.values()]
    soma_card = sum(len(s) for s in conjuntos)
    uniao = set().union(*conjuntos)
    exigir(soma_card == len(uniao) == 44 and uniao == mmod.ATRIBUTOS_FECHADOS_44, "Particao 5 categorias inconsistente")
    exigir(len(inv["transacional_canonico"]) == 28, "Cat 1 != 28")
    exigir(len(inv["controle_seguranca_rev14"]) == 6, "Cat 2 != 6")
    exigir(len(inv["transacional_auxiliar"]) == 0, "Cat 3 != 0")
    exigir(len(inv["telemetria_monotonica"]) == 0, "Cat 4 != 0")
    exigir(len(inv["constante_imutavel"]) == 10, "Cat 5 != 10")

    m = mmod.MotorV4P2(500, modo="paridade")
    mmod.executar_fase1_v4(m, semente=314, configuracao="ESTR_ESPECTRAL", b_cand_total=32)
    rng_2a = random.Random()
    rng_2a.seed(314 + 104729, version=2)
    for passo in range(200):
        pr = m.obter_metricas(proposta_passo={"fase": "2A", "rng": rng_2a})
        if pr["terminar"]:
            break
        idx_m, zu_m, zv_m, _nz, _nm = pr["mov"]
        m.aplicar_troca_aceita("2A", passo, idx_m, -1, zu_m, zv_m)

    est_base = m.obter_metricas()
    exigir(est_base["ss_obs_int"] == 0 and est_base["cobertura_unicos"]["4"] == 12650, "Base rollback 9/9 invalida")

    rng_rb = random.Random()
    rng_rb.seed(314 + 209713, version=2)
    snap_base = m.capturar_snapshot(rng_rb)

    trocas_aplicadas = []
    ctx_2b = {"tent_2b": 0, "pares_baixos": [], "pares_altos": []}
    for _ in range(1500):
        if len(trocas_aplicadas) >= 2:
            break
        pr = m.obter_metricas(proposta_passo={"fase": "2B", "ctx": ctx_2b, "rng": rng_rb})
        if pr.get("aceitar"):
            idx_i, idx_j, zu, zv = pr["mov"]
            m.aplicar_troca_aceita("2C", len(trocas_aplicadas) + 1, idx_i, idx_j, zu, zv, atualizar_trocas_2c=True)
            trocas_aplicadas.append((idx_i, idx_j, zu, zv))
    exigir(len(trocas_aplicadas) >= 1, "Nao encontrou troca para teste de rollback")

    rb_ok = m.executar_rollback(snap_base, "TESTE_ROLLBACK_LIMPO_P2_V4")
    exigir(
        rb_ok["rollback_executado"]
        and all(rb_ok["checks_9_de_9"].values())
        and rb_ok["auditoria_interna_pos_rollback"]["estado_interno_ok"]
        and (not m._log_lock.locked())
        and m.estado_valido
        and m.fase2c_encerrada_por_rollback,
        f"Rollback limpo 9/9 falhou: {rb_ok}",
    )

    bloq_retomada = False
    try:
        mmod.executar_fase2_v4(m, semente=314)
    except RuntimeError as exc:
        bloq_retomada = "FASE2C_BLOQUEADA_APOS_ROLLBACK" in str(exc)
    exigir(bloq_retomada, "Fase 2C permitiu retomada apos rollback")

    def _novo_motor_do_snap():
        mc = mmod.MotorV4P2(500, modo="paridade")
        mmod.carregar_carteira_v4(mc, snap_base["dados"]["jogos"])
        for ent in mmod.desserializar_log_trocas_bytes(snap_base["log_prefixo_bytes_snap"], 500):
            mc.atualizar_contadores_ou_log(entrada_log=ent)
        mc.atualizar_contadores_ou_log(contadores_set=snap_base["contadores_fase2c"])
        snap_c = mc.capturar_snapshot(rng_rb)
        return mc, snap_c

    fi_res = {}
    for tipo_corr in ("u_mat_auxiliar", "sig_dict_auxiliar", "log_trocas_truncamento_errado"):
        mc, sc = _novo_motor_do_snap()
        bloq = False
        try:
            mc.executar_rollback(sc, f"FI_{tipo_corr}", _corrupcao_teste=tipo_corr)
        except RuntimeError as exc:
            bloq = "REPROVADO_INTEGRIDADE_ROLLBACK" in str(exc)
        exigir(bloq and (not mc.estado_valido) and mc.rollback_falhou and (not mc._log_lock.locked()), f"FI {tipo_corr} falhou")
        fi_res[tipo_corr] = bloq

    mc_exc, sc_exc = _novo_motor_do_snap()
    bloq_meio = False
    try:
        def _lancar_meio(_s):
            raise RuntimeError("INJECAO_EXCECAO_INTERMEDIARIA_ROLLBACK")
        mc_exc.executar_rollback(sc_exc, "TESTE_EXCECAO_MEIO", _hook_meio_commit=_lancar_meio)
    except RuntimeError as exc:
        bloq_meio = "INJECAO_EXCECAO_INTERMEDIARIA_ROLLBACK" in str(exc)
    exigir(bloq_meio and (not mc_exc.estado_valido) and mc_exc.rollback_falhou and (not mc_exc._log_lock.locked()), "Excecao meio commit falhou")

    recusa_pos_falha = {}
    for nome_op, fn_op in (
        ("obter_metricas", lambda: mc_exc.obter_metricas()),
        ("exportar_carteira", lambda: mc_exc.exportar_carteira()),
        ("persistir_carteira", lambda: mc_exc.persistir_carteira(DIR_PILOTO / "_nao_deve_existir.json")),
    ):
        bloq = False
        try:
            fn_op()
        except RuntimeError as exc:
            bloq = "ESTADO_CORROMPIDO_ROLLBACK_INCOMPLETO" in str(exc)
        exigir(bloq, f"{nome_op} nao recusou pos-falha")
        recusa_pos_falha[nome_op] = bloq

    aud_44 = m.auditar_estado_interno()
    exigir(aud_44["inventario_5_categorias_ok"] and len(vars(m)) == 44, "Inventario 44 atributos falhou")
    mc_45, _ = _novo_motor_do_snap()
    object.__setattr__(mc_45, "_atributo_espurio_45", 999)
    bloq_45 = False
    try:
        mc_45.auditar_estado_interno()
    except RuntimeError as exc:
        bloq_45 = "INVENTARIO_5_CATEGORIAS_VIOLADO" in str(exc)
    exigir(bloq_45, "Verificador 5 categorias nao detectou 45o atributo")

    def _executar_teste_segunda_thread_durante_rollback(op_segunda_thread):
        mt, st = _novo_motor_do_snap()
        entrou_rb = threading.Event()
        liberar_rb = threading.Event()
        res_t2 = {"excecao": None, "concluido": False, "tempo_s": None}

        def _hook_pausa(_s):
            entrou_rb.set()
            ok_wait = liberar_rb.wait(timeout=5.0)
            exigir(ok_wait, "TIMEOUT_TESTE_CONCORRENCIA_LOCK")

        def _trabalhador_t2():
            entrou_rb.wait(timeout=5.0)
            t_ini = time.perf_counter()
            try:
                op_segunda_thread(mt)
            except Exception as exc:
                res_t2["excecao"] = f"{type(exc).__name__}: {exc}"
            finally:
                res_t2["tempo_s"] = time.perf_counter() - t_ini
                res_t2["concluido"] = True
                liberar_rb.set()

        th2 = threading.Thread(target=_trabalhador_t2, daemon=True)
        th2.start()
        rb_res_local = mt.executar_rollback(st, "TESTE_LOCK_CONCORRENTE", _hook_pos_preparo=_hook_pausa)
        th2.join(timeout=5.0)
        exigir(not th2.is_alive() and res_t2["concluido"], "Segunda thread nao concluiu")
        exigir(
            res_t2["excecao"] is not None and "LOG_LOCK_CONCORRENCIA_OU_REENTRANCIA" in res_t2["excecao"],
            f"Segunda thread sem ErroTravaLogConcorrencia: {res_t2}",
        )
        exigir(
            rb_res_local["rollback_executado"] and mt.estado_valido and (not mt.rollback_falhou) and (not mt._log_lock.locked()),
            "Estado corrompido apos teste concorrente",
        )
        return {
            "excecao_recusada": res_t2["excecao"],
            "tempo_recusa_ms": round(res_t2["tempo_s"] * 1000.0, 4),
            "rollback_detentor_integro": True,
            "aprovado": True,
        }

    lk1 = _executar_teste_segunda_thread_durante_rollback(lambda mt: mt.atualizar_contadores_ou_log(contadores_delta={"tent_2c": 1}))
    lk2 = _executar_teste_segunda_thread_durante_rollback(lambda mt: mt.obter_metricas())
    lk3_exp = _executar_teste_segunda_thread_durante_rollback(lambda mt: mt.exportar_carteira())
    arq_bloq_t3 = DIR_PILOTO / "_nao_deve_ser_criado_t3.json"
    lk3_per = _executar_teste_segunda_thread_durante_rollback(lambda mt: mt.persistir_carteira(arq_bloq_t3))
    exigir(not arq_bloq_t3.exists(), "persistir_carteira concorrente gravou arquivo")

    class _ContadorLock:
        def __init__(self):
            self._real = threading.Lock()
            self.chamadas_acquire = 0
            self.chamadas_release = 0

        def acquire(self, blocking=True, timeout=-1):
            exigir(blocking is False, "AQUISICAO_BLOQUEANTE_DETECTADA_TESTE6")
            self.chamadas_acquire += 1
            return self._real.acquire(blocking=False)

        def release(self):
            self.chamadas_release += 1
            self._real.release()

        def locked(self):
            return self._real.locked()

    m_t6, s_t6 = _novo_motor_do_snap()
    cnt_lk = _ContadorLock()
    object.__setattr__(m_t6, "_log_lock", cnt_lk)
    m_t6.executar_rollback(s_t6, "TESTE_LOCK_6_UNICA_AQUISICAO")
    exigir(cnt_lk.chamadas_acquire == 1 and cnt_lk.chamadas_release == 1 and (not cnt_lk.locked()), "Teste 6 lock != 1")

    ast_fix_ok = _verificar_ast_reentrancia_fixture_negativa()
    exigir(ast_fix_ok, "Fixture negativa AST falhou")
    m_t7, s_t7 = _novo_motor_do_snap()
    t7_ini = time.perf_counter()
    bloq_t7 = False
    try:
        m_t7.executar_rollback(s_t7, "TESTE_LOCK_7_REENTRANCIA", _hook_pos_preparo=lambda s: s.obter_metricas())
    except mmod.ErroTravaLogConcorrencia as exc:
        bloq_t7 = "LOG_LOCK_CONCORRENCIA_OU_REENTRANCIA" in str(exc)
    t7_dt_ms = round((time.perf_counter() - t7_ini) * 1000.0, 4)
    exigir(bloq_t7 and (not m_t7.estado_valido) and m_t7.rollback_falhou and (not m_t7._log_lock.locked()), "Teste 7 falhou")

    return {
        "inventario_5_categorias": {
            "categorias": {k: len(v) for k, v in inv.items()},
            "total_atributos_fechados": len(vars(m)),
            "atributo_45_rejeitado_fail_closed": bloq_45,
            "disjuncao_e_completude_ok": True,
        },
        "rollback_limpo_9_de_9": rb_ok,
        "retomada_2c_bloqueada_pos_rollback": bloq_retomada,
        "fault_injections_bloqueadas": fi_res,
        "excecao_intermediaria_meio_commit": {
            "bloqueada": bloq_meio,
            "estado_valido_false": not mc_exc.estado_valido,
            "rollback_falhou_true": mc_exc.rollback_falhou,
            "leituras_recusadas": recusa_pos_falha,
        },
        "bateria_7_testes_dinamicos_log_lock": {
            "teste_1_t2_mutacao_durante_rollback": lk1,
            "teste_2_t2_obter_metricas_durante_rollback": lk2,
            "teste_3_t2_exportar_e_persistir_durante_rollback": {"exportar": lk3_exp, "persistir": lk3_per},
            "teste_4_detentor_sucesso_finally": {"aprovado": True, "locked_final": m._log_lock.locked()},
            "teste_5_detentor_falha_invalidacao_finally": {"aprovado": True, "locked_final": mc_exc._log_lock.locked()},
            "teste_6_fluxo_legitimo_unica_aquisicao": {
                "aquisicoes_externas": cnt_lk.chamadas_acquire,
                "liberacoes_finally": cnt_lk.chamadas_release,
                "aprovado": True,
            },
            "teste_7_auxiliar_chama_topo_ast_e_dinamico": {
                "detectado_ast_fixture": ast_fix_ok,
                "reentrancia_dinamica_recusada": bloq_t7,
                "tempo_recusa_ms": t7_dt_ms,
                "aprovado": True,
            },
            "todos_7_aprovados": True,
        },
        "todos_ok": True,
    }


# =============================================================================
# BARREIRA DE PARIDADE OBRIGATORIA P2-V4 VS P1-V4 (5 EIXOS, 34 CAMPOS, 0 DIFF)
# =============================================================================


def _extrair_campo_34_eixo2(metricas_dict, max_seq_val):
    """Monta dicionario normalizado com exatamente os 34 campos nominais do Eixo 2."""
    out = {}
    for nome in CAMPOS_EIXO2_CAT1_19:
        if nome == "max_seq":
            out[nome] = int(max_seq_val)
        elif nome == "jogo_saturacao_t":
            out[nome] = {str(k): v for k, v in metricas_dict["jogo_saturacao_t"].items()}
        elif nome == "cobertura_unicos":
            out[nome] = {str(k): int(v) for k, v in metricas_dict["cobertura_unicos"].items()}
        elif nome == "quadras_raras_20":
            out[nome] = {str(k): int(v) for k, v in metricas_dict["quadras_raras_20"].items()}
        elif nome == "contadores_fase2c":
            out[nome] = {str(k): int(v) for k, v in metricas_dict["contadores_fase2c"].items()}
        elif nome == "hist_global":
            out[nome] = [int(x) for x in metricas_dict["hist_global"]]
        else:
            out[nome] = int(metricas_dict[nome])
    for nome in CAMPOS_EIXO2_CAT2_5:
        out[nome] = str(metricas_dict[nome])
    for nome in CAMPOS_EIXO2_CAT3_10:
        if nome.startswith("componentes."):
            sub = nome.split(".", 1)[1]
            fv = float(metricas_dict["componentes"][sub])
        else:
            fv = float(metricas_dict[nome])
        out[nome] = {"float": fv, "hex": fv.hex()}
    return out


def _comparar_34_campos_eixo2(obs_34, ref_34):
    """Compara todos os 34 campos nominais com 0 divergencia (Cat.1 ==, Cat.2 Fraction, Cat.3 <d + hex 0 ULP)."""
    exigir(
        len(CAMPOS_EIXO2_CAT1_19) == 19
        and len(CAMPOS_EIXO2_CAT2_5) == 5
        and len(CAMPOS_EIXO2_CAT3_10) == 10,
        "CONTAGEM_34_CAMPOS_INCONSISTENTE",
    )
    divs_cat1 = []
    for nome in CAMPOS_EIXO2_CAT1_19:
        if obs_34[nome] != ref_34[nome]:
            divs_cat1.append({"campo": nome, "obs": obs_34[nome], "ref": ref_34[nome]})
    divs_cat2 = []
    for nome in CAMPOS_EIXO2_CAT2_5:
        s_o, s_r = obs_34[nome], ref_34[nome]
        if s_o != s_r or Fraction(s_o) != Fraction(s_r):
            divs_cat2.append({"campo": nome, "obs": s_o, "ref": s_r})
    divs_cat3 = []
    for nome in CAMPOS_EIXO2_CAT3_10:
        fo, ho = float(obs_34[nome]["float"]), str(obs_34[nome]["hex"])
        fr, hr = float(ref_34[nome]["float"]), str(ref_34[nome]["hex"])
        b_o = struct.pack("<d", fo)
        b_r = struct.pack("<d", fr)
        if b_o != b_r or ho != hr or fo.hex() != ho or fr.hex() != hr:
            divs_cat3.append({"campo": nome, "obs_hex": ho, "ref_hex": hr, "obs_float": fo, "ref_float": fr})
    return {
        "total_campos_verificados": 34,
        "cat1_inteiros_19_ok": len(divs_cat1) == 0,
        "cat2_fraction_5_ok": len(divs_cat2) == 0,
        "cat3_float64_0ulp_10_ok": len(divs_cat3) == 0,
        "divergencias_cat1": divs_cat1,
        "divergencias_cat2": divs_cat2,
        "divergencias_cat3": divs_cat3,
        "todos_34_campos_ok": len(divs_cat1) == 0 and len(divs_cat2) == 0 and len(divs_cat3) == 0,
    }


def _validar_ambiente_worker_m11(rotulo, expected_hashseed, expected_opt):
    cab = coletar_cabecalho_ambiente_referencia()
    sf = cab["sys_flags"]
    py_env = cab["python_env_vars"]
    exigir(py_env == {"PYTHONHASHSEED": str(expected_hashseed)}, f"ALLOWLIST_PYTHON_VIOLADA em {rotulo}: {py_env}")
    exigir(sf["isolated"] == 0 and sf["ignore_environment"] == 0, f"FLAGS_I_INCORRETAS em {rotulo}: {sf}")
    exigir(sf["no_site"] == 1 and sf["no_user_site"] == 1 and sf["dont_write_bytecode"] == 1, f"FLAGS_M11_INCORRETAS em {rotulo}: {sf}")
    exigir(sf["safe_path"] is True, f"SAFE_PATH_FALSE em {rotulo}")
    exigir(sf["optimize"] == int(expected_opt), f"OPTIMIZE_DIVERGENTE em {rotulo}: {sf['optimize']} != {expected_opt}")
    exigir(sf["hash_randomization"] == 1, f"HASH_RANDOMIZATION_OFF em {rotulo}")
    exigir(not cab["site_carregado"], f"SITE_CARREGADO em {rotulo}")

    # Garantir ausencia de qualquer modulo ou caminho de piloto_p1_v4 ou B2B LOTERIAS
    mods_proibidos = [
        k for k in sys.modules
        if k in ("motor_v4_p1", "testar_portao_p1_v4", "carregador_controlado_v11", "auditor_independente_v4", "lotofacil_modo4")
        or k.startswith("lotofacil_modo4.")
        or k.startswith("motor_v4_p1.")
    ]
    exigir(len(mods_proibidos) == 0, f"MODULOS_PROIBIDOS_EM_SYS_MODULES em {rotulo}: {mods_proibidos}")

    paths_cfg = sysconfig.get_paths()
    purelib = os.path.realpath(paths_cfg["purelib"])
    platlib = os.path.realpath(paths_cfg["platlib"])
    site_pkgs = []
    for p in cab["sys_path"]:
        if not p:
            continue
        pr = os.path.realpath(p)
        if "site-packages" in os.path.normcase(pr).split(os.sep) or _contido_em(pr, purelib) or _contido_em(pr, platlib):
            site_pkgs.append(p)
        exigir(not _contido_em(pr, DIR_PILOTO_P1), f"PILOTO_P1_EM_SYS_PATH em {rotulo}: {p}")
        exigir(not _contido_em(pr, DIR_REPO_B2B), f"REPO_B2B_EM_SYS_PATH em {rotulo}: {p}")
    exigir(len(site_pkgs) == 0, f"SITE_PACKAGES_EM_SYS_PATH em {rotulo}: {site_pkgs}")
    return cab, site_pkgs


def executar_worker_paridade(expected_opt):
    """Subprocesso isolado que executa MotorV4P2 em modo='paridade' (J=250 e J=500) sem ler P1-V4."""
    rotulo = f"PARIDADE_OPT{expected_opt}"
    cab, site_pkgs = _validar_ambiente_worker_m11(rotulo, "1", expected_opt)
    resultados = {}
    for j_esc, cfg_f2 in (
        (
            250,
            {
                "max_iter_2a": 200,
                "max_tentativas_2b": 6_000,
                "max_verif_exatas_2b": 300,
                "max_tentativas_2c": 6_000,
                "max_verif_exatas_2c": 300,
                "cv300_alvo_2b_pct": 0.50,
                "piso_F_frac": Fraction(489, 500),
            },
        ),
        (
            500,
            {
                "max_iter_2a": 200,
                "max_tentativas_2b": 12_000,
                "max_verif_exatas_2b": 600,
                "max_tentativas_2c": 12_000,
                "max_verif_exatas_2c": 600,
                "cv300_alvo_2b_pct": 0.50,
                "piso_F_frac": Fraction(489, 500),
            },
        ),
    ):
        t0 = time.perf_counter()
        motor = mmod.MotorV4P2(j_esc, modo="paridade")
        r1 = mmod.executar_fase1_v4(motor, semente=2029, configuracao="ESTR_ESPECTRAL", b_cand_total=32)
        r2 = mmod.executar_fase2_v4(
            motor,
            semente=2029,
            configuracao="ESTR_ESPECTRAL",
            max_iter_2a=cfg_f2["max_iter_2a"],
            max_tentativas_2b=cfg_f2["max_tentativas_2b"],
            max_verif_exatas_2b=cfg_f2["max_verif_exatas_2b"],
            max_tentativas_2c=cfg_f2["max_tentativas_2c"],
            max_verif_exatas_2c=cfg_f2["max_verif_exatas_2c"],
            cv300_alvo_2b_pct=cfg_f2["cv300_alvo_2b_pct"],
            piso_F_frac=cfg_f2["piso_F_frac"],
        )
        aud_int = motor.auditar_estado_interno()
        exigir(aud_int["estado_interno_ok"], f"Estado interno paridade J={j_esc} falhou: {aud_int['erros']}")
        exp = motor.exportar_carteira()
        est_f = r2["estado_pos_fase2"]
        dt = time.perf_counter() - t0
        resultados[f"J_{j_esc}"] = {
            "tempo_s": round(dt, 4),
            "tempo_fase1_s": r1["tempo_fase1_s"],
            "tempo_fase2_s": r2["tempo_fase2_total_s"],
            "eixo_1_sha256_jogos_canonicos": exp["sha256_jogos_canonicos"],
            "jogos": exp["jogos"],
            "eixo_2_34_campos": _extrair_campo_34_eixo2(est_f, exp["max_seq"]),
            "eixo_3_log_trocas": {"len": exp["log_trocas_len"], "sha256": exp["log_trocas_sha256"]},
            "eixo_4_chave_desempate_sha256": est_f["chave_desempate_sha256"],
            "eixo_5_hash_estado_integral_30_itens": est_f["hash_estado_integral"],
        }
    print(
        json.dumps(
            {
                "rotulo": rotulo,
                "cabecalho_ambiente": cab,
                "site_packages_em_sys_path": site_pkgs,
                "escalas": resultados,
            },
            ensure_ascii=True,
        )
    )
    return 0


def executar_barreira_paridade_p2_vs_p1(t_global_inicio):
    """
    Executa barreira obrigatoria de paridade (5 eixos, 34 campos nominais, 0 divergencia, 0 ULP)
    contra os 5 JSONs congelados de P1-V4 (apos validacao previa de MANIFEST_P1_V4.sha256).
    """
    t0 = time.perf_counter()
    # Ler exclusivamente os 5 artefatos JSON congelados de P1-V4 (zero imports de codigo Python P1)
    p1_rel = json.loads((DIR_PILOTO_P1 / "relatorio_portao_p1_v4.json").read_text(encoding="utf-8"))
    p1_c250 = json.loads((DIR_PILOTO_P1 / "carteira_piloto_p1_v4_j250.json").read_text(encoding="utf-8"))
    p1_c500 = json.loads((DIR_PILOTO_P1 / "carteira_piloto_p1_v4_j500.json").read_text(encoding="utf-8"))
    p1_a250 = json.loads((DIR_PILOTO_P1 / "relatorio_auditor_independente_j250.json").read_text(encoding="utf-8"))
    p1_a500 = json.loads((DIR_PILOTO_P1 / "relatorio_auditor_independente_j500.json").read_text(encoding="utf-8"))

    refs = {}
    for chave_j, c_obj, a_obj in (("J_250", p1_c250, p1_a250), ("J_500", p1_c500, p1_a500)):
        par_p1 = p1_rel["teste_7_m11_determinismo_exec_a_b_c"]["paridade_bit_a_bit_5_eixos"][chave_j]
        refs[chave_j] = {
            "eixo_1_sha256_jogos_canonicos": c_obj["sha256_jogos_canonicos"],
            "jogos": c_obj["jogos"],
            "eixo_2_34_campos": _extrair_campo_34_eixo2(
                c_obj["metricas_impl1"], a_obj["auditoria_carteira"]["max_seq"]
            ),
            "eixo_3_log_trocas": {
                "len": int(c_obj["log_trocas_len"]),
                "sha256": str(c_obj["log_trocas_sha256"]),
            },
            "eixo_4_chave_desempate_sha256": str(c_obj["chave_desempate_sha256"]),
            "eixo_5_hash_estado_integral_30_itens": str(par_p1["eixo_5_hash_estado_integral_30_itens"]),
        }

    comparacoes = {}
    tudo_ok = True
    for opt_flag in (0, 1):
        rot = f"optimize_{opt_flag}"
        env_p = _construir_env_m11("1")
        cmd = [PYTHON_REF, "-S", "-B", "-s", "-P"]
        if opt_flag == 1:
            cmd.append("-O")
        cmd.extend([str(ARQ_ORQUESTRADOR), "--worker-paridade", str(opt_flag)])
        rest_par = max(1.0, min(T_PARIDADE_E_PRE_S - (time.perf_counter() - t0), _restante_corte_operacional_s(t_global_inicio)))
        proc = subprocess.run(cmd, env=env_p, capture_output=True, text=True, check=False, timeout=rest_par)
        exigir(
            proc.returncode == 0,
            f"Worker paridade {rot} falhou (rc={proc.returncode}): stderr={proc.stderr[:600]}",
        )
        out_w = json.loads(proc.stdout)
        comp_opt = {}
        for chave_j in ("J_250", "J_500"):
            obs = out_w["escalas"][chave_j]
            ref = refs[chave_j]
            e1_ok = (obs["eixo_1_sha256_jogos_canonicos"] == ref["eixo_1_sha256_jogos_canonicos"]) and (obs["jogos"] == ref["jogos"])
            e2_det = _comparar_34_campos_eixo2(obs["eixo_2_34_campos"], ref["eixo_2_34_campos"])
            e2_ok = e2_det["todos_34_campos_ok"]
            e3_ok = obs["eixo_3_log_trocas"] == ref["eixo_3_log_trocas"]
            e4_ok = obs["eixo_4_chave_desempate_sha256"] == ref["eixo_4_chave_desempate_sha256"]
            e5_ok = obs["eixo_5_hash_estado_integral_30_itens"] == ref["eixo_5_hash_estado_integral_30_itens"]
            ok_j = e1_ok and e2_ok and e3_ok and e4_ok and e5_ok
            if not ok_j:
                tudo_ok = False
            comp_opt[chave_j] = {
                "tempo_s": obs["tempo_s"],
                "tempo_fase1_s": obs["tempo_fase1_s"],
                "tempo_fase2_s": obs["tempo_fase2_s"],
                "eixo_1_sha256_e_jogos_ok": e1_ok,
                "eixo_1_sha256_jogos_canonicos": obs["eixo_1_sha256_jogos_canonicos"],
                "eixo_2_34_campos_detalhe": e2_det,
                "eixo_3_log_trocas_ok": e3_ok,
                "eixo_3_log_trocas": obs["eixo_3_log_trocas"],
                "eixo_4_chave_desempate_ok": e4_ok,
                "eixo_4_chave_desempate_sha256": obs["eixo_4_chave_desempate_sha256"],
                "eixo_5_hash_estado_30_itens_ok": e5_ok,
                "eixo_5_hash_estado_integral_30_itens": obs["eixo_5_hash_estado_integral_30_itens"],
                "paridade_5_eixos_ok": ok_j,
            }
        comparacoes[rot] = {
            "sys_flags": out_w["cabecalho_ambiente"]["sys_flags"],
            "python_env_vars": out_w["cabecalho_ambiente"]["python_env_vars"],
            "escalas": comp_opt,
        }

    dt_par = round(time.perf_counter() - t0, 4)
    return {
        "tempo_barreira_paridade_s": dt_par,
        "fontes_congeladas_p1_lidas": [
            "relatorio_portao_p1_v4.json",
            "carteira_piloto_p1_v4_j250.json",
            "carteira_piloto_p1_v4_j500.json",
            "relatorio_auditor_independente_j250.json",
            "relatorio_auditor_independente_j500.json",
        ],
        "zero_imports_python_p1": True,
        "total_campos_nominais_eixo2": 34,
        "comparacoes": comparacoes,
        "barreira_paridade_aprovada": tudo_ok,
    }


# =============================================================================
# WORKER M11 PARA J = 10.000 (EXEC_A, EXEC_B, EXEC_C)
# =============================================================================


def executar_worker_p2_j10000(rotulo_exec, expected_hashseed, expected_opt, persistir_staging, orcamento_global_restante_s):
    t_pass_ini = time.perf_counter()
    monitor = mmod.MonitorExecucaoP2(
        t_passagem_inicio=t_pass_ini,
        orcamento_global_restante_s=float(orcamento_global_restante_s),
        teto_passagem_s=T_PASSAGEM_S,
    )
    monitor.iniciar_fase("init_subproc")
    cab, site_pkgs = _validar_ambiente_worker_m11(rotulo_exec, expected_hashseed, expected_opt)
    sonda_hashes = [int(hash(s)) for s in LITERAIS_SONDA_HASHSEED]
    mem_inicio = monitor.amostrar_memoria("init_subproc", "inicio_passagem")

    # Em EXEC_C (-O), executar tambem os testes negativos dinamicos obrigatorios sob -O
    testes_negativos_o = executar_testes_negativos_travas_p2(usar_flag_o_cli=True) if int(expected_opt) == 1 else None
    motor = mmod.MotorV4P2(10_000, modo="piloto")
    monitor.encerrar_fase(
        "init_subproc",
        {
            "passagem": rotulo_exec,
            "J_alvo": motor.j_alvo,
            "modo": motor.modo_execucao,
            "optimize": int(expected_opt),
        },
    )

    try:
        r1 = mmod.executar_fase1_v4(
            motor,
            semente=2029,
            configuracao="ESTR_ESPECTRAL",
            b_cand_total=32,
            monitor=monitor,
        )
        r2 = mmod.executar_fase2_v4(
            motor,
            semente=2029,
            configuracao="ESTR_ESPECTRAL",
            max_iter_2a=1_000,
            max_tentativas_2b=80_000,
            max_verif_exatas_2b=4_000,
            max_tentativas_2c=80_000,
            max_verif_exatas_2c=4_000,
            cv300_alvo_2b_pct=0.25,
            piso_F_frac=Fraction(193, 200),
            bloco_snapshot_k=50,
            monitor=monitor,
        )
        aud_int = motor.auditar_estado_interno()
        exigir(aud_int["estado_interno_ok"], f"Estado interno J=10000 divergente em {rotulo_exec}: {aud_int['erros']}")
        monitor.verificar_limites("encerramento_passagem", "pos_auditoria_interna", amostra_memoria=True)

        exp = motor.exportar_carteira()
        est_f = r2["estado_pos_fase2"]
        dt_total = time.perf_counter() - t_pass_ini

        arq_staging_info = None
        if int(persistir_staging) == 1:
            arq_staging_info = motor.persistir_carteira(
                OUT_STAGING_J10K,
                metadados={
                    "passagem": rotulo_exec,
                    "semente": 2029,
                    "configuracao": "ESTR_ESPECTRAL",
                    "b_cand_total": 32,
                    "max_iter_2a": 1000,
                    "max_tentativas_2b": 80000,
                    "max_verif_exatas_2b": 4000,
                    "cv300_alvo_2b_pct": 0.25,
                    "max_tentativas_2c": 80000,
                    "max_verif_exatas_2c": 4000,
                    "piso_F_frac": "193/200",
                    "bloco_snapshot_k": 50,
                    "tempo_total_passagem_s": round(dt_total, 4),
                },
            )

        mem_fim = monitor.amostrar_memoria("encerramento_passagem", "fim_passagem")
        verifs_tot = r2["estagio_2b"]["verif_exatas"] + r2["estagio_2c"]["verif_exatas"]
        trocas_tot = r2["reconciliacao_global_movimentos"]["total_aceitas_liquidas"]
        ms_por_verif = (
            ((r2["estagio_2b"]["tempo_s"] + r2["estagio_2c"]["tempo_s"]) * 1000.0) / verifs_tot
            if verifs_tot > 0
            else 0.0
        )
        ms_por_troca = (r2["tempo_fase2_total_s"] * 1000.0) / trocas_tot if trocas_tot > 0 else 0.0

        saida = {
            "status_worker": "OK",
            "passagem": rotulo_exec,
            "cabecalho_ambiente": cab,
            "site_packages_em_sys_path": site_pkgs,
            "sonda_pythonhashseed": {
                "literais_congelados": list(LITERAIS_SONDA_HASHSEED),
                "hashes_observados": sonda_hashes,
            },
            "testes_negativos_dinamicos_sob_O": testes_negativos_o,
            "tempo_total_passagem_s": round(dt_total, 4),
            "tempo_fase1_s": r1["tempo_fase1_s"],
            "tempo_fase2_total_s": r2["tempo_fase2_total_s"],
            "tempo_fases_detalhado_s": {
                "fase1": r1["tempo_fase1_s"],
                "fase2a": r2["estagio_2a"]["tempo_s"],
                "fase2b": r2["estagio_2b"]["tempo_s"],
                "fase2c": r2["estagio_2c"]["tempo_s"],
            },
            "benchmark_p2_j10000": {
                "verif_exatas_2b_2c": verifs_tot,
                "trocas_aceitas_liquidas_total": trocas_tot,
                "ms_por_verif_exata_2b_2c": round(ms_por_verif, 4),
                "ms_por_troca_liquida_fase2": round(ms_por_troca, 4),
            },
            "eixo_1_sha256_jogos_canonicos": exp["sha256_jogos_canonicos"],
            "eixo_2_34_campos": _extrair_campo_34_eixo2(est_f, exp["max_seq"]),
            "eixo_3_log_trocas": {"len": exp["log_trocas_len"], "sha256": exp["log_trocas_sha256"]},
            "eixo_4_chave_desempate_sha256": est_f["chave_desempate_sha256"],
            "eixo_5_hash_estado_integral_30_itens": est_f["hash_estado_integral"],
            "telemetria_fases": {
                "fase1": r1["telemetria"],
                "quadras_raras_20_pos_fase1": r1["quadras_raras_20_pos_fase1"],
                "quadras_raras_20_final": est_f["quadras_raras_20"],
                "comprimentos_log_trocas": r2["comprimentos_log_trocas"],
                "reconciliacao_global_movimentos": r2["reconciliacao_global_movimentos"],
                "estagio_2a": {k: v for k, v in r2["estagio_2a"].items() if k != "estado_pos_2a"},
                "estagio_2b": {k: v for k, v in r2["estagio_2b"].items() if k != "estado_pos_2b"},
                "estagio_2c": {k: v for k, v in r2["estagio_2c"].items() if k != "estado_pos_2c"},
                "cv300_pos_2b_pct": r2["estagio_2b"]["estado_pos_2b"]["cv300_pct"],
                "cv300_pos_2b_frac": r2["estagio_2b"]["estado_pos_2b"]["cv300_quadrado_frac"],
                "F_pos_fase1": r1["estado_pos_fase1"]["funcao_objetivo_F"],
                "F_pos_2a": r2["estagio_2a"]["estado_pos_2a"]["funcao_objetivo_F"],
                "F_pos_2b": r2["estagio_2b"]["estado_pos_2b"]["funcao_objetivo_F"],
                "F_pos_2c": est_f["funcao_objetivo_F"],
            },
            "auditoria_estado_interno": aud_int,
            "monitor_execucao": monitor.exportar_relatorio(),
            "memoria_win32_resumo": {"inicio": mem_inicio, "encerramento": mem_fim},
            "arquivo_staging": arq_staging_info,
        }
        print(json.dumps(saida, ensure_ascii=True))
        return 0
    except mmod.ErroTimeoutOperacionalP2 as exc:
        saida_to = {
            "status_worker": "TIMEOUT_OPERACIONAL",
            "passagem": rotulo_exec,
            "cabecalho_ambiente": cab,
            "site_packages_em_sys_path": site_pkgs,
            "sonda_pythonhashseed": {
                "literais_congelados": list(LITERAIS_SONDA_HASHSEED),
                "hashes_observados": sonda_hashes,
            },
            "erro_timeout": str(exc),
            "detalhes_timeout": exc.detalhes,
            "monitor_execucao": monitor.exportar_relatorio(),
        }
        print(json.dumps(saida_to, ensure_ascii=True))
        return 0
    except mmod.ErroLimiteMemoriaP2 as exc:
        saida_mem = {
            "status_worker": "LIMITE_MEMORIA_EXCEDIDO",
            "passagem": rotulo_exec,
            "cabecalho_ambiente": cab,
            "site_packages_em_sys_path": site_pkgs,
            "sonda_pythonhashseed": {
                "literais_congelados": list(LITERAIS_SONDA_HASHSEED),
                "hashes_observados": sonda_hashes,
            },
            "erro_memoria": str(exc),
            "detalhes_memoria": exc.detalhes,
            "monitor_execucao": monitor.exportar_relatorio(),
        }
        print(json.dumps(saida_mem, ensure_ascii=True))
        return 0


# =============================================================================
# AUDITOR_3 ISOLADO + CAMADA A J=10.000 + EXCELENCIA E01-E04
# =============================================================================


def _invocar_auditor_3(args_cli, timeout_s):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("PYTHON")}
    cmd = [PYTHON_REF, "-I", "-S", "-B", str(ARQ_AUDITOR)] + list(args_cli)
    proc = subprocess.run(cmd, env=env, capture_output=True, text=True, check=False, timeout=timeout_s)
    exigir(
        proc.returncode == 0,
        f"AUDITOR_3 falhou (rc={proc.returncode}): stderr={proc.stderr[:600]} stdout={proc.stdout[:300]}",
    )
    return json.loads(proc.stdout), proc.stdout, proc.stderr


def _avaliar_camada_a_e_excelencia_j10000(aud_j10k, av_impl2, eixo2_impl1_34, m10_ok, m11_ok):
    """Avalia Camada A (11 portoes, 100% Fraction, tolerancia zero), D_comb e E01-E04 em J=10.000."""
    c1 = aud_j10k["auditoria_carteira"]["categoria_1_inteiros"]
    c2 = aud_j10k["auditoria_carteira"]["categoria_2_fraction"]
    f_impl2 = float(av_impl2["funcao_objetivo_F"])
    f_exato = Fraction.from_float(f_impl2)

    cv_sq = Fraction(c2["cv300_quadrado_frac"])
    cov_p2 = Fraction(c2["cov_p2_frac"])
    var_dep = Fraction(c2["Var_dep_frac"])
    s_div = Fraction(c2["S_div_exato_frac"])
    prop_ge13 = Fraction(c2["prop_pares_ge_13_frac"])
    s_div_est = Fraction(c2["S_div_est_exato_frac"])

    p1_frac = Fraction(15733, 148580)
    var_ind_10000 = Fraction(10_000, 1) * p1_frac * (1 - p1_frac)
    exigir(var_ind_10000 == Fraction(52_252_046_275, 55_190_041), "VAR_IND_10000_DIVERGENTE_REV14")

    m01_ok = (c1["J"] == 10_000) and (c1["jogos_unicos"] == 10_000) and (c1["duplicatas"] == 0)
    m02_ok = (c1["max_seq"] <= 4) and (c1["jogos_seq_ge_5"] == 0)
    m03_ok = (
        c1["cobertura_t1"] == 25
        and c1["cobertura_t2"] == 300
        and c1["cobertura_t3"] == 2300
        and c1["cobertura_t4"] == 12650
    )
    m04_ok = c1["SS_obs"] == 0
    m05_ok = (c1["pares_14"] == 0) and (c1["pares_15"] == 0) and (c1["k_max"] <= 13)
    m06_ok = cv_sq < Fraction(1, 40_000)
    m07_ok = (cov_p2 < Fraction(0, 1)) and (var_dep < var_ind_10000)
    m08_ok = f_exato >= Fraction(193, 200)
    m09a_ok = s_div >= Fraction(1979, 2000)
    m09b_ok = prop_ge13 < Fraction(14917, 10_000_000)
    m09_ok = m09a_ok and m09b_ok

    # Calculo exato de D_comb em 100% Fraction (Rev14 Secao 3.5.1)
    eps = Fraction(1, 10**12)
    d_m03 = Fraction(12650 - c1["cobertura_t4"], 12650)
    d_m04 = Fraction(c1["SS_obs"], 6 * 10_000 * 10_000)
    l_m06 = Fraction(1, 40_000)
    d_m06 = Fraction(0, 1) if cv_sq < l_m06 else ((cv_sq - l_m06) / l_m06) + eps
    d_m07 = Fraction(0, 1) if cov_p2 < 0 else (cov_p2 / (var_ind_10000 / 2)) + eps
    l_m08 = Fraction(193, 200)
    d_m08 = Fraction(0, 1) if f_exato >= l_m08 else (l_m08 - f_exato) / (1 - l_m08)
    l_m09a = Fraction(1979, 2000)
    d_m09a = Fraction(0, 1) if s_div >= l_m09a else (l_m09a - s_div) / (1 - l_m09a)
    l_m09b = Fraction(14917, 10_000_000)
    d_m09b = Fraction(0, 1) if prop_ge13 < l_m09b else ((prop_ge13 - l_m09b) / l_m09b) + eps
    d_comb = (d_m03 + d_m04 + d_m06 + d_m07 + d_m08 + d_m09a + d_m09b) / 7

    # Decomposicao estrutural de diversidade (Versao 4 Secao 2.1)
    a_obs = int(c1["assinaturas_distintas"])
    s_assinaturas = Fraction(3, 100) * Fraction(a_obs, 10_000)
    contrib_total_div_est = Fraction(1, 20) * s_div_est

    # Indicadores de excelencia E01-E04 (informativos, nao bloqueantes)
    e01_ok = cv_sq < Fraction(1, 1_000_000)
    e02_ok = prop_ge13 <= Fraction(27, 20_000)
    e03_ok = cov_p2 <= Fraction(-320, 1)
    e04_ok = a_obs >= 300

    portoes = {
        "M01_unicidade": m01_ok,
        "M02_max_seq_le_4": m02_ok,
        "M03_cobertura_t1_a_t4": m03_ok,
        "M04_SS_obs_zero": m04_ok,
        "M05_pares_14_zero": m05_ok,
        "M06_cv300_lt_0_50pct": m06_ok,
        "M07_cov_p2_lt_0": m07_ok,
        "M08_F_ge_193_200": m08_ok,
        "M09_composto": m09_ok,
        "M09a_S_div_ge_1979_2000": m09a_ok,
        "M09b_prop_ge13_lt_14917_10M": m09b_ok,
        "M10_tripla_validacao": m10_ok,
        "M11_determinismo_env_ast_win32": m11_ok,
    }
    chaves_11 = (
        "M01_unicidade",
        "M02_max_seq_le_4",
        "M03_cobertura_t1_a_t4",
        "M04_SS_obs_zero",
        "M05_pares_14_zero",
        "M06_cv300_lt_0_50pct",
        "M07_cov_p2_lt_0",
        "M08_F_ge_193_200",
        "M09_composto",
        "M10_tripla_validacao",
        "M11_determinismo_env_ast_win32",
    )
    aprovados_11 = sum(1 for k in chaves_11 if portoes[k])
    reprovados_lista = [k for k in chaves_11 if not portoes[k]]

    return {
        "portoes_camada_a": portoes,
        "total_aprovados_11": f"{aprovados_11}/11",
        "todos_11_aprovados": aprovados_11 == 11,
        "portoes_reprovados": reprovados_lista,
        "D_comb_fraction": f"{d_comb.numerator}/{d_comb.denominator}",
        "D_comb_float": float(d_comb),
        "deficits_individuais_fraction": {
            "d_M03": f"{d_m03.numerator}/{d_m03.denominator}",
            "d_M04": f"{d_m04.numerator}/{d_m04.denominator}",
            "d_M06": f"{d_m06.numerator}/{d_m06.denominator}",
            "d_M07": f"{d_m07.numerator}/{d_m07.denominator}",
            "d_M08": f"{d_m08.numerator}/{d_m08.denominator}",
            "d_M09a": f"{d_m09a.numerator}/{d_m09a.denominator}",
            "d_M09b": f"{d_m09b.numerator}/{d_m09b.denominator}",
        },
        "metricas_chave_j10000": {
            "F_MODO4_impl2": f_impl2,
            "F_MODO4_impl2_hex": f_impl2.hex(),
            "F_MODO4_impl2_from_float_frac": f"{f_exato.numerator}/{f_exato.denominator}",
            "F_MODO4_impl1": float(eixo2_impl1_34["funcao_objetivo_F"]["float"]),
            "F_MODO4_impl1_hex": eixo2_impl1_34["funcao_objetivo_F"]["hex"],
            "cv300_quadrado_frac": c2["cv300_quadrado_frac"],
            "cv300_pct": aud_j10k["auditoria_carteira"]["categoria_3_float64"]["cv300_pct"],
            "cov_p2_frac": c2["cov_p2_frac"],
            "cov_p2_float": float(cov_p2),
            "Var_dep_frac": c2["Var_dep_frac"],
            "Var_dep_float": float(var_dep),
            "Var_ind_10000_frac": f"{var_ind_10000.numerator}/{var_ind_10000.denominator}",
            "S_div_exato_frac": c2["S_div_exato_frac"],
            "S_div_exato_float": float(s_div),
            "prop_pares_ge_13_frac": c2["prop_pares_ge_13_frac"],
            "prop_pares_ge_13_float": float(prop_ge13),
            "pares_ge_13": c1["pares_ge_13"],
            "pares_13": c1["pares_13"],
            "pares_14": c1["pares_14"],
            "pares_15": c1["pares_15"],
            "k_max": c1["k_max"],
            "max_seq": c1["max_seq"],
            "SS_obs": c1["SS_obs"],
            "cobertura_t1_a_t4": [c1["cobertura_t1"], c1["cobertura_t2"], c1["cobertura_t3"], c1["cobertura_t4"]],
        },
        "decomposicao_diversidade_estrutural_v4": {
            "assinaturas_distintas_A": a_obs,
            "S_div_est_exato_frac": c2["S_div_est_exato_frac"],
            "S_div_est_exato_float": float(s_div_est),
            "S_assinaturas_exato_frac": f"{s_assinaturas.numerator}/{s_assinaturas.denominator}",
            "S_assinaturas_exato_float": float(s_assinaturas),
            "contribuicao_total_0_05_S_div_est_frac": f"{contrib_total_div_est.numerator}/{contrib_total_div_est.denominator}",
            "contribuicao_total_0_05_S_div_est_float": float(contrib_total_div_est),
        },
        "indicadores_excelencia_informativos": {
            "E01_cv300_lt_0_10pct": e01_ok,
            "E02_prop_ge13_le_0_135pct": e02_ok,
            "E03_cov_p2_le_menos_320": e03_ok,
            "E04_assinaturas_ge_300": e04_ok,
            "total_excelencia_4": f"{sum(1 for b in (e01_ok, e02_ok, e03_ok, e04_ok) if b)}/4",
            "nao_bloqueante": True,
        },
        "camada_b": "N/A",
    }


# =============================================================================
# ORQUESTRADOR PRINCIPAL DO PORTAO P2-V4
# =============================================================================


def executar_portao_p2_v4():
    # Primeira instrucao operacional: relogio monotonico global (T_global = 3.600 s)
    t_global_inicio = time.perf_counter()

    mem_baseline = mmod.medir_memoria_processo_windows()
    exigir(mem_baseline.get("disponivel") is True, "Telemetria Win32 indisponivel no orquestrador")

    # 1) Isolamento fisico e ausencia de residuos (fail-closed antes de qualquer gravacao)
    isolamento = verificar_isolamento_diretorio_p2()
    cab_orq = coletar_cabecalho_ambiente_referencia()
    parent_python_vars = dict(cab_orq["python_env_vars"])

    # 2) Pre-custodia integral de B2B LOTERIAS/lotofacil_modo4/ e de piloto_p1_v4/MANIFEST_P1_V4.sha256
    arvore_b2b_antes = cmod.auditar_arvore_lotofacil_modo4()
    exigir(
        arvore_b2b_antes["total_arquivos"] == 54
        and arvore_b2b_antes["total_diretorios"] == 2
        and arvore_b2b_antes["total_pyc_arquivos"] == 32
        and arvore_b2b_antes["soma_bytes"] == 7_082_730,
        f"Baseline lotofacil_modo4 divergente: {arvore_b2b_antes['total_arquivos']} arqs, {arvore_b2b_antes['soma_bytes']} B",
    )
    custodia_p1_antes = cmod.validar_custodia_p1_v4()

    # Estado acumulado para relatorio (preservado mesmo em falha/timeout)
    status_desfecho = None
    prioridade_desfecho = None
    motivo_desfecho = None
    falha_capturada = None

    arquivos_proprios = (ARQ_MOTOR, ARQ_AUDITOR, ARQ_CARREGADOR, ARQ_ORQUESTRADOR)
    ast_4_contagens = {}
    ast_zero_p1_b2b = None
    ast_indep_aud3 = None
    ast_trava_motor = None
    ast_e1 = None
    ast_e2 = None
    res_travas = None
    res_rb_lock = None
    res_paridade = None
    exec_saidas = {}
    sonda_res = None
    paridade_m11_j10k = None
    rel_carga_v11 = None
    aud_j10k = None
    tripla_final = None
    camada_a_j10k = None
    tempo_auditoria_final_s = None
    carteira_valida_publicada = False
    mem_pos_pre = None
    mem_pos_m11 = None
    mem_pos_aud = None

    try:
        # 3) Guardas AST (Adendo 4, zero imports P1/B2B, AUDITOR_3, MotorV4P2)
        for arq in arquivos_proprios:
            r_ast = _analisar_ast_4_contagens_arquivo(arq)
            exigir(r_ast["conforme_adendo4"], f"Guarda AST 4 contagens falhou em {arq.name}: {r_ast}")
            ast_4_contagens[arq.name] = r_ast

        ast_zero_p1_b2b = auditar_ast_zero_imports_p1_e_b2b(arquivos_proprios)
        exigir(ast_zero_p1_b2b["zero_imports_p1_e_b2b_ok"], f"Imports proibidos P1/B2B detectados: {ast_zero_p1_b2b}")

        ast_e1 = _analisar_ast_4_contagens_arquivo(Path(cmod.REF_E1_PATH))
        ast_e2 = _analisar_ast_4_contagens_arquivo(Path(cmod.REF_IMPL2_PATH))
        exigir(ast_e1["ast_assert_count"] == 0, f"E1 ast_assert_count != 0: {ast_e1['ast_assert_count']}")

        ast_indep_aud3 = auditar_ast_independencia_auditor3(ARQ_AUDITOR)
        exigir(ast_indep_aud3["ast_independencia_ok"], f"AST independencia AUDITOR_3 falhou: {ast_indep_aud3}")

        ast_trava_motor = auditar_ast_trava_e_grafo_chamadas_motor(ARQ_MOTOR)
        exigir(ast_trava_motor["guarda_ast_trava_ok"], f"AST trava/grafo MotorV4P2 falhou: {ast_trava_motor}")

        # 4) Testes dinamicos de travas, 5 categorias, rollback 9/9 e 7 testes _log_lock
        res_travas = executar_testes_negativos_travas_p2()
        res_rb_lock = teste_rollback_5_categorias_e_7_lock_p2()
        mem_pos_pre = mmod.medir_memoria_processo_windows()

        # 5) BARREIRA FISICA OBRIGATORIA DE PARIDADE P2-V4 VS P1-V4 (J=250 e J=500)
        #    DEVE SER 100% APROVADA ANTES DE QUALQUER ALOCACAO J=10.000
        if _restante_corte_operacional_s(t_global_inicio) <= 0.0:
            raise mmod.ErroTimeoutOperacionalP2(
                "T_CORTE_OPERACIONAL_3510S_EXCEDIDO_ANTES_PARIDADE",
                {"motivo_timeout": "T_CORTE_OPERACIONAL_3510S_EXCEDIDO", "fase": "pre_paridade"},
            )
        res_paridade = executar_barreira_paridade_p2_vs_p1(t_global_inicio)
        exigir(
            res_paridade["barreira_paridade_aprovada"],
            "PARIDADE_P2_VS_P1_FALHOU: divergencia detectada em J=250 ou J=500; passagem para J=10.000 bloqueada",
        )

        # 6) EXECUCAO J=10.000 SOB M11 (EXEC_A, EXEC_B, EXEC_C)
        for rotulo, hseed, opt_flag, persistir_stg in (
            ("EXEC_A", "1", 0, 1),
            ("EXEC_B", "42", 0, 0),
            ("EXEC_C", "1", 1, 0),
        ):
            rest_global = _restante_corte_operacional_s(t_global_inicio)
            if rest_global <= 1.0:
                raise mmod.ErroTimeoutOperacionalP2(
                    f"T_CORTE_OPERACIONAL_3510S_EXCEDIDO_ANTES_{rotulo}",
                    {"motivo_timeout": "T_CORTE_OPERACIONAL_3510S_EXCEDIDO", "fase": rotulo},
                )
            env_filho = _construir_env_m11(hseed)
            cmd = [PYTHON_REF, "-S", "-B", "-s", "-P"]
            if opt_flag == 1:
                cmd.append("-O")
            cmd.extend(
                [
                    str(ARQ_ORQUESTRADOR),
                    "--worker-p2-j10000",
                    rotulo,
                    str(hseed),
                    str(opt_flag),
                    str(persistir_stg),
                    f"{rest_global:.6f}",
                ]
            )
            timeout_sub = min(T_PASSAGEM_S + 10.0, rest_global + 10.0)
            try:
                proc = subprocess.run(cmd, env=env_filho, capture_output=True, text=True, check=False, timeout=timeout_sub)
            except subprocess.TimeoutExpired as exc_to:
                raise mmod.ErroTimeoutOperacionalP2(
                    f"SUBPROCESS_TIMEOUT_{rotulo}: excedeu {timeout_sub:.2f}s",
                    {"motivo_timeout": f"SUBPROCESS_TIMEOUT_{rotulo}", "fase": rotulo, "timeout_s": round(timeout_sub, 4)},
                ) from exc_to

            exigir(
                proc.returncode == 0,
                f"Worker P2 {rotulo} falhou (rc={proc.returncode}): stderr={proc.stderr[:800]} stdout={proc.stdout[:300]}",
            )
            out_exec = json.loads(proc.stdout)
            exec_saidas[rotulo] = out_exec

            st_w = out_exec.get("status_worker")
            if st_w == "TIMEOUT_OPERACIONAL":
                raise mmod.ErroTimeoutOperacionalP2(
                    out_exec.get("erro_timeout", f"TIMEOUT_OPERACIONAL_{rotulo}"),
                    out_exec.get("detalhes_timeout", {"fase": rotulo}),
                )
            if st_w == "LIMITE_MEMORIA_EXCEDIDO":
                raise mmod.ErroLimiteMemoriaP2(
                    out_exec.get("erro_memoria", f"LIMITE_MEMORIA_EXCEDIDO_{rotulo}"),
                    out_exec.get("detalhes_memoria", {"fase": rotulo}),
                )
            exigir(st_w == "OK", f"Status worker inesperado em {rotulo}: {st_w!r}")

        mem_pos_m11 = mmod.medir_memoria_processo_windows()

        # Verificar sonda 4 literais congelados
        sonda_a = exec_saidas["EXEC_A"]["sonda_pythonhashseed"]["hashes_observados"]
        sonda_b = exec_saidas["EXEC_B"]["sonda_pythonhashseed"]["hashes_observados"]
        sonda_c = exec_saidas["EXEC_C"]["sonda_pythonhashseed"]["hashes_observados"]
        sonda_ok = (sonda_a == sonda_c) and (sonda_a != sonda_b)
        sonda_res = {
            "literais_congelados": list(LITERAIS_SONDA_HASHSEED),
            "EXEC_A_hashes": sonda_a,
            "EXEC_B_hashes": sonda_b,
            "EXEC_C_hashes": sonda_c,
            "A_igual_C": sonda_a == sonda_c,
            "A_diferente_B": sonda_a != sonda_b,
            "efetividade_comprovada": sonda_ok,
        }
        exigir(sonda_ok, f"Sonda PYTHONHASHSEED P2 falhou: {sonda_res}")

        # Verificar igualdade bit a bit nos 5 eixos (e 34 campos do Eixo 2) entre EXEC_A, EXEC_B e EXEC_C
        ea = exec_saidas["EXEC_A"]
        eb = exec_saidas["EXEC_B"]
        ec = exec_saidas["EXEC_C"]
        e2_ab = _comparar_34_campos_eixo2(ea["eixo_2_34_campos"], eb["eixo_2_34_campos"])
        e2_ac = _comparar_34_campos_eixo2(ea["eixo_2_34_campos"], ec["eixo_2_34_campos"])
        det_ab = {
            "eixo_1_sha256_jogos_canonicos": ea["eixo_1_sha256_jogos_canonicos"] == eb["eixo_1_sha256_jogos_canonicos"],
            "eixo_2_34_campos": e2_ab["todos_34_campos_ok"],
            "eixo_3_log_trocas": ea["eixo_3_log_trocas"] == eb["eixo_3_log_trocas"],
            "eixo_4_chave_desempate_sha256": ea["eixo_4_chave_desempate_sha256"] == eb["eixo_4_chave_desempate_sha256"],
            "eixo_5_hash_estado_integral_30_itens": ea["eixo_5_hash_estado_integral_30_itens"] == eb["eixo_5_hash_estado_integral_30_itens"],
        }
        det_ac = {
            "eixo_1_sha256_jogos_canonicos": ea["eixo_1_sha256_jogos_canonicos"] == ec["eixo_1_sha256_jogos_canonicos"],
            "eixo_2_34_campos": e2_ac["todos_34_campos_ok"],
            "eixo_3_log_trocas": ea["eixo_3_log_trocas"] == ec["eixo_3_log_trocas"],
            "eixo_4_chave_desempate_sha256": ea["eixo_4_chave_desempate_sha256"] == ec["eixo_4_chave_desempate_sha256"],
            "eixo_5_hash_estado_integral_30_itens": ea["eixo_5_hash_estado_integral_30_itens"] == ec["eixo_5_hash_estado_integral_30_itens"],
        }
        paridade_m11_j10k = {
            "EXEC_A_igual_EXEC_B_bit_a_bit": all(det_ab.values()),
            "EXEC_A_igual_EXEC_C_bit_a_bit": all(det_ac.values()),
            "detalhe_AB": det_ab,
            "detalhe_AC": det_ac,
            "eixo_2_34_campos_AB": e2_ab,
            "eixo_2_34_campos_AC": e2_ac,
            "eixo_1_sha256_jogos_canonicos": ea["eixo_1_sha256_jogos_canonicos"],
            "eixo_3_log_trocas": ea["eixo_3_log_trocas"],
            "eixo_4_chave_desempate_sha256": ea["eixo_4_chave_desempate_sha256"],
            "eixo_5_hash_estado_integral_30_itens": ea["eixo_5_hash_estado_integral_30_itens"],
        }
        exigir(
            paridade_m11_j10k["EXEC_A_igual_EXEC_B_bit_a_bit"] and paridade_m11_j10k["EXEC_A_igual_EXEC_C_bit_a_bit"],
            f"QUEBRA_DETERMINISMO_M11_J10000: AB={det_ab}, AC={det_ac}",
        )

        # 7) TRIPLA VALIDACAO FINAL M10 (IMPL_1 vs IMPL_2 via carregador v11 vs AUDITOR_3 -I -S -B)
        t_aud_ini = time.perf_counter()
        rest_aud = min(T_AUDITORIA_FINAL_S, _restante_corte_operacional_s(t_global_inicio))
        if rest_aud <= 1.0:
            raise mmod.ErroTimeoutOperacionalP2(
                "T_CORTE_OPERACIONAL_3510S_EXCEDIDO_ANTES_AUDITORIA_FINAL",
                {"motivo_timeout": "T_CORTE_OPERACIONAL_3510S_EXCEDIDO", "fase": "auditoria_final"},
            )

        # Promover staging -> carteira_piloto_p2_v4_j10000.json para auditoria direta sobre o artefato persistido;
        # sera removida automaticamente caso M10 ou pos-custodia resulte em Prioridade 1 ou 2
        exigir(OUT_STAGING_J10K.is_file(), "STAGING_CARTEIRA_J10000_AUSENTE")
        os.rename(OUT_STAGING_J10K, OUT_CARTEIRA_J10K)
        carteira_valida_publicada = True

        # Carregar IMPL_2 pelo carregador controlado em memoria v11
        mod_impl2, rel_carga_v11 = cmod.carregar_impl2_controlado_v11()
        dados_cart = json.loads(OUT_CARTEIRA_J10K.read_text(encoding="utf-8"))
        av_impl2 = mod_impl2.avaliar_carteira_etapa2(dados_cart["jogos"], pool=POOL_25)

        dt_pos_impl2 = time.perf_counter() - t_aud_ini
        rest_aud3 = min(T_AUDITORIA_FINAL_S - dt_pos_impl2, _restante_corte_operacional_s(t_global_inicio))
        if rest_aud3 <= 1.0:
            raise mmod.ErroTimeoutOperacionalP2(
                "TIMEOUT_AUDITORIA_FINAL_APOS_IMPL2",
                {"motivo_timeout": "T_AUDITORIA_FINAL_390S_EXCEDIDO", "fase": "auditoria_final", "decorrido_s": round(dt_pos_impl2, 4)},
            )

        try:
            aud_j10k, _, _ = _invocar_auditor_3([str(OUT_CARTEIRA_J10K), "--verificar-nucleo-e-vdom"], timeout_s=rest_aud3)
        except subprocess.TimeoutExpired as exc_aud_to:
            raise mmod.ErroTimeoutOperacionalP2(
                f"TIMEOUT_AUDITOR_3: excedeu {rest_aud3:.2f}s",
                {"motivo_timeout": "T_AUDITORIA_FINAL_390S_EXCEDIDO", "fase": "auditor_3", "timeout_s": round(rest_aud3, 4)},
            ) from exc_aud_to

        tempo_auditoria_final_s = round(time.perf_counter() - t_aud_ini, 4)
        if tempo_auditoria_final_s > T_AUDITORIA_FINAL_S:
            raise mmod.ErroTimeoutOperacionalP2(
                f"T_AUDITORIA_FINAL_390S_EXCEDIDO: {tempo_auditoria_final_s}s > {T_AUDITORIA_FINAL_S}s",
                {"motivo_timeout": "T_AUDITORIA_FINAL_390S_EXCEDIDO", "fase": "auditoria_final", "decorrido_s": tempo_auditoria_final_s},
            )
        mem_pos_aud = mmod.medir_memoria_processo_windows()

        # Verificar conformidade integral do AUDITOR_3
        exigir(aud_j10k["independencia_dinamica_121"]["independencia_verificada_ok"], "AUDITOR_3 independencia 1.2.1 falhou")
        exigir(aud_j10k["auditoria_norm_1e"]["todos_ok"], "AUDITOR_3 NORM_1E falhou")
        nuc_v4 = aud_j10k["auditoria_nucleo_v4_e_vdom"]
        exigir(nuc_v4["certificado_nucleo_v4"]["coincide_rev14"], "AUDITOR_3 certificado nucleo V4 divergente")
        exigir(
            nuc_v4["v_dom_espectral"]["N_D"] == REF_VDOM_ESPECTRAL_ND
            and nuc_v4["v_dom_espectral"]["sha256_v_dom"] == REF_VDOM_ESPECTRAL_SHA256,
            "AUDITOR_3 V_dom espectral divergente",
        )
        exigir(
            nuc_v4["v_dom_gs"]["N_D"] == REF_VDOM_GS17_ND
            and nuc_v4["v_dom_gs"]["sha256_v_dom"] == REF_VDOM_GS17_SHA256,
            "AUDITOR_3 V_dom GS r=17 divergente",
        )

        # Tripla validacao M10: IMPL_1 vs IMPL_2 vs AUDITOR_3 (0 diff Cat.1/2, <= 1e-12 Cat.3)
        m1_34 = ea["eixo_2_34_campos"]
        aud_c = aud_j10k["auditoria_carteira"]
        c1 = aud_c["categoria_1_inteiros"]
        c2 = aud_c["categoria_2_fraction"]
        c3 = aud_c["categoria_3_float64"]
        reconc = aud_c["reconciliacao_intermediarios"]

        exigir(reconc["fubini_ordem1_ok"] and reconc["fubini_ordem2_ok"], "AUDITOR_3 falhou identidades de Fubini")
        exigir(aud_c["sha256_jogos_canonicos"] == ea["eixo_1_sha256_jogos_canonicos"], "sha256_jogos_canonicos IMPL_1 vs AUDITOR_3 divergiu")
        exigir(aud_c["chave_desempate_sha256"] == ea["eixo_4_chave_desempate_sha256"], "chave_desempate IMPL_1 vs AUDITOR_3 divergiu")

        # Cat 1 (0 divergencia)
        exigir(c1["J"] == m1_34["J"] == 10_000, "M10 Cat1 J divergiu")
        exigir(c1["max_seq"] == m1_34["max_seq"], "M10 Cat1 max_seq divergiu")
        exigir(c1["SS_obs"] == m1_34["ss_obs_int"], "M10 Cat1 SS_obs divergiu")
        exigir(c1["k_max"] == m1_34["k_max"], "M10 Cat1 k_max divergiu")
        exigir(
            c1["pares_13"] == m1_34["pares_13"]
            and c1["pares_14"] == m1_34["pares_14"]
            and c1["pares_15"] == m1_34["pares_15"]
            and c1["pares_ge_13"] == m1_34["pares_ge_13"],
            "M10 Cat1 pares 13/14/15 divergiu",
        )
        exigir(
            c1["cobertura_t1"] == m1_34["cobertura_unicos"]["1"]
            and c1["cobertura_t2"] == m1_34["cobertura_unicos"]["2"]
            and c1["cobertura_t3"] == m1_34["cobertura_unicos"]["3"]
            and c1["cobertura_t4"] == m1_34["cobertura_unicos"]["4"],
            "M10 Cat1 cobertura t=1..4 divergiu",
        )
        exigir(
            c1["soma_u_d_sq"] == m1_34["soma_u_d_sq"]
            and c1["soma_u_ab_sq"] == m1_34["soma_u_ab_sq"]
            and c1["soma_inter"] == m1_34["soma_inter"]
            and c1["soma_np2"] == m1_34["soma_np2"]
            and c1["hist_global"] == m1_34["hist_global"],
            "M10 Cat1 somatorios/hist_global divergiu",
        )
        sigs_impl2 = av_impl2["detalhes"]["estrutura_e_descritivo"]["diversidade_estrutural_otimizacao"]["perfis_estruturais_distintos"]
        soma_inter_impl2 = av_impl2["detalhes"]["diversificacao_sobreposicao"]["soma_intersecoes"]
        exigir(
            c1["assinaturas_distintas"] == m1_34["assinaturas_distintas"] == sigs_impl2,
            "M10 Cat1 assinaturas_distintas divergiu entre IMPL_1/IMPL_2/AUDITOR_3",
        )
        exigir(
            c1["soma_inter"] == soma_inter_impl2,
            "M10 Cat1 soma_intersecoes divergiu entre AUDITOR_3 e IMPL_2",
        )
        exigir(
            aud_c["quadras_raras_20"] == m1_34["quadras_raras_20"],
            "M10 Cat1 quadras_raras_20 divergiu",
        )

        # Cat 2 (0 divergencia Fraction)
        exigir(
            c2["cv300_quadrado_frac"] == m1_34["cv300_quadrado_frac"]
            and c2["cov_p2_frac"] == m1_34["cov_p2_frac"]
            and c2["Var_dep_frac"] == m1_34["var_dep_frac"]
            and c2["S_div_exato_frac"] == m1_34["s_div_frac"]
            and c2["prop_pares_ge_13_frac"] == m1_34["prop_pares_ge_13_frac"],
            "M10 Cat2 Fraction divergiu entre IMPL_1 e AUDITOR_3",
        )

        # Cat 3 (<= 1e-12)
        f1 = float(m1_34["funcao_objetivo_F"]["float"])
        f2 = float(av_impl2["funcao_objetivo_F"])
        f3 = float(c3["F_MODO4"])
        df_12 = abs(f1 - f2)
        df_13 = abs(f1 - f3)
        df_23 = abs(f2 - f3)
        exigir(df_12 <= TOL_1E12 and df_13 <= TOL_1E12 and df_23 <= TOL_1E12, f"M10 Cat3 F divergiu: {df_12}, {df_13}, {df_23}")

        comp_diffs = {}
        max_div_comp = 0.0
        for nc in ("cobertura_combinatoria", "probabilidade_conjunta", "diversificacao_sobreposicao", "distribuicao_dezenas", "custo_beneficio", "diversidade_estrutural"):
            v1 = float(m1_34[f"componentes.{nc}"]["float"])
            v2 = float(av_impl2["componentes"][nc])
            v3 = float(c3["componentes"][nc])
            d12, d13, d23 = abs(v1 - v2), abs(v1 - v3), abs(v2 - v3)
            dm = max(d12, d13, d23)
            if dm > max_div_comp:
                max_div_comp = dm
            exigir(dm <= TOL_1E12, f"M10 Cat3 componente {nc} divergiu: {dm}")
            comp_diffs[nc] = {"IMPL_1": v1, "IMPL_2": v2, "AUDITOR_3": v3, "max_diff": dm}

        tripla_final = {
            "tempo_auditoria_final_s": tempo_auditoria_final_s,
            "teto_auditoria_final_s": T_AUDITORIA_FINAL_S,
            "F_IMPL1": f1,
            "F_IMPL1_hex": f1.hex(),
            "F_IMPL2": f2,
            "F_IMPL2_hex": f2.hex(),
            "F_AUDITOR3": f3,
            "F_AUDITOR3_hex": f3.hex(),
            "diff_F_1_vs_2": df_12,
            "diff_F_1_vs_3": df_13,
            "diff_F_2_vs_3": df_23,
            "max_diff_componentes": max_div_comp,
            "componentes_comparacao": comp_diffs,
            "diff_cat1_inteiros": 0,
            "diff_cat2_fraction": 0,
            "auditor3_fubini_ordem1_ok": reconc["fubini_ordem1_ok"],
            "auditor3_fubini_ordem2_ok": reconc["fubini_ordem2_ok"],
            "auditor3_independencia_ok": True,
            "auditor3_norm_1e_ok": True,
            "auditor3_nucleo_v4_ok": True,
            "auditor3_vdom_espectral_ok": True,
            "auditor3_vdom_gs17_ok": True,
            "aprovado": True,
        }

        m10_ok = tripla_final["aprovado"]
        m11_ok = (
            sonda_ok
            and paridade_m11_j10k["EXEC_A_igual_EXEC_B_bit_a_bit"]
            and paridade_m11_j10k["EXEC_A_igual_EXEC_C_bit_a_bit"]
            and res_paridade["barreira_paridade_aprovada"]
        )
        camada_a_j10k = _avaliar_camada_a_e_excelencia_j10000(aud_j10k, av_impl2, m1_34, m10_ok, m11_ok)

        # Taxonomia provisoria (sujeita a pos-custodia e teto global na Etapa 8)
        if camada_a_j10k["todos_11_aprovados"]:
            status_desfecho = "APROVADO_EXPLORATORIO_V4"
            prioridade_desfecho = 5
            motivo_desfecho = "Todos os 11/11 portoes da Camada A, paridade P2 vs P1, M10 e M11 aprovados em J=10.000."
        else:
            status_desfecho = "CANDIDATA_REPROVADA"
            prioridade_desfecho = 4
            motivo_desfecho = (
                f"Execucao tecnicamente integra (paridade, M10 e M11 aprovados), porem carteira candidata J=10.000 "
                f"reprovou em {camada_a_j10k['portoes_reprovados']} ({camada_a_j10k['total_aprovados_11']}, "
                f"D_comb={camada_a_j10k['D_comb_fraction']})."
            )

    except mmod.ErroTimeoutOperacionalP2 as exc_to:
        status_desfecho = "EXECUCAO_INCONCLUSIVA_POR_TEMPO"
        prioridade_desfecho = 2
        motivo_desfecho = str(exc_to)
        falha_capturada = {"tipo": "ErroTimeoutOperacionalP2", "mensagem": str(exc_to), "detalhes": exc_to.detalhes}
    except mmod.ErroLimiteMemoriaP2 as exc_mem:
        status_desfecho = "REPROVADO_TECNICAMENTE"
        prioridade_desfecho = 1
        motivo_desfecho = str(exc_mem)
        falha_capturada = {"tipo": "ErroLimiteMemoriaP2", "mensagem": str(exc_mem), "detalhes": exc_mem.detalhes}
    except Exception as exc:
        status_desfecho = "REPROVADO_TECNICAMENTE"
        prioridade_desfecho = 1
        motivo_desfecho = f"{type(exc).__name__}: {exc}"
        falha_capturada = {"tipo": type(exc).__name__, "mensagem": str(exc)}

    # =========================================================================
    # 8) JANELA PROTEGIDA DE ENCERRAMENTO E POS-CUSTODIA (90 s DENTRO DE 3.600 s)
    # =========================================================================
    t_enc_ini = time.perf_counter()

    # Remover staging ou carteira caso desfecho seja Prioridade 1 ou 2 (Versao 4 Secao 6)
    if OUT_STAGING_J10K.exists():
        OUT_STAGING_J10K.unlink()
    if prioridade_desfecho in (1, 2) and OUT_CARTEIRA_J10K.exists():
        OUT_CARTEIRA_J10K.unlink()
        carteira_valida_publicada = False

    # Reauditar integralmente custodia externa (B2B 54 arquivos e P1-V4 10/10 entradas)
    arvore_b2b_depois = cmod.auditar_arvore_lotofacil_modo4()
    arvore_b2b_identica = arvore_b2b_antes == arvore_b2b_depois
    try:
        custodia_p1_depois = cmod.validar_custodia_p1_v4()
        custodia_p1_identica = custodia_p1_antes == custodia_p1_depois
    except Exception as exc_p1:
        custodia_p1_depois = {"erro": str(exc_p1), "todos_ok": False}
        custodia_p1_identica = False

    t_pos_custodia_s = time.perf_counter() - t_global_inicio
    estouro_teto_global_em_pos_auditoria = t_pos_custodia_s > T_GLOBAL_S

    if (not arvore_b2b_identica) or (not custodia_p1_identica):
        status_desfecho = "REPROVADO_TECNICAMENTE"
        prioridade_desfecho = 1
        motivo_desfecho = "VIOLACAO_CUSTODIA_POS_EXECUCAO: arvore B2B LOTERIAS ou artefatos P1-V4 alterados."
        if OUT_CARTEIRA_J10K.exists():
            OUT_CARTEIRA_J10K.unlink()
            carteira_valida_publicada = False
    elif estouro_teto_global_em_pos_auditoria:
        status_desfecho = "REPROVADO_TECNICAMENTE"
        prioridade_desfecho = 1
        motivo_desfecho = (
            f"CUSTODIA_POS_EXECUCAO_NAO_CONCLUIDA_NO_TETO_GLOBAL: "
            f"t_pos_custodia={t_pos_custodia_s:.3f}s > T_global={T_GLOBAL_S:.1f}s."
        )
        if OUT_CARTEIRA_J10K.exists():
            OUT_CARTEIRA_J10K.unlink()
            carteira_valida_publicada = False

    mem_final = mmod.medir_memoria_processo_windows()
    tempo_total_global_s = round(time.perf_counter() - t_global_inicio, 4)
    tempo_janela_encerramento_s = round(time.perf_counter() - t_enc_ini, 4)

    # Publicacao em duas fases dos artefatos persistentes autorizados
    artefatos_emitidos = {}
    if carteira_valida_publicada and OUT_CARTEIRA_J10K.is_file():
        h_c, sz_c = sha256_arquivo(OUT_CARTEIRA_J10K)
        artefatos_emitidos["carteira_piloto_p2_v4_j10000.json"] = {
            "arquivo": OUT_CARTEIRA_J10K.name,
            "caminho": str(OUT_CARTEIRA_J10K),
            "bytes": sz_c,
            "sha256": h_c,
        }

    if aud_j10k is not None:
        pub_aud = _publicar_duas_fases(
            OUT_AUDITOR_J10K,
            (json.dumps(aud_j10k, indent=2, sort_keys=True, ensure_ascii=True) + "\n").encode("utf-8"),
        )
        artefatos_emitidos[OUT_AUDITOR_J10K.name] = pub_aud

    # Manifesto de dependencias e AST
    manifesto_ast_obj = {
        "identificador": "MANIFESTO_DEPENDENCIAS_E_AST_PORTAO_P2_V4",
        "gerado_em_utc": datetime.now(timezone.utc).isoformat(),
        "referencia_contratos": f"origin/docs/especificacao-v2-v4-selada @ {COMMIT_REV14_REF}",
        "ancora_externa_v2": ANCORA_EXTERNA_V2,
        "cabecalho_ambiente_referencia": cab_orq,
        "entradas": [
            {
                "caminho_relativo": f"piloto_p2_v4_j10000/{arq.name}",
                "origem": str(DIR_PILOTO),
                "versao": mmod.VERSAO_MOTOR_P2_V4,
                "sha256": ast_4_contagens[arq.name]["sha256"],
                "tamanho_bytes": ast_4_contagens[arq.name]["bytes"],
                "classificacao": "codigo_proprio_portao_p2_v4",
                "ast_assert_count": ast_4_contagens[arq.name]["ast_assert_count"],
                "ast_debug_name_count": ast_4_contagens[arq.name]["ast_debug_name_count"],
                "ast_optimize_flag_read_count": ast_4_contagens[arq.name]["ast_optimize_flag_read_count"],
                "ast_doc_dependency_count": ast_4_contagens[arq.name]["ast_doc_dependency_count"],
            }
            for arq in arquivos_proprios
            if arq.name in ast_4_contagens
        ]
        + [
            {
                "caminho_relativo": "lotofacil_modo4/etapa1_regras_oficiais.py",
                "origem": f"B2B LOTERIAS @ {COMMIT_B2B_REF}",
                "commit_referencia": COMMIT_B2B_REF,
                "sha256": cmod.REF_E1_SHA256,
                "tamanho_bytes": cmod.REF_E1_BYTES,
                "classificacao": "dependencia_externa_congelada",
                "ast_assert_count": ast_e1["ast_assert_count"] if ast_e1 else None,
                "regra_acesso": "somente leitura, carregada em memoria pelo carregador v11, proibida no AUDITOR_3",
            },
            {
                "caminho_relativo": "lotofacil_modo4/etapa2_funcao_objetivo.py",
                "origem": f"B2B LOTERIAS @ {COMMIT_B2B_REF}",
                "commit_referencia": COMMIT_B2B_REF,
                "sha256": cmod.REF_IMPL2_SHA256,
                "tamanho_bytes": cmod.REF_IMPL2_BYTES,
                "classificacao": "dependencia_externa_congelada",
                "ast_assert_count": ast_e2["ast_assert_count"] if ast_e2 else None,
                "regra_acesso": "somente leitura, juiz oficial F_MODO4, carregada em memoria pelo carregador v11",
            },
        ],
        "guarda_zero_imports_p1_e_b2b": ast_zero_p1_b2b,
        "guarda_ast_independencia_auditor3": ast_indep_aud3,
        "guarda_ast_trava_e_grafo_motor": ast_trava_motor,
        "inventario_5_categorias_motor_p2": {k: list(v) for k, v in mmod.INVENTARIO_5_CATEGORIAS_MOTOR_P2.items()},
        "ressalva_a_dependencias_transitivas": cmod.RESSALVA_A_DEPENDENCIAS_TRANSITIVAS,
        "ressalva_b_alcance_audit_hook": cmod.RESSALVA_B_ALCANCE_AUDIT_HOOK,
    }
    pub_manifesto = _publicar_duas_fases(
        OUT_MANIFESTO_AST,
        (json.dumps(manifesto_ast_obj, indent=2, sort_keys=True, ensure_ascii=True) + "\n").encode("utf-8"),
    )
    artefatos_emitidos[OUT_MANIFESTO_AST.name] = pub_manifesto

    relatorio_final = {
        "etapa": "PORTAO_P2_V4_PILOTO_ESTRUTURAL_J10000",
        "carta_operacional": "Carta Operacional Consolidada P2-V4 - Versao 4 (APROVADA_DOCUMENTALMENTE)",
        "veredito_formal_taxonomia": {
            "status_final": status_desfecho,
            "prioridade_taxonomia": prioridade_desfecho,
            "motivo": motivo_desfecho,
            "prioridade_3_incompatibilidade_empirica": "INALCANCAVEL_EM_PILOTO_UNICO (reservada a multiplas sementes/configuracoes)",
            "falha_capturada": falha_capturada,
        },
        "gerado_em_utc": datetime.now(timezone.utc).isoformat(),
        "governanca_temporal_e_tetos": {
            "T_paridade_e_pre_s": T_PARIDADE_E_PRE_S,
            "T_passagem_s": T_PASSAGEM_S,
            "T_auditoria_final_s": T_AUDITORIA_FINAL_S,
            "T_overhead_orq_s": T_OVERHEAD_ORQ_S,
            "T_corte_operacional_s": T_CORTE_OPERACIONAL_S,
            "T_reserva_custodia_s": T_RESERVA_CUSTODIA_S,
            "T_global_s": T_GLOBAL_S,
            "tempo_pos_custodia_s": round(t_pos_custodia_s, 4),
            "tempo_janela_encerramento_s": tempo_janela_encerramento_s,
            "tempo_total_global_s": tempo_total_global_s,
            "estouro_teto_global_em_pos_auditoria": estouro_teto_global_em_pos_auditoria,
        },
        "governanca_e_bloqueios_preservados": {
            "diretorio_exclusivo_p2_v4": str(DIR_PILOTO),
            "escala_piloto_autorizada": mmod.ESCALA_PILOTO_AUTORIZADA,
            "escalas_paridade_autorizadas": list(mmod.ESCALAS_PARIDADE_AUTORIZADAS),
            "regime": "V4 (max_seq <= 4)",
            "especificacao_rev14_congelada": COMMIT_REV14_REF,
            "ancora_externa_v2": ANCORA_EXTERNA_V2,
            "heuristica_inalterada": True,
            "carteira_oficial_homologada": False,
            "trilha_comparativa_bloqueada_e_nao_executada": True,
            "lotofacil_modo4_ativo": False,
            "servidores_8000_8777_tocados": False,
            "tracemalloc_ativo": False,
            "repositorio_b2b_loterias_d1babf1_inalterado": arvore_b2b_identica,
            "artefatos_p1_v4_inalterados": custodia_p1_identica,
        },
        "clausula_encerramento_automatico": (
            "A autorizacao operacional do Portao P2-V4 encerra-se com a entrega deste relatorio "
            "e dos artefatos emitidos em scratch\\piloto_p2_v4_j10000\\. Nenhum portao subsequente, "
            "Trilha Comparativa, alteracao heuristica ou ativacao em producao e aberto automaticamente."
        ),
        "ressalva_a_dependencias_transitivas": cmod.RESSALVA_A_DEPENDENCIAS_TRANSITIVAS,
        "ressalva_b_alcance_audit_hook": cmod.RESSALVA_B_ALCANCE_AUDIT_HOOK,
        "isolamento_fisico": isolamento,
        "auditoria_custodia_externa": {
            "b2b_lotofacil_modo4": {
                "total_arquivos_antes": arvore_b2b_antes["total_arquivos"],
                "total_arquivos_depois": arvore_b2b_depois["total_arquivos"],
                "total_diretorios_antes": arvore_b2b_antes["total_diretorios"],
                "total_diretorios_depois": arvore_b2b_depois["total_diretorios"],
                "total_pyc_antes": arvore_b2b_antes["total_pyc_arquivos"],
                "total_pyc_depois": arvore_b2b_depois["total_pyc_arquivos"],
                "soma_bytes_antes": arvore_b2b_antes["soma_bytes"],
                "soma_bytes_depois": arvore_b2b_depois["soma_bytes"],
                "arvore_54_arquivos_identica": arvore_b2b_identica,
            },
            "piloto_p1_v4": {
                "manifest_sha256": custodia_p1_antes["manifest_sha256"],
                "total_entradas_manifesto_antes": custodia_p1_antes["total_entradas_manifesto"],
                "total_arquivos_antes": custodia_p1_antes["total_arquivos_diretorio"],
                "todos_10_identicos_apos_execucao": custodia_p1_identica,
            },
        },
        "guardas_ast": {
            "contagens_4_separadas_por_arquivo": ast_4_contagens,
            "zero_imports_p1_e_b2b": ast_zero_p1_b2b,
            "independencia_auditor3": ast_indep_aud3,
            "trava_e_grafo_chamadas_motor": ast_trava_motor,
        },
        "testes_travas_escala_m01_m02_float_lock": res_travas,
        "testes_rollback_5_categorias_e_7_lock": res_rb_lock,
        "barreira_paridade_p2_vs_p1": res_paridade,
        "execucao_m11_j10000": {
            "variaveis_python_ambiente_pai": parent_python_vars,
            "sonda_pythonhashseed": sonda_res,
            "paridade_bit_a_bit_5_eixos_j10000": paridade_m11_j10k,
            "passagens": {
                rot: {
                    "status_worker": out.get("status_worker"),
                    "tempo_total_passagem_s": out.get("tempo_total_passagem_s"),
                    "tempo_fases_detalhado_s": out.get("tempo_fases_detalhado_s"),
                    "benchmark_p2_j10000": out.get("benchmark_p2_j10000"),
                    "allowlist_e_flags": {
                        "python_env_vars": out.get("cabecalho_ambiente", {}).get("python_env_vars"),
                        "sys_flags": out.get("cabecalho_ambiente", {}).get("sys_flags"),
                        "site_carregado": out.get("cabecalho_ambiente", {}).get("site_carregado"),
                        "site_packages_em_sys_path": out.get("site_packages_em_sys_path"),
                    },
                    "telemetria_fases": out.get("telemetria_fases"),
                    "monitor_execucao": out.get("monitor_execucao"),
                    "testes_negativos_dinamicos_sob_O": out.get("testes_negativos_dinamicos_sob_O"),
                }
                for rot, out in exec_saidas.items()
            },
        },
        "carga_controlada_impl2_v11": rel_carga_v11,
        "tripla_validacao_final_m10_j10000": tripla_final,
        "avaliacao_camada_a_e_excelencia_j10000": camada_a_j10k,
        "telemetria_memoria_win32_orquestrador": {
            "baseline": mem_baseline,
            "pos_pre_e_rollback": mem_pos_pre,
            "pos_m11_j10000": mem_pos_m11,
            "pos_auditoria_final": mem_pos_aud,
            "final": mem_final,
        },
        "artefatos_persistentes": artefatos_emitidos,
    }

    pub_relatorio = _publicar_duas_fases(
        OUT_RELATORIO,
        (json.dumps(relatorio_final, indent=2, sort_keys=True, ensure_ascii=True) + "\n").encode("utf-8"),
    )
    artefatos_emitidos[OUT_RELATORIO.name] = pub_relatorio

    # Emitir MANIFEST_P2_V4.sha256 cobrindo todos os artefatos persistentes presentes em piloto_p2_v4_j10000/
    lista_manifesto = sorted(
        [p for p in DIR_PILOTO.iterdir() if p.is_file() and p.name != OUT_SHA256.name],
        key=lambda p: p.name,
    )
    linhas_sha = []
    tabela_hashes = {}
    for p in lista_manifesto:
        h, sz = sha256_arquivo(p)
        linhas_sha.append(f"{h}  {p.name}")
        tabela_hashes[p.name] = {"bytes": sz, "sha256": h}
    pub_sha = _publicar_duas_fases(OUT_SHA256, ("\n".join(linhas_sha) + "\n").encode("utf-8"))
    tabela_hashes[OUT_SHA256.name] = {"bytes": pub_sha["bytes"], "sha256": pub_sha["sha256"]}

    # Conferencia final de ausencia de __pycache__ e .tmp
    residuos_finais = sorted(
        p.name
        for p in DIR_PILOTO.iterdir()
        if p.name == "__pycache__" or p.name.endswith(".tmp") or p.name.endswith(".pyc")
    )
    exigir(len(residuos_finais) == 0, f"RESIDUOS_FINAIS_ENCONTRADOS: {residuos_finais}")

    resumo_stdout = {
        "veredito_formal": status_desfecho,
        "prioridade_taxonomia": prioridade_desfecho,
        "motivo": motivo_desfecho,
        "tempo_total_global_s": tempo_total_global_s,
        "estouro_teto_global_em_pos_auditoria": estouro_teto_global_em_pos_auditoria,
        "barreira_paridade_aprovada": res_paridade["barreira_paridade_aprovada"] if res_paridade else False,
        "m11_sonda_ok": sonda_res["efetividade_comprovada"] if sonda_res else False,
        "m11_J10000_bit_a_bit": (
            paridade_m11_j10k["EXEC_A_igual_EXEC_B_bit_a_bit"] and paridade_m11_j10k["EXEC_A_igual_EXEC_C_bit_a_bit"]
            if paridade_m11_j10k
            else False
        ),
        "m10_tripla_validacao_ok": tripla_final["aprovado"] if tripla_final else False,
        "camada_a_j10000": camada_a_j10k["total_aprovados_11"] if camada_a_j10k else None,
        "D_comb_fraction": camada_a_j10k["D_comb_fraction"] if camada_a_j10k else None,
        "arvore_b2b_54_arquivos_identica": arvore_b2b_identica,
        "artefatos_p1_v4_identicos": custodia_p1_identica,
        "hashes_artefatos": tabela_hashes,
    }
    print(json.dumps(resumo_stdout, indent=2, sort_keys=True, ensure_ascii=True))
    return 0


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) == 2 and args[0] == "--worker-paridade":
        return executar_worker_paridade(int(args[1]))
    if len(args) == 6 and args[0] == "--worker-p2-j10000":
        return executar_worker_p2_j10000(args[1], args[2], int(args[3]), int(args[4]), float(args[5]))
    if len(args) == 0:
        return executar_portao_p2_v4()
    raise RuntimeError(
        "USO: executar_portao_p2_v4.py | --worker-paridade <opt> | "
        "--worker-p2-j10000 <rotulo> <hashseed> <opt> <persistir_stg> <orcamento_rest_s>"
    )


if __name__ == "__main__":
    raise SystemExit(main())
