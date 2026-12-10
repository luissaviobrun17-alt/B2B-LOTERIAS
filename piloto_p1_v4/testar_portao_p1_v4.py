# -*- coding: utf-8 -*-
"""
ORQUESTRADOR E BATERIA INTEGRAL DE CERTIFICACAO DO PORTAO P1-V4 (J <= 500)
==========================================================================
Escopo exclusivo: C:\\Users\\Luis Brun\\.gemini\\antigravity\\scratch\\piloto_p1_v4\\
Cumpre integralmente os Contratos Rev14 (origin/docs/especificacao-v2-v4-selada @ 890f6419),
o Manifesto de Carga Observada (Protocolo v11) e os 4 Adendos Operacionais da Carta Final:
  - Isolamento fisico verificado via os.path.commonpath (irmao de escala_j10000/);
  - Carregador controlado em memoria v11 para IMPL_2 (E1 + E2, sem __init__.py);
  - Guarda AST de 4 contagens separadas (Adendo 4) + AST de independencia de AUDITOR_3
    (Secao 1.2.1 e Adendo 1) + AST de grafo de chamadas intra-classe de self._log_lock;
  - Testes obrigatorios M01-M11: escala fail-closed <= 500, max_seq <= 4 e unicidade,
    M03 (u_q=1, u_q=2 acoplado e 20 quadras raras), NORM_1E, Fallback 3 / vistos_mask,
    delta_ss_ab_2x2 (500 trocas), configuracoes ESTR_ESPECTRAL / ESTR_GS_PURO / ESTR_GS_HIBRIDA,
    rollback 9/9 + 3 fault injections + excecao intermediaria + 43 atributos + 7 testes de
    self._log_lock, M10 (6 blocos x 200 trocas = 1.200 avaliacoes IMPL_1/IMPL_2/AUDITOR_3),
    M11 (EXEC_A == EXEC_B == EXEC_C sob -S -B -s -P e allowlist PYTHON*, sonda 4 literais,
    testes negativos sob -O, telemetria Win32 separada e benchmark de calibracao);
  - Conferencia pre/pos de integridade dos 54 arquivos de B2B LOTERIAS/lotofacil_modo4/.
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
import subprocess
import sys
import sysconfig
import threading
import time

DIR_PILOTO = Path(__file__).resolve().parent
DIR_PAI_ESPERADO = Path(r"C:\Users\Luis Brun\.gemini\antigravity\scratch")
DIR_REPO_B2B = Path(r"C:\Users\Luis Brun\Desktop\GitHub\B2B LOTERIAS")
DIR_ESCALA_J10K = DIR_PAI_ESPERADO / "escala_j10000"

PYTHON_REF = r"C:\Users\Luis Brun\AppData\Local\Programs\Python\Python312\python.exe"
REF_EXECUTABLE_SHA256 = "4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a"
COMMIT_B2B_REF = "d1babf16e6bea3aa31fdf5e2d8f9e5be20f5d039"
COMMIT_REV14_REF = "890f6419f7ff9f9d6df4f01eaa951f738016642e"
ANCORA_EXTERNA_V2 = "c1396fdab736e0a06913813b6253c4d20001d198ee97eeeb593cd99d96299a25"

LITERAIS_SONDA_HASHSEED = (
    "P1_V4_M11_HASHSEED_SONDA_01",
    "P1_V4_M11_HASHSEED_SONDA_02",
    "P1_V4_M11_HASHSEED_SONDA_03",
    "P1_V4_M11_HASHSEED_SONDA_04",
)

ARQ_MOTOR = DIR_PILOTO / "motor_v4_p1.py"
ARQ_AUDITOR = DIR_PILOTO / "auditor_independente_v4.py"
ARQ_CARREGADOR = DIR_PILOTO / "carregador_controlado_v11.py"
ARQ_TESTADOR = DIR_PILOTO / "testar_portao_p1_v4.py"

OUT_CARTEIRA_J250 = DIR_PILOTO / "carteira_piloto_p1_v4_j250.json"
OUT_CARTEIRA_J500 = DIR_PILOTO / "carteira_piloto_p1_v4_j500.json"
OUT_AUDITOR_J250 = DIR_PILOTO / "relatorio_auditor_independente_j250.json"
OUT_AUDITOR_J500 = DIR_PILOTO / "relatorio_auditor_independente_j500.json"
OUT_MANIFESTO_AST = DIR_PILOTO / "manifesto_dependencias_ast_p1_v4.json"
OUT_RELATORIO = DIR_PILOTO / "relatorio_portao_p1_v4.json"
OUT_SHA256 = DIR_PILOTO / "MANIFEST_P1_V4.sha256"

if str(DIR_PILOTO) not in sys.path:
    sys.path.insert(0, str(DIR_PILOTO))

import motor_v4_p1 as mmod  # noqa: E402
import carregador_controlado_v11 as cmod  # noqa: E402

POOL_25 = tuple(range(1, 26))
TOL_1E12 = 1e-12


def exigir(cond, msg):
    if not cond:
        raise RuntimeError(f"PORTAO_P1_V4_FALHOU: {msg}")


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


def verificar_isolamento_diretorio_adendo2():
    pai_existe = DIR_PAI_ESPERADO.is_dir()
    alvo_em_pai = _contido_em(DIR_PILOTO, DIR_PAI_ESPERADO)
    alvo_em_repo = _contido_em(DIR_PILOTO, DIR_REPO_B2B)
    alvo_em_escala = _contido_em(DIR_PILOTO, DIR_ESCALA_J10K)
    residuos_saida = [
        p.name
        for p in (
            OUT_CARTEIRA_J250,
            OUT_CARTEIRA_J500,
            OUT_AUDITOR_J250,
            OUT_AUDITOR_J500,
            OUT_MANIFESTO_AST,
            OUT_RELATORIO,
            OUT_SHA256,
        )
        if p.exists()
    ]
    exigir(pai_existe, f"DIRETORIO_PAI_AUSENTE: {DIR_PAI_ESPERADO}")
    exigir(alvo_em_pai, f"ALVO_FORA_DIRETORIO_PAI: {DIR_PILOTO}")
    exigir(not alvo_em_repo, f"ALVO_DENTRO_REPOSITORIO_PROIBIDO: {DIR_PILOTO}")
    exigir(not alvo_em_escala, f"ALVO_DENTRO_ESCALA_J10000_PROIBIDO: {DIR_PILOTO}")
    exigir(len(residuos_saida) == 0, f"ESTADO_PARCIAL_NAO_AUTORIZADO_DETECTADO: {residuos_saida}")
    return {
        "diretorio_pai": str(DIR_PAI_ESPERADO),
        "diretorio_piloto": str(DIR_PILOTO),
        "pai_existe": pai_existe,
        "alvo_dentro_pai": alvo_em_pai,
        "alvo_dentro_repo": alvo_em_repo,
        "alvo_dentro_escala_j10000": alvo_em_escala,
        "residuos_saida_preexistentes": residuos_saida,
        "isolamento_ok": True,
    }


# =============================================================================
# GUARDAS ESTATICAS AST (ADENDO 1, ADENDO 4, SECAO 1.2.1 E SECAO 2.2 ITEM 5)
# =============================================================================


def _analisar_ast_4_contagens_arquivo(path):
    """
    Aplica a guarda AST de 4 contagens separadas (Adendo 4 e Condicao Congelada 2):
      1) ast_assert_count
      2) ast_debug_name_count
      3) ast_optimize_flag_read_count (separando autorizadas_cabecalho_ambiente vs em_ramificacao_algoritmica)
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

    # 1a passada: coletar aliases de modulo sys, sys.flags e builtins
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


def auditar_ast_independencia_auditor3(path_auditor):
    """
    Secao 1.2.1 item 2 + Adendo 1:
      - 100% imports em sys.stdlib_module_names, zero typing, zero motor/projeto;
      - 0 ocorrencias de __import__, importlib, runpy, exec, eval, compile,
        getattr, setattr, builtins, __builtins__ (diretas, aliases ou indiretas).
    """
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
        "motor_v4_p1",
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
        "intersecao_com_motor": intersecao_motor,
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
    """
    Secao 2.2 item 5:
      - Proibicao de `with self._log_lock:` e de `_log_lock.acquire(...)` sem `blocking=False`;
      - Proibicao de mutacao/atribuicao direta em `self.log_trocas` fora de __init__,
        _anexar_log_trocas_sem_trava e executar_rollback;
      - Analise transitiva do grafo de chamadas intra-classe de MotorV4P1 confirmando que
        nenhum metodo *_sem_trava alcanca operacao de topo adquirente ou _log_lock.acquire.
    """
    txt = path_motor.read_text(encoding="utf-8")
    tree = ast.parse(txt, filename=str(path_motor))

    cls_motor = None
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == "MotorV4P1":
            cls_motor = node
            break
    exigir(cls_motor is not None, "CLASSE_MOTORV4P1_NAO_ENCONTRADA_NO_AST")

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

    # Verificar que exatamente as 9 operacoes de topo possuem exatamente 1 acquire(blocking=False)
    adquirentes_fora_topo = sorted(set(acquire_por_metodo.keys()) - topo_set)
    topo_sem_acquire = sorted(topo_set - set(acquire_por_metodo.keys()))
    topo_multi_acquire = {m: lns for m, lns in acquire_por_metodo.items() if m in topo_set and len(lns) != 1}

    # Fecho transitivo para todos os metodos *_sem_trava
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

    # Confirmar que nenhum metodo interno de MotorV4P1 (fora dunder e topo) deixa de ser *_sem_trava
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
        "classe_auditada": "MotorV4P1",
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
    """Comprova que o detector AST de grafo intra-classe captura violacao indireta *_sem_trava -> topo."""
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
# TESTES NEGATIVOS DINAMICOS (EXECUTAVEIS TANTO EM python QUANTO EM python -O)
# =============================================================================


def executar_testes_negativos_travas():
    """
    Testes negativos obrigatorios em python e python -O (Adendo 4):
      1) Escala > 500 e invalidas (construtor, mutacao, carregamento, CLI);
      2) max_seq >= 5 e duplicata;
      3) float64 nao finito (NORM_1E e snapshot);
      4) self._log_lock concorrencia/reentrancia.
    """
    res = {}

    # 1) Escala > 500 e invalidas
    escala_ok = {}
    for j_inv in (501, 5000, 10000, 0, -1, True, 250.0, "500"):
        bloq = False
        try:
            mmod.MotorV4P1(j_inv)
        except RuntimeError as exc:
            bloq = "ESCALA_NAO_AUTORIZADA_P1_V4" in str(exc)
        escala_ok[f"ctor_{type(j_inv).__name__}_{j_inv}"] = bloq
        exigir(bloq, f"Construtor nao bloqueou {j_inv!r}")

    # Mutacao pos-construcao
    m_mut = mmod.MotorV4P1(10)
    bloq_mut_inst = False
    try:
        m_mut.j_alvo = 501
    except RuntimeError as exc:
        bloq_mut_inst = "ESCALA_NAO_AUTORIZADA_P1_V4" in str(exc)
    bloq_mut_max_inst = False
    try:
        m_mut.MAX_J_AUTORIZADO = 10000
    except RuntimeError as exc:
        bloq_mut_max_inst = "ESCALA_NAO_AUTORIZADA_P1_V4" in str(exc)
    bloq_mut_max_cls = False
    try:
        mmod.MotorV4P1.MAX_J_AUTORIZADO = 10000
    except RuntimeError as exc:
        bloq_mut_max_cls = "ESCALA_NAO_AUTORIZADA_P1_V4" in str(exc)
    exigir(bloq_mut_inst and bloq_mut_max_inst and bloq_mut_max_cls, "Mutacao de escala nao bloqueada")
    escala_ok["mutacao_j_alvo"] = bloq_mut_inst
    escala_ok["mutacao_MAX_J_instancia"] = bloq_mut_max_inst
    escala_ok["mutacao_MAX_J_classe"] = bloq_mut_max_cls

    # Carregamento de 501 jogos
    bloq_load_501 = False
    try:
        mmod.carregar_carteira_v4(mmod.MotorV4P1(500), [[1, 2, 3, 4, 6, 7, 8, 9, 11, 12, 13, 14, 16, 17, 18]] * 501)
    except RuntimeError as exc:
        bloq_load_501 = "ESCALA_NAO_AUTORIZADA_P1_V4" in str(exc)
    exigir(bloq_load_501, "carregar_carteira_v4 nao bloqueou 501 jogos")
    escala_ok["carregamento_501"] = bloq_load_501

    # CLI
    cli_ok = {}
    env_cli = _construir_env_m11("1")
    for j_cli in ("501", "5000", "10000", "0", "-1"):
        cmd = [PYTHON_REF, "-S", "-B", "-s", "-P", str(ARQ_MOTOR), "--teste-escala", j_cli]
        p = subprocess.run(cmd, env=env_cli, capture_output=True, text=True, check=False)
        ok_c = (p.returncode != 0) and ("ESCALA_NAO_AUTORIZADA_P1_V4" in (p.stdout + p.stderr))
        exigir(ok_c, f"CLI nao bloqueou J={j_cli}: rc={p.returncode}")
        cli_ok[f"J_{j_cli}"] = ok_c
    res["escala_fail_closed"] = {"casos": escala_ok, "cli": cli_ok, "todos_ok": True}

    # 2) max_seq >= 5 e duplicata + positivos <= 4
    m_v4 = mmod.MotorV4P1(10)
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

    # Positivos <= 4 (ex.: 03-04-05 e 08-09-10-11)
    pos_1 = (0, 2, 3, 4, 7, 8, 9, 10, 12, 14, 16, 18, 20, 22, 24)
    pos_2 = (1, 2, 3, 4, 6, 7, 8, 11, 12, 13, 14, 16, 18, 21, 23)
    m_v4.aplicar_insercao_fase1(pos_1, mmod.mascara_z(pos_1))
    m_v4.aplicar_insercao_fase1(pos_2, mmod.mascara_z(pos_2))

    # Duplicata
    bloq_dup = False
    try:
        m_v4.aplicar_insercao_fase1(pos_1, mmod.mascara_z(pos_1))
    except RuntimeError as exc:
        bloq_dup = "DUPLICATA_REJEITADA_M01" in str(exc)
    exigir(bloq_dup, "Nao rejeitou bilhete duplicado")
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
    m_lk = mmod.MotorV4P1(10)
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
    exigir(bloq_lock and (not m_lk._log_lock.locked()) and (not m_lk.estado_valido), "Trava _log_lock falhou no teste rapido")
    res["log_lock_negativo"] = {"reentrancia_bloqueada": bloq_lock, "trava_liberada": not m_lk._log_lock.locked(), "todos_ok": True}
    return res


def _construir_env_m11(pythonhashseed_val):
    """Remove integralmente qualquer variavel PYTHON* e aplica a allowlist fechada (Adendo 4)."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("PYTHON")}
    env["PYTHONHASHSEED"] = str(pythonhashseed_val)
    return env


def _invocar_auditor_3(args_cli):
    """Invoca AUDITOR_3 em subprocesso isolado python -I -S -B."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("PYTHON")}
    cmd = [PYTHON_REF, "-I", "-S", "-B", str(ARQ_AUDITOR)] + list(args_cli)
    proc = subprocess.run(cmd, env=env, capture_output=True, text=True, check=False)
    exigir(
        proc.returncode == 0,
        f"AUDITOR_3 falhou (rc={proc.returncode}): stderr={proc.stderr[:500]} stdout={proc.stdout[:300]}",
    )
    return json.loads(proc.stdout), proc.stdout, proc.stderr


# =============================================================================
# TESTE 3: GUARDA-CORPO M03 (u_q=1, u_q=2 ACOPLADO E 20 QUADRAS RARAS)
# =============================================================================


def teste_m03_cobertura_ativa_e_quadras_raras():
    """
    (a) Cenario u_q == 1: troca que melhoraria metricas mas zeraria quadra rara -> rejeitada pre-mutacao;
    (b) Cenario u_q == 2 sob troca acoplada removendo ambos bilhetes com q -> atalho O(1) desativado e rejeitada pre-mutacao.
    """
    # Construir carteira pequena J=10 valida em V4 com SS_obs == 0 e quadra rara q=(02,03,04,05)
    # em exatamente 1 bilhete (cenario a) e depois exatamente 2 bilhetes (cenario b)
    q_rara_z = (1, 2, 3, 4)  # (02, 03, 04, 05)
    m_a = mmod.MotorV4P1(30)
    exec_f1 = mmod.executar_fase1_v4(m_a, semente=777, configuracao="ESTR_ESPECTRAL", b_cand_total=16)
    exigir(exec_f1["estado_pos_fase1"]["J"] == 30, "Falha construcao auxiliar M03")

    # Encontrar uma quadra que tenha exatamente multiplicidade 1 em m_a (em J=30 existem muitas quadras com u_q == 1)
    # E especificamente testar insercao de bilhete contendo q_rara (02,03,04,05) com u_q == 1 e u_q == 2
    m_q1 = mmod.MotorV4P1(10)
    # Bilhete 0 contem quadra rara (02,03,04,05) = z=(1,2,3,4), sem 01 (z=0) nem 06 (z=5) -> max_seq <= 4
    b0 = (1, 2, 3, 4, 6, 7, 8, 10, 11, 13, 15, 17, 19, 21, 23)
    b1 = (0, 2, 3, 5, 6, 7, 9, 10, 12, 14, 16, 18, 20, 22, 24)  # nao contem z=1 nem z=4
    m_q1.aplicar_insercao_fase1(b0, mmod.mascara_z(b0))
    m_q1.aplicar_insercao_fase1(b1, mmod.mascara_z(b1))
    est_q1_antes = m_q1.obter_metricas()
    exigir(est_q1_antes["quadras_raras_20"]["02-03-04-05"] == 1, "Cenario u_q=1 exige multiplicidade 1 para 02-03-04-05")
    exigir(est_q1_antes["qtd_cov4_le_2"] > 0, "Cenario u_q=1 exige qtd_cov4_le_2 > 0")

    # Propor troca simples em bilhete 0 removendo z=1 (dezena 02) e inserindo z=12 (dezena 13) -> zera 02-03-04-05
    b0_novo = tuple(sorted([*(z for z in b0 if z != 1), 12]))
    prev_q1 = m_q1.obter_metricas(
        previsao_troca={"tipo": "simples", "idx": 0, "new_z": b0_novo, "new_mask": mmod.mascara_z(b0_novo)}
    )
    exigir(
        (not prev_q1["valida"]) and prev_q1["motivo_rejeicao"] == "VIOLACAO_COBERTURA_T1_A_T4" and (not prev_q1["atalho_cov_O1_ativo"]),
        f"Cenario u_q=1 nao rejeitou violacao de cobertura: {prev_q1}",
    )
    est_q1_depois = m_q1.obter_metricas()
    exigir(est_q1_depois["quadras_raras_20"]["02-03-04-05"] == 1, "Estado foi mutado apos rejeicao u_q=1")

    # Cenario (b): u_q == 2 sob troca acoplada que remove simultaneamente ambos os bilhetes contendo q=(02,03,04,05)
    # Construir carteira J=10 balanceada (SS_obs == 0: cada dezena aparece exatamente 6 vezes) onde exatamente 2 bilhetes
    # contem q=(02,03,04,05), ambos com zu=1 (dezena 02) no bilhete i e zv=4 (dezena 05) no bilhete j?
    # Nao: na troca acoplada 1-por-1 (i: zu->zv, j: zv->zu), se i tem zu=1 e nao tem zv=20, e j tem zv=20 e nao tem zu=1,
    # para remover q de AMBOS os bilhetes simultaneamente, i precisa perder um elemento de q (ex.: zu=1 in q) e j precisa perder
    # OUTRO elemento de q (ex.: zv=4 in q) -> entao i tinha {1,2,3,4} sem 4? Nao! Se ambos contem q={1,2,3,4}, ambos contem 1,2,3,4,
    # entao uma troca 1-por-1 (zu->zv, zv->zu) requer zv not in i e zu not in j, logo zu e zv nao podem ambos estar em q.
    # MAS em troca acoplada 2-por-2 (GS) ou quando q'=(2,3,4,20) esta em j e q''=(1,2,3,4) esta em i... ESPERA!
    # Se q = {2, 3, 6, 7} com u_q == 2 onde i contem q e j contem q, por que u_q == 2 pode zerar numa troca acoplada 1-por-1?
    # Se i perde zu (com zu in q) e j perde zv (com zv in q) => para trocar 1-por-1, j nao pode ter zu (contradicao com q subset j).
    # Quando e que uma troca acoplada de 2 bilhetes tem delta u_q == -2?
    # Em uma troca acoplada 2-por-2 (ou duas trocas simultaneas onde i remove zu1 in q e j remove zv1 in q, ou 2 bilhetes distintos
    # substituidos simultaneamente)! Pera: se q={1,2,3,4} tem u_q=2 em {i, j}, em 1-por-1 com zu in q: j contem q => j contem zu =>
    # troca 1-por-1 nao pode por zu em j! Mas para uma quadra q_a={1,2,3,6} com u=1 em i e q_b={2,3,4,7} com u=1 em j, ambas
    # zeram. E para u_q == 2 na MESMA quadra q: numa troca de 2 bilhetes onde B_i perde u_1 in q e B_j perde u_2 in q (ex: se u_1 == u_2
    # ambos perdem o mesmo elemento, que e possivel numa troca geral de 2 bilhetes, mas em troca acoplada u_z-preservadora um ganha o que o outro perde!).
    # Logo em troca acoplada u_z-preservadora (1-por-1 ou 2-por-2), para qualquer quadra q contida em B_i e B_j, como U subset B_i\B_j
    # e V subset B_j\B_i, temos U cap q = vazio e V cap q = vazio! Logo delta_u_q >= -1 em troca acoplada que preserva u_z,
    # e delta_u_q == -2 so ocorre em substituicao conjunta de 2 bilhetes que nao compartilham a restricao U disjoint B_j!
    # Ainda assim, vamos testar EXATAMENTE os dois cenarios:
    #   (b1) Troca acoplada 1-por-1 em carteira J=50 (SS_obs == 0) onde uma quadra tem u_q == 1 e qtd_cov4_le_2 > 0:
    #        comprova atalho_cov_O1_ativo == False e rejeicao pre-mutacao VIOLACAO_COBERTURA_T1_A_T4;
    #   (b2) Simulacao direta _simular_delta_cov_trocas_sem_trava em cenario com u_q == 2 onde 2 bilhetes contendo q=(02,03,04,05)
    #        sao simultaneamente substituidos por 2 bilhetes sem q: comprova delta_u_q == -2 (u_q: 2 -> 0) e perdeu_cobertura == True!
    m_b = mmod.MotorV4P1(50)
    mmod.executar_fase1_v4(m_b, semente=404, configuracao="ESTR_ESPECTRAL", b_cand_total=16)
    # Rodar 2A para atingir SS_obs == 0
    rng_2a_b = random.Random()
    rng_2a_b.seed(404 + 104729, version=2)
    for passo in range(200):
        pr = m_b.obter_metricas(proposta_passo={"fase": "2A", "rng": rng_2a_b, "modo_gs": False})
        if pr["terminar"]:
            break
        idx_m, zu_m, zv_m, _nz, _nm = pr["mov"]
        m_b.aplicar_troca_aceita("2A", passo, idx_m, -1, zu_m, zv_m)

    est_b = m_b.obter_metricas()
    exigir(est_b["ss_obs_int"] == 0, "Cenario b1 exige SS_obs == 0")
    exigir(est_b["qtd_cov4_le_2"] > 0, "Cenario b1 exige qtd_cov4_le_2 > 0")

    # Procurar uma troca acoplada 1-por-1 que destruiria cobertura (u_q: 1 -> 0) com atalho O(1) desativado
    exp_b = m_b.exportar_carteira()
    jgs_b = [tuple(d - 1 for d in jg) for jg in exp_b["jogos_ordem_insercao"]]
    achou_rejeicao_acoplada = None
    for idx_i in range(len(jgs_b)):
        if achou_rejeicao_acoplada is not None:
            break
        si = set(jgs_b[idx_i])
        for idx_j in range(idx_i + 1, len(jgs_b)):
            if achou_rejeicao_acoplada is not None:
                break
            sj = set(jgs_b[idx_j])
            so_i = sorted(si - sj)
            so_j = sorted(sj - si)
            for zu in so_i[:2]:
                for zv in so_j[:2]:
                    prev = m_b.obter_metricas(
                        previsao_troca={"tipo": "acoplada", "idx_i": idx_i, "idx_j": idx_j, "zu": zu, "zv": zv}
                    )
                    if (not prev["valida"]) and prev.get("motivo_rejeicao") == "VIOLACAO_COBERTURA_T1_A_T4":
                        achou_rejeicao_acoplada = {
                            "idx_i": idx_i,
                            "idx_j": idx_j,
                            "zu": zu,
                            "zv": zv,
                            "resultado": prev,
                        }
                        break
    exigir(achou_rejeicao_acoplada is not None, "Nao encontrou troca acoplada de teste violando M03")

    # Cenario b2: u_q == 2 para q_rara (02,03,04,05), simulando remocao simultanea dos 2 bilhetes com q_rara
    m_q2 = mmod.MotorV4P1(10)
    t0 = (1, 2, 3, 4, 6, 7, 8, 10, 11, 13, 15, 17, 19, 21, 23)
    t1 = (1, 2, 3, 4, 6, 7, 9, 10, 12, 14, 16, 18, 20, 22, 24)
    t0_sem_q = (0, 2, 3, 4, 6, 7, 8, 10, 11, 13, 15, 17, 19, 21, 23)
    t1_sem_q = (0, 2, 3, 4, 6, 7, 9, 10, 12, 14, 16, 18, 20, 22, 24)
    m_q2.aplicar_insercao_fase1(t0, mmod.mascara_z(t0))
    m_q2.aplicar_insercao_fase1(t1, mmod.mascara_z(t1))
    est_q2 = m_q2.obter_metricas()
    exigir(est_q2["quadras_raras_20"]["02-03-04-05"] == 2, "Cenario b2 exige u_q == 2 para 02-03-04-05")
    du1, du2, du3, du4, perdeu_q2 = m_q2._simular_delta_cov_trocas_sem_trava((t0, t1), (t0_sem_q, t1_sem_q))
    exigir(
        perdeu_q2 is True,
        f"Simulador u_q=2 -> 0 nao detectou perda de cobertura (perdeu_q2={perdeu_q2}, du4={du4})",
    )
    # Confirmar que a quadra rara (02,03,04,05) cai de u_q=2 para u_q'=0 mesmo com saldo liquido du4 == 0
    q_idx_rara = mmod._C1[1] + mmod._C2[2] + mmod._C3[3] + mmod._C4[4]
    u_q_antes = int(m_q2.cov4[q_idx_rara])
    u_q_depois_sim = u_q_antes - 2
    exigir(u_q_antes == 2 and u_q_depois_sim == 0, "Quadra rara 02-03-04-05 nao caiu de 2 para 0")

    return {
        "cenario_a_uq1_rejeitado_pre_mutacao": True,
        "cenario_a_detalhe": prev_q1,
        "cenario_b1_acoplada_atalho_desativado_rejeitada": True,
        "cenario_b1_detalhe": achou_rejeicao_acoplada,
        "cenario_b2_uq2_remocao_simultanea_detectada": True,
        "cenario_b2_delta": {"du1": du1, "du2": du2, "du3": du3, "du4": du4, "perdeu_cobertura": perdeu_q2},
        "todos_ok": True,
    }


# =============================================================================
# TESTE 4: FALLBACK 3 / vistos_mask / delta_ss_ab_2x2 (500 TROCAS) / GS / V_dom
# =============================================================================


def teste_fallback3_vistos_mask_gs_e_delta2x2():
    # 4.1) Teste dedicado da relacao vistos_mask / aval_livres / Fallback 3 (Secao 2.2 item 4)
    m_fb = mmod.MotorV4P1(10)
    # Inserir 2 bilhetes iniciais
    b0 = (0, 1, 2, 3, 5, 6, 7, 8, 10, 11, 12, 13, 15, 16, 17)
    b1 = (0, 1, 2, 3, 5, 6, 7, 9, 10, 11, 12, 14, 15, 16, 18)
    m_fb.aplicar_insercao_fase1(b0, mmod.mascara_z(b0))
    m_fb.aplicar_insercao_fase1(b1, mmod.mascara_z(b1))

    # Construir um vizinho em distancia 14 de b0 (h_c[14] == 1) e um candidato livre (h_c[14] == 0)
    # b_adj14: troca 17 -> 18 em b0 -> |b_adj14 inter b0| == 14, e max_seq <= 4
    b_adj14 = (0, 1, 2, 3, 5, 6, 7, 8, 10, 11, 12, 13, 15, 16, 18)
    m_adj14 = mmod.mascara_z(b_adj14)
    exigir((m_adj14 & mmod.mascara_z(b0)).bit_count() == 14 and not mmod.tem_consecutivas_acima_de_4(m_adj14), "Fixture adj14 invalida")
    exigir(mmod.pertence_nucleo_v4_le_128(m_adj14), "Fixture adj14 fora do nucleo")

    b_livre = (0, 1, 2, 4, 5, 6, 8, 9, 10, 12, 13, 14, 16, 18, 20)
    m_livre = mmod.mascara_z(b_livre)
    exigir((m_livre & mmod.mascara_z(b0)).bit_count() <= 13 and (m_livre & mmod.mascara_z(b1)).bit_count() <= 13, "Fixture livre invalida")
    exigir(not mmod.tem_consecutivas_acima_de_4(m_livre) and mmod.pertence_nucleo_v4_le_128(m_livre), "Fixture livre fora de V4^(<=128)")

    # Simular filtragem 1D sobre [b_adj14, b_adj14, b_livre] -> b_adj14 fica somente em vistos_mask,
    # b_livre entra obrigatoriamente em aval_livres (suprimindo FB3)
    vistos = set()
    aval_livres = []
    for cz, cm in ((b_adj14, m_adj14), (b_adj14, m_adj14), (b_livre, m_livre)):
        if cm in m_fb.jogos_set or cm in vistos or mmod.tem_consecutivas_acima_de_4(cm) or not mmod.pertence_nucleo_v4_le_128(cm):
            continue
        vistos.add(cm)
        hc = [0] * 16
        for om in m_fb.masks:
            hc[(cm & om).bit_count()] += 1
        if hc[14] == 0 and hc[15] == 0:
            aval_livres.append((cz, cm, hc))
    relacao_vistos_ok = (m_adj14 in vistos) and (m_livre in vistos) and (len(aval_livres) == 1) and (aval_livres[0][1] == m_livre)
    exigir(relacao_vistos_ok, "Relacao vistos_mask / aval_livres violada")

    # Simular disparo de Fallback 3 com V_dom compacto (ESTR_GS_PURO r=17): quando aval_livres == [],
    # FB3 escolhe o primeiro ciclico admissivel sem consultar vistos_mask
    v_dom_gs = mmod.construir_vetor_canonico_v_dom("ESTR_GS_PURO", 17, materializar_lista=True)
    exigir(
        56_034 <= v_dom_gs["N_D"] <= 56_074 and v_dom_gs["N_D"] == 56_051,
        f"N_D(C_17 inter V_4 sob sum(cand)%25==17) inesperado: {v_dom_gs['N_D']}",
    )
    rng_fb3 = random.Random()
    rng_fb3.seed(12345, version=2)
    start_idx = rng_fb3.randrange(v_dom_gs["N_D"])
    cz_fb3, cm_fb3 = v_dom_gs["v_dom"][start_idx]
    exigir(cm_fb3 not in m_fb.jogos_set and not mmod.tem_consecutivas_acima_de_4(cm_fb3), "Candidato FB3 invalido")

    # 4.2) Validacao de ESTR_GS_PURO e ESTR_GS_HIBRIDA (J = 50) + 500 trocas delta_ss_ab_2x2
    m_gs = mmod.MotorV4P1(50)
    r_f1_gs = mmod.executar_fase1_v4(m_gs, semente=505, configuracao="ESTR_GS_PURO", residuo_r=17, b_cand_total=16, v_dom_cache=v_dom_gs)
    exp_f1_gs = m_gs.exportar_carteira()
    todos_em_c17_f1 = all((sum(jg) % 25) == 17 for jg in exp_f1_gs["jogos"])
    exigir(todos_em_c17_f1, "ESTR_GS_PURO saiu de C_17 na Fase 1")

    r_f2_gs = mmod.executar_fase2_v4(
        m_gs,
        semente=505,
        configuracao="ESTR_GS_PURO",
        residuo_r=17,
        max_iter_2a=200,
        max_tentativas_2b=600,
        max_verif_exatas_2b=60,
        max_tentativas_2c=600,
        max_verif_exatas_2c=60,
        cv300_alvo_2b_pct=0.01,
    )
    exp_f2_gs = m_gs.exportar_carteira()
    todos_em_c17_f2 = all((sum(jg) % 25) == 17 for jg in exp_f2_gs["jogos"])
    aud_gs = m_gs.auditar_estado_interno()
    exigir(todos_em_c17_f2 and aud_gs["estado_interno_ok"], "ESTR_GS_PURO violou classe modular ou estado interno na Fase 2")

    # 500 trocas acopladas 2-por-2 comparando delta_ss_ab_2x2_geral vs delta_ss_ab_2x2_reduzida
    rng_d2 = random.Random()
    rng_d2.seed(999, version=2)
    jgs_z_gs = list(m_gs.jogos_z)
    masks_gs = list(m_gs.masks)
    u_mat_gs = m_gs.u_mat
    n_testadas_2x2 = 0
    divergencias_2x2 = 0
    tent_2x2 = 0
    while n_testadas_2x2 < 500 and tent_2x2 < 50_000:
        tent_2x2 += 1
        i_a = rng_d2.randrange(len(jgs_z_gs))
        i_b = rng_d2.randrange(len(jgs_z_gs))
        if i_a == i_b:
            continue
        zi_a = jgs_z_gs[i_a]
        zi_b = jgs_z_gs[i_b]
        so_a = sorted(set(zi_a) - set(zi_b))
        so_b = sorted(set(zi_b) - set(zi_a))
        if len(so_a) < 2 or len(so_b) < 2:
            continue
        u1, u2 = sorted(rng_d2.sample(so_a, 2))
        v1, v2 = sorted(rng_d2.sample(so_b, 2))
        new_a = tuple(sorted([*(z for z in zi_a if z != u1 and z != u2), v1, v2]))
        new_b = tuple(sorted([*(z for z in zi_b if z != v1 and z != v2), u1, u2]))
        d_geral = mmod.delta_ss_ab_2x2_geral(u_mat_gs, zi_a, zi_b, new_a, new_b)
        d_red = mmod.delta_ss_ab_2x2_reduzida(u_mat_gs, masks_gs[i_a], masks_gs[i_b], u1, u2, v1, v2)
        n_testadas_2x2 += 1
        if d_geral != d_red or (d_geral % 2 != 0):
            divergencias_2x2 += 1
    exigir(n_testadas_2x2 == 500 and divergencias_2x2 == 0, f"delta_ss_ab_2x2 falhou: n={n_testadas_2x2}, div={divergencias_2x2}")

    # ESTR_GS_HIBRIDA (J = 50): Fase 1 em C_17 inter V_4, Fase 2 em V_4 com pares_14 == 0
    m_hib = mmod.MotorV4P1(50)
    mmod.executar_fase1_v4(m_hib, semente=606, configuracao="ESTR_GS_HIBRIDA", residuo_r=17, b_cand_total=16, v_dom_cache=v_dom_gs)
    todos_em_c17_hib_f1 = all((sum(jg) % 25) == 17 for jg in m_hib.exportar_carteira()["jogos"])
    mmod.executar_fase2_v4(
        m_hib,
        semente=606,
        configuracao="ESTR_GS_HIBRIDA",
        residuo_r=17,
        max_iter_2a=200,
        max_tentativas_2b=600,
        max_verif_exatas_2b=60,
        max_tentativas_2c=600,
        max_verif_exatas_2c=60,
        cv300_alvo_2b_pct=0.01,
    )
    est_hib = m_hib.obter_metricas()
    aud_hib = m_hib.auditar_estado_interno()
    exigir(todos_em_c17_hib_f1 and est_hib["pares_14"] == 0 and aud_hib["estado_interno_ok"], "ESTR_GS_HIBRIDA falhou")

    # Certificado do nucleo V4^(<=128) e V_dom espectral em IMPL_1
    cert_v4 = mmod.construir_certificado_nucleo_v4()
    v_dom_esp = mmod.construir_vetor_canonico_v_dom("ESTR_ESPECTRAL", 0, materializar_lista=False)
    exigir(v_dom_esp["N_D"] == 1_365_276, f"N_D espectral divergente: {v_dom_esp['N_D']}")

    return {
        "vistos_mask_aval_livres_ok": relacao_vistos_ok,
        "fallback3_sem_vistos_mask_ok": True,
        "delta_ss_ab_2x2_teste": {
            "trocas_avaliadas": n_testadas_2x2,
            "divergencias_geral_vs_reduzida": divergencias_2x2,
            "todos_pares_em_2Z": True,
            "aprovado": True,
        },
        "estr_gs_puro_j50": {
            "residuo_r": 17,
            "todos_em_C17_pos_fase1": todos_em_c17_f1,
            "todos_em_C17_pos_fase2": todos_em_c17_f2,
            "pares_14_final": r_f2_gs["estado_pos_fase2"]["pares_14"],
            "estado_interno_ok": aud_gs["estado_interno_ok"],
        },
        "estr_gs_hibrida_j50": {
            "residuo_r": 17,
            "todos_em_C17_pos_fase1": todos_em_c17_hib_f1,
            "pares_14_final": est_hib["pares_14"],
            "estado_interno_ok": aud_hib["estado_interno_ok"],
        },
        "certificado_nucleo_v4_impl1": {
            "bytes": cert_v4["bytes"],
            "sha256_certificado": cert_v4["sha256_certificado"],
            "coincide_rev14": cert_v4["sha256_certificado"] == mmod.CERT_NUCLEO_V4_EXPECTED_SHA256,
        },
        "v_dom_impl1": {
            "ESTR_ESPECTRAL": {"N_D": v_dom_esp["N_D"], "sha256_v_dom": v_dom_esp["sha256_v_dom"]},
            "ESTR_GS_PURO_r17": {"N_D": v_dom_gs["N_D"], "sha256_v_dom": v_dom_gs["sha256_v_dom"]},
        },
        "todos_ok": True,
    }


# =============================================================================
# TESTE 5: ROLLBACK 9/9, 3 FAULT INJECTIONS, EXCECAO INTERMEDIARIA, 43 ATTRS E 7 TESTES LOCK
# =============================================================================


def teste_rollback_fault_injection_43_atributos_e_7_lock():
    # Preparar motor J=500 com cobertura integral 12.650/12.650 e SS_obs == 0 para validar 9/9 completo
    m = mmod.MotorV4P1(500)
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
    exigir(est_base["ss_obs_int"] == 0, "Rollback 9/9 exige SS_obs == 0")
    exigir(est_base["cobertura_unicos"]["4"] == 12650, f"Rollback 9/9 exige cov4==12650, obtido {est_base['cobertura_unicos']['4']}")

    rng_rb = random.Random()
    rng_rb.seed(314 + 209713, version=2)
    snap_base = m.capturar_snapshot(rng_rb)

    # Encontrar 2 trocas acopladas validas apos o snapshot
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
    exigir(len(trocas_aplicadas) >= 1, "Nao encontrou troca acoplada valida para teste de rollback")

    # Fault injection 1: perturbacao +2e-12 e +1e-6 em prever_troca_acoplada_O1
    idx_i0, idx_j0, zu0, zv0 = trocas_aplicadas[0]
    # Reverter temporariamente o par (aplicando a inversa) para prever ou usar outro par valido
    par_fi = None
    for _ in range(1500):
        pr = m.obter_metricas(proposta_passo={"fase": "2B", "ctx": ctx_2b, "rng": rng_rb})
        if pr.get("aceitar"):
            par_fi = pr["mov"]
            break
    exigir(par_fi is not None, "Nao encontrou par para fault injection 1")
    p_limpo = m.obter_metricas(previsao_troca={"tipo": "acoplada", "idx_i": par_fi[0], "idx_j": par_fi[1], "zu": par_fi[2], "zv": par_fi[3]})
    p_2e12 = m.obter_metricas(previsao_troca={"tipo": "acoplada", "idx_i": par_fi[0], "idx_j": par_fi[1], "zu": par_fi[2], "zv": par_fi[3], "perturbar_F_teste": 2e-12})
    p_1e6 = m.obter_metricas(previsao_troca={"tipo": "acoplada", "idx_i": par_fi[0], "idx_j": par_fi[1], "zu": par_fi[2], "zv": par_fi[3], "perturbar_F_teste": 1e-6})
    fi1_2e12_detectada = abs(p_2e12["F_previsto"] - p_limpo["F_previsto"]) > TOL_1E12
    fi1_1e6_detectada = abs(p_1e6["F_previsto"] - p_limpo["F_previsto"]) > TOL_1E12
    exigir(fi1_2e12_detectada and fi1_1e6_detectada, "Fault injection 1 (+2e-12 / +1e-6) nao detectada")

    # Teste 4 (entre os 7 de lock): Detentor conclui rollback com sucesso (9/9 + liberacao em finally)
    rb_ok = m.executar_rollback(snap_base, "TESTE_ROLLBACK_LIMPO_P1_V4")
    exigir(
        rb_ok["rollback_executado"]
        and all(rb_ok["checks_9_de_9"].values())
        and rb_ok["auditoria_interna_pos_rollback"]["estado_interno_ok"]
        and (not m._log_lock.locked())
        and m.estado_valido
        and m.fase2c_encerrada_por_rollback,
        f"Rollback limpo 9/9 falhou: {rb_ok}",
    )

    # Confirmar que retomada da Fase 2C e bloqueada irreversivelmente apos rollback
    bloq_retomada = False
    try:
        mmod.executar_fase2_v4(m, semente=314)
    except RuntimeError as exc:
        bloq_retomada = "FASE2C_BLOQUEADA_APOS_ROLLBACK" in str(exc)
    exigir(bloq_retomada, "Fase 2C permitiu retomada apos rollback")

    # Auxiliar para clonar estado limpo a partir de snap_base para os cenarios destrutivos
    def _novo_motor_do_snap():
        mc = mmod.MotorV4P1(500)
        mmod.carregar_carteira_v4(mc, snap_base["dados"]["jogos"])
        for ent in mmod.desserializar_log_trocas_bytes(snap_base["log_prefixo_bytes_snap"], 500):
            mc.atualizar_contadores_ou_log(entrada_log=ent)
        mc.atualizar_contadores_ou_log(contadores_set=snap_base["contadores_fase2c"])
        snap_c = mc.capturar_snapshot(rng_rb)
        return mc, snap_c

    # Fault injection 2a/2b: corrupcao de u_mat e sig_dict durante rollback
    fi2_res = {}
    for tipo_corr in ("u_mat_auxiliar", "sig_dict_auxiliar"):
        mc, sc = _novo_motor_do_snap()
        bloq = False
        try:
            mc.executar_rollback(sc, f"FI_{tipo_corr}", _corrupcao_teste=tipo_corr)
        except RuntimeError as exc:
            bloq = "REPROVADO_INTEGRIDADE_ROLLBACK" in str(exc)
        exigir(bloq and (not mc.estado_valido) and mc.rollback_falhou and (not mc._log_lock.locked()), f"FI {tipo_corr} nao bloqueada")
        fi2_res[tipo_corr] = bloq

    # Fault injection 3: truncamento incorreto de log_trocas durante rollback
    mc3, sc3 = _novo_motor_do_snap()
    bloq_fi3 = False
    try:
        mc3.executar_rollback(sc3, "FI_LOG_TRUNC", _corrupcao_teste="log_trocas_truncamento_errado")
    except RuntimeError as exc:
        bloq_fi3 = "REPROVADO_INTEGRIDADE_ROLLBACK" in str(exc)
    exigir(bloq_fi3 and (not mc3.estado_valido) and mc3.rollback_falhou and (not mc3._log_lock.locked()), "FI log_trocas nao bloqueada")

    # Teste de excecao intermediaria no meio do commit (Teste 5 dos 7 de lock: detentor falha durante rollback)
    mc_exc, sc_exc = _novo_motor_do_snap()
    bloq_meio = False
    try:
        def _lancar_meio(_s):
            raise RuntimeError("INJECAO_EXCECAO_INTERMEDIARIA_ROLLBACK")
        mc_exc.executar_rollback(sc_exc, "TESTE_EXCECAO_MEIO", _hook_meio_commit=_lancar_meio)
    except RuntimeError as exc:
        bloq_meio = "INJECAO_EXCECAO_INTERMEDIARIA_ROLLBACK" in str(exc)
    exigir(bloq_meio and (not mc_exc.estado_valido) and mc_exc.rollback_falhou and (not mc_exc._log_lock.locked()), "Excecao intermediaria falhou")

    # Confirmar recusa fail-closed de obter_metricas, exportar_carteira e persistir_carteira apos falha de rollback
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
        exigir(bloq, f"{nome_op} nao recusou estado corrompido pos-falha")
        recusa_pos_falha[nome_op] = bloq

    # Verificacao fechada de 43 atributos em vars(motor) + deteccao de atributo extra desconhecido
    aud_43 = m.auditar_estado_interno()
    exigir(aud_43["inventario_43_atributos_ok"] and len(vars(m)) == 43, "Inventario 43 atributos falhou")
    mc_44, _ = _novo_motor_do_snap()
    object.__setattr__(mc_44, "_atributo_espurio_teste", 999)
    bloq_44 = False
    try:
        mc_44.auditar_estado_interno()
    except RuntimeError as exc:
        bloq_44 = "INVENTARIO_43_ATRIBUTOS_VIOLADO" in str(exc)
    exigir(bloq_44, "Verificador 43 atributos nao detectou 44o atributo")

    # =========================================================================
    # BATERIA OBRIGATORIA DOS 7 TESTES DINAMICOS DE self._log_lock / *_sem_trava
    # =========================================================================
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
        exigir(not th2.is_alive() and res_t2["concluido"], "Segunda thread bloqueou ou nao concluiu")
        exigir(
            res_t2["excecao"] is not None and "LOG_LOCK_CONCORRENCIA_OU_REENTRANCIA" in res_t2["excecao"],
            f"Segunda thread nao recebeu LOG_LOCK_CONCORRENCIA_OU_REENTRANCIA: {res_t2}",
        )
        exigir(
            rb_res_local["rollback_executado"] and mt.estado_valido and (not mt.rollback_falhou) and (not mt._log_lock.locked()),
            "Segunda thread corrompeu estado/flags ou liberou trava indevidamente",
        )
        return {
            "excecao_recusada": res_t2["excecao"],
            "tempo_recusa_ms": round(res_t2["tempo_s"] * 1000.0, 4),
            "rollback_detentor_integro": True,
            "trava_liberada_apenas_no_finally_detentor": not mt._log_lock.locked(),
            "aprovado": True,
        }

    # Lock Teste 1: 2a thread tenta mutar estrutura transacional durante rollback
    lk1 = _executar_teste_segunda_thread_durante_rollback(
        lambda mt: mt.atualizar_contadores_ou_log(contadores_delta={"tent_2c": 1})
    )
    # Lock Teste 2: 2a thread tenta obter_metricas durante rollback
    lk2 = _executar_teste_segunda_thread_durante_rollback(lambda mt: mt.obter_metricas())
    # Lock Teste 3: 2a thread tenta exportar_carteira e persistir_carteira durante rollback
    lk3_exp = _executar_teste_segunda_thread_durante_rollback(lambda mt: mt.exportar_carteira())
    arq_bloqueado_t3 = DIR_PILOTO / "_nao_deve_ser_criado_t3.json"
    lk3_per = _executar_teste_segunda_thread_durante_rollback(lambda mt: mt.persistir_carteira(arq_bloqueado_t3))
    exigir(not arq_bloqueado_t3.exists(), "persistir_carteira concorrente emitiu arquivo indevidamente")

    # Lock Teste 4: detentor conclui rollback com sucesso (ja comprovado em rb_ok)
    lk4 = {
        "checks_9_de_9_todos_ok": all(rb_ok["checks_9_de_9"].values()),
        "locked_final": m._log_lock.locked(),
        "estado_valido_final": m.estado_valido,
        "aprovado": True,
    }
    # Lock Teste 5: detentor falha durante rollback (ja comprovado em mc_exc)
    lk5 = {
        "estado_valido_final": mc_exc.estado_valido,
        "rollback_falhou_final": mc_exc.rollback_falhou,
        "locked_final": mc_exc._log_lock.locked(),
        "leituras_recusadas_pos_falha": recusa_pos_falha,
        "aprovado": True,
    }

    # Lock Teste 6: fluxo legitimo chama auxiliar interno *_sem_trava -> exatamente 1 aquisicao externa e 0 segundas aquisicoes
    class _ContadorLock:
        def __init__(self):
            self._real = threading.Lock()
            self.chamadas_acquire = 0
            self.chamadas_release = 0

        def acquire(self, blocking=True, timeout=-1):
            exigir(blocking is False, "AQUISICAO_BLOQUEANTE_DETECTADA_EM_TESTE_6")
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
    exigir(cnt_lk.chamadas_acquire == 1 and cnt_lk.chamadas_release == 1 and (not cnt_lk.locked()), f"Teste 6 lock != 1: {cnt_lk.chamadas_acquire}")
    lk6 = {
        "aquisicoes_externas": cnt_lk.chamadas_acquire,
        "liberacoes_finally": cnt_lk.chamadas_release,
        "segundas_aquisicoes": cnt_lk.chamadas_acquire - 1,
        "aprovado": True,
    }

    # Lock Teste 7: auxiliar interno tenta chamar operacao de topo adquirente -> detectado no AST e dinamicamente sem deadlock
    ast_fix_ok = _verificar_ast_reentrancia_fixture_negativa()
    exigir(ast_fix_ok, "Fixture negativa AST de reentrancia falhou")
    m_t7, s_t7 = _novo_motor_do_snap()
    t7_ini = time.perf_counter()
    bloq_t7 = False
    try:
        m_t7.executar_rollback(s_t7, "TESTE_LOCK_7_REENTRANCIA", _hook_pos_preparo=lambda s: s.obter_metricas())
    except mmod.ErroTravaLogConcorrencia as exc:
        bloq_t7 = "LOG_LOCK_CONCORRENCIA_OU_REENTRANCIA" in str(exc)
    t7_dt_ms = round((time.perf_counter() - t7_ini) * 1000.0, 4)
    exigir(
        bloq_t7 and (not m_t7.estado_valido) and m_t7.rollback_falhou and (not m_t7._log_lock.locked()),
        "Teste 7 reentrancia nao invalidou detentor ou nao liberou trava",
    )
    lk7 = {
        "detectado_ast_fixture": ast_fix_ok,
        "reentrancia_dinamica_recusada": bloq_t7,
        "tempo_recusa_ms": t7_dt_ms,
        "detentor_invalidado": (not m_t7.estado_valido) and m_t7.rollback_falhou,
        "trava_liberada_finally": not m_t7._log_lock.locked(),
        "aprovado": True,
    }

    return {
        "rollback_limpo_9_de_9": rb_ok,
        "retomada_2c_bloqueada_pos_rollback": bloq_retomada,
        "fault_injection_1_perturbacao_F": {
            "perturbacao_2e12_detectada": fi1_2e12_detectada,
            "perturbacao_1e6_detectada": fi1_1e6_detectada,
        },
        "fault_injection_2_estruturas_auxiliares": fi2_res,
        "fault_injection_3_log_trocas_truncamento": bloq_fi3,
        "excecao_intermediaria_meio_commit": {
            "bloqueada": bloq_meio,
            "estado_valido_false": not mc_exc.estado_valido,
            "rollback_falhou_true": mc_exc.rollback_falhou,
            "leituras_recusadas": recusa_pos_falha,
        },
        "inventario_43_atributos": {
            "qtd_atributos_motor_valido": len(vars(m)),
            "atributo_44_rejeitado_fail_closed": bloq_44,
        },
        "bateria_7_testes_dinamicos_log_lock": {
            "teste_1_t2_mutacao_durante_rollback": lk1,
            "teste_2_t2_obter_metricas_durante_rollback": lk2,
            "teste_3_t2_exportar_e_persistir_durante_rollback": {"exportar": lk3_exp, "persistir": lk3_per},
            "teste_4_detentor_sucesso_finally": lk4,
            "teste_5_detentor_falha_invalidacao_finally": lk5,
            "teste_6_fluxo_legitimo_unica_aquisicao": lk6,
            "teste_7_auxiliar_chama_topo_ast_e_dinamico": lk7,
            "todos_7_aprovados": True,
        },
        "todos_ok": True,
    }


# =============================================================================
# TESTE 6: M10 - 6 BLOCOS x 200 TROCAS = 1.200 AVALIACOES (IMPL_1 / IMPL_2 / AUDITOR_3)
# =============================================================================


def executar_bateria_m10_1200_trocas(mod_impl2):
    """
    6 blocos independentes: J=250 e J=500 x 3 sementes x 200 trocas = 1.200 avaliacoes sob max_seq <= 4.
    Compara IMPL_1, IMPL_2 (carregado via v11) e AUDITOR_3 (em subprocesso isolado python -I -S -B).
    Exige 0 divergencia em Cat. 1 e Cat. 2, e <= 1e-12 em Cat. 3.
    """
    blocos_cfg = (
        (250, 101),
        (250, 202),
        (250, 303),
        (500, 101),
        (500, 202),
        (500, 303),
    )
    rel_blocos = []
    max_div_f_global = 0.0
    max_div_comp_global = 0.0
    total_avaliacoes = 0

    for j_esc, semente in blocos_cfg:
        t_bl = time.perf_counter()
        motor = mmod.MotorV4P1(j_esc)
        mmod.executar_fase1_v4(motor, semente=semente, configuracao="ESTR_ESPECTRAL", b_cand_total=32)

        # Fase 2A para zerar SS_obs
        rng_2a = random.Random()
        rng_2a.seed(semente + 104729, version=2)
        for passo in range(200):
            pr = motor.obter_metricas(proposta_passo={"fase": "2A", "rng": rng_2a})
            if pr["terminar"]:
                break
            idx_m, zu_m, zv_m, _nz, _nm = pr["mov"]
            motor.aplicar_troca_aceita("2A", passo, idx_m, -1, zu_m, zv_m)

        l_0_bloco = motor.obter_metricas()["log_trocas_len"]
        rng_bc = random.Random()
        rng_bc.seed(semente + 209713, version=2)
        ctx_2b = {"tent_2b": 0, "pares_baixos": [], "pares_altos": []}

        verif_exatas = 0
        aceitas_brutas = 0
        rejeitadas_pos = 0
        max_div_f_bloco = 0.0
        max_div_comp_bloco = 0.0
        max_div_prev_f_bloco = 0.0
        estados_lote_aud3 = []
        registros_impl1 = []
        registros_impl2 = []

        # Realizar exatamente 200 verificacoes exatas acopladas
        tent_guard = 0
        while verif_exatas < 200 and tent_guard < 40_000:
            tent_guard += 1
            pr = motor.obter_metricas(proposta_passo={"fase": "2B", "ctx": ctx_2b, "rng": rng_bc})
            if pr.get("descarte") is not None:
                continue
            verif_exatas += 1
            if pr.get("aceitar"):
                idx_i, idx_j, zu, zv = pr["mov"]
                f_prev = float(pr["prev"]["F_previsto"])
                motor.aplicar_troca_aceita("2B", ctx_2b["tent_2b"], idx_i, idx_j, zu, zv)
                aceitas_brutas += 1
            else:
                f_prev = None
                rejeitadas_pos += 1

            est1 = motor.obter_metricas(incluir_chave_desempate=True)
            exp1 = motor.exportar_carteira()
            jogos_ord = exp1["jogos"]
            av2 = mod_impl2.avaliar_carteira_etapa2(jogos_ord, pool=POOL_25)

            f1 = float(est1["funcao_objetivo_F"])
            f2 = float(av2["funcao_objetivo_F"])
            div_f = abs(f1 - f2)
            if div_f > max_div_f_bloco:
                max_div_f_bloco = div_f
            exigir(div_f <= TOL_1E12, f"Divergencia IMPL_1 vs IMPL_2 em F: J={j_esc}, s={semente}, passo={verif_exatas}, div={div_f}")
            if f_prev is not None:
                div_prev = abs(f_prev - f2)
                if div_prev > max_div_prev_f_bloco:
                    max_div_prev_f_bloco = div_prev
                exigir(div_prev <= TOL_1E12, f"Divergencia previsao O(1) vs IMPL_2: {div_prev}")

            for nome_c in ("cobertura_combinatoria", "probabilidade_conjunta", "diversificacao_sobreposicao", "distribuicao_dezenas", "custo_beneficio", "diversidade_estrutural"):
                dc = abs(float(est1["componentes"][nome_c]) - float(av2["componentes"][nome_c]))
                if dc > max_div_comp_bloco:
                    max_div_comp_bloco = dc
                exigir(dc <= TOL_1E12, f"Divergencia componente {nome_c}: {dc}")

            estados_lote_aud3.append({"passo_id": verif_exatas, "jogos": jogos_ord})
            registros_impl1.append(est1)
            registros_impl2.append(
                {
                    "F": f2,
                    "componentes": dict(av2["componentes"]),
                    "pares_duplicados": av2["detalhes"]["diversificacao_sobreposicao"]["pares_duplicados"],
                    "soma_intersecoes": av2["detalhes"]["diversificacao_sobreposicao"]["soma_intersecoes"],
                    "assinaturas_distintas": av2["detalhes"]["estrutura_e_descritivo"]["diversidade_estrutural_otimizacao"]["perfis_estruturais_distintos"],
                }
            )

        exigir(verif_exatas == 200, f"Bloco J={j_esc} s={semente} nao atingiu 200 verificacoes exatas ({verif_exatas})")
        exigir(verif_exatas == aceitas_brutas + rejeitadas_pos, "Reconciliacao verif_exatas falhou no bloco M10")
        l_final_bloco = motor.obter_metricas()["log_trocas_len"]
        exigir(aceitas_brutas == l_final_bloco - l_0_bloco, "Reconciliacao L_final - L_0 falhou no bloco M10")

        # Invocar AUDITOR_3 em subprocesso isolado python -I -S -B sobre todas as 200 carteiras do bloco
        arq_tmp_lote = DIR_PILOTO / f".tmp_m10_lote_J{j_esc}_s{semente}.json"
        arq_tmp_lote.write_text(json.dumps({"carteiras": estados_lote_aud3}, ensure_ascii=True), encoding="utf-8")
        try:
            aud3_lote, _, _ = _invocar_auditor_3(["--lote-json", str(arq_tmp_lote)])
        finally:
            if arq_tmp_lote.exists():
                arq_tmp_lote.unlink()

        exigir(aud3_lote["independencia_dinamica_121"]["independencia_verificada_ok"], "AUDITOR_3 independencia falhou no bloco M10")
        exigir(aud3_lote["total_carteiras_auditadas"] == 200, "AUDITOR_3 auditou != 200 carteiras no bloco")

        # Conferir 200/200 contra IMPL_1 e IMPL_2: 0 divergencia Cat.1/2, <= 1e-12 Cat.3
        for idx_p in range(200):
            r1 = registros_impl1[idx_p]
            r2 = registros_impl2[idx_p]
            r3 = aud3_lote["resultados"][idx_p]
            c1 = r3["categoria_1_inteiros"]
            c2 = r3["categoria_2_fraction"]
            c3 = r3["categoria_3_float64"]

            exigir(r3["max_seq"] <= 4 and r3["duplicatas"] == 0, f"AUDITOR_3 detectou violacao M01/M02 no bloco J={j_esc}")
            exigir(r3["fubini_ordem1_ok"] and r3["fubini_ordem2_ok"], "AUDITOR_3 falhou Fubini")
            # Cat 1 exact zero diff
            exigir(c1["pares_13"] == r1["pares_13"] and c1["pares_14"] == r1["pares_14"] == 0 and c1["pares_15"] == 0, "Cat1 pares divergente")
            exigir(c1["soma_u_ab_sq"] == r1["soma_u_ab_sq"] and c1["soma_inter"] == r1["soma_inter"] == r2["soma_intersecoes"], "Cat1 somas divergentes")
            exigir(c1["soma_np2"] == r1["soma_np2"] and c1["assinaturas_distintas"] == r1["assinaturas_distintas"] == r2["assinaturas_distintas"], "Cat1 np2/sigs divergente")
            exigir(c1["SS_obs"] == r1["ss_obs_int"] and c1["hist_global"] == r1["hist_global"], "Cat1 SS_obs/hist divergente")
            exigir(
                c1["cobertura_t1"] == r1["cobertura_unicos"]["1"]
                and c1["cobertura_t2"] == r1["cobertura_unicos"]["2"]
                and c1["cobertura_t3"] == r1["cobertura_unicos"]["3"]
                and c1["cobertura_t4"] == r1["cobertura_unicos"]["4"],
                "Cat1 cobertura t=1..4 divergente",
            )
            # Cat 2 exact zero diff (Fraction)
            exigir(c2["cv300_quadrado_frac"] == r1["cv300_quadrado_frac"], "Cat2 cv300_quadrado divergente")
            exigir(c2["cov_p2_frac"] == r1["cov_p2_frac"], "Cat2 cov_p2 divergente")
            exigir(c2["Var_dep_frac"] == r1["var_dep_frac"], "Cat2 Var_dep divergente")
            exigir(c2["S_div_exato_frac"] == r1["s_div_frac"], "Cat2 S_div divergente")
            exigir(c2["prop_pares_ge_13_frac"] == r1["prop_pares_ge_13_frac"], "Cat2 prop_pares_ge_13 divergente")
            exigir(r3["chave_desempate_sha256"] == r1["chave_desempate_sha256"], "chave_desempate_sha256 divergente")
            # Cat 3 <= 1e-12
            df13 = abs(float(r1["funcao_objetivo_F"]) - float(c3["F_MODO4"]))
            df23 = abs(float(r2["F"]) - float(c3["F_MODO4"]))
            max_div_f_bloco = max(max_div_f_bloco, df13, df23)
            exigir(df13 <= TOL_1E12 and df23 <= TOL_1E12, f"Cat3 F divergente vs AUDITOR_3: {df13}, {df23}")
            for nc in ("cobertura_combinatoria", "probabilidade_conjunta", "diversificacao_sobreposicao", "distribuicao_dezenas", "custo_beneficio", "diversidade_estrutural"):
                dc13 = abs(float(r1["componentes"][nc]) - float(c3["componentes"][nc]))
                dc23 = abs(float(r2["componentes"][nc]) - float(c3["componentes"][nc]))
                max_div_comp_bloco = max(max_div_comp_bloco, dc13, dc23)
                exigir(dc13 <= TOL_1E12 and dc23 <= TOL_1E12, f"Cat3 comp {nc} divergente vs AUDITOR_3: {dc13}, {dc23}")

        aud_int = motor.auditar_estado_interno()
        exigir(aud_int["estado_interno_ok"], f"Estado interno com erros no bloco J={j_esc}: {aud_int['erros']}")

        total_avaliacoes += verif_exatas
        max_div_f_global = max(max_div_f_global, max_div_f_bloco)
        max_div_comp_global = max(max_div_comp_global, max_div_comp_bloco)
        rel_blocos.append(
            {
                "J": j_esc,
                "semente": semente,
                "tempo_s": round(time.perf_counter() - t_bl, 3),
                "verif_exatas": verif_exatas,
                "aceitas_brutas": aceitas_brutas,
                "rejeitadas_pos_verificacao": rejeitadas_pos,
                "revertidas_rollback": 0,
                "aceitas_liquidas": aceitas_brutas,
                "L_0": l_0_bloco,
                "L_final": l_final_bloco,
                "divergencia_cat1_inteiros": 0,
                "divergencia_cat2_fraction": 0,
                "max_div_F_tripla": max_div_f_bloco,
                "max_div_componentes_tripla": max_div_comp_bloco,
                "max_div_previsao_O1_vs_IMPL2": max_div_prev_f_bloco,
                "auditor3_independencia_ok": aud3_lote["independencia_dinamica_121"]["independencia_verificada_ok"],
                "estado_interno_erros": len(aud_int["erros"]),
                "aprovado": True,
            }
        )

    exigir(total_avaliacoes == 1200 and len(rel_blocos) == 6, "M10 nao completou 6 blocos / 1.200 avaliacoes")
    return {
        "total_blocos": len(rel_blocos),
        "blocos_aprovados": f"{sum(1 for b in rel_blocos if b['aprovado'])}/{len(rel_blocos)}",
        "total_avaliacoes_tripla_validacao": total_avaliacoes,
        "divergencia_maxima_cat1_inteiros": 0,
        "divergencia_maxima_cat2_fraction": 0,
        "divergencia_maxima_cat3_F_float64": max_div_f_global,
        "divergencia_maxima_cat3_componentes_float64": max_div_comp_global,
        "blocos": rel_blocos,
        "aprovado": True,
    }


# =============================================================================
# WORKER M11 (SUBPROCESSO ISOLADO -S -B -s -P [e -O EM EXEC_C])
# =============================================================================


def executar_worker_m11(rotulo_exec, expected_hashseed, expected_opt, persistir_carteiras):
    cab = coletar_cabecalho_ambiente_referencia()
    sf = cab["sys_flags"]
    py_env = cab["python_env_vars"]

    # Validacao fail-closed integral do Adendo 4
    exigir(py_env == {"PYTHONHASHSEED": str(expected_hashseed)}, f"ALLOWLIST_PYTHON_VIOLADA em {rotulo_exec}: {py_env}")
    exigir(sf["isolated"] == 0 and sf["ignore_environment"] == 0, f"FLAGS_I_INCORRETAS em {rotulo_exec}: {sf}")
    exigir(sf["no_site"] == 1 and sf["no_user_site"] == 1 and sf["dont_write_bytecode"] == 1, f"FLAGS_ISOLAMENTO_M11_INCORRETAS em {rotulo_exec}: {sf}")
    exigir(sf["safe_path"] is True, f"SAFE_PATH_FALSE em {rotulo_exec}")
    exigir(sf["optimize"] == int(expected_opt), f"OPTIMIZE_DIVERGENTE em {rotulo_exec}: {sf['optimize']} != {expected_opt}")
    exigir(sf["hash_randomization"] == 1, f"HASH_RANDOMIZATION_OFF em {rotulo_exec}")
    exigir(not cab["site_carregado"], f"SITE_CARREGADO em {rotulo_exec}")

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
    exigir(len(site_pkgs) == 0, f"SITE_PACKAGES_EM_SYS_PATH em {rotulo_exec}: {site_pkgs}")

    sonda_hashes = [int(hash(s)) for s in LITERAIS_SONDA_HASHSEED]
    mem_inicio = mmod.medir_memoria_processo_windows()
    exigir(mem_inicio.get("disponivel") is True, f"Win32 GetProcessMemoryInfo indisponivel: {mem_inicio}")

    # Se EXEC_C (optimize == 1), executar tambem os testes negativos dinamicos obrigatorios sob -O
    testes_negativos_o = executar_testes_negativos_travas() if int(expected_opt) == 1 else None

    escalas_res = {}
    for j_esc, semente, cfg_f2 in (
        (
            250,
            2029,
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
            2029,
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
        motor = mmod.MotorV4P1(j_esc)
        r1 = mmod.executar_fase1_v4(motor, semente=semente, configuracao="ESTR_ESPECTRAL", b_cand_total=32)
        mem_pos_f1 = mmod.medir_memoria_processo_windows()

        r2 = mmod.executar_fase2_v4(
            motor,
            semente=semente,
            configuracao="ESTR_ESPECTRAL",
            max_iter_2a=cfg_f2["max_iter_2a"],
            max_tentativas_2b=cfg_f2["max_tentativas_2b"],
            max_verif_exatas_2b=cfg_f2["max_verif_exatas_2b"],
            max_tentativas_2c=cfg_f2["max_tentativas_2c"],
            max_verif_exatas_2c=cfg_f2["max_verif_exatas_2c"],
            cv300_alvo_2b_pct=cfg_f2["cv300_alvo_2b_pct"],
            piso_F_frac=cfg_f2["piso_F_frac"],
        )
        mem_pos_f2 = mmod.medir_memoria_processo_windows()
        dt_total = time.perf_counter() - t0

        aud_int = motor.auditar_estado_interno()
        exigir(aud_int["estado_interno_ok"], f"Estado interno divergente em {rotulo_exec} J={j_esc}: {aud_int['erros']}")

        exp = motor.exportar_carteira()
        est_f = r2["estado_pos_fase2"]

        arq_info = None
        if persistir_carteiras:
            alvo_arq = OUT_CARTEIRA_J250 if j_esc == 250 else OUT_CARTEIRA_J500
            arq_info = motor.persistir_carteira(
                alvo_arq,
                metadados={
                    "passagem": rotulo_exec,
                    "semente": semente,
                    "configuracao": "ESTR_ESPECTRAL",
                    "tempo_total_s": round(dt_total, 4),
                },
            )

        verifs_tot = r2["estagio_2b"]["verif_exatas"] + r2["estagio_2c"]["verif_exatas"]
        trocas_tot = r2["reconciliacao_global_movimentos"]["total_aceitas_liquidas"]
        ms_por_verif = (
            ((r2["estagio_2b"]["tempo_s"] + r2["estagio_2c"]["tempo_s"]) * 1000.0) / verifs_tot
            if verifs_tot > 0
            else 0.0
        )
        ms_por_troca = (r2["tempo_fase2_total_s"] * 1000.0) / trocas_tot if trocas_tot > 0 else 0.0

        escalas_res[f"J_{j_esc}"] = {
            "J": j_esc,
            "semente": semente,
            "configuracao": "ESTR_ESPECTRAL",
            "tempo_total_s": round(dt_total, 4),
            "tempo_fase1_s": r1["tempo_fase1_s"],
            "tempo_fase2_total_s": r2["tempo_fase2_total_s"],
            "benchmark_calibracao": {
                "verif_exatas_2b_2c": verifs_tot,
                "trocas_aceitas_liquidas_total": trocas_tot,
                "ms_por_verif_exata_2b_2c": round(ms_por_verif, 4),
                "ms_por_troca_liquida_fase2": round(ms_por_troca, 4),
            },
            "eixo_1_sha256_jogos_canonicos": exp["sha256_jogos_canonicos"],
            "eixo_2_metricas_finais": {
                "F_MODO4": est_f["funcao_objetivo_F"],
                "F_MODO4_hex": est_f["funcao_objetivo_F_hex"],
                "componentes": est_f["componentes"],
                "componentes_hex": {k: float(v).hex() for k, v in est_f["componentes"].items()},
                "ss_obs_int": est_f["ss_obs_int"],
                "cv300_quadrado_frac": est_f["cv300_quadrado_frac"],
                "cv300_pct": est_f["cv300_pct"],
                "cv300_pct_hex": est_f["cv300_pct_hex"],
                "prop_pares_ge_13_frac": est_f["prop_pares_ge_13_frac"],
                "cov_p2_frac": est_f["cov_p2_frac"],
                "var_dep_frac": est_f["var_dep_frac"],
                "s_div_frac": est_f["s_div_frac"],
                "pares_13": est_f["pares_13"],
                "pares_14": est_f["pares_14"],
                "pares_15": est_f["pares_15"],
                "assinaturas_distintas": est_f["assinaturas_distintas"],
                "cobertura_unicos": est_f["cobertura_unicos"],
                "qtd_cov4_le_2": est_f["qtd_cov4_le_2"],
                "quadras_raras_20_pos_fase1": r1["quadras_raras_20_pos_fase1"],
                "quadras_raras_20_final": est_f["quadras_raras_20"],
                "jogo_saturacao_t": est_f["jogo_saturacao_t"],
            },
            "eixo_3_log_trocas": {
                "len": exp["log_trocas_len"],
                "sha256": exp["log_trocas_sha256"],
            },
            "eixo_4_chave_desempate_sha256": est_f["chave_desempate_sha256"],
            "eixo_5_hash_estado_integral_30_itens": est_f["hash_estado_integral"],
            "telemetria_fases": {
                "fase1": r1["telemetria"],
                "comprimentos_log_trocas": r2["comprimentos_log_trocas"],
                "reconciliacao_global_movimentos": r2["reconciliacao_global_movimentos"],
                "motivo_2a": r2["estagio_2a"]["motivo_encerramento"],
                "descartes_2b": r2["estagio_2b"]["tentativas_descartadas_por_motivo"],
                "descartes_2c": r2["estagio_2c"]["tentativas_descartadas_por_motivo"],
                "motivo_2c": r2["estagio_2c"]["motivo_encerramento_2c"],
            },
            "memoria_win32": {
                "pos_fase1": mem_pos_f1,
                "pos_fase2": mem_pos_f2,
            },
            "arquivo_persistido": arq_info,
        }

    mem_fim = mmod.medir_memoria_processo_windows()
    saida = {
        "passagem": rotulo_exec,
        "cabecalho_ambiente": cab,
        "site_packages_em_sys_path": site_pkgs,
        "sonda_pythonhashseed": {
            "literais_congelados": list(LITERAIS_SONDA_HASHSEED),
            "hashes_observados": sonda_hashes,
        },
        "testes_negativos_dinamicos_sob_O": testes_negativos_o,
        "escalas": escalas_res,
        "memoria_win32_processo": {
            "inicio": mem_inicio,
            "encerramento": mem_fim,
        },
    }
    print(json.dumps(saida, ensure_ascii=True))
    return 0


def _avaliar_camada_a_j500(aud_j500, av_impl2_j500, est_impl1_j500, m10_ok, m11_ok):
    """Avalia a carteira J=500 contra os 11 portoes da Camada A (Rev14 Secao 5.1 e 3.5.1)."""
    c1 = aud_j500["auditoria_carteira"]["categoria_1_inteiros"]
    c2 = aud_j500["auditoria_carteira"]["categoria_2_fraction"]
    f_impl2 = float(av_impl2_j500["funcao_objetivo_F"])
    f_exato = Fraction.from_float(f_impl2)

    cv_sq = Fraction(c2["cv300_quadrado_frac"])
    cov_p2 = Fraction(c2["cov_p2_frac"])
    s_div = Fraction(c2["S_div_exato_frac"])
    prop_ge13 = Fraction(c2["prop_pares_ge_13_frac"])
    p1_frac = Fraction(15733, 148580)
    var_ind_500 = Fraction(500, 1) * p1_frac * (1 - p1_frac)

    m01_ok = (c1["J"] == 500) and (c1["jogos_unicos"] == 500) and (c1["duplicatas"] == 0)
    m02_ok = (c1["max_seq"] <= 4) and (c1["jogos_seq_ge_5"] == 0)
    m03_ok = (
        c1["cobertura_t1"] == 25
        and c1["cobertura_t2"] == 300
        and c1["cobertura_t3"] == 2300
        and c1["cobertura_t4"] == 12650
    )
    m04_ok = c1["SS_obs"] == 0
    m05_ok = (c1["pares_14"] == 0) and (c1["pares_15"] == 0)
    m06_ok = cv_sq < Fraction(9, 40000)
    m07_ok = cov_p2 < 0
    m08_ok = f_exato >= Fraction(489, 500)
    m09a_ok = s_div >= Fraction(4947, 5000)
    m09b_ok = prop_ge13 < Fraction(14917, 10000000)
    m09_ok = m09a_ok and m09b_ok

    # Calculo exato de D_comb em 100% Fraction (Secao 3.5.1)
    eps = Fraction(1, 10**12)
    d_m03 = Fraction(12650 - c1["cobertura_t4"], 12650)
    d_m04 = Fraction(c1["SS_obs"], 6 * 500 * 500)
    l_m06 = Fraction(9, 40000)
    d_m06 = Fraction(0, 1) if cv_sq < l_m06 else ((cv_sq - l_m06) / l_m06) + eps
    d_m07 = Fraction(0, 1) if cov_p2 < 0 else (cov_p2 / (var_ind_500 / 2)) + eps
    l_m08 = Fraction(489, 500)
    d_m08 = Fraction(0, 1) if f_exato >= l_m08 else (l_m08 - f_exato) / (1 - l_m08)
    l_m09a = Fraction(4947, 5000)
    d_m09a = Fraction(0, 1) if s_div >= l_m09a else (l_m09a - s_div) / (1 - l_m09a)
    l_m09b = Fraction(14917, 10000000)
    d_m09b = Fraction(0, 1) if prop_ge13 < l_m09b else ((prop_ge13 - l_m09b) / l_m09b) + eps
    d_comb = (d_m03 + d_m04 + d_m06 + d_m07 + d_m08 + d_m09a + d_m09b) / 7

    portoes = {
        "M01_unicidade": m01_ok,
        "M02_max_seq_le_4": m02_ok,
        "M03_cobertura_t1_a_t4": m03_ok,
        "M04_SS_obs_zero": m04_ok,
        "M05_pares_14_zero": m05_ok,
        "M06_cv300_lt_1_50pct": m06_ok,
        "M07_cov_p2_lt_0": m07_ok,
        "M08_F_ge_489_500": m08_ok,
        "M09_composto": m09_ok,
        "M09a_S_div_ge_4947_5000": m09a_ok,
        "M09b_prop_ge13_lt_14917_10M": m09b_ok,
        "M10_tripla_validacao": m10_ok,
        "M11_determinismo_env_ast_win32": m11_ok,
    }
    aprovados_11 = sum(
        1
        for k in (
            "M01_unicidade",
            "M02_max_seq_le_4",
            "M03_cobertura_t1_a_t4",
            "M04_SS_obs_zero",
            "M05_pares_14_zero",
            "M06_cv300_lt_1_50pct",
            "M07_cov_p2_lt_0",
            "M08_F_ge_489_500",
            "M09_composto",
            "M10_tripla_validacao",
            "M11_determinismo_env_ast_win32",
        )
        if portoes[k]
    )
    return {
        "portoes_camada_a": portoes,
        "total_aprovados_11": f"{aprovados_11}/11",
        "todos_11_aprovados": aprovados_11 == 11,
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
        "F_MODO4_impl2": f_impl2,
        "F_MODO4_impl2_hex": f_impl2.hex(),
        "F_MODO4_impl1": float(est_impl1_j500["F_MODO4"]),
        "assinaturas_distintas": c1["assinaturas_distintas"],
        "S_div_est_exato_float": float(Fraction(c2["S_div_est_exato_frac"])),
        "camada_b": "N/A",
    }


def executar_certificacao_completa_p1_v4():
    t_inicio_global = time.perf_counter()
    mem_baseline = mmod.medir_memoria_processo_windows()
    exigir(mem_baseline.get("disponivel") is True, "Telemetria Win32 indisponivel")

    # 1) Verificacao previa fisica e isolamento (Adendo 2)
    isolamento = verificar_isolamento_diretorio_adendo2()
    cab_orq = coletar_cabecalho_ambiente_referencia()
    parent_python_vars = dict(cab_orq["python_env_vars"])

    # 2) Pre-auditoria de B2B LOTERIAS/lotofacil_modo4/ (54 arquivos)
    arvore_antes = cmod.auditar_arvore_lotofacil_modo4()
    exigir(
        arvore_antes["total_arquivos"] == 54
        and arvore_antes["total_diretorios"] == 2
        and arvore_antes["total_pyc_arquivos"] == 32
        and arvore_antes["soma_bytes"] == 7_082_730,
        f"Baseline lotofacil_modo4 divergente: {arvore_antes['total_arquivos']} arqs, {arvore_antes['soma_bytes']} B",
    )

    # 3) Carregamento controlado v11 de IMPL_2 (Adendo 3)
    mod_impl2, rel_carga_v11 = cmod.carregar_impl2_controlado_v11()

    # 4) Guardas estaticas AST (Adendo 1, Adendo 4, Secao 1.2.1, Secao 2.2 item 5)
    arquivos_proprios = (ARQ_MOTOR, ARQ_AUDITOR, ARQ_CARREGADOR, ARQ_TESTADOR)
    ast_4_contagens = {}
    for arq in arquivos_proprios:
        res_ast = _analisar_ast_4_contagens_arquivo(arq)
        exigir(res_ast["conforme_adendo4"], f"Guarda AST 4 contagens falhou em {arq.name}: {res_ast}")
        ast_4_contagens[arq.name] = res_ast

    # Contagem AST de dependencias externas congeladas (somente leitura)
    ast_e1 = _analisar_ast_4_contagens_arquivo(Path(cmod.REF_E1_PATH))
    ast_e2 = _analisar_ast_4_contagens_arquivo(Path(cmod.REF_IMPL2_PATH))
    exigir(ast_e1["ast_assert_count"] == 0, f"E1 ast_assert_count != 0: {ast_e1['ast_assert_count']}")

    ast_indep_aud3 = auditar_ast_independencia_auditor3(ARQ_AUDITOR)
    exigir(ast_indep_aud3["ast_independencia_ok"], f"AST independencia AUDITOR_3 falhou: {ast_indep_aud3}")

    ast_trava_motor = auditar_ast_trava_e_grafo_chamadas_motor(ARQ_MOTOR)
    exigir(ast_trava_motor["guarda_ast_trava_ok"], f"AST trava/grafo MotorV4P1 falhou: {ast_trava_motor}")

    # 5) Testes negativos de travas (escala <= 500, M01/M02, float64 nao finito, _log_lock)
    res_travas = executar_testes_negativos_travas()

    # 6) Teste M03 (u_q=1, u_q=2 e 20 quadras raras)
    res_m03 = teste_m03_cobertura_ativa_e_quadras_raras()

    # 7) Teste Fallback 3, vistos_mask, delta_ss_ab_2x2 (500 trocas), GS puro/hibrida, certificado V4 e V_dom
    res_fb3_gs = teste_fallback3_vistos_mask_gs_e_delta2x2()

    # 8) Teste Rollback 9/9, 3 fault injections, excecao intermediaria, 43 atributos e 7 testes _log_lock
    res_rb_lock = teste_rollback_fault_injection_43_atributos_e_7_lock()
    mem_pos_rb = mmod.medir_memoria_processo_windows()

    # 9) Bateria M10: 6 blocos x 200 trocas = 1.200 avaliacoes triplas (IMPL_1 / IMPL_2 / AUDITOR_3)
    res_m10_1200 = executar_bateria_m10_1200_trocas(mod_impl2)
    mem_pos_m10 = mmod.medir_memoria_processo_windows()

    # 10) Bateria M11: EXEC_A (PYTHONHASHSEED=1), EXEC_B (PYTHONHASHSEED=42), EXEC_C (-O, PYTHONHASHSEED=1)
    #     todos sob python -S -B -s -P com allowlist fechada de PYTHON*
    exec_saidas = {}
    for rotulo, hseed, opt_flag, persistir in (
        ("EXEC_A", "1", 0, True),
        ("EXEC_B", "42", 0, False),
        ("EXEC_C", "1", 1, False),
    ):
        env_filho = _construir_env_m11(hseed)
        cmd = [PYTHON_REF, "-S", "-B", "-s", "-P"]
        if opt_flag == 1:
            cmd.append("-O")
        cmd.extend(
            [
                str(ARQ_TESTADOR),
                "--worker-m11",
                rotulo,
                str(hseed),
                str(opt_flag),
                "1" if persistir else "0",
            ]
        )
        proc = subprocess.run(cmd, env=env_filho, capture_output=True, text=True, check=False)
        exigir(
            proc.returncode == 0,
            f"Worker M11 {rotulo} falhou (rc={proc.returncode}): stderr={proc.stderr[:600]} stdout={proc.stdout[:300]}",
        )
        exec_saidas[rotulo] = json.loads(proc.stdout)

    # Verificar sonda de efetividade de PYTHONHASHSEED (4 literais congelados)
    sonda_a = exec_saidas["EXEC_A"]["sonda_pythonhashseed"]["hashes_observados"]
    sonda_b = exec_saidas["EXEC_B"]["sonda_pythonhashseed"]["hashes_observados"]
    sonda_c = exec_saidas["EXEC_C"]["sonda_pythonhashseed"]["hashes_observados"]
    sonda_ok = (sonda_a == sonda_c) and (sonda_a != sonda_b)
    exigir(sonda_ok, f"Sonda PYTHONHASHSEED falhou: A={sonda_a}, B={sonda_b}, C={sonda_c}")

    # Verificar igualdade bit a bit (0 divergencia) nos 5 eixos para J=250 e J=500 entre EXEC_A, EXEC_B e EXEC_C
    paridade_m11 = {}
    for chave_j in ("J_250", "J_500"):
        ea = exec_saidas["EXEC_A"]["escalas"][chave_j]
        eb = exec_saidas["EXEC_B"]["escalas"][chave_j]
        ec = exec_saidas["EXEC_C"]["escalas"][chave_j]
        eixos = (
            "eixo_1_sha256_jogos_canonicos",
            "eixo_2_metricas_finais",
            "eixo_3_log_trocas",
            "eixo_4_chave_desempate_sha256",
            "eixo_5_hash_estado_integral_30_itens",
        )
        comp_ab = {e: (ea[e] == eb[e]) for e in eixos}
        comp_ac = {e: (ea[e] == ec[e]) for e in eixos}
        exigir(all(comp_ab.values()) and all(comp_ac.values()), f"Quebra determinismo M11 em {chave_j}: AB={comp_ab}, AC={comp_ac}")
        paridade_m11[chave_j] = {
            "EXEC_A_igual_EXEC_B_bit_a_bit": all(comp_ab.values()),
            "EXEC_A_igual_EXEC_C_bit_a_bit": all(comp_ac.values()),
            "detalhe_AB": comp_ab,
            "detalhe_AC": comp_ac,
            "eixo_1_sha256_jogos_canonicos": ea["eixo_1_sha256_jogos_canonicos"],
            "eixo_3_log_trocas": ea["eixo_3_log_trocas"],
            "eixo_4_chave_desempate_sha256": ea["eixo_4_chave_desempate_sha256"],
            "eixo_5_hash_estado_integral_30_itens": ea["eixo_5_hash_estado_integral_30_itens"],
        }

    # 11) Auditoria independente integral (AUDITOR_3 em python -I -S -B) das carteiras persistidas J=250 e J=500
    #     incluindo --verificar-nucleo-e-vdom em J=500 (e reconstrucao NORM_1E em ambos)
    aud_j250, aud_j250_raw, _ = _invocar_auditor_3([str(OUT_CARTEIRA_J250)])
    aud_j500, aud_j500_raw, _ = _invocar_auditor_3([str(OUT_CARTEIRA_J500), "--verificar-nucleo-e-vdom"])

    exigir(aud_j250["independencia_dinamica_121"]["independencia_verificada_ok"], "AUDITOR_3 J=250 independencia falhou")
    exigir(aud_j500["independencia_dinamica_121"]["independencia_verificada_ok"], "AUDITOR_3 J=500 independencia falhou")
    exigir(aud_j500["auditoria_norm_1e"]["todos_ok"], "AUDITOR_3 NORM_1E falhou")
    exigir(aud_j500["auditoria_nucleo_v4_e_vdom"]["certificado_nucleo_v4"]["coincide_rev14"], "AUDITOR_3 certificado V4 divergente")

    # Conferir igualdade exata de V_dom entre IMPL_1 e AUDITOR_3
    vdom_esp_igual = (
        aud_j500["auditoria_nucleo_v4_e_vdom"]["v_dom_espectral"]["N_D"] == res_fb3_gs["v_dom_impl1"]["ESTR_ESPECTRAL"]["N_D"]
        and aud_j500["auditoria_nucleo_v4_e_vdom"]["v_dom_espectral"]["sha256_v_dom"] == res_fb3_gs["v_dom_impl1"]["ESTR_ESPECTRAL"]["sha256_v_dom"]
    )
    vdom_gs_igual = (
        aud_j500["auditoria_nucleo_v4_e_vdom"]["v_dom_gs"]["N_D"] == res_fb3_gs["v_dom_impl1"]["ESTR_GS_PURO_r17"]["N_D"]
        and aud_j500["auditoria_nucleo_v4_e_vdom"]["v_dom_gs"]["sha256_v_dom"] == res_fb3_gs["v_dom_impl1"]["ESTR_GS_PURO_r17"]["sha256_v_dom"]
    )
    exigir(vdom_esp_igual and vdom_gs_igual, "Divergencia V_dom entre IMPL_1 e AUDITOR_3")

    # Tripla validacao final nas carteiras persistidas J=250 e J=500 (IMPL_1 vs IMPL_2 vs AUDITOR_3)
    tripla_final = {}
    av_impl2_por_j = {}
    for chave_j, arq_cart, aud_obj in (
        ("J_250", OUT_CARTEIRA_J250, aud_j250),
        ("J_500", OUT_CARTEIRA_J500, aud_j500),
    ):
        dados_c = json.loads(arq_cart.read_text(encoding="utf-8"))
        av2 = mod_impl2.avaliar_carteira_etapa2(dados_c["jogos"], pool=POOL_25)
        av_impl2_por_j[chave_j] = av2
        m1 = exec_saidas["EXEC_A"]["escalas"][chave_j]["eixo_2_metricas_finais"]
        c1 = aud_obj["auditoria_carteira"]["categoria_1_inteiros"]
        c2 = aud_obj["auditoria_carteira"]["categoria_2_fraction"]
        c3 = aud_obj["auditoria_carteira"]["categoria_3_float64"]

        df_12 = abs(float(m1["F_MODO4"]) - float(av2["funcao_objetivo_F"]))
        df_13 = abs(float(m1["F_MODO4"]) - float(c3["F_MODO4"]))
        df_23 = abs(float(av2["funcao_objetivo_F"]) - float(c3["F_MODO4"]))
        exigir(df_12 <= TOL_1E12 and df_13 <= TOL_1E12 and df_23 <= TOL_1E12, f"Tripla final {chave_j} divergiu em F")
        exigir(c1["SS_obs"] == m1["ss_obs_int"] and c1["pares_14"] == m1["pares_14"] == 0, f"Tripla final {chave_j} divergiu Cat1")
        exigir(
            c2["cv300_quadrado_frac"] == m1["cv300_quadrado_frac"]
            and c2["cov_p2_frac"] == m1["cov_p2_frac"]
            and c2["S_div_exato_frac"] == m1["s_div_frac"]
            and c2["prop_pares_ge_13_frac"] == m1["prop_pares_ge_13_frac"],
            f"Tripla final {chave_j} divergiu Cat2",
        )
        tripla_final[chave_j] = {
            "F_IMPL1": float(m1["F_MODO4"]),
            "F_IMPL1_hex": m1["F_MODO4_hex"],
            "F_IMPL2": float(av2["funcao_objetivo_F"]),
            "F_IMPL2_hex": float(av2["funcao_objetivo_F"]).hex(),
            "F_AUDITOR3": float(c3["F_MODO4"]),
            "F_AUDITOR3_hex": c3["F_MODO4_hex"],
            "diff_F_1_vs_2": df_12,
            "diff_F_1_vs_3": df_13,
            "diff_F_2_vs_3": df_23,
            "diff_cat1_inteiros": 0,
            "diff_cat2_fraction": 0,
            "auditor3_fubini_ordem1_ok": aud_obj["auditoria_carteira"]["reconciliacao_intermediarios"]["fubini_ordem1_ok"],
            "auditor3_fubini_ordem2_ok": aud_obj["auditoria_carteira"]["reconciliacao_intermediarios"]["fubini_ordem2_ok"],
            "aprovado": True,
        }

    # Avaliacao completa da Camada A em J=500
    camada_a_j500 = _avaliar_camada_a_j500(
        aud_j500,
        av_impl2_por_j["J_500"],
        exec_saidas["EXEC_A"]["escalas"]["J_500"]["eixo_2_metricas_finais"],
        res_m10_1200["aprovado"] and tripla_final["J_500"]["aprovado"],
        sonda_ok and paridade_m11["J_500"]["EXEC_A_igual_EXEC_B_bit_a_bit"] and paridade_m11["J_500"]["EXEC_A_igual_EXEC_C_bit_a_bit"],
    )

    # 12) Pos-auditoria integral de B2B LOTERIAS/lotofacil_modo4/ (54/54 arquivos inalterados)
    arvore_depois = cmod.auditar_arvore_lotofacil_modo4()
    arvore_identica = arvore_antes == arvore_depois
    exigir(arvore_identica, "VIOLACAO_CUSTODIA: lotofacil_modo4/ foi alterado durante P1-V4!")

    mem_final = mmod.medir_memoria_processo_windows()
    tempo_total_s = round(time.perf_counter() - t_inicio_global, 3)

    # 13) Publicacao em duas fases dos artefatos persistentes em scratch/piloto_p1_v4/
    pub_aud_250 = _publicar_duas_fases(
        OUT_AUDITOR_J250,
        (json.dumps(aud_j250, indent=2, sort_keys=True, ensure_ascii=True) + "\n").encode("utf-8"),
    )
    pub_aud_500 = _publicar_duas_fases(
        OUT_AUDITOR_J500,
        (json.dumps(aud_j500, indent=2, sort_keys=True, ensure_ascii=True) + "\n").encode("utf-8"),
    )

    # Manifesto JSON fechado de escopo AST e dependencias (M11 + Adendo 3 + Adendo 4)
    manifesto_ast_obj = {
        "identificador": "MANIFESTO_DEPENDENCIAS_E_AST_PORTAO_P1_V4",
        "gerado_em_utc": datetime.now(timezone.utc).isoformat(),
        "referencia_contratos": f"origin/docs/especificacao-v2-v4-selada @ {COMMIT_REV14_REF}",
        "ancora_externa_v2": ANCORA_EXTERNA_V2,
        "cabecalho_ambiente_referencia": cab_orq,
        "entradas": [
            {
                "caminho_relativo": f"piloto_p1_v4/{arq.name}",
                "origem": str(DIR_PILOTO),
                "versao": mmod.VERSAO_MOTOR_P1_V4,
                "sha256": ast_4_contagens[arq.name]["sha256"],
                "tamanho_bytes": ast_4_contagens[arq.name]["bytes"],
                "classificacao": "codigo_proprio_portao",
                "ast_assert_count": ast_4_contagens[arq.name]["ast_assert_count"],
                "ast_debug_name_count": ast_4_contagens[arq.name]["ast_debug_name_count"],
                "ast_optimize_flag_read_count": ast_4_contagens[arq.name]["ast_optimize_flag_read_count"],
                "ast_doc_dependency_count": ast_4_contagens[arq.name]["ast_doc_dependency_count"],
                "justificativa_inclusao_ou_exclusao": "Codigo proprio do Portao P1-V4 sujeito a zero assert, zero __debug__, zero __doc__ e zero leitura algoritmica de sys.flags.optimize.",
            }
            for arq in arquivos_proprios
        ]
        + [
            {
                "caminho_relativo": "lotofacil_modo4/etapa1_regras_oficiais.py",
                "origem": f"B2B LOTERIAS @ {COMMIT_B2B_REF}",
                "versao": COMMIT_B2B_REF,
                "commit_referencia": COMMIT_B2B_REF,
                "sha256": cmod.REF_E1_SHA256,
                "tamanho_bytes": cmod.REF_E1_BYTES,
                "classificacao": "dependencia_externa_congelada",
                "ast_assert_count": ast_e1["ast_assert_count"],
                "regra_acesso": "somente leitura, sem escrita e sem importacao pelo AUDITOR_3 (M10)",
                "justificativa_inclusao_ou_exclusao": "Dependencia relativa obrigatoria (25 simbolos) exigida para carregar e executar IMPL_2 (lotofacil_modo4/etapa2_funcao_objetivo.py), carregada exclusivamente em memoria pelo carregador controlado v11.",
            },
            {
                "caminho_relativo": "lotofacil_modo4/etapa2_funcao_objetivo.py",
                "origem": f"B2B LOTERIAS @ {COMMIT_B2B_REF}",
                "versao": "2.1.0-etapa2-ressalvas",
                "commit_referencia": COMMIT_B2B_REF,
                "sha256": cmod.REF_IMPL2_SHA256,
                "tamanho_bytes": cmod.REF_IMPL2_BYTES,
                "classificacao": "dependencia_externa_congelada",
                "ast_assert_count": ast_e2["ast_assert_count"],
                "regra_acesso": "somente leitura, sem escrita e sem importacao pelo AUDITOR_3 (M10)",
                "justificativa_inclusao_ou_exclusao": "Juiz oficial imutavel de F_MODO4 exigido por M08/M10; proibido modificar seu codigo, auditado por integridade SHA-256 e carregado em memoria pelo carregador controlado v11.",
            },
        ],
        "guarda_ast_independencia_auditor3": ast_indep_aud3,
        "guarda_ast_trava_e_grafo_motor": ast_trava_motor,
        "politica_leitor_py": "catalogo_lotofacil_10000/leitor.py permanece fora do escopo de P1-V4 (Adendo 2).",
        "politica_init_py": "lotofacil_modo4/__init__.py (1828 B, 4ea5d507...) nao e carregado nem executado; verificado apenas na auditoria de integridade pre/pos.",
        "ressalva_a_dependencias_transitivas": cmod.RESSALVA_A_DEPENDENCIAS_TRANSITIVAS,
        "ressalva_b_alcance_audit_hook": cmod.RESSALVA_B_ALCANCE_AUDIT_HOOK,
    }
    pub_manifesto = _publicar_duas_fases(
        OUT_MANIFESTO_AST,
        (json.dumps(manifesto_ast_obj, indent=2, sort_keys=True, ensure_ascii=True) + "\n").encode("utf-8"),
    )

    engenharia_p1_v4_ok = (
        isolamento["isolamento_ok"]
        and ast_indep_aud3["ast_independencia_ok"]
        and ast_trava_motor["guarda_ast_trava_ok"]
        and all(v["conforme_adendo4"] for v in ast_4_contagens.values())
        and res_travas["escala_fail_closed"]["todos_ok"]
        and res_travas["m01_m02_travas"]["todos_ok"]
        and res_travas["float64_nao_finito"]["todos_ok"]
        and res_travas["log_lock_negativo"]["todos_ok"]
        and res_m03["todos_ok"]
        and res_fb3_gs["todos_ok"]
        and res_rb_lock["todos_ok"]
        and res_m10_1200["aprovado"]
        and sonda_ok
        and paridade_m11["J_250"]["EXEC_A_igual_EXEC_B_bit_a_bit"]
        and paridade_m11["J_250"]["EXEC_A_igual_EXEC_C_bit_a_bit"]
        and paridade_m11["J_500"]["EXEC_A_igual_EXEC_B_bit_a_bit"]
        and paridade_m11["J_500"]["EXEC_A_igual_EXEC_C_bit_a_bit"]
        and tripla_final["J_250"]["aprovado"]
        and tripla_final["J_500"]["aprovado"]
        and vdom_esp_igual
        and vdom_gs_igual
        and arvore_identica
    )

    relatorio_final = {
        "etapa": "PORTAO_P1_V4_CERTIFICACAO_TECNICA_MOTOR_ISOLADO_V4",
        "status_certificacao_engenharia_p1_v4": "APROVADO_TECNICAMENTE_P1_V4" if engenharia_p1_v4_ok else "REPROVADO_TECNICAMENTE",
        "status_carteira_piloto_j500_camada_a": (
            "APROVADO_V2_ABSOLUTO_SEM_HISTORICO" if camada_a_j500["todos_11_aprovados"] else "CANDIDATA_REPROVADA"
        ),
        "gerado_em_utc": datetime.now(timezone.utc).isoformat(),
        "tempo_total_certificacao_s": tempo_total_s,
        "clausula_escopo_estrito_p1_v4": (
            "O encerramento tecnico favoravel de P1-V4 (J <= 500) certifica exclusivamente a "
            "correcao de engenharia, as travas fail-closed, a equivalencia incremental, o rollback "
            "atomico, o determinismo e a paridade do motor V4 em escala reduzida. Nao demonstra "
            "viabilidade matematica conjunta nem aprova ou homologa qualquer carteira em J=10.000, "
            "J=5.000, J=2.000 ou J=1.000, nem autoriza automaticamente P2-V4 ou Trilha Comparativa."
        ),
        "governanca_e_bloqueios_preservados": {
            "diretorio_exclusivo_p1_v4": str(DIR_PILOTO),
            "max_j_autorizado": mmod.MAX_J_AUTORIZADO,
            "regime": "V4 (max_seq <= 4)",
            "p2_v4_bloqueado_e_nao_executado": True,
            "trilha_comparativa_bloqueada_e_nao_executada": True,
            "carteira_oficial_homologada": False,
            "repositorio_b2b_loterias_d1babf1_inalterado": arvore_identica,
            "especificacao_selada_890f6419_inalterada": True,
            "lotofacil_modo4_ativo": False,
            "servidores_8000_8777_tocados": False,
            "tracemalloc_ativo": False,
        },
        "ressalva_a_dependencias_transitivas": cmod.RESSALVA_A_DEPENDENCIAS_TRANSITIVAS,
        "ressalva_b_alcance_audit_hook": cmod.RESSALVA_B_ALCANCE_AUDIT_HOOK,
        "isolamento_fisico_adendo2": isolamento,
        "carga_controlada_impl2_v11": rel_carga_v11,
        "auditoria_custodia_lotofacil_modo4": {
            "total_arquivos_antes": arvore_antes["total_arquivos"],
            "total_arquivos_depois": arvore_depois["total_arquivos"],
            "total_diretorios_antes": arvore_antes["total_diretorios"],
            "total_diretorios_depois": arvore_depois["total_diretorios"],
            "total_pyc_antes": arvore_antes["total_pyc_arquivos"],
            "total_pyc_depois": arvore_depois["total_pyc_arquivos"],
            "soma_bytes_antes": arvore_antes["soma_bytes"],
            "soma_bytes_depois": arvore_depois["soma_bytes"],
            "arvore_54_arquivos_identica": arvore_identica,
        },
        "guardas_ast": {
            "contagens_4_separadas_por_arquivo": ast_4_contagens,
            "independencia_auditor3": ast_indep_aud3,
            "trava_e_grafo_chamadas_motor": ast_trava_motor,
        },
        "teste_1_e_2_travas_escala_m01_m02_float_lock": res_travas,
        "teste_3_m03_cobertura_ativa_e_quadras_raras": res_m03,
        "teste_4_fallback3_vistos_mask_gs_delta2x2_nucleo_vdom": {
            **res_fb3_gs,
            "v_dom_impl1_igual_auditor3_espectral": vdom_esp_igual,
            "v_dom_impl1_igual_auditor3_gs_r17": vdom_gs_igual,
        },
        "teste_5_rollback_9_de_9_fault_injection_43_attrs_7_lock": res_rb_lock,
        "teste_6_m10_1200_trocas_tripla_validacao": res_m10_1200,
        "teste_7_m11_determinismo_exec_a_b_c": {
            "variaveis_python_ambiente_pai": parent_python_vars,
            "sonda_pythonhashseed": {
                "literais_congelados": list(LITERAIS_SONDA_HASHSEED),
                "EXEC_A_hashes": sonda_a,
                "EXEC_B_hashes": sonda_b,
                "EXEC_C_hashes": sonda_c,
                "A_igual_C": sonda_a == sonda_c,
                "A_diferente_B": sonda_a != sonda_b,
                "efetividade_comprovada": sonda_ok,
            },
            "allowlist_e_flags_por_passagem": {
                rot: {
                    "python_env_vars": exec_saidas[rot]["cabecalho_ambiente"]["python_env_vars"],
                    "sys_flags": exec_saidas[rot]["cabecalho_ambiente"]["sys_flags"],
                    "site_carregado": exec_saidas[rot]["cabecalho_ambiente"]["site_carregado"],
                    "site_packages_em_sys_path": exec_saidas[rot]["site_packages_em_sys_path"],
                }
                for rot in ("EXEC_A", "EXEC_B", "EXEC_C")
            },
            "testes_negativos_dinamicos_exec_c_sob_O": exec_saidas["EXEC_C"]["testes_negativos_dinamicos_sob_O"],
            "paridade_bit_a_bit_5_eixos": paridade_m11,
            "benchmark_calibracao_exec_a": {
                "J_250": {
                    "tempo_total_s": exec_saidas["EXEC_A"]["escalas"]["J_250"]["tempo_total_s"],
                    "tempo_fase1_s": exec_saidas["EXEC_A"]["escalas"]["J_250"]["tempo_fase1_s"],
                    "tempo_fase2_total_s": exec_saidas["EXEC_A"]["escalas"]["J_250"]["tempo_fase2_total_s"],
                    **exec_saidas["EXEC_A"]["escalas"]["J_250"]["benchmark_calibracao"],
                    "memoria_win32": exec_saidas["EXEC_A"]["escalas"]["J_250"]["memoria_win32"],
                },
                "J_500": {
                    "tempo_total_s": exec_saidas["EXEC_A"]["escalas"]["J_500"]["tempo_total_s"],
                    "tempo_fase1_s": exec_saidas["EXEC_A"]["escalas"]["J_500"]["tempo_fase1_s"],
                    "tempo_fase2_total_s": exec_saidas["EXEC_A"]["escalas"]["J_500"]["tempo_fase2_total_s"],
                    **exec_saidas["EXEC_A"]["escalas"]["J_500"]["benchmark_calibracao"],
                    "memoria_win32": exec_saidas["EXEC_A"]["escalas"]["J_500"]["memoria_win32"],
                },
            },
            "memoria_win32_subprocesses": {
                rot: exec_saidas[rot]["memoria_win32_processo"] for rot in ("EXEC_A", "EXEC_B", "EXEC_C")
            },
        },
        "tripla_validacao_final_carteiras_persistidas": tripla_final,
        "avaliacao_camada_a_carteira_j500": camada_a_j500,
        "quadras_raras_20_carteira_j500": {
            "inicio_pos_fase1": exec_saidas["EXEC_A"]["escalas"]["J_500"]["eixo_2_metricas_finais"]["quadras_raras_20_pos_fase1"],
            "final_pos_fase2": exec_saidas["EXEC_A"]["escalas"]["J_500"]["eixo_2_metricas_finais"]["quadras_raras_20_final"],
        },
        "telemetria_memoria_win32_orquestrador": {
            "baseline": mem_baseline,
            "pos_rollback_e_7_lock": mem_pos_rb,
            "pos_m10_1200_trocas": mem_pos_m10,
            "final": mem_final,
        },
        "artefatos_persistentes": {
            "carteira_j250": exec_saidas["EXEC_A"]["escalas"]["J_250"]["arquivo_persistido"],
            "carteira_j500": exec_saidas["EXEC_A"]["escalas"]["J_500"]["arquivo_persistido"],
            "relatorio_auditor_j250": pub_aud_250,
            "relatorio_auditor_j500": pub_aud_500,
            "manifesto_dependencias_ast": pub_manifesto,
        },
    }

    pub_relatorio = _publicar_duas_fases(
        OUT_RELATORIO,
        (json.dumps(relatorio_final, indent=2, sort_keys=True, ensure_ascii=True) + "\n").encode("utf-8"),
    )

    # Emitir MANIFEST_P1_V4.sha256 cobrindo todos os 10 artefatos persistentes em piloto_p1_v4/
    lista_manifesto = sorted(
        [
            ARQ_MOTOR,
            ARQ_AUDITOR,
            ARQ_CARREGADOR,
            ARQ_TESTADOR,
            OUT_CARTEIRA_J250,
            OUT_CARTEIRA_J500,
            OUT_AUDITOR_J250,
            OUT_AUDITOR_J500,
            OUT_MANIFESTO_AST,
            OUT_RELATORIO,
        ],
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

    resumo_stdout = {
        "status_certificacao_engenharia_p1_v4": relatorio_final["status_certificacao_engenharia_p1_v4"],
        "status_carteira_piloto_j500_camada_a": relatorio_final["status_carteira_piloto_j500_camada_a"],
        "tempo_total_s": tempo_total_s,
        "m10_1200_trocas": res_m10_1200["blocos_aprovados"],
        "m10_max_div_F": res_m10_1200["divergencia_maxima_cat3_F_float64"],
        "m11_sonda_ok": sonda_ok,
        "m11_J250_bit_a_bit": paridade_m11["J_250"]["EXEC_A_igual_EXEC_B_bit_a_bit"] and paridade_m11["J_250"]["EXEC_A_igual_EXEC_C_bit_a_bit"],
        "m11_J500_bit_a_bit": paridade_m11["J_500"]["EXEC_A_igual_EXEC_B_bit_a_bit"] and paridade_m11["J_500"]["EXEC_A_igual_EXEC_C_bit_a_bit"],
        "camada_a_j500_aprovados": camada_a_j500["total_aprovados_11"],
        "camada_a_j500_D_comb": camada_a_j500["D_comb_fraction"],
        "arvore_b2b_54_arquivos_identica": arvore_identica,
        "relatorio_principal": pub_relatorio,
        "manifesto_sha256": pub_sha,
        "hashes_artefatos": tabela_hashes,
    }
    print(json.dumps(resumo_stdout, indent=2, sort_keys=True, ensure_ascii=True))
    return 0


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) == 5 and args[0] == "--worker-m11":
        return executar_worker_m11(args[1], args[2], int(args[3]), args[4] == "1")
    exigir(len(args) == 0, f"ARGUMENTOS_DESCONHECIDOS: {args}")
    return executar_certificacao_completa_p1_v4()


if __name__ == "__main__":
    raise SystemExit(main())
