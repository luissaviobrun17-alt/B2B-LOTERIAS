# -*- coding: utf-8 -*-
"""
Suite de validacao da Rev6: Adaptador Estatico de Catalogo Lotofacil MODO 4
(J=1.000, J=2.000 e J=5.000 com Web Crypto SHA-256 e gerador dinamico bloqueado).

Compativel com `python` e `python -O` (sem instrucoes `assert`).
"""

from __future__ import annotations

from functools import partial
import hashlib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import sys
import threading
import unittest
import urllib.request
import zipfile

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from catalogo_lotofacil_10000.leitor import (
    HASH_DOCUMENTO_OFICIAL_J1000,
    HASH_DOCUMENTO_OFICIAL_J2000,
    HASH_DOCUMENTO_OFICIAL_J5000,
    HASH_FISICO_OFICIAL_J1000,
    HASH_FISICO_OFICIAL_J2000,
    HASH_FISICO_OFICIAL_J5000,
    HASH_JOGOS_OFICIAL_J1000,
    HASH_JOGOS_OFICIAL_J2000,
    HASH_JOGOS_OFICIAL_J5000,
)
from lotofacil_modo4.promocao_producao import verificar_integridade_promocao


def _exigir(condicao: bool, mensagem: str) -> None:
    if not condicao:
        raise AssertionError(mensagem)


def _sha256_arquivo(caminho: str) -> str:
    with open(caminho, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


class _SilenciosoHandler(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        return


class TestLotofacilModo4CatalogoEstaticoRev6(unittest.TestCase):
    def test_01_manifesto_rev6_e_cadeia_criptografica_integra(self) -> None:
        man_path = os.path.join(BASE_DIR, "auditoria", "lotofacil_modo4", "manifesto_promocao_controlada.json")
        with open(man_path, "r", encoding="utf-8") as f:
            man = json.load(f)

        _exigir(
            man.get("revisao_manifesto") == "5.1.0-promocao-controlada+rev6-adaptador-catalogo-estatico",
            f"Revisao do manifesto divergente: {man.get('revisao_manifesto')}",
        )
        hv = man.get("historico_versionamento", {})
        _exigir(hv.get("revisao_numero") == 6, "Numero de revisao deve ser 6.")
        arq_ant = os.path.join(BASE_DIR, hv.get("manifesto_anterior_rel", ""))
        _exigir(os.path.isfile(arq_ant), f"Manifesto pre-rev6 ausente: {arq_ant}")
        _exigir(
            _sha256_arquivo(arq_ant) == hv.get("manifesto_anterior_sha256"),
            "Hash do manifesto pre-rev6 arquivado diverge do registro.",
        )

        res = verificar_integridade_promocao(diretorio_base=BASE_DIR)
        _exigir(res.get("integro") is True, f"Cadeia de promocao nao integra: {res}")
        _exigir(res.get("selo_lotomania_valido") is True, "Selo Ed25519 da Lotomania invalido.")
        _exigir(res.get("divergencias") == [], f"Divergencias encontradas: {res.get('divergencias')}")

    def test_02_hashes_certificados_e_guardas_webcrypto_desktop_e_mobile(self) -> None:
        ui_txt = open(os.path.join(BASE_DIR, "js", "ui.js"), "r", encoding="utf-8").read()
        mob_txt = open(os.path.join(BASE_DIR, "B2B_Loterias_Mobile.html"), "r", encoding="utf-8").read()
        idx_txt = open(os.path.join(BASE_DIR, "index.html"), "r", encoding="utf-8").read()

        _exigir("20261210_MODO4_CATALOGO_ESTATICO_REV6" in idx_txt, "Cache buster rev6 ausente em index.html.")

        todos_hashes = (
            HASH_FISICO_OFICIAL_J1000,
            HASH_JOGOS_OFICIAL_J1000,
            HASH_DOCUMENTO_OFICIAL_J1000,
            HASH_FISICO_OFICIAL_J2000,
            HASH_JOGOS_OFICIAL_J2000,
            HASH_DOCUMENTO_OFICIAL_J2000,
            HASH_FISICO_OFICIAL_J5000,
            HASH_JOGOS_OFICIAL_J5000,
            HASH_DOCUMENTO_OFICIAL_J5000,
        )
        for h in todos_hashes:
            _exigir(len(h) == 64, f"Hash oficial nao tem 64 caracteres hex: {h}")

        simbolos_rev6 = (
            "_obterRegistroCatalogoLotofacilEstatico",
            "_isAmbienteEstaticoLotofacil",
            "_sha256HexNavegadorLotofacil",
            "_carregarEVerificarCatalogoEstatico",
            "_aplicarBloqueioGeradorEstaticoLotofacil",
            "window.crypto.subtle.digest('SHA-256'",
            "OFF_STANDBY (ESTATICO)",
            "Gerador dinâmico LOTOFÁCIL MODO 4 permanentemente bloqueado no modo estático",
        )
        for nome, txt in (("js/ui.js", ui_txt), ("B2B_Loterias_Mobile.html", mob_txt)):
            ini = txt.index("    _initLotofacilModo4Controls() {")
            fim = txt.index("// Export removed for global script compatibility", ini)
            bloco = txt[ini:fim]
            for h in todos_hashes:
                _exigir(h in bloco, f"Hash oficial {h} ausente no bloco MODO 4 de {nome}.")
            for simb in simbolos_rev6:
                _exigir(simb in bloco, f"Simbolo/guarda Rev6 '{simb}' ausente em {nome}.")
            for proibido in ("MotorLotofacilB2BEngine", "LotofacilDualStrategy", "Math.random"):
                _exigir(proibido not in bloco, f"Fallback proibido '{proibido}' encontrado em {nome}.")

    def test_03_zip_mobile_sincronizado_e_crc_ok(self) -> None:
        mob_html = os.path.join(BASE_DIR, "B2B_Loterias_Mobile.html")
        mob_zip = os.path.join(BASE_DIR, "B2B_Loterias_Mobile.zip")
        _exigir(os.path.isfile(mob_zip), "B2B_Loterias_Mobile.zip ausente.")
        h_disk = _sha256_arquivo(mob_html)
        with zipfile.ZipFile(mob_zip, "r") as zf:
            _exigir(zf.testzip() is None, "CRC invalido em B2B_Loterias_Mobile.zip.")
            h_zip = hashlib.sha256(zf.read("B2B_Loterias_Mobile.html")).hexdigest()
            _exigir(h_zip == h_disk, "HTML extraido do ZIP diverge de B2B_Loterias_Mobile.html em disco.")

    def test_04_servidor_estatico_puro_serve_bytes_exatos_sem_api_8000(self) -> None:
        handler = partial(_SilenciosoHandler, directory=BASE_DIR)
        srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        porta = srv.server_port
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        try:
            esperados = {
                1000: (HASH_FISICO_OFICIAL_J1000, HASH_JOGOS_OFICIAL_J1000, HASH_DOCUMENTO_OFICIAL_J1000),
                2000: (HASH_FISICO_OFICIAL_J2000, HASH_JOGOS_OFICIAL_J2000, HASH_DOCUMENTO_OFICIAL_J2000),
                5000: (HASH_FISICO_OFICIAL_J5000, HASH_JOGOS_OFICIAL_J5000, HASH_DOCUMENTO_OFICIAL_J5000),
            }
            for tam, (hf, hj, hd) in esperados.items():
                url = f"http://127.0.0.1:{porta}/catalogo_lotofacil_10000/lotofacil_carteira_{tam}.json"
                with urllib.request.urlopen(url, timeout=10) as resp:
                    _exigir(resp.status == 200, f"HTTP inesperado para J={tam}: {resp.status}")
                    raw = resp.read()
                _exigir(hashlib.sha256(raw).hexdigest() == hf, f"Hash fisico HTTP divergiu para J={tam}.")
                doc = json.loads(raw.decode("utf-8"))
                jogos = doc["jogos"]
                _exigir(len(jogos) == tam, f"Quantidade de jogos divergente para J={tam}.")
                h_jog_obs = hashlib.sha256(json.dumps(jogos, separators=(",", ":")).encode("utf-8")).hexdigest()
                _exigir(h_jog_obs == hj, f"Hash canonico de jogos divergiu para J={tam}.")
                _exigir(doc.get("sha256_documento_catalogo") == hd, f"Campo sha256_documento_catalogo divergiu para J={tam}.")
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    unittest.main()
