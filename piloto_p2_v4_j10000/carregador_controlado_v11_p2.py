# -*- coding: utf-8 -*-
"""
CARREGADOR CONTROLADO EM MEMORIA V11 PARA IMPL_2 (ADENDO 3 - PORTAO P2-V4)
==========================================================================
Modulo fisicamente independente em scratch\\piloto_p2_v4_j10000\\ (zero imports de P1-V4):
  - Validacao criptografica previa de python.exe, Lib\\typing.py, E1 e IMPL_2 antes de compile/exec;
  - Compilacao e execucao em memoria diretamente dos mesmos objetos bytes validados;
  - Pacote sintetico lotofacil_modo4 com __path__=[] e sem insercao de B2B LOTERIAS em sys.path;
  - Ausencia comprovada de execucao de __init__.py;
  - sys.addaudithook fail-closed contra escrita/subprocesso/rede (mascara 0x034B), prova positiva
    de compile e comprovacao de zero reaberturas dos arquivos controlados na etapa de carga;
  - Conferencia somente leitura da arvore lotofacil_modo4 (54 arquivos) e de MANIFEST_P1_V4.sha256;
  - Preservacao expressa das Ressalvas R-A e R-B.
"""

import hashlib
import os
import sys
import sysconfig
import types

REF_EXECUTABLE_REALPATH = r"C:\Users\Luis Brun\AppData\Local\Programs\Python\Python312\python.exe"
REF_EXECUTABLE_BYTES = 104952
REF_EXECUTABLE_SHA256 = "4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a"

REF_TYPING_BYTES = 122330
REF_TYPING_SHA256 = "26506916777c5fb375f98d13824895adb110565a12a9674c03cb596332e13c43"

REPO_B2B_ROOT = r"C:\Users\Luis Brun\Desktop\GitHub\B2B LOTERIAS"
DIR_LOTOFACIL_MODO4 = os.path.join(REPO_B2B_ROOT, "lotofacil_modo4")

REF_E1_PATH = os.path.join(DIR_LOTOFACIL_MODO4, "etapa1_regras_oficiais.py")
REF_E1_BYTES = 30198
REF_E1_SHA256 = "09bc206ca1b35372f59d522a4653931f2d2cc637ca8880eeff149dc4e3ad06af"

REF_IMPL2_PATH = os.path.join(DIR_LOTOFACIL_MODO4, "etapa2_funcao_objetivo.py")
REF_IMPL2_BYTES = 66585
REF_IMPL2_SHA256 = "bbdab3bc7efb25602cc118c6998e37eab1cc4e4d03d62210926ae2a908db484e"

REF_INIT_PATH = os.path.join(DIR_LOTOFACIL_MODO4, "__init__.py")
REF_INIT_BYTES = 1828
REF_INIT_SHA256 = "4ea5d507cdc437af1fe93a4a6e83eee0b8d63edc5f6aefadcacb03aab0a4c664"

DIR_PILOTO_P1_REF = r"C:\Users\Luis Brun\.gemini\antigravity\scratch\piloto_p1_v4"
REF_MANIFEST_P1_FILENAME = "MANIFEST_P1_V4.sha256"
REF_MANIFEST_P1_BYTES = 966
REF_MANIFEST_P1_SHA256 = "54b8ceba61b16f8b903908fe1bb38bb8de563a57bfcb5bc419a470f004334d50"

RESSALVA_A_DEPENDENCIAS_TRANSITIVAS = (
    "A vinculacao criptografica direta cobre exclusivamente Lib\\typing.py, E1 e IMPL_2. "
    "Os demais modulos transitivos carregados durante a execucao continuam sujeitos aos loaders "
    "padrao do CPython 3.12.10; a classificacao integral de sys.modules nao equivale a validacao "
    "criptografica de todos os arquivos transitivos."
)

RESSALVA_B_ALCANCE_AUDIT_HOOK = (
    "O sys.addaudithook e o registro de opens benignos comprovam a ausencia de reaberturas dos "
    "arquivos controlados na etapa de carga dentro dos eventos auditados pelo CPython, mas nao "
    "demonstram ausencia de escritas transitorias nem bloqueiam operacoes nativas fora dos eventos "
    "interceptados."
)

_EVENTOS_BLOQUEADOS_LITERAIS = frozenset(
    {
        "http.client.connect",
        "os.chflags",
        "os.chmod",
        "os.chown",
        "os.ftruncate",
        "os.lchflags",
        "os.link",
        "os.makedirs",
        "os.mkdir",
        "os.popen",
        "os.posix_spawn",
        "os.putenv",
        "os.remove",
        "os.rename",
        "os.replace",
        "os.rmdir",
        "os.startfile",
        "os.symlink",
        "os.system",
        "os.truncate",
        "os.unlink",
        "socket.connect",
        "subprocess.Popen",
        "urllib.Request",
    }
)


def _exigir(cond, msg):
    if not cond:
        raise RuntimeError(f"CARREGADOR_V11_P2_FALHA: {msg}")


def _sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _ler_e_validar_arquivo(caminho, bytes_esp, sha_esp, rotulo):
    real = os.path.realpath(caminho)
    _exigir(os.path.isfile(real), f"{rotulo}_AUSENTE: {real}")
    st = os.stat(real)
    with open(real, "rb") as fh:
        raw = fh.read()
    sha = _sha256_bytes(raw)
    _exigir(len(raw) == bytes_esp and st.st_size == bytes_esp, f"{rotulo}_BYTES_DIVERGENTES: {len(raw)} != {bytes_esp}")
    _exigir(sha == sha_esp, f"{rotulo}_SHA256_DIVERGENTE: {sha} != {sha_esp}")
    return raw, real, st.st_size, st.st_mtime_ns, sha


def auditar_arvore_lotofacil_modo4():
    """Inventario somente leitura de B2B LOTERIAS/lotofacil_modo4/ (54 arquivos esperados)."""
    raiz = os.path.realpath(DIR_LOTOFACIL_MODO4)
    _exigir(os.path.isdir(raiz), f"ARVORE_LOTOFACIL_MODO4_AUSENTE: {raiz}")
    diretorios = []
    arquivos = {}
    pyc_arquivos = []
    pycache_dirs = []
    soma_bytes = 0
    for dirpath, dirnames, filenames in os.walk(raiz):
        dirnames.sort()
        filenames.sort()
        for dn in dirnames:
            rel_d = os.path.relpath(os.path.join(dirpath, dn), raiz).replace("\\", "/")
            diretorios.append(rel_d)
            if dn == "__pycache__":
                pycache_dirs.append(rel_d)
        for fn in filenames:
            full = os.path.join(dirpath, fn)
            rel_f = os.path.relpath(full, raiz).replace("\\", "/")
            st = os.stat(full)
            with open(full, "rb") as fh:
                raw = fh.read()
            soma_bytes += len(raw)
            if fn.endswith(".pyc"):
                pyc_arquivos.append(rel_f)
            arquivos[rel_f] = {
                "tamanho_bytes": len(raw),
                "mtime_ns": int(st.st_mtime_ns),
                "sha256": _sha256_bytes(raw),
            }
    return {
        "raiz": raiz,
        "total_diretorios": len(diretorios),
        "total_arquivos": len(arquivos),
        "total_pycache_dirs": len(pycache_dirs),
        "total_pyc_arquivos": len(pyc_arquivos),
        "soma_bytes": soma_bytes,
        "diretorios": sorted(diretorios),
        "pycache_dirs": sorted(pycache_dirs),
        "pyc_arquivos": sorted(pyc_arquivos),
        "arquivos": arquivos,
    }


def validar_custodia_p1_v4():
    """Valida integralmente MANIFEST_P1_V4.sha256 (10/10 entradas + hash do manifesto + 11 arquivos)."""
    raiz = os.path.realpath(DIR_PILOTO_P1_REF)
    _exigir(os.path.isdir(raiz), f"DIR_PILOTO_P1_AUSENTE: {raiz}")
    mf_path = os.path.join(raiz, REF_MANIFEST_P1_FILENAME)
    raw_mf, real_mf, sz_mf, mt_mf, sha_mf = _ler_e_validar_arquivo(
        mf_path, REF_MANIFEST_P1_BYTES, REF_MANIFEST_P1_SHA256, "MANIFEST_P1_V4"
    )
    entradas_validadas = {}
    linhas = [ln.strip() for ln in raw_mf.decode("utf-8").splitlines() if ln.strip()]
    _exigir(len(linhas) == 10, f"MANIFEST_P1_V4_QTD_LINHAS_INESPERADA: {len(linhas)}")
    for ln in linhas:
        partes = ln.split("  ")
        _exigir(len(partes) == 2, f"MANIFEST_P1_V4_FORMATO_INVALIDO: {ln}")
        sha_esp, nome_arq = partes
        alvo = os.path.realpath(os.path.join(raiz, nome_arq))
        _exigir(
            os.path.commonpath([os.path.normcase(alvo), os.path.normcase(raiz)]) == os.path.normcase(raiz),
            f"MANIFEST_P1_V4_FORA_DIRETORIO: {nome_arq}",
        )
        _exigir(os.path.isfile(alvo), f"MANIFEST_P1_V4_ARQUIVO_AUSENTE: {nome_arq}")
        st = os.stat(alvo)
        with open(alvo, "rb") as fh:
            raw_a = fh.read()
        sha_obs = _sha256_bytes(raw_a)
        _exigir(sha_obs == sha_esp, f"MANIFEST_P1_V4_HASH_DIVERGENTE em {nome_arq}: {sha_obs} != {sha_esp}")
        entradas_validadas[nome_arq] = {
            "bytes": len(raw_a),
            "mtime_ns": int(st.st_mtime_ns),
            "sha256": sha_obs,
        }
    itens_dir = sorted(os.listdir(raiz))
    esperados = sorted(list(entradas_validadas.keys()) + [REF_MANIFEST_P1_FILENAME])
    _exigir(itens_dir == esperados, f"DIR_PILOTO_P1_ARQUIVOS_INESPERADOS: {itens_dir}")
    return {
        "raiz": raiz,
        "manifest_realpath": real_mf,
        "manifest_bytes": sz_mf,
        "manifest_mtime_ns": int(mt_mf),
        "manifest_sha256": sha_mf,
        "total_entradas_manifesto": len(entradas_validadas),
        "total_arquivos_diretorio": len(itens_dir),
        "todos_ok": True,
        "entradas": entradas_validadas,
    }


def carregar_impl2_controlado_v11():
    """
    Carrega Lib\\typing.py, E1 e IMPL_2 em memoria a partir dos mesmos objetos bytes
    previamente validados por SHA-256, sob audit hook ativo durante a carga.
    Retorna (mod_impl2, relatorio_evidencia_v11).
    """
    _exigir("lotofacil_modo4" not in sys.modules, "LOTOFACIL_MODO4_JA_CARREGADO_ANTES_CARGA_V11")
    _exigir("lotofacil_modo4.etapa1_regras_oficiais" not in sys.modules, "E1_JA_CARREGADO_ANTES_CARGA_V11")
    _exigir("lotofacil_modo4.etapa2_funcao_objetivo" not in sys.modules, "IMPL2_JA_CARREGADO_ANTES_CARGA_V11")

    real_exe = os.path.realpath(sys.executable)
    _exigir(
        os.path.normcase(real_exe) == os.path.normcase(os.path.realpath(REF_EXECUTABLE_REALPATH)),
        f"EXECUTAVEL_DIVERGENTE: {real_exe}",
    )
    raw_exe, _, sz_exe, mt_exe, sha_exe = _ler_e_validar_arquivo(
        real_exe, REF_EXECUTABLE_BYTES, REF_EXECUTABLE_SHA256, "PYTHON_EXE"
    )
    del raw_exe

    dir_stdlib = os.path.realpath(sysconfig.get_paths()["stdlib"])
    typing_path = os.path.realpath(os.path.join(dir_stdlib, "typing.py"))
    _exigir(
        os.path.commonpath([os.path.normcase(typing_path), os.path.normcase(dir_stdlib)]) == os.path.normcase(dir_stdlib),
        "TYPING_FORA_STDLIB",
    )

    typing_ja_presente = "typing" in sys.modules
    raw_bytes_typing, real_typing, sz_typing, mt_typing, sha_typing = _ler_e_validar_arquivo(
        typing_path, REF_TYPING_BYTES, REF_TYPING_SHA256, "LIB_TYPING_PY"
    )
    raw_bytes_e1, real_e1, sz_e1, mt_e1, sha_e1 = _ler_e_validar_arquivo(
        REF_E1_PATH, REF_E1_BYTES, REF_E1_SHA256, "E1"
    )
    raw_bytes_e2, real_e2, sz_e2, mt_e2, sha_e2 = _ler_e_validar_arquivo(
        REF_IMPL2_PATH, REF_IMPL2_BYTES, REF_IMPL2_SHA256, "IMPL_2"
    )
    raw_init, real_init, sz_init, mt_init, sha_init = _ler_e_validar_arquivo(
        REF_INIT_PATH, REF_INIT_BYTES, REF_INIT_SHA256, "INIT_PY"
    )
    del raw_init

    repo_norm = os.path.normcase(os.path.realpath(REPO_B2B_ROOT))
    p1_norm = os.path.normcase(os.path.realpath(DIR_PILOTO_P1_REF))
    for p in sys.path:
        if not p:
            continue
        try:
            pn = os.path.normcase(os.path.realpath(p))
            if os.path.commonpath([pn, repo_norm]) == repo_norm:
                raise RuntimeError(f"REPO_B2B_PRESENTE_EM_SYS_PATH: {p}")
            if os.path.commonpath([pn, p1_norm]) == p1_norm:
                raise RuntimeError(f"PILOTO_P1_PRESENTE_EM_SYS_PATH: {p}")
        except ValueError:
            pass

    const_o = {
        "O_WRONLY": int(os.O_WRONLY),
        "O_RDWR": int(os.O_RDWR),
        "O_APPEND": int(os.O_APPEND),
        "O_CREAT": int(os.O_CREAT),
        "O_TRUNC": int(os.O_TRUNC),
        "O_TEMPORARY": int(os.O_TEMPORARY),
    }
    write_flags_mask = (
        const_o["O_WRONLY"]
        | const_o["O_RDWR"]
        | const_o["O_APPEND"]
        | const_o["O_CREAT"]
        | const_o["O_TRUNC"]
        | const_o["O_TEMPORARY"]
    )
    _exigir(write_flags_mask == 0x034B, f"MASCARA_OS_O_DIVERGENTE: {hex(write_flags_mask)}")

    estado_hook = {
        "ativo": True,
        "eventos_compile": [],
        "eventos_open_etapa_carga": [],
        "eventos_bloqueados": [],
    }
    alvos_norm = {
        os.path.normcase(real_typing),
        os.path.normcase(real_e1),
        os.path.normcase(real_e2),
        os.path.normcase(real_init),
    }

    def _audit_hook(event, args):
        if not estado_hook["ativo"]:
            return
        if event == "compile":
            fname = str(args[1]) if len(args) >= 2 else ""
            estado_hook["eventos_compile"].append(fname)
            return
        if event == "open":
            if len(args) != 3:
                estado_hook["eventos_bloqueados"].append({"event": event, "motivo": "OPEN_ARIDADE_INVALIDA"})
                raise RuntimeError("AUDIT_HOOK_BLOQUEADO: OPEN_ARIDADE_INVALIDA")
            path_arg, mode, flags = args
            if mode is not None and type(mode) is not str:
                estado_hook["eventos_bloqueados"].append({"event": event, "motivo": "OPEN_MODE_TIPO_INVALIDO"})
                raise RuntimeError("AUDIT_HOOK_BLOQUEADO: OPEN_MODE_TIPO_INVALIDO")
            if flags is not None and (type(flags) is not int or flags < 0):
                estado_hook["eventos_bloqueados"].append({"event": event, "motivo": "OPEN_FLAGS_TIPO_INVALIDO"})
                raise RuntimeError("AUDIT_HOOK_BLOQUEADO: OPEN_FLAGS_TIPO_INVALIDO")
            if mode is None and flags is None:
                estado_hook["eventos_bloqueados"].append({"event": event, "motivo": "OPEN_ARGUMENTOS_INSUFICIENTES"})
                raise RuntimeError("AUDIT_HOOK_BLOQUEADO: OPEN_ARGUMENTOS_INSUFICIENTES")
            if mode is not None and any(ch in mode for ch in ("w", "a", "x", "+")):
                estado_hook["eventos_bloqueados"].append({"event": event, "motivo": f"OPEN_MODO_ESCRITA:{mode}"})
                raise RuntimeError(f"AUDIT_HOOK_BLOQUEADO: OPEN_MODO_ESCRITA:{mode}")
            if flags is not None and (flags & write_flags_mask) != 0:
                estado_hook["eventos_bloqueados"].append({"event": event, "motivo": f"OPEN_FLAGS_ESCRITA:{flags}"})
                raise RuntimeError(f"AUDIT_HOOK_BLOQUEADO: OPEN_FLAGS_ESCRITA:{flags}")
            p_str = str(path_arg)
            estado_hook["eventos_open_etapa_carga"].append({"path": p_str, "mode": mode, "flags": flags})
            return
        if event in _EVENTOS_BLOQUEADOS_LITERAIS or event.startswith("shutil."):
            estado_hook["eventos_bloqueados"].append({"event": event, "motivo": "EVENTO_PROIBIDO"})
            raise RuntimeError(f"AUDIT_HOOK_BLOQUEADO: {event}")

    sys.addaudithook(_audit_hook)

    try:
        if not typing_ja_presente:
            code_typing = compile(raw_bytes_typing, real_typing, "exec")
            _exigir(real_typing in estado_hook["eventos_compile"], "HOOK_NAO_CONFIRMOU_COMPILE_TYPING")
            mod_typing = types.ModuleType("typing")
            mod_typing.__file__ = real_typing
            mod_typing.__package__ = ""
            sys.modules["typing"] = mod_typing
            exec(code_typing, mod_typing.__dict__)

        pkg = types.ModuleType("lotofacil_modo4")
        pkg.__path__ = []
        pkg.__package__ = "lotofacil_modo4"
        sys.modules["lotofacil_modo4"] = pkg

        code_e1 = compile(raw_bytes_e1, real_e1, "exec")
        _exigir(real_e1 in estado_hook["eventos_compile"], "HOOK_NAO_CONFIRMOU_COMPILE_E1")
        mod_e1 = types.ModuleType("lotofacil_modo4.etapa1_regras_oficiais")
        mod_e1.__file__ = real_e1
        mod_e1.__package__ = "lotofacil_modo4"
        sys.modules["lotofacil_modo4.etapa1_regras_oficiais"] = mod_e1
        exec(code_e1, mod_e1.__dict__)

        code_e2 = compile(raw_bytes_e2, real_e2, "exec")
        _exigir(real_e2 in estado_hook["eventos_compile"], "HOOK_NAO_CONFIRMOU_COMPILE_IMPL2")
        mod_e2 = types.ModuleType("lotofacil_modo4.etapa2_funcao_objetivo")
        mod_e2.__file__ = real_e2
        mod_e2.__package__ = "lotofacil_modo4"
        sys.modules["lotofacil_modo4.etapa2_funcao_objetivo"] = mod_e2
        exec(code_e2, mod_e2.__dict__)
    finally:
        estado_hook["ativo"] = False

    reaberturas = []
    for ev in estado_hook["eventos_open_etapa_carga"]:
        try:
            p_norm = os.path.normcase(os.path.realpath(ev["path"]))
        except Exception:
            p_norm = ""
        if p_norm in alvos_norm:
            reaberturas.append(ev)
    _exigir(len(reaberturas) == 0, f"REABERTURA_ARQUIVO_CONTROLADO_DETECTADA: {reaberturas}")
    _exigir(len(estado_hook["eventos_bloqueados"]) == 0, f"EVENTOS_BLOQUEADOS_NA_CARGA: {estado_hook['eventos_bloqueados']}")

    _exigir(_sha256_bytes(raw_bytes_typing) == REF_TYPING_SHA256, "HASH_MEMORIA_TYPING_ALTERADO")
    _exigir(_sha256_bytes(raw_bytes_e1) == REF_E1_SHA256, "HASH_MEMORIA_E1_ALTERADO")
    _exigir(_sha256_bytes(raw_bytes_e2) == REF_IMPL2_SHA256, "HASH_MEMORIA_IMPL2_ALTERADO")
    _ler_e_validar_arquivo(real_typing, REF_TYPING_BYTES, REF_TYPING_SHA256, "POS_TYPING")
    _ler_e_validar_arquivo(real_e1, REF_E1_BYTES, REF_E1_SHA256, "POS_E1")
    _ler_e_validar_arquivo(real_e2, REF_IMPL2_BYTES, REF_IMPL2_SHA256, "POS_IMPL2")
    _ler_e_validar_arquivo(real_init, REF_INIT_BYTES, REF_INIT_SHA256, "POS_INIT")

    os_path_ok = ("os.path" in sys.modules) and ("ntpath" in sys.modules) and (sys.modules["os.path"] is sys.modules["ntpath"])
    typing_io_presente = "typing.io" in sys.modules
    typing_re_presente = "typing.re" in sys.modules

    relatorio = {
        "protocolo": "CARGA_CONTROLADA_EM_MEMORIA_V11_ADENDO3",
        "denominacao_formal": "Carga controlada em memoria de typing, E1 e IMPL_2 a partir de bytes pre-validados, com pacote sintetico e sem execucao de __init__.py",
        "typing_carregado_manualmente_dos_bytes": not typing_ja_presente,
        "init_py_executado": False,
        "versao_modelo_impl2": mod_e2.VERSAO_MODELO_OBJETIVO_ETAPA2,
        "identidades_validadas": {
            "python_exe": {"realpath": real_exe, "bytes": sz_exe, "mtime_ns": mt_exe, "sha256": sha_exe},
            "lib_typing_py": {"realpath": real_typing, "bytes": sz_typing, "mtime_ns": mt_typing, "sha256": sha_typing},
            "etapa1_regras_oficiais": {"realpath": real_e1, "bytes": sz_e1, "mtime_ns": mt_e1, "sha256": sha_e1},
            "etapa2_funcao_objetivo": {"realpath": real_e2, "bytes": sz_e2, "mtime_ns": mt_e2, "sha256": sha_e2},
            "init_py_nao_executado": {"realpath": real_init, "bytes": sz_init, "mtime_ns": mt_init, "sha256": sha_init},
        },
        "audit_hook": {
            "write_flags_mask_hex": hex(write_flags_mask),
            "eventos_compile_confirmados": list(estado_hook["eventos_compile"]),
            "total_eventos_open_etapa_carga": len(estado_hook["eventos_open_etapa_carga"]),
            "reaberturas_arquivos_controlados": reaberturas,
            "total_eventos_bloqueados": len(estado_hook["eventos_bloqueados"]),
        },
        "verificacao_entradas_especiais": {
            "os_path_is_ntpath": os_path_ok,
            "typing_io_presente": typing_io_presente,
            "typing_re_presente": typing_re_presente,
        },
        "ressalva_a_dependencias_transitivas": RESSALVA_A_DEPENDENCIAS_TRANSITIVAS,
        "ressalva_b_alcance_audit_hook": RESSALVA_B_ALCANCE_AUDIT_HOOK,
    }
    return mod_e2, relatorio
