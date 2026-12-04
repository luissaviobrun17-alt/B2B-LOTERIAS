# -*- coding: utf-8 -*-
"""
SUÍTE DE TESTES OPERACIONAIS NÍVEL 2: CATÁLOGO LOTOFÁCIL J=5.000
================================================================
Validação operacional de ponta a ponta da integração oficial da carteira
canônica J=5.000 (B32 / seed 2029, Regra A) no leitor oficial e na camada
HTTP da API do B2B Loterias, em servidor ASGI uvicorn temporário isolado
(127.0.0.1:0, sem tocar na porta 8000).

Testes executados:
1. Auditoria AST confirmando zero instruções assert nos módulos do Nível 2.
2. Leitura direta, polimórfica e tempo de resposta para J=5.000.
3. Status multicarteira, governança OFF_STANDBY e retrocompatibilidade J=1.000/J=2.000.
4. Consulta paginada, carga integral de 5.000 jogos, hash SHA-256 e validação HTTP 422.
5. Auditoria em tempo real do triplo hash SHA-256 via endpoint /auditoria.
6. Integridade dos metadados, métricas Regra A e tripla validação via /metadados.
7. Restauração isolada via custódia independente preservando J=1.000, J=2.000 e J=5.000.
8. Regime fail-closed HTTP 503 em /api/v1/lotofacil-modo4/gerar e integridade rev4 em /health.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import socket
import threading
import time
from typing import Dict, List, Optional, Tuple
import unittest
import urllib.error
import urllib.request

import uvicorn
from api import app

from catalogo_lotofacil_10000.leitor import (
    CAMINHO_CATALOGO_1000,
    CAMINHO_CATALOGO_2000,
    CAMINHO_CATALOGO_5000,
    CAMINHO_MANIFESTO_5000,
    HASH_DOCUMENTO_OFICIAL_J1000,
    HASH_DOCUMENTO_OFICIAL_J2000,
    HASH_DOCUMENTO_OFICIAL_J5000,
    HASH_FISICO_OFICIAL_J1000,
    HASH_FISICO_OFICIAL_J2000,
    HASH_FISICO_OFICIAL_J5000,
    HASH_JOGOS_OFICIAL_J1000,
    HASH_JOGOS_OFICIAL_J2000,
    HASH_JOGOS_OFICIAL_J5000,
    IDENTIFICADOR_CANONICO_J1000,
    IDENTIFICADOR_CANONICO_J2000,
    IDENTIFICADOR_CANONICO_J5000,
    carregar_documento_catalogo,
    obter_carteira_oficial,
    obter_carteira_oficial_5000,
    verificar_integridade_catalogo,
    verificar_integridade_catalogo_1000,
    verificar_integridade_catalogo_2000,
    verificar_integridade_catalogo_5000,
)

HASH_MANIFESTO_SHA256_J5000 = "232e71db949821dc4891db1d599d9e1029c6eec8efcbd19785c6d2ceeee4c2fa"
DIR_RAIZ_REPO = Path(__file__).resolve().parent.parent


@dataclass
class _ServidorUvicornTemporario:
    port: int
    server: uvicorn.Server
    thread: threading.Thread

    def url(self, caminho: str) -> str:
        return f"http://127.0.0.1:{self.port}{caminho}"


def _iniciar_uvicorn_temporario() -> _ServidorUvicornTemporario:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    port = int(sock.getsockname()[1])
    sock.close()

    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    prazo = time.monotonic() + 10.0
    while time.monotonic() < prazo:
        if server.started:
            return _ServidorUvicornTemporario(port=port, server=server, thread=thread)
        time.sleep(0.02)
    server.should_exit = True
    thread.join(timeout=2.0)
    raise RuntimeError("Servidor uvicorn temporario nao iniciou a tempo.")


def _parar_uvicorn_temporario(srv: _ServidorUvicornTemporario) -> None:
    srv.server.should_exit = True
    srv.thread.join(timeout=5.0)


def _requisitar_http(
    url: str,
    *,
    method: str = "GET",
    headers: Optional[Dict[str, str]] = None,
    data: Optional[bytes] = None,
) -> Tuple[int, Dict[str, str], bytes]:
    req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=15.0) as resp:
            hdrs = {k.lower(): v for k, v in resp.headers.items()}
            return int(resp.status), hdrs, resp.read()
    except urllib.error.HTTPError as err:
        hdrs = {k.lower(): v for k, v in (err.headers.items() if err.headers else [])}
        return int(err.code), hdrs, err.read()


def _sha256_arquivo(caminho: Path) -> str:
    with open(caminho, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


class TestIntegracaoOperacionalCatalogo5000(unittest.TestCase):
    """Bateria de testes operacionais Nível 2 da carteira canônica J=5.000."""

    srv: Optional[_ServidorUvicornTemporario] = None
    carteira_esperada_5000: List[List[int]] = []

    @classmethod
    def setUpClass(cls) -> None:
        cls.srv = _iniciar_uvicorn_temporario()
        cls.carteira_esperada_5000 = obter_carteira_oficial_5000(auto_recuperar=False)

    @classmethod
    def tearDownClass(cls) -> None:
        if cls.srv is not None:
            _parar_uvicorn_temporario(cls.srv)

    def test_01_ast_zero_assert_nivel2(self) -> None:
        """Garante via AST que nenhum arquivo do Nível 2 contém instruções assert."""
        alvos = [
            DIR_RAIZ_REPO / "catalogo_lotofacil_10000" / "leitor.py",
            DIR_RAIZ_REPO / "catalogo_lotofacil_10000" / "integracao_api.py",
            Path(__file__).resolve(),
        ]
        for caminho in alvos:
            self.assertTrue(caminho.is_file(), f"Arquivo ausente para inspeção AST: {caminho}")
            codigo = caminho.read_text(encoding="utf-8")
            arvore = ast.parse(codigo, filename=str(caminho))
            asserts_encontrados = [
                getattr(no, "lineno", -1)
                for no in ast.walk(arvore)
                if isinstance(no, ast.Assert)
            ]
            self.assertEqual(
                asserts_encontrados,
                [],
                f"Encontradas instruções assert em {caminho.name}: linhas {asserts_encontrados}.",
            )

    def test_02_leitura_direta_polimorfica_e_desempenho_5000(self) -> None:
        """Valida leitura direta e polimórfica de J=5.000, unicidade, ordenação e rejeição de tamanhos inválidos."""
        t0 = time.perf_counter()
        carteira_direta = obter_carteira_oficial_5000(auto_recuperar=False)
        duracao_ms = (time.perf_counter() - t0) * 1000.0

        self.assertEqual(len(carteira_direta), 5000, "Devem ser carregados exatamente 5.000 jogos.")
        self.assertLess(duracao_ms, 500.0, f"Tempo de carregamento excessivo para J=5.000: {duracao_ms:.2f} ms.")

        carteira_poli = obter_carteira_oficial(tamanho=5000, auto_recuperar=False)
        self.assertEqual(carteira_poli, carteira_direta, "Leitura polimórfica deve coincidir com a direta.")
        self.assertEqual(carteira_direta, sorted(carteira_direta), "Carteira canônica deve estar ordenada lexicograficamente.")

        jogos_unicos = set(tuple(jg) for jg in carteira_direta)
        self.assertEqual(len(jogos_unicos), 5000, "Não podem existir bilhetes duplicados.")
        for jg in carteira_direta:
            self.assertEqual(len(jg), 15, "Cada aposta deve conter exatamente 15 dezenas.")
            self.assertEqual(len(set(jg)), 15, "Não podem existir dezenas repetidas na aposta.")
            self.assertEqual(jg, sorted(jg), "Dezenas da aposta devem estar ordenadas.")
            self.assertTrue(all(1 <= d <= 25 for d in jg), "Dezenas devem estar no domínio 1..25.")

        serializacao = json.dumps(carteira_direta, separators=(",", ":"))
        hash_jogos = hashlib.sha256(serializacao.encode("utf-8")).hexdigest()
        self.assertEqual(hash_jogos, HASH_JOGOS_OFICIAL_J5000)

        with self.assertRaises(ValueError):
            obter_carteira_oficial(tamanho=3000, auto_recuperar=False)
        with self.assertRaises(ValueError):
            carregar_documento_catalogo(tamanho=3000, auto_recuperar=False)
        with self.assertRaises(ValueError):
            verificar_integridade_catalogo(tamanho=3000)

    def test_03_status_governanca_multicarteira_5000(self) -> None:
        """Valida endpoint /status?tamanho=5000, governança OFF_STANDBY e retrocompatibilidade."""
        code, _, body = _requisitar_http(self.srv.url("/api/v1/lotofacil-catalogo/status?tamanho=5000"))
        self.assertEqual(code, 200)
        data = json.loads(body.decode("utf-8"))

        self.assertTrue(data["sucesso"])
        self.assertEqual(data["catalogo"], IDENTIFICADOR_CANONICO_J5000)
        self.assertEqual(data["quantidade_jogos"], 5000)
        self.assertEqual(data["tamanho_aposta"], 15)
        self.assertEqual(data["pool"], 25)

        gov = data["governanca"]
        self.assertEqual(gov["versao_catalogo"], "3.0-canonica-multicarteira")
        self.assertEqual(gov["estado_operacional"], "OFF_STANDBY")
        self.assertFalse(gov["feature_flag_ativa"])
        self.assertFalse(gov["em_producao"])
        self.assertTrue(gov["integridade_confirmada"])

        # Retrocompatibilidade do campo hashes de topo (aponta para J=1.000)
        self.assertEqual(gov["hashes"]["arquivo_fisico"], HASH_FISICO_OFICIAL_J1000)
        self.assertEqual(gov["hashes"]["jogos_canonicos"], HASH_JOGOS_OFICIAL_J1000)
        self.assertEqual(gov["hashes"]["documento_estrutural"], HASH_DOCUMENTO_OFICIAL_J1000)

        carteiras = gov["carteiras_disponiveis"]
        self.assertEqual(set(carteiras.keys()), {"1000", "2000", "5000"})

        self.assertEqual(carteiras["1000"]["identificador"], IDENTIFICADOR_CANONICO_J1000)
        self.assertTrue(carteiras["1000"]["integro"])
        self.assertEqual(carteiras["1000"]["hashes"]["arquivo_fisico"], HASH_FISICO_OFICIAL_J1000)

        self.assertEqual(carteiras["2000"]["identificador"], IDENTIFICADOR_CANONICO_J2000)
        self.assertTrue(carteiras["2000"]["integro"])
        self.assertEqual(carteiras["2000"]["hashes"]["arquivo_fisico"], HASH_FISICO_OFICIAL_J2000)

        c5000 = carteiras["5000"]
        self.assertEqual(c5000["identificador"], IDENTIFICADOR_CANONICO_J5000)
        self.assertEqual(c5000["quantidade_jogos"], 5000)
        self.assertTrue(c5000["integro"])
        self.assertEqual(c5000["hashes"]["arquivo_fisico"], HASH_FISICO_OFICIAL_J5000)
        self.assertEqual(c5000["hashes"]["jogos_canonicos"], HASH_JOGOS_OFICIAL_J5000)
        self.assertEqual(c5000["hashes"]["documento_estrutural"], HASH_DOCUMENTO_OFICIAL_J5000)

        aud = data["auditoria_resumida"]
        self.assertTrue(aud["integro"])
        self.assertEqual(aud["status"], "INTEGRO")
        self.assertTrue(aud["hash_fisico_valido"])
        self.assertTrue(aud["hash_jogos_valido"])
        self.assertTrue(aud["hash_documento_valido"])

        code_inv, _, _ = _requisitar_http(self.srv.url("/api/v1/lotofacil-catalogo/status?tamanho=3000"))
        self.assertEqual(code_inv, 422)

    def test_04_paginacao_limites_e_leitura_integral_5000(self) -> None:
        """Valida paginação em múltiplos offsets, carga integral de 5.000 jogos e validações HTTP 422."""
        # Página inicial (0 a 99)
        c1, _, b1 = _requisitar_http(
            self.srv.url("/api/v1/lotofacil-catalogo/jogos?tamanho=5000&offset=0&limit=100")
        )
        self.assertEqual(c1, 200)
        d1 = json.loads(b1.decode("utf-8"))
        self.assertEqual(d1["catalogo"], IDENTIFICADOR_CANONICO_J5000)
        self.assertEqual(d1["total_jogos"], 5000)
        self.assertEqual(d1["retornados"], 100)
        self.assertEqual(d1["jogos"], self.carteira_esperada_5000[:100])

        # Página intermediária (2450 a 2549)
        c2, _, b2 = _requisitar_http(
            self.srv.url("/api/v1/lotofacil-catalogo/jogos?tamanho=5000&offset=2450&limit=100")
        )
        self.assertEqual(c2, 200)
        d2 = json.loads(b2.decode("utf-8"))
        self.assertEqual(d2["retornados"], 100)
        self.assertEqual(d2["jogos"], self.carteira_esperada_5000[2450:2550])

        # Página final (4900 a 4999)
        c3, _, b3 = _requisitar_http(
            self.srv.url("/api/v1/lotofacil-catalogo/jogos?tamanho=5000&offset=4900&limit=100")
        )
        self.assertEqual(c3, 200)
        d3 = json.loads(b3.decode("utf-8"))
        self.assertEqual(d3["retornados"], 100)
        self.assertEqual(d3["jogos"], self.carteira_esperada_5000[4900:5000])

        # Página parcial no limite superior (4950 a 4999)
        c4, _, b4 = _requisitar_http(
            self.srv.url("/api/v1/lotofacil-catalogo/jogos?tamanho=5000&offset=4950&limit=100")
        )
        self.assertEqual(c4, 200)
        d4 = json.loads(b4.decode("utf-8"))
        self.assertEqual(d4["retornados"], 50)
        self.assertEqual(d4["jogos"], self.carteira_esperada_5000[4950:5000])

        # Carga integral via HTTP (offset=0, limit=5000) e conferência SHA-256
        c_full, _, b_full = _requisitar_http(
            self.srv.url("/api/v1/lotofacil-catalogo/jogos?tamanho=5000&offset=0&limit=5000")
        )
        self.assertEqual(c_full, 200)
        d_full = json.loads(b_full.decode("utf-8"))
        self.assertEqual(d_full["total_jogos"], 5000)
        self.assertEqual(d_full["retornados"], 5000)
        self.assertEqual(d_full["sha256_jogos_canonicos"], HASH_JOGOS_OFICIAL_J5000)

        jogos_api = d_full["jogos"]
        self.assertEqual(jogos_api, self.carteira_esperada_5000)
        hash_jogos_api = hashlib.sha256(
            json.dumps(jogos_api, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        self.assertEqual(hash_jogos_api, HASH_JOGOS_OFICIAL_J5000)

        # Limites fora do domínio -> HTTP 422
        for rota_invalida in (
            "/api/v1/lotofacil-catalogo/jogos?tamanho=5000&offset=5000",
            "/api/v1/lotofacil-catalogo/jogos?tamanho=5000&limit=0",
            "/api/v1/lotofacil-catalogo/jogos?tamanho=5000&limit=5001",
            "/api/v1/lotofacil-catalogo/jogos?tamanho=3000&offset=0&limit=10",
        ):
            code_err, _, _ = _requisitar_http(self.srv.url(rota_invalida))
            self.assertEqual(code_err, 422, f"Esperado HTTP 422 para {rota_invalida}, obtido {code_err}.")

    def test_05_auditoria_triplo_hash_em_tempo_real_5000(self) -> None:
        """Valida endpoint /auditoria?tamanho=5000 com verificação integral dos três hashes SHA-256."""
        code, _, body = _requisitar_http(self.srv.url("/api/v1/lotofacil-catalogo/auditoria?tamanho=5000"))
        self.assertEqual(code, 200)
        data = json.loads(body.decode("utf-8"))

        self.assertTrue(data["sucesso"])
        self.assertEqual(data["catalogo"], IDENTIFICADOR_CANONICO_J5000)
        aud = data["auditoria"]
        self.assertTrue(aud["arquivo_existe"])
        self.assertTrue(aud["hash_fisico_valido"])
        self.assertTrue(aud["hash_jogos_valido"])
        self.assertTrue(aud["hash_documento_valido"])
        self.assertEqual(aud["hash_fisico_observado"], HASH_FISICO_OFICIAL_J5000)
        self.assertEqual(aud["hash_jogos_observado"], HASH_JOGOS_OFICIAL_J5000)
        self.assertEqual(aud["hash_documento_observado"], HASH_DOCUMENTO_OFICIAL_J5000)
        self.assertEqual(aud["total_jogos"], 5000)
        self.assertEqual(aud["jogos_unicos"], 5000)
        self.assertEqual(aud["status_geral"], "INTEGRO")

        code_inv, _, _ = _requisitar_http(self.srv.url("/api/v1/lotofacil-catalogo/auditoria?tamanho=3000"))
        self.assertEqual(code_inv, 422)

    def test_06_metadados_regra_a_e_tripla_validacao_5000(self) -> None:
        """Valida endpoint /metadados?tamanho=5000, confirmando Regra A (B32/2029) e tripla validação."""
        code, _, body = _requisitar_http(self.srv.url("/api/v1/lotofacil-catalogo/metadados?tamanho=5000"))
        self.assertEqual(code, 200)
        data = json.loads(body.decode("utf-8"))

        self.assertTrue(data["sucesso"])
        self.assertEqual(data["identificador"], IDENTIFICADOR_CANONICO_J5000)
        self.assertEqual(data["versao_formato"], "2.0")
        self.assertEqual(data["semente_utilizada"], 2029)
        self.assertEqual(data["b_cand_utilizado"], 32)
        self.assertEqual(data["orcamento_max_avaliacoes"], 167484)
        self.assertEqual(data["sha256_jogos_canonicos"], HASH_JOGOS_OFICIAL_J5000)
        self.assertEqual(data["sha256_documento_catalogo"], HASH_DOCUMENTO_OFICIAL_J5000)

        mq = data["metricas_qualidade"]
        self.assertEqual(mq["duplicatas"], 0)
        self.assertEqual(mq["unicidade_pct"], 100.0)
        self.assertEqual(mq["cobertura_t1_pct"], 100.0)
        self.assertEqual(mq["cobertura_t2_pct"], 100.0)
        self.assertEqual(mq["cobertura_t3_pct"], 100.0)
        self.assertEqual(mq["cobertura_t4_pct"], 100.0)
        self.assertEqual(mq["quadras_cobertas"], 12650)
        self.assertEqual(mq["ss_minimo"], 0.0)
        self.assertEqual(mq["ss_observado"], 0.0)
        self.assertEqual(mq["maior_sequencia_consecutiva"], 6)
        self.assertEqual(mq["jogos_seq_ge_7"], 0)
        self.assertEqual(mq["k_max"], 13)
        self.assertEqual(mq["pares_eq_14"], 0)
        self.assertEqual(mq["pares_eq_13"], 16201)
        self.assertEqual(mq["pares_300_min"], 1748)
        self.assertEqual(mq["pares_300_max"], 1752)
        self.assertAlmostEqual(mq["pares_300_cv_pct"], 0.0528, places=4)
        self.assertEqual(mq["assinaturas_distintas"], 286)
        self.assertAlmostEqual(mq["funcao_objetivo_F"], 0.966347709629, places=9)

        tv = data["tripla_validacao"]
        self.assertTrue(tv["aprovado_tolerancia_1e12"])
        self.assertLessEqual(tv["divergencia_e4_e2"], 1e-12)
        self.assertLessEqual(tv["divergencia_e4_ref"], 1e-12)
        self.assertLessEqual(tv["divergencia_e2_ref"], 1e-12)

        tel = data["telemetria"]
        self.assertEqual(tel["politica_selecao"], "REGRA_A_JUIZ_OFICIAL_ESTRITO")
        self.assertEqual(tel["teto_consecutivos"], 6)

        code_inv, _, _ = _requisitar_http(self.srv.url("/api/v1/lotofacil-catalogo/metadados?tamanho=3000"))
        self.assertEqual(code_inv, 422)

    def test_07_restauracao_isolada_custodia_5000(self) -> None:
        """Valida POST /restaurar?tamanho=5000 preservando integralmente J=1.000, J=2.000 e J=5.000."""
        sha_1000_antes = _sha256_arquivo(CAMINHO_CATALOGO_1000)
        sha_2000_antes = _sha256_arquivo(CAMINHO_CATALOGO_2000)
        sha_5000_antes = _sha256_arquivo(CAMINHO_CATALOGO_5000)
        sha_man_5000_antes = _sha256_arquivo(CAMINHO_MANIFESTO_5000)

        code, _, body = _requisitar_http(
            self.srv.url("/api/v1/lotofacil-catalogo/restaurar?tamanho=5000"),
            method="POST",
            data=b"{}",
        )
        self.assertEqual(code, 200)
        data = json.loads(body.decode("utf-8"))
        self.assertTrue(data["sucesso"])
        self.assertEqual(data["auditoria_pos_restauracao"]["status_geral"], "INTEGRO")

        valido_5000, rel_5000 = verificar_integridade_catalogo_5000()
        valido_1000, _ = verificar_integridade_catalogo_1000()
        valido_2000, _ = verificar_integridade_catalogo_2000()
        self.assertTrue(valido_5000)
        self.assertTrue(valido_1000)
        self.assertTrue(valido_2000)
        self.assertEqual(rel_5000["status_geral"], "INTEGRO")

        self.assertEqual(_sha256_arquivo(CAMINHO_CATALOGO_1000), sha_1000_antes)
        self.assertEqual(_sha256_arquivo(CAMINHO_CATALOGO_2000), sha_2000_antes)
        self.assertEqual(_sha256_arquivo(CAMINHO_CATALOGO_5000), sha_5000_antes)
        self.assertEqual(_sha256_arquivo(CAMINHO_CATALOGO_5000), HASH_FISICO_OFICIAL_J5000)
        self.assertEqual(_sha256_arquivo(CAMINHO_MANIFESTO_5000), sha_man_5000_antes)
        self.assertEqual(_sha256_arquivo(CAMINHO_MANIFESTO_5000), HASH_MANIFESTO_SHA256_J5000)

        code_inv, _, _ = _requisitar_http(
            self.srv.url("/api/v1/lotofacil-catalogo/restaurar?tamanho=3000"),
            method="POST",
            data=b"{}",
        )
        self.assertEqual(code_inv, 422)

    def test_08_fail_closed_gerar_http_503_e_integridade_rev4(self) -> None:
        """Confirma regime fail-closed HTTP 503 em /gerar e integridade integral de rev4 em /health."""
        code_gerar, _, body_gerar = _requisitar_http(
            self.srv.url("/api/v1/lotofacil-modo4/gerar"),
            method="POST",
            headers={"Content-Type": "application/json"},
            data=json.dumps({"quantidade_jogos": 10}).encode("utf-8"),
        )
        self.assertEqual(code_gerar, 503)
        err_data = json.loads(body_gerar.decode("utf-8"))
        self.assertFalse(err_data["sucesso"])
        self.assertEqual(err_data["erro"], "LOTOFACIL_MODO4_DESATIVADO")
        self.assertEqual(err_data["motivo"], "feature_flag_desativada")
        self.assertEqual(err_data["jogos"], [])
        self.assertEqual(err_data["quantidade_entregue"], 0)
        self.assertFalse(err_data["fallback_executado"])
        self.assertFalse(err_data["feature_flag_ativa"])

        code_health, _, body_health = _requisitar_http(self.srv.url("/health"))
        self.assertEqual(code_health, 200)
        health = json.loads(body_health.decode("utf-8"))
        self.assertEqual(health["status"], "ok")
        self.assertTrue(health["modo4"]["selo_valido"])

        lf4 = health["lotofacil_modo4"]
        self.assertFalse(lf4["disponivel"])
        self.assertFalse(lf4["feature_flag_ativa"])
        self.assertEqual(lf4["status"], "desativado_por_feature_flag")
        self.assertTrue(lf4["integridade_verificada"])
        self.assertTrue(lf4["integridade_etapas_1_a_5_valida"])
        self.assertTrue(lf4["selo_lotomania_valido"])
        self.assertTrue(lf4["manifesto_promocao_presente"])
        self.assertEqual(lf4["divergencias_integridade"], [])


if __name__ == "__main__":
    unittest.main()
