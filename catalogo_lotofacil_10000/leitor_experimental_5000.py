# -*- coding: utf-8 -*-
"""
MODULO EXPERIMENTAL ISOLADO: LEITOR DO CATALOGO CANONICO J=5.000 (NIVEL 1)
==========================================================================
Modulo de instalacao experimental isolada para carregamento, auditoria de
triplo hash SHA-256 e auto-recuperacao da carteira canonica de 5.000 jogos
da Lotofacil MODO 4 (selecionada pela Regra A: B32 / seed 2029).

Diretrizes obrigatorias de governanca (Nivel 1):
1. 100% desacoplado de leitor.py e integracao_api.py (nao importa nem modifica).
2. Sem integracao na API oficial, sem alteracao em frontend e sem ativacao
   em producao (LOTOFACIL_MODO4_ATIVO = False / OFF_STANDBY).
3. Verificacao criptografica de triplo hash (fisico, jogos e documento) por
   leitura binaria direta em disco.
4. Auto-recuperacao restrita exclusivamente a custodia isolada de J=5.000.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
from typing import Any, Dict, List, Optional, Tuple

DIR_CATALOGO = Path(__file__).resolve().parent

CAMINHO_CATALOGO_5000 = DIR_CATALOGO / "lotofacil_carteira_5000.json"
CAMINHO_MANIFESTO_5000 = DIR_CATALOGO / "lotofacil_carteira_5000.json.sha256"
CAMINHO_BACKUP_5000 = (
    Path(r"C:\Users\Luis Brun\.gemini\antigravity\scratch\backup_oficial_lotofacil_5000")
    / "lotofacil_carteira_5000.json"
)

HASH_FISICO_OFICIAL_J5000 = "da09c96a7a74b6e30160b7f70e6ec1401c13bf93972f1d18afb55256aa826dd4"
HASH_JOGOS_OFICIAL_J5000 = "99852abc12e044b6a36353c5c62b66cf2d1e2a9a9d6c3954e1fdc5ab3c9dee7d"
HASH_DOCUMENTO_OFICIAL_J5000 = "f41b3a2fc306f568784ca8767aaae719909a82052939bb5dd3c43c0e1fe7e1d9"
IDENTIFICADOR_CANONICO_J5000 = "LOTOFACIL_MODO4_J5000_CANONICA"


class ErroIntegridadeCatalogo5000(Exception):
    """Excecao lancada quando a carteira J=5.000 diverge dos hashes certificados."""


def _calcular_hash_arquivo(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 16), b""):
            h.update(bloco)
    return h.hexdigest()


def _ler_feature_flag_lotofacil_modo4_env() -> Tuple[bool, str]:
    """Le dinamicamente LOTOFACIL_MODO4_ATIVO em modo fail-closed (padrao OFF)."""
    raw = os.environ.get("LOTOFACIL_MODO4_ATIVO")
    if raw is None:
        return False, "env_ausente_padrao_off"
    norm = raw.strip().lower()
    if norm in ("1", "true", "sim", "yes", "on"):
        return True, "env_ativo"
    if norm in ("0", "false", "nao", "no", "off", ""):
        return False, "env_desligado"
    return False, "env_invalido_fail_closed"


def verificar_integridade_catalogo_5000(
    *,
    caminho_catalogo: Optional[Path] = None,
) -> Tuple[bool, Dict[str, Any]]:
    """
    Audita em cadeia os tres niveis de hash SHA-256 (fisico, jogos e documento),
    alem de quantidade exata (5.000), unicidade integral e ordenacao canonica.
    """
    alvo = Path(caminho_catalogo) if caminho_catalogo is not None else CAMINHO_CATALOGO_5000
    relatorio: Dict[str, Any] = {
        "arquivo_existe": False,
        "hash_fisico_valido": False,
        "hash_jogos_valido": False,
        "hash_documento_valido": False,
        "ordenacao_lexicografica_valida": False,
        "total_jogos": 0,
        "jogos_unicos": 0,
        "status_geral": "FALHA",
    }

    if not alvo.is_file():
        relatorio["motivo"] = f"Arquivo lotofacil_carteira_5000.json ausente em: {alvo}"
        return False, relatorio

    relatorio["arquivo_existe"] = True
    hash_fisico = _calcular_hash_arquivo(alvo)
    relatorio["hash_fisico_observado"] = hash_fisico
    relatorio["hash_fisico_esperado"] = HASH_FISICO_OFICIAL_J5000
    relatorio["hash_fisico_valido"] = hash_fisico == HASH_FISICO_OFICIAL_J5000

    try:
        with open(alvo, "r", encoding="utf-8") as f:
            doc = json.load(f)
    except Exception as exc:
        relatorio["motivo"] = f"JSON corrompido: {type(exc).__name__}"
        return False, relatorio

    jogos = doc.get("jogos", [])
    relatorio["total_jogos"] = len(jogos)
    relatorio["jogos_unicos"] = len({tuple(sorted(jg)) for jg in jogos})
    relatorio["ordenacao_lexicografica_valida"] = jogos == sorted(
        [sorted(int(d) for d in jg) for jg in jogos]
    )

    serializacao = json.dumps(jogos, separators=(",", ":"))
    hash_jogos = hashlib.sha256(serializacao.encode("utf-8")).hexdigest()
    relatorio["hash_jogos_observado"] = hash_jogos
    relatorio["hash_jogos_esperado"] = HASH_JOGOS_OFICIAL_J5000
    relatorio["hash_jogos_valido"] = hash_jogos == HASH_JOGOS_OFICIAL_J5000

    doc_sem_hash = {k: v for k, v in doc.items() if k != "sha256_documento_catalogo"}
    hash_doc = hashlib.sha256(
        json.dumps(doc_sem_hash, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    relatorio["hash_documento_observado"] = hash_doc
    relatorio["hash_documento_esperado"] = HASH_DOCUMENTO_OFICIAL_J5000
    relatorio["hash_documento_valido"] = hash_doc == HASH_DOCUMENTO_OFICIAL_J5000

    valido = (
        relatorio["hash_fisico_valido"]
        and relatorio["hash_jogos_valido"]
        and relatorio["hash_documento_valido"]
        and relatorio["ordenacao_lexicografica_valida"]
        and relatorio["total_jogos"] == 5000
        and relatorio["jogos_unicos"] == 5000
    )
    relatorio["status_geral"] = "INTEGRO" if valido else "DIVERGENTE"
    return valido, relatorio


def restaurar_catalogo_5000_do_backup(
    *,
    caminho_catalogo: Optional[Path] = None,
    caminho_manifesto: Optional[Path] = None,
    caminho_backup: Optional[Path] = None,
) -> bool:
    """
    Restaura lotofacil_carteira_5000.json exclusivamente a partir da custodia
    isolada de J=5.000, validando o hash fisico antes e apos a copia.
    """
    alvo_cat = Path(caminho_catalogo) if caminho_catalogo is not None else CAMINHO_CATALOGO_5000
    alvo_man = Path(caminho_manifesto) if caminho_manifesto is not None else CAMINHO_MANIFESTO_5000
    origem_bkp = Path(caminho_backup) if caminho_backup is not None else CAMINHO_BACKUP_5000

    if not origem_bkp.is_file():
        raise FileNotFoundError(
            f"Backup isolado de J=5.000 nao encontrado em: {origem_bkp}"
        )

    hash_bkp = _calcular_hash_arquivo(origem_bkp)
    if hash_bkp != HASH_FISICO_OFICIAL_J5000:
        raise ErroIntegridadeCatalogo5000(
            f"Backup isolado de J=5.000 comprometido: hash {hash_bkp} diverge do oficial."
        )

    alvo_cat.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(origem_bkp, alvo_cat)

    man_origem = origem_bkp.parent / "lotofacil_carteira_5000.json.sha256"
    if man_origem.is_file():
        shutil.copy2(man_origem, alvo_man)

    valido, _ = verificar_integridade_catalogo_5000(caminho_catalogo=alvo_cat)
    if not valido:
        raise ErroIntegridadeCatalogo5000(
            "Falha de integridade apos restauracao da custodia isolada de J=5.000."
        )
    return True


def carregar_documento_catalogo_5000(
    *,
    auto_recuperar: bool = True,
    caminho_catalogo: Optional[Path] = None,
    caminho_manifesto: Optional[Path] = None,
    caminho_backup: Optional[Path] = None,
) -> Dict[str, Any]:
    """Carrega o documento JSON estruturado (v2.0) do catalogo experimental J=5.000."""
    alvo_cat = Path(caminho_catalogo) if caminho_catalogo is not None else CAMINHO_CATALOGO_5000
    valido, rel = verificar_integridade_catalogo_5000(caminho_catalogo=alvo_cat)
    if not valido:
        if auto_recuperar:
            restaurar_catalogo_5000_do_backup(
                caminho_catalogo=alvo_cat,
                caminho_manifesto=caminho_manifesto,
                caminho_backup=caminho_backup,
            )
        else:
            raise ErroIntegridadeCatalogo5000(
                f"Catalogo J=5.000 invalido: {rel.get('motivo', 'Divergencia de hashes')}"
            )

    with open(alvo_cat, "r", encoding="utf-8") as f:
        return json.load(f)


def obter_carteira_oficial_5000(
    *,
    auto_recuperar: bool = True,
    caminho_catalogo: Optional[Path] = None,
    caminho_manifesto: Optional[Path] = None,
    caminho_backup: Optional[Path] = None,
) -> List[List[int]]:
    """Retorna copia imutavel da matriz de 5.000 bilhetes canonicos ordenados."""
    doc = carregar_documento_catalogo_5000(
        auto_recuperar=auto_recuperar,
        caminho_catalogo=caminho_catalogo,
        caminho_manifesto=caminho_manifesto,
        caminho_backup=caminho_backup,
    )
    return [list(sorted(int(d) for d in jg)) for jg in doc["jogos"]]


def obter_status_governanca_5000() -> Dict[str, Any]:
    """
    Retorna o status isolado de governanca do modulo experimental J=5.000 (Nivel 1),
    sem importar nem consultar o leitor oficial de J=1.000/J=2.000.
    """
    valido_5000, rel_5000 = verificar_integridade_catalogo_5000()
    ativo, origem = _ler_feature_flag_lotofacil_modo4_env()
    return {
        "nivel_instalacao": "NIVEL_1_EXPERIMENTAL_ISOLADO",
        "modalidade": "LOTOFACIL",
        "modo": 4,
        "identificador": IDENTIFICADOR_CANONICO_J5000,
        "quantidade_jogos": 5000,
        "politica_selecao": "REGRA_A_JUIZ_OFICIAL_ESTRITO",
        "feature_flag": "LOTOFACIL_MODO4_ATIVO",
        "feature_flag_ativa": ativo,
        "estado_operacional": "ATIVO" if ativo else "OFF_STANDBY",
        "em_producao": False,
        "origem_estado_operacional": origem,
        "desacoplado_de_leitor_oficial": True,
        "integridade_confirmada": valido_5000,
        "hashes": {
            "arquivo_fisico": HASH_FISICO_OFICIAL_J5000,
            "jogos_canonicos": HASH_JOGOS_OFICIAL_J5000,
            "documento_estrutural": HASH_DOCUMENTO_OFICIAL_J5000,
        },
        "auditoria": rel_5000,
    }
