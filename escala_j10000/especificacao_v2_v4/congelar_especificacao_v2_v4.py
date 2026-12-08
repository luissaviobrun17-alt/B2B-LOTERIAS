# -*- coding: utf-8 -*-
"""
SELAGEM DOCUMENTAL COM VERIFICACAO DE INTEGRIDADE INTERNA
ESPECIFICACAO CONTROLADA V2 (V4, max_seq <= 4) MULTI-ESCALA
===========================================================
Escopo estritamente restrito a scratch/escala_j10000/:
  - `--emitir-selagem`: emite uma unica vez na raiz canonica derivada de
    `Path(__file__).resolve().parent.parent` os manifestos
    `especificacao_v2_v4/ESPECIFICACAO_CONGELADA_V2_V4.json` e
    `especificacao_v2_v4/ESPECIFICACAO_CONGELADA_V2_V4.sha256`, proibindo
    sobrescrita de selagem existente ou estado parcial;
  - `--verificar [--raiz <dir>] [--ancora-sha256 <64-hex>]`: modo estritamente
    somente leitura que valida integralmente hashes SHA-256, tamanhos,
    inventario fechado (26 obrigatorios + 0..2 caches historicos opcionais),
    AST zero-assert (4 scripts), imports fechados stdlib, referencia historica
    V1 (7/7, nao validacao de V4), NORM_1E, certificado V4^(<=128), flags de
    governanca e opcionalmente a ancora externa de confianca;
  - Sem execucao de P1-V4, P2-V4 ou Trilha Comparativa, sem geracao de
    carteiras e sem alteracao nos 23 arquivos pre-existentes, repositorio
    d1babf1, GitHub ou API local.
"""
from __future__ import annotations

import ast
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

IDENTIFICADOR_V2 = "ESPECIFICACAO_CONGELADA_LOTOFACIL_MODO4_V2_V4_REV14"
STATUS_V2 = "ESPECIFICACAO_V2_V4_SELADA_DOCUMENTALMENTE_PORTOES_BLOQUEADOS"
QUALIFICACAO_SELAGEM = "SELAGEM_DOCUMENTAL_COM_VERIFICACAO_DE_INTEGRIDADE_INTERNA"

REL_OUT_JSON = "especificacao_v2_v4/ESPECIFICACAO_CONGELADA_V2_V4.json"
REL_OUT_SHA = "especificacao_v2_v4/ESPECIFICACAO_CONGELADA_V2_V4.sha256"
REL_VERIFICADOR = "especificacao_v2_v4/congelar_especificacao_v2_v4.py"
REL_TMP_JSON = "especificacao_v2_v4/.ESPECIFICACAO_CONGELADA_V2_V4.json.tmp"
REL_TMP_SHA = "especificacao_v2_v4/.ESPECIFICACAO_CONGELADA_V2_V4.sha256.tmp"

REL_SPEC_V2 = "especificacao_v2_v4/MINUTA_ESPECIFICACAO_V2_V4_MULTIESCALA.md"
REL_CONTRATOS = "especificacao_v2_v4/MINUTA_CONTRATOS_P1_V4_E_P2_V4.md"
REL_DOSSIE_V4 = "estudo_v4/DOSSIE_ESTUDO_IMPACTO_V4.md"
REL_V1_SHA = "ESPECIFICACAO_CONGELADA_PORTOES_J10000.sha256"

HASH_ESPERADO_SPEC_V2_REV14 = "0358cb908d64137dd8c5f84979fe4511e1a44a8ad37d053318ccb2001c922426"
HASH_ESPERADO_CONTRATOS_REV14 = "b86a143ba2049ca98f196d960fc1ed070b9fa7850e7e714637f6de29cc1d5fc7"
HASH_ESPERADO_DOSSIE_V4_REV4 = "112ccf571d0e16fb7a45201b07ca7bc4160a7f72d2fb278a5de83d0fce35f41e"

NORM_1E_EXPECTED_BYTES = 1395
NORM_1E_EXPECTED_SHA256 = "d892cfecd3eec19179d907bebda7d273cfbbb7547c3176d1d47da723a9bf458f"
CERT_NUCLEO_V4_EXPECTED_SHA256 = "f3e75783e43574c27cc395732a6f7310ef53716bc1609ebfbe0f0a2be5bf4200"

DOCUMENTOS_PRINCIPAIS_V2: Tuple[Tuple[str, str], ...] = (
    (
        REL_SPEC_V2,
        "Especificacao Controlada V2 (V4, max_seq <= 4) Multi-Escala, Revisao 14",
    ),
    (
        REL_CONTRATOS,
        "Contratos dos Portoes Futuros P1-V4, P2-V4 e Trilha Comparativa V4, Revisao 14",
    ),
    (
        REL_DOSSIE_V4,
        "Dossie do Estudo de Impacto V4 (max_seq <= 4), Revisao 4 imutavel",
    ),
)

ARTEFATOS_TECNICOS_V4_E_HISTORICO: Tuple[Tuple[str, str], ...] = (
    (
        "especificacao_v2_v4/extrair_referencia_historica_d1babf1.py",
        "Extrator somente leitura da referencia historica oficial d1babf1",
    ),
    (
        "especificacao_v2_v4/referencia_historica_d1babf1.json",
        "Referencia historica integral sem arredondamento extraida de d1babf1",
    ),
    (
        "estudo_v4/estudo_impacto_v4_j10000.py",
        "Script do estudo de impacto combinatorio V4 (max_seq <= 4)",
    ),
    (
        "estudo_v4/resultado_estudo_impacto_v4.json",
        "Resultados numericos e combinatorios exatos do estudo V4",
    ),
)

VERIFICADOR_SELAGEM_V2: Tuple[Tuple[str, str], ...] = (
    (
        REL_VERIFICADOR,
        "Emissor e verificador somente leitura da selagem documental V2 (0 ast.Assert)",
    ),
)

REFERENCIA_V1_SELAGEM: Tuple[Tuple[str, str], ...] = (
    (
        "ESPECIFICACAO_CONGELADA_PORTOES_J10000.json",
        "Manifesto historico congelado V1 (max_seq <= 6; referencia historica, nao validacao V4)",
    ),
    (
        REL_V1_SHA,
        "Manifesto SHA-256 historico V1 cobrindo 7 arquivos (referencia historica, nao validacao V4)",
    ),
    (
        "DOSSIE_REVISAO_MATEMATICA_J10000.md",
        "Dossie matematico historico V1 (referencia historica, nao validacao V4)",
    ),
    (
        "revisao_matematica_j10000.py",
        "Script de revisao matematica historico V1 (referencia historica, nao validacao V4)",
    ),
    (
        "resultado_revisao_matematica_j10000.json",
        "Resultado da revisao matematica historica V1 (referencia historica, nao validacao V4)",
    ),
    (
        "auditoria_consistencia_j10000.py",
        "Script de auditoria de consistencia historico V1 (referencia historica, nao validacao V4)",
    ),
    (
        "relatorio_auditoria_consistencia_j10000.json",
        "Relatorio de auditoria de consistencia historico V1 (referencia historica, nao validacao V4)",
    ),
    (
        "congelar_especificacao_j10000.py",
        "Verificador historico da selagem V1 (referencia historica, nao validacao V4)",
    ),
)

REFERENCIA_P1_E_HISTORICO_V1: Tuple[Tuple[str, str], ...] = (
    (
        "piloto_j10000/motor_ciclo2_j10000.py",
        "Motor historico do piloto P1 sob V1 (referencia historica, nao validacao V4)",
    ),
    (
        "piloto_j10000/testar_portao_p1_j10000.py",
        "Bateria historica do portao P1 sob V1 (referencia historica, nao validacao V4)",
    ),
    (
        "piloto_j10000/relatorio_portao_p1_j10000.json",
        "Relatorio historico do portao P1 sob V1 (referencia historica, nao validacao V4)",
    ),
    (
        "CONTRATO_ENCERRAMENTO_P1_E_PORTAO_P2.md",
        "Contrato historico de encerramento P1/P2 sob V1 (referencia historica, nao validacao V4)",
    ),
    (
        "PROPOSTA_TECNICA_PILOTO_J10000.md",
        "Proposta tecnica historica inicial J=10.000 (referencia historica, nao validacao V4)",
    ),
    (
        "CHECKPOINT_RETOMADA_J10000.md",
        "Checkpoint historico de retomada J=10.000 (referencia historica, nao validacao V4)",
    ),
    (
        "estudo_pre_execucao_j10000.py",
        "Script historico do estudo pre-execucao V1 (referencia historica, nao validacao V4)",
    ),
    (
        "resultado_estudo_pre_execucao_j10000.json",
        "Resultado historico do estudo pre-execucao V1 (referencia historica, nao validacao V4)",
    ),
)

ALLOWED_OPTIONAL_FILES: Tuple[str, ...] = (
    "piloto_j10000/__pycache__/motor_ciclo2_j10000.cpython-312.opt-1.pyc",
    "piloto_j10000/__pycache__/motor_ciclo2_j10000.cpython-312.pyc",
)

SCRIPTS_ZERO_ASSERT: Tuple[str, ...] = (
    REL_VERIFICADOR,
    "congelar_especificacao_j10000.py",
    "revisao_matematica_j10000.py",
    "auditoria_consistencia_j10000.py",
)

IMPORTS_STDLIB_PERMITIDOS: Set[str] = {
    "__future__",
    "ast",
    "datetime",
    "hashlib",
    "json",
    "os",
    "pathlib",
    "re",
    "sys",
    "typing",
}

FLAGS_GOVERNANCA_OBRIGATORIAS_FALSE: Tuple[str, ...] = (
    "p1_v4_autorizado",
    "p1_v4_executado",
    "p2_v4_autorizado",
    "p2_v4_executado",
    "trilha_comparativa_autorizada",
    "trilha_comparativa_executada",
    "motor_v4_implementado",
    "carteira_v4_gerada",
    "repositorio_d1babf1_alterado",
    "api_porta_8000_alterada",
    "github_alterado",
)

RE_SHA256_HEX = re.compile(r"^[0-9a-f]{64}$")
RE_SHA256_LINHA = re.compile(r"^([0-9a-f]{64})  ([A-Za-z0-9_./-]+)$")


class SelagemErro(RuntimeError):
    def __init__(
        self,
        codigo: str,
        mensagem: str,
        *,
        missing: Optional[List[str]] = None,
        mismatch: Optional[List[str]] = None,
        extras: Optional[List[str]] = None,
    ) -> None:
        super().__init__(f"{codigo}: {mensagem}")
        self.codigo = codigo
        self.mensagem = mensagem
        self.missing = list(missing or [])
        self.mismatch = list(mismatch or [])
        self.extras = list(extras or [])

    def para_dict(self) -> Dict[str, Any]:
        return {
            "ok": False,
            "codigo": self.codigo,
            "mensagem": self.mensagem,
            "missing": self.missing,
            "mismatch": self.mismatch,
            "extras": self.extras,
        }


def exigir(
    cond: bool,
    codigo: str,
    mensagem: str,
    *,
    missing: Optional[List[str]] = None,
    mismatch: Optional[List[str]] = None,
    extras: Optional[List[str]] = None,
) -> None:
    if not cond:
        raise SelagemErro(
            codigo,
            mensagem,
            missing=missing,
            mismatch=mismatch,
            extras=extras,
        )


def raiz_canonica_script() -> Path:
    script_path = Path(__file__).resolve()
    exigir(
        script_path.parent.name == "especificacao_v2_v4",
        "RAIZ_CANONICA_INVALIDA",
        f"O script deve residir em especificacao_v2_v4/, encontrado em {script_path.parent}",
    )
    return script_path.parent.parent


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def ler_bytes_regular(path: Path, rel: str) -> bytes:
    exigir(not path.is_symlink(), "SYMLINK_PROIBIDO", f"Symlink proibido em {rel}")
    exigir(path.is_file(), "ARQUIVO_AUSENTE", f"Arquivo obrigatorio ausente: {rel}", missing=[rel])
    return path.read_bytes()


def validar_utf8_lf_sem_bom(raw: bytes, rel: str) -> str:
    exigir(not raw.startswith(b"\xef\xbb\xbf"), "BOM_PROIBIDO", f"BOM UTF-8 proibido em {rel}")
    exigir(b"\r\n" not in raw, "CRLF_PROIBIDO", f"Quebra CRLF proibida em {rel}")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SelagemErro("UTF8_INVALIDO", f"UTF-8 invalido em {rel}: {exc}") from exc


def caminhos_internos_24() -> List[str]:
    todos = (
        [c for c, _ in DOCUMENTOS_PRINCIPAIS_V2]
        + [c for c, _ in ARTEFATOS_TECNICOS_V4_E_HISTORICO]
        + [c for c, _ in VERIFICADOR_SELAGEM_V2]
        + [c for c, _ in REFERENCIA_V1_SELAGEM]
        + [c for c, _ in REFERENCIA_P1_E_HISTORICO_V1]
    )
    exigir(len(todos) == 24 and len(set(todos)) == 24, "INVENTARIO_INTERNO_CORROMPIDO", "Inventario interno != 24 unicos")
    return sorted(todos)


def caminhos_sha256_25() -> List[str]:
    return sorted(caminhos_internos_24() + [REL_OUT_JSON])


def caminhos_obrigatorios_26() -> List[str]:
    return sorted(caminhos_sha256_25() + [REL_OUT_SHA])


def varrer_arvore_arquivos(raiz: Path) -> List[str]:
    exigir(raiz.is_dir(), "RAIZ_INEXISTENTE", f"Diretorio raiz inexistente: {raiz}")
    encontrados: List[str] = []
    for p in sorted(raiz.rglob("*")):
        rel = p.relative_to(raiz).as_posix()
        exigir(not p.is_symlink(), "SYMLINK_PROIBIDO", f"Symlink proibido na arvore: {rel}")
        if p.is_file():
            encontrados.append(rel)
    return sorted(encontrados)


def verificar_ast_scripts(raiz: Path) -> Dict[str, Any]:
    res: Dict[str, Any] = {}
    for rel in SCRIPTS_ZERO_ASSERT:
        raw = ler_bytes_regular(raiz / rel, rel)
        txt = raw.decode("utf-8")
        tree = ast.parse(txt, filename=rel)
        assert_lines = [int(getattr(n, "lineno", -1)) for n in ast.walk(tree) if isinstance(n, ast.Assert)]
        exigir(
            len(assert_lines) == 0,
            "AST_ASSERT_DETECTADO",
            f"Instrucao assert encontrada em {rel}: linhas {assert_lines}",
        )
        if rel == REL_VERIFICADOR:
            mods: Set[str] = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        mods.add(alias.name.split(".")[0])
                elif isinstance(node, ast.ImportFrom):
                    exigir(node.level == 0 and node.module is not None, "IMPORT_RELATIVO_PROIBIDO", f"Import relativo em {rel}")
                    mods.add(node.module.split(".")[0])
            nao_autorizados = sorted(mods - IMPORTS_STDLIB_PERMITIDOS)
            exigir(
                len(nao_autorizados) == 0,
                "IMPORT_NAO_AUTORIZADO",
                f"Imports fora da lista stdlib fechada em {rel}: {nao_autorizados}",
            )
        res[rel] = {
            "total_instrucoes_assert": 0,
            "zero_assert_ok": True,
            "bytes": len(raw),
            "sha256": sha256_bytes(raw),
        }
    return res


def verificar_documentos_principais_e_invariantes(raiz: Path, *, exigir_hashes_rev14: bool) -> Dict[str, Any]:
    hashes_docs: Dict[str, str] = {}
    for rel, _ in DOCUMENTOS_PRINCIPAIS_V2:
        raw = ler_bytes_regular(raiz / rel, rel)
        txt = validar_utf8_lf_sem_bom(raw, rel)
        exigir("\u2014" not in txt and "\u2013" not in txt, "TRAVESSAO_DETECTADO", f"Travessao detectado em {rel}")
        hashes_docs[rel] = sha256_bytes(raw)

    if exigir_hashes_rev14:
        exigir(
            hashes_docs[REL_SPEC_V2] == HASH_ESPERADO_SPEC_V2_REV14,
            "DIVERGENCIA_SHA256",
            f"Hash divergente em {REL_SPEC_V2}: obtido {hashes_docs[REL_SPEC_V2]}",
            mismatch=[REL_SPEC_V2],
        )
        exigir(
            hashes_docs[REL_CONTRATOS] == HASH_ESPERADO_CONTRATOS_REV14,
            "DIVERGENCIA_SHA256",
            f"Hash divergente em {REL_CONTRATOS}: obtido {hashes_docs[REL_CONTRATOS]}",
            mismatch=[REL_CONTRATOS],
        )
        exigir(
            hashes_docs[REL_DOSSIE_V4] == HASH_ESPERADO_DOSSIE_V4_REV4,
            "DIVERGENCIA_SHA256",
            f"Hash divergente em {REL_DOSSIE_V4}: obtido {hashes_docs[REL_DOSSIE_V4]}",
            mismatch=[REL_DOSSIE_V4],
        )

    ct_txt = (raiz / REL_CONTRATOS).read_text(encoding="utf-8")
    m_norm = re.search(
        r"```json\s*\n(.*?\"versao_norm_1e\"\s*:\s*\"NORM_1E_V2_V4_REV1\".*?)\n\s*```",
        ct_txt,
        re.S,
    )
    exigir(m_norm is not None, "NORM_1E_AUSENTE", "Bloco JSON NORM_1E_V2_V4_REV1 ausente nos Contratos")
    norm_obj = json.loads(m_norm.group(1))
    norm_raw = json.dumps(norm_obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    norm_sha = sha256_bytes(norm_raw)
    exigir(
        len(norm_raw) == NORM_1E_EXPECTED_BYTES and norm_sha == NORM_1E_EXPECTED_SHA256,
        "NORM_1E_DIVERGENTE",
        f"NORM_1E_V2_V4_REV1 divergente: bytes={len(norm_raw)}, sha256={norm_sha}",
        mismatch=[REL_CONTRATOS],
    )
    exigir(
        CERT_NUCLEO_V4_EXPECTED_SHA256 in ct_txt,
        "CERTIFICADO_NUCLEO_V4_AUSENTE",
        f"Hash do certificado V4^(<=128) ausente em {REL_CONTRATOS}",
        mismatch=[REL_CONTRATOS],
    )
    return {
        "norm_1e_bytes": len(norm_raw),
        "norm_1e_sha256": norm_sha,
        "certificado_nucleo_v4_sha256": CERT_NUCLEO_V4_EXPECTED_SHA256,
    }


def verificar_referencia_historica_v1(raiz: Path) -> Dict[str, Any]:
    raw_sha = ler_bytes_regular(raiz / REL_V1_SHA, REL_V1_SHA)
    linhas = [ln.strip() for ln in raw_sha.decode("utf-8").splitlines() if ln.strip()]
    exigir(
        len(linhas) == 7,
        "V1_REFERENCIA_FALHOU",
        f"Manifesto historico V1 deve conter 7 linhas; encontradas {len(linhas)}",
        mismatch=[REL_V1_SHA],
    )
    hashes_v1: Dict[str, str] = {}
    for ln in linhas:
        m = RE_SHA256_LINHA.match(ln)
        exigir(m is not None, "V1_REFERENCIA_FALHOU", f"Linha invalida no manifesto V1: {ln}", mismatch=[REL_V1_SHA])
        exp_h, nome = m.group(1), m.group(2)
        exigir("/" not in nome and ".." not in nome, "V1_REFERENCIA_FALHOU", f"Caminho invalido no manifesto V1: {nome}")
        alvo = raiz / nome
        exigir(alvo.is_file(), "ARQUIVO_AUSENTE", f"Arquivo historico V1 ausente: {nome}", missing=[nome])
        got_h = sha256_bytes(ler_bytes_regular(alvo, nome))
        exigir(
            got_h == exp_h,
            "V1_REFERENCIA_FALHOU",
            f"Divergencia SHA-256 na referencia historica V1 ({nome}): esperado {exp_h}, atual {got_h}",
            mismatch=[nome],
        )
        hashes_v1[nome] = got_h
    return {
        "v1_referencia_historica_7_arquivos_ok": True,
        "v1_referencia_historica_apenas_nao_validacao_v4": True,
        "v1_manifesto_sha256": sha256_bytes(raw_sha),
        "v1_7_arquivos_verificados": hashes_v1,
    }


def _registrar_grupo(raiz: Path, grupo: Sequence[Tuple[str, str]], categoria: str) -> List[Dict[str, Any]]:
    itens: List[Dict[str, Any]] = []
    for rel, papel in grupo:
        raw = ler_bytes_regular(raiz / rel, rel)
        itens.append(
            {
                "caminho_relativo": rel,
                "bytes": len(raw),
                "sha256": sha256_bytes(raw),
                "categoria": categoria,
                "papel": papel,
            }
        )
    return itens


def parsear_manifesto_sha256(raw: bytes) -> Dict[str, str]:
    txt = validar_utf8_lf_sem_bom(raw, REL_OUT_SHA)
    linhas = txt.splitlines()
    exigir(len(linhas) == 25, "MANIFESTO_SHA256_FORMATO_INVALIDO", f"Esperadas 25 linhas em {REL_OUT_SHA}, obtidas {len(linhas)}")
    pares: List[Tuple[str, str]] = []
    mapa: Dict[str, str] = {}
    for ln in linhas:
        m = RE_SHA256_LINHA.match(ln)
        exigir(m is not None, "MANIFESTO_SHA256_FORMATO_INVALIDO", f"Formato invalido em {REL_OUT_SHA}: {ln}")
        h_hex, rel = m.group(1), m.group(2)
        exigir(
            not rel.startswith("/") and ".." not in rel.split("/") and "\\" not in rel,
            "MANIFESTO_SHA256_CAMINHO_INVALIDO",
            f"Caminho relativo POSIX invalido em {REL_OUT_SHA}: {rel}",
        )
        exigir(rel not in mapa, "MANIFESTO_SHA256_DUPLICATA", f"Caminho duplicado em {REL_OUT_SHA}: {rel}")
        mapa[rel] = h_hex
        pares.append((rel, h_hex))
    caminhos_lidos = [r for r, _ in pares]
    exigir(
        caminhos_lidos == sorted(caminhos_lidos),
        "MANIFESTO_SHA256_ORDEM_INVALIDA",
        f"Entradas em {REL_OUT_SHA} devem estar em ordem lexicografica estrita",
    )
    esperados_25 = caminhos_sha256_25()
    faltando = sorted(set(esperados_25) - set(caminhos_lidos))
    sobrando = sorted(set(caminhos_lidos) - set(esperados_25))
    exigir(
        not faltando and not sobrando,
        "MANIFESTO_SHA256_CONJUNTO_INVALIDO",
        f"Conjunto de entradas em {REL_OUT_SHA} diverge do fechado (25)",
        missing=faltando,
        extras=sobrando,
    )
    return mapa


def _validar_estrutura_manifesto_json(spec: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    exigir(spec.get("identificador") == IDENTIFICADOR_V2, "MANIFESTO_JSON_INVALIDO", "Identificador V2 divergente")
    exigir(spec.get("status") == STATUS_V2, "MANIFESTO_JSON_INVALIDO", "Status V2 divergente")
    exigir(spec.get("qualificacao_selagem") == QUALIFICACAO_SELAGEM, "MANIFESTO_JSON_INVALIDO", "Qualificacao de selagem divergente")
    exigir(
        "sha256_manifesto_json" not in spec and "sha256_manifesto_sha256" not in spec,
        "CIRCULARIDADE_PROIBIDA_NO_MANIFESTO",
        "Hashes dos proprios manifestos nao podem constar dentro de ESPECIFICACAO_CONGELADA_V2_V4.json",
    )
    exigir(
        isinstance(spec.get("clausula_obrigatoria_nao_homologacao_carteira"), str)
        and "nao representa aprovacao matematica ou operacional de uma carteira"
        in spec["clausula_obrigatoria_nao_homologacao_carteira"].lower(),
        "CLAUSULA_OBRIGATORIA_AUSENTE",
        "Clausula obrigatoria de nao homologacao de carteira ausente no manifesto",
    )
    exigir(
        isinstance(spec.get("clausula_delimitacao_evidencia_ast_fixtures"), str)
        and "fixtures em memoria" in spec["clausula_delimitacao_evidencia_ast_fixtures"].lower(),
        "CLAUSULA_OBRIGATORIA_AUSENTE",
        "Clausula de delimitacao de fixtures AST em memoria ausente no manifesto",
    )
    gov = spec.get("governanca_e_portoes_bloqueados")
    exigir(isinstance(gov, dict), "FLAG_GOVERNANCA_INVALIDA", "Bloco governanca_e_portoes_bloqueados ausente")
    for flag in FLAGS_GOVERNANCA_OBRIGATORIAS_FALSE:
        exigir(
            gov.get(flag) is False,
            "FLAG_GOVERNANCA_INVALIDA",
            f"Flag de governanca obrigatoria deve ser false: {flag}={gov.get(flag)!r}",
        )

    pol_cache = spec.get("politica_pycache_historico_p1")
    exigir(
        isinstance(pol_cache, dict)
        and pol_cache.get("arquivos_opcionais_permitidos") == list(ALLOWED_OPTIONAL_FILES)
        and pol_cache.get("integrantes_conjunto_selado") is False,
        "POLITICA_CACHE_INVALIDA",
        "Politica fechada de caches opcionais divergente no manifesto",
    )

    ref_v1 = spec.get("referencia_historica_imutavel_v1_e_p1")
    exigir(
        isinstance(ref_v1, dict) and ref_v1.get("referencia_historica_apenas_nao_validacao_v4") is True,
        "REFERENCIA_V1_QUALIFICACAO_INVALIDA",
        "Bloco referencia_historica_imutavel_v1_e_p1 deve declarar referencia_historica_apenas_nao_validacao_v4=true",
    )

    listas_grupos: List[Tuple[str, Sequence[Dict[str, Any]], int]] = [
        ("documentos_principais_v2", spec.get("documentos_principais_v2", []), 3),
        ("artefatos_tecnicos_v4_e_referencia_historica", spec.get("artefatos_tecnicos_v4_e_referencia_historica", []), 4),
        ("verificador_selagem_v2", spec.get("verificador_selagem_v2", []), 1),
        ("selagem_v1_7_arquivos_mais_manifesto", ref_v1.get("selagem_v1_7_arquivos_mais_manifesto", []), 8),
        ("piloto_p1_e_documentos_historicos_v1", ref_v1.get("piloto_p1_e_documentos_historicos_v1", []), 8),
    ]
    mapa_interno: Dict[str, Dict[str, Any]] = {}
    for nome_grp, lista, qtd_esp in listas_grupos:
        exigir(
            isinstance(lista, list) and len(lista) == qtd_esp,
            "MANIFESTO_JSON_GRUPO_INVALIDO",
            f"Grupo {nome_grp} deve conter {qtd_esp} itens",
        )
        for item in lista:
            exigir(isinstance(item, dict), "MANIFESTO_JSON_ITEM_INVALIDO", f"Item invalido em {nome_grp}")
            rel = item.get("caminho_relativo")
            b_len = item.get("bytes")
            h_hex = item.get("sha256")
            exigir(
                isinstance(rel, str)
                and not rel.startswith("/")
                and ".." not in rel.split("/")
                and "\\" not in rel,
                "MANIFESTO_JSON_CAMINHO_INVALIDO",
                f"Caminho relativo POSIX invalido no JSON: {rel!r}",
            )
            exigir(type(b_len) is int and b_len >= 0, "MANIFESTO_JSON_BYTES_INVALIDO", f"Campo bytes invalido para {rel}")
            exigir(isinstance(h_hex, str) and RE_SHA256_HEX.match(h_hex) is not None, "MANIFESTO_JSON_HASH_INVALIDO", f"SHA-256 invalido para {rel}")
            exigir(rel not in mapa_interno, "MANIFESTO_JSON_DUPLICATA", f"Caminho duplicado entre categorias no JSON: {rel}")
            mapa_interno[rel] = item

    esperados_24 = caminhos_internos_24()
    exigir(
        sorted(mapa_interno.keys()) == esperados_24,
        "MANIFESTO_JSON_CONJUNTO_INVALIDO",
        "Conjunto dos 24 artefatos internos no JSON diverge do inventario fechado",
        missing=sorted(set(esperados_24) - set(mapa_interno.keys())),
        extras=sorted(set(mapa_interno.keys()) - set(esperados_24)),
    )
    return mapa_interno


def verificar_selagem_v2(
    raiz: Path,
    *,
    ancora_externa: Optional[str] = None,
) -> Dict[str, Any]:
    ancora_fornecida = ancora_externa is not None
    if ancora_fornecida:
        exigir(
            isinstance(ancora_externa, str) and RE_SHA256_HEX.match(ancora_externa) is not None,
            "ANCORA_EXTERNA_FORMATO_INVALIDO",
            "O parametro --ancora-sha256 deve conter exatamente 64 digitos hexadecimais minusculos",
        )

    expected_26 = caminhos_obrigatorios_26()
    optional_set = set(ALLOWED_OPTIONAL_FILES)

    # 1. Varredura fisica integral da arvore: detectar ausentes e extras antes de tudo
    fisicos = varrer_arvore_arquivos(raiz)
    fisicos_set = set(fisicos)
    expected_set = set(expected_26)

    missing = sorted(expected_set - fisicos_set)
    extras = sorted(fisicos_set - expected_set - optional_set)
    optional_found = sorted(fisicos_set & optional_set)

    exigir(
        len(missing) == 0,
        "ARQUIVO_AUSENTE",
        f"Arquivos obrigatorios ausentes na arvore ({len(missing)}): {missing}",
        missing=missing,
        extras=extras,
    )
    exigir(
        len(extras) == 0,
        "ARQUIVO_EXTRA_NAO_AUTORIZADO",
        f"Arquivos extras nao autorizados detectados na arvore ({len(extras)}): {extras}",
        missing=missing,
        extras=extras,
    )
    exigir(
        len(fisicos) in (26, 27, 28),
        "CONTAGEM_FISICA_INVALIDA",
        f"Contagem fisica fora de {{26, 27, 28}}: {len(fisicos)}",
    )

    # 2. Ler e validar os manifestos .sha256 e .json
    raw_sha = ler_bytes_regular(raiz / REL_OUT_SHA, REL_OUT_SHA)
    raw_json = ler_bytes_regular(raiz / REL_OUT_JSON, REL_OUT_JSON)

    sha256_manifesto_sha256 = sha256_bytes(raw_sha)
    sha256_manifesto_json = sha256_bytes(raw_json)

    # Se ancora externa foi fornecida, conferir primeiro (fail-closed)
    ancora_verificada = False
    if ancora_fornecida:
        exigir(
            sha256_manifesto_sha256 == ancora_externa,
            "DIVERGENCIA_ANCORA_EXTERNA",
            f"Ancora externa divergente: esperada {ancora_externa}, atual {sha256_manifesto_sha256}",
            mismatch=[REL_OUT_SHA],
        )
        ancora_verificada = True

    mapa_sha = parsear_manifesto_sha256(raw_sha)
    txt_json = validar_utf8_lf_sem_bom(raw_json, REL_OUT_JSON)
    try:
        spec = json.loads(txt_json)
    except json.JSONDecodeError as exc:
        raise SelagemErro("MANIFESTO_JSON_SINTAXE_INVALIDA", f"JSON invalido em {REL_OUT_JSON}: {exc}") from exc
    exigir(isinstance(spec, dict), "MANIFESTO_JSON_INVALIDO", f"Objeto raiz invalido em {REL_OUT_JSON}")
    mapa_interno = _validar_estrutura_manifesto_json(spec)

    # 3. Conferencia integral bit a bit de todos os 25 arquivos listados em .sha256 contra disco e JSON
    mismatch: List[str] = []
    for rel in caminhos_sha256_25():
        raw_alvo = ler_bytes_regular(raiz / rel, rel)
        h_disco = sha256_bytes(raw_alvo)
        if h_disco != mapa_sha[rel]:
            mismatch.append(rel)
            continue
        if rel != REL_OUT_JSON:
            meta = mapa_interno[rel]
            if h_disco != meta["sha256"] or len(raw_alvo) != meta["bytes"]:
                mismatch.append(rel)

    exigir(
        len(mismatch) == 0,
        "DIVERGENCIA_SHA256",
        f"Divergencia de hash ou tamanho em {len(mismatch)} arquivo(s): {mismatch}",
        mismatch=sorted(mismatch),
    )

    # 4. Verificacoes de AST, documentos principais, NORM_1E, certificado V4 e referencia historica V1
    ast_res = verificar_ast_scripts(raiz)
    inv_res = verificar_documentos_principais_e_invariantes(raiz, exigir_hashes_rev14=False)
    v1_res = verificar_referencia_historica_v1(raiz)

    inv_json = spec.get("invariantes_vinculados_v2", {})
    exigir(
        inv_json.get("norm_1e_sha256") == inv_res["norm_1e_sha256"]
        and inv_json.get("norm_1e_bytes") == inv_res["norm_1e_bytes"]
        and inv_json.get("certificado_nucleo_v4_sha256") == inv_res["certificado_nucleo_v4_sha256"],
        "DIVERGENCIA_METADADOS",
        "Invariantes vinculados no manifesto JSON divergem do contrato em disco",
        mismatch=[REL_OUT_JSON],
    )

    return {
        "identificador": IDENTIFICADOR_V2,
        "qualificacao_selagem": QUALIFICACAO_SELAGEM,
        "integridade_interna_aprovada": True,
        "ancora_externa_fornecida": ancora_fornecida,
        "ancora_externa_verificada": ancora_verificada,
        "modo_python": "python" if __debug__ else "python -O",
        "debug_flag": bool(__debug__),
        "python_version": sys.version.split()[0],
        "sha256_manifesto_json": sha256_manifesto_json,
        "sha256_manifesto_sha256": sha256_manifesto_sha256,
        "expected_files_count": len(expected_26),
        "expected_files": expected_26,
        "allowed_optional_files": list(ALLOWED_OPTIONAL_FILES),
        "allowed_optional_files_found": optional_found,
        "physical_files_count": len(fisicos),
        "missing": [],
        "mismatch": [],
        "extras": [],
        "v1_referencia_historica_7_arquivos_ok": v1_res["v1_referencia_historica_7_arquivos_ok"],
        "v1_referencia_historica_apenas_nao_validacao_v4": v1_res["v1_referencia_historica_apenas_nao_validacao_v4"],
        "ast_zero_assert_4_scripts_ok": all(v["zero_assert_ok"] for v in ast_res.values()),
        "norm_1e_sha256_ok": True,
        "certificado_nucleo_v4_ok": True,
        "governanca_portoes_bloqueados_ok": True,
    }


def _escrever_temp_exclusivo(path: Path, payload: bytes) -> None:
    with open(path, "xb") as fh:
        fh.write(payload)
        fh.flush()
        os.fsync(fh.fileno())


def emitir_selagem_v2(raiz: Path) -> Dict[str, Any]:
    out_json = raiz / REL_OUT_JSON
    out_sha = raiz / REL_OUT_SHA
    tmp_json = raiz / REL_TMP_JSON
    tmp_sha = raiz / REL_TMP_SHA
    dir_v2 = raiz / "especificacao_v2_v4"

    # Etapa 1: Guarda previa anti-sobrescrita e anti-estado-parcial
    tmps_residuais = sorted(
        p.relative_to(raiz).as_posix()
        for p in dir_v2.glob(".ESPECIFICACAO_CONGELADA_V2_V4.*.tmp")
    ) if dir_v2.is_dir() else []
    existentes: List[str] = []
    if out_json.exists() or out_json.is_symlink():
        existentes.append(REL_OUT_JSON)
    if out_sha.exists() or out_sha.is_symlink():
        existentes.append(REL_OUT_SHA)
    existentes.extend(tmps_residuais)
    exigir(
        len(existentes) == 0,
        "SELAGEM_JA_EXISTE_OU_ESTADO_PARCIAL_SOBRESCRITA_PROIBIDA",
        f"Sobrescrita proibida: artefato(s) de selagem ou temporario(s) ja existente(s): {existentes}",
        extras=existentes,
    )

    # Etapa 2: Pre-validacao integral dos 24 artefatos de entrada e ausencia de extras
    fisicos_pre = varrer_arvore_arquivos(raiz)
    esperados_24 = set(caminhos_internos_24())
    optional_set = set(ALLOWED_OPTIONAL_FILES)
    missing_pre = sorted(esperados_24 - set(fisicos_pre))
    extras_pre = sorted(set(fisicos_pre) - esperados_24 - optional_set)
    exigir(
        len(missing_pre) == 0,
        "ARQUIVO_AUSENTE",
        f"Artefatos obrigatorios ausentes antes da emissao: {missing_pre}",
        missing=missing_pre,
    )
    exigir(
        len(extras_pre) == 0,
        "ARQUIVO_EXTRA_NAO_AUTORIZADO",
        f"Arquivos extras presentes antes da emissao: {extras_pre}",
        extras=extras_pre,
    )

    ast_res = verificar_ast_scripts(raiz)
    inv_res = verificar_documentos_principais_e_invariantes(raiz, exigir_hashes_rev14=True)
    v1_res = verificar_referencia_historica_v1(raiz)

    spec_obj: Dict[str, Any] = {
        "identificador": IDENTIFICADOR_V2,
        "status": STATUS_V2,
        "qualificacao_selagem": QUALIFICACAO_SELAGEM,
        "congelado_em_utc": datetime.now(timezone.utc).isoformat(),
        "autorizacao_formal": (
            "Autorizacao direta e restrita ao Marco 1 (selagem documental com verificacao "
            "de integridade interna da Especificacao Controlada V2 V4 em scratch/escala_j10000/"
            "especificacao_v2_v4/), sem arquivamento no GitHub, sem abertura ou execucao de "
            "P1-V4/P2-V4/Trilha Comparativa, sem geracao de carteiras e sem alteracao em "
            "d1babf1, API local ou artefatos pre-existentes."
        ),
        "clausula_obrigatoria_nao_homologacao_carteira": (
            "A selagem documental desta Especificacao Controlada V2 (V4) nao representa "
            "aprovacao matematica ou operacional de uma carteira em nenhuma escala. Qualquer "
            "homologacao futura depende de autorizacao expressa e separada dos portoes P1-V4, "
            "P2-V4 e Trilha Comparativa com aprovacao integral dos criterios M01 a M11."
        ),
        "clausula_delimitacao_evidencia_ast_fixtures": (
            "Os testes dinamicos de self._log_lock e a guarda AST de grafo de chamadas "
            "intra-classe auditados na Revisao 14 validam as clausulas contratuais e o "
            "analisador sobre fixtures em memoria; nao constituem validacao de um motor "
            "P1-V4 implementado, que permanece inexistente e bloqueado."
        ),
        "garantias_emissao_duas_fases": {
            "transacao_atomica_conjunta_fs": False,
            "garantias_efetivas": [
                "Nenhuma sobrescrita silenciosa de manifestos ou estados parciais.",
                "Nenhum estado parcial pode ser aprovado pelo verificador.",
                "Falhas detectaveis produzem erro explicito com codigo de saida diferente de zero.",
                "Interrupcao abrupta pode deixar residuos, obrigatoriamente identificados como estado invalido.",
                "Recuperacao exige intervencao deliberada e auditada, jamais correcao automatica destrutiva.",
            ],
        },
        "governanca_e_portoes_bloqueados": {
            "repositorio_congelado_branch": "feat/lotofacil-modo4-catalogo-j5000-rev5",
            "repositorio_congelado_commit": "d1babf16e6bea3aa31fdf5e2d8f9e5be20f5d039",
            "etapa2_congelada_intocada": "lotofacil_modo4/etapa2_funcao_objetivo.py (VERSAO 2.1.0-etapa2-ressalvas)",
            "p1_v4_autorizado": False,
            "p1_v4_executado": False,
            "p2_v4_autorizado": False,
            "p2_v4_executado": False,
            "trilha_comparativa_autorizada": False,
            "trilha_comparativa_executada": False,
            "motor_v4_implementado": False,
            "carteira_v4_gerada": False,
            "repositorio_d1babf1_alterado": False,
            "api_porta_8000_alterada": False,
            "github_alterado": False,
        },
        "politica_pycache_historico_p1": {
            "integrantes_conjunto_selado": False,
            "arquivos_opcionais_permitidos": list(ALLOWED_OPTIONAL_FILES),
            "regra": (
                "Permitidos exclusivamente como excecao opcional pre-existente de P1 em "
                "piloto_j10000/__pycache__/; total fisico admissivel de 26, 27 ou 28 arquivos. "
                "Qualquer outro __pycache__ ou arquivo extra e rejeitado fail-closed."
            ),
        },
        "invariantes_vinculados_v2": {
            "regime": "V4 (max_seq <= 4)",
            "escalas_cobertas": [500, 1000, 2000, 5000, 10000],
            "portoes_bloqueantes_camada_a": 11,
            "indicadores_excelencia_nao_bloqueantes": 4,
            "universo_C_25_15": 3268760,
            "universo_V4": 1401444,
            "nucleo_espectral_V4_le_128": 1365276,
            "quadras_raras_abaixo_5pct_V4": 20,
            "snapshot_itens_totais": 30,
            "snapshot_posicoes_operacionais": 27,
            "snapshot_atributos_operacionais_self": 28,
            "snapshot_elementos_registro_imutavel": 3,
            "vars_self_atributos_totais": 43,
            "vars_self_atributos_mutaveis_sob_trava": 34,
            "norm_1e_spec_id": "NORM_1E_V2_V4_REV1",
            "norm_1e_bytes": inv_res["norm_1e_bytes"],
            "norm_1e_sha256": inv_res["norm_1e_sha256"],
            "certificado_nucleo_v4_bytes": 925,
            "certificado_nucleo_v4_sha256": inv_res["certificado_nucleo_v4_sha256"],
        },
        "auditoria_ast_zero_assert_scripts": ast_res,
        "documentos_principais_v2": _registrar_grupo(raiz, DOCUMENTOS_PRINCIPAIS_V2, "documentos_principais_v2"),
        "artefatos_tecnicos_v4_e_referencia_historica": _registrar_grupo(
            raiz, ARTEFATOS_TECNICOS_V4_E_HISTORICO, "artefatos_tecnicos_v4_e_referencia_historica"
        ),
        "verificador_selagem_v2": _registrar_grupo(raiz, VERIFICADOR_SELAGEM_V2, "verificador_selagem_v2"),
        "referencia_historica_imutavel_v1_e_p1": {
            "referencia_historica_apenas_nao_validacao_v4": True,
            "v1_referencia_historica_7_arquivos_ok": v1_res["v1_referencia_historica_7_arquivos_ok"],
            "v1_manifesto_sha256": v1_res["v1_manifesto_sha256"],
            "selagem_v1_7_arquivos_mais_manifesto": _registrar_grupo(
                raiz, REFERENCIA_V1_SELAGEM, "referencia_historica_v1_selagem"
            ),
            "piloto_p1_e_documentos_historicos_v1": _registrar_grupo(
                raiz, REFERENCIA_P1_E_HISTORICO_V1, "referencia_historica_p1_e_v1"
            ),
        },
    }

    # Etapa 3: Preparacao e validacao integral em dois arquivos temporarios exclusivos
    json_bytes = (json.dumps(spec_obj, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    exigir(b"\r\n" not in json_bytes and not json_bytes.startswith(b"\xef\xbb\xbf"), "PREPARACAO_INVALIDA", "Payload JSON invalido")
    h_json_prep = sha256_bytes(json_bytes)

    hashes_25: Dict[str, str] = {REL_OUT_JSON: h_json_prep}
    for rel in caminhos_internos_24():
        hashes_25[rel] = sha256_bytes(ler_bytes_regular(raiz / rel, rel))
    sha_linhas = [f"{hashes_25[rel]}  {rel}" for rel in caminhos_sha256_25()]
    sha_bytes = ("\n".join(sha_linhas) + "\n").encode("utf-8")

    # Gravar temporarios exclusivos e validar relendo do disco antes de qualquer publicacao
    try:
        _escrever_temp_exclusivo(tmp_json, json_bytes)
        _escrever_temp_exclusivo(tmp_sha, sha_bytes)

        relido_json = tmp_json.read_bytes()
        relido_sha = tmp_sha.read_bytes()
        exigir(relido_json == json_bytes, "PREPARACAO_INVALIDA", "Divergencia ao reler temporario JSON")
        exigir(relido_sha == sha_bytes, "PREPARACAO_INVALIDA", "Divergencia ao reler temporario SHA-256")
        spec_check = json.loads(validar_utf8_lf_sem_bom(relido_json, REL_TMP_JSON))
        mapa_int_check = _validar_estrutura_manifesto_json(spec_check)
        mapa_sha_check = parsear_manifesto_sha256(relido_sha)
        exigir(mapa_sha_check[REL_OUT_JSON] == sha256_bytes(relido_json), "PREPARACAO_INVALIDA", "Hash JSON divergente no temporario SHA-256")
        for rel, meta in mapa_int_check.items():
            exigir(mapa_sha_check[rel] == meta["sha256"], "PREPARACAO_INVALIDA", f"Divergencia interna no preparo para {rel}")
    except Exception:
        for t in (tmp_sha, tmp_json):
            if t.exists():
                try:
                    t.unlink()
                except OSError:
                    pass
        raise

    # Etapa 4 e 5: Publicacao individual nao sobrescritiva (os.rename) com tratamento de falha parcial
    try:
        os.rename(tmp_json, out_json)
    except Exception as exc:
        for t in (tmp_sha, tmp_json):
            if t.exists():
                try:
                    t.unlink()
                except OSError:
                    pass
        raise SelagemErro(
            "FALHA_PUBLICACAO_JSON",
            f"Falha ao publicar {REL_OUT_JSON} (nenhum manifesto final publicado): {exc}",
        ) from exc

    try:
        os.rename(tmp_sha, out_sha)
    except Exception as exc:
        # 1a publicacao concluiu, 2a falhou: remover apenas tmp_sha restante,
        # NAO sobrescrever nem apagar out_json, e sinalizar estado parcial explicitamente.
        if tmp_sha.exists():
            try:
                tmp_sha.unlink()
            except OSError:
                pass
        raise SelagemErro(
            "SELAGEM_PARCIAL_INTERRUPCAO_ENTRE_PUBLICACOES",
            f"Interrupcao entre publicacoes: {REL_OUT_JSON} publicado, falha ao publicar {REL_OUT_SHA}: {exc}",
            missing=[REL_OUT_SHA],
        ) from exc

    # Etapa 6: Verificacao final integral obrigatoria sobre os dois manifestos publicados
    return verificar_selagem_v2(raiz)


def parsear_argumentos(argv: Sequence[str]) -> Tuple[str, Optional[Path], Optional[str]]:
    if not argv:
        raise SelagemErro("ARGUMENTO_INVALIDO", "Informe explicitamente --verificar ou --emitir-selagem")

    modo: Optional[str] = None
    raiz_opt: Optional[Path] = None
    ancora_opt: Optional[str] = None
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--verificar":
            exigir(modo is None, "ARGUMENTO_INVALIDO", "Modos conflitantes ou duplicados")
            modo = "verificar"
            i += 1
        elif arg == "--emitir-selagem":
            exigir(modo is None, "ARGUMENTO_INVALIDO", "Modos conflitantes ou duplicados")
            modo = "emitir"
            i += 1
        elif arg == "--raiz":
            exigir(raiz_opt is None and i + 1 < len(argv), "ARGUMENTO_INVALIDO", "Uso invalido de --raiz <dir>")
            raiz_opt = Path(argv[i + 1]).resolve()
            i += 2
        elif arg == "--ancora-sha256":
            exigir(ancora_opt is None and i + 1 < len(argv), "ARGUMENTO_INVALIDO", "Uso invalido de --ancora-sha256 <64-hex>")
            ancora_opt = argv[i + 1]
            i += 2
        else:
            raise SelagemErro("ARGUMENTO_INVALIDO", f"Argumento desconhecido: {arg}")

    exigir(modo is not None, "ARGUMENTO_INVALIDO", "Modo obrigatorio ausente (--verificar ou --emitir-selagem)")
    if modo == "emitir":
        exigir(raiz_opt is None, "ARGUMENTO_INVALIDO", "--emitir-selagem proibe --raiz; opera apenas na raiz canonica do script")
        exigir(ancora_opt is None, "ARGUMENTO_INVALIDO", "--emitir-selagem nao aceita --ancora-sha256")
    return modo, raiz_opt, ancora_opt


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    try:
        modo, raiz_opt, ancora_opt = parsear_argumentos(args)
    except SelagemErro as exc:
        print(json.dumps(exc.para_dict(), indent=2, ensure_ascii=False), file=sys.stderr)
        return 2

    try:
        raiz = raiz_opt if raiz_opt is not None else raiz_canonica_script()
        if modo == "verificar":
            res = verificar_selagem_v2(raiz, ancora_externa=ancora_opt)
        else:
            res = emitir_selagem_v2(raiz)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0
    except SelagemErro as exc:
        print(json.dumps(exc.para_dict(), indent=2, ensure_ascii=False), file=sys.stderr)
        return 1
    except Exception as exc:
        err = SelagemErro("ERRO_INESPERADO", f"{type(exc).__name__}: {exc}")
        print(json.dumps(err.para_dict(), indent=2, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
