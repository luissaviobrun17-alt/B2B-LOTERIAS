# -*- coding: utf-8 -*-
"""
SUITE EXCLUSIVA DE TESTES: INSTALACAO EXPERIMENTAL ISOLADA J=5.000 (NIVEL 1)
============================================================================
Valida integralmente as 8 condicoes do Nivel 1 para a carteira selecionada
pela Regra A (B32 / seed 2029) em catalogo_lotofacil_10000/:

  1. Desacoplamento AST de leitor_experimental_5000.py (sem importar leitor.py).
  2. Triplo hash SHA-256 (fisico, jogos canonicos = 99852abc...9d6c..., documento)
     e manifesto fisico .sha256.
  3. Igualdade exata de conjunto dos 5.000 jogos antes e depois do empacotamento,
     com preservacao binaria da copia experimental original.
  4. Esquema oficial v2.0 (20 chaves), leitura direta e latencia controlada.
  5. Regras oficiais da Caixa, unicidade 100%, consecutivos <= 6, SS_obs = 0,
     equilibrio de 300 pares [1748, 1752] e coberturas t=1..4 = 100%.
  6. Tripla validacao pos-empacotamento contra Etapa 2 congelada (<= 1e-12).
  7. Restauracao exclusiva via custodia isolada de J=5.000 (com simulacao segura
     de corrupcao em diretorio temporario + conferencia do arquivo oficial).
  8. Governanca OFF_STANDBY e nao regressao de J=1.000, J=2.000, rev4 e Etapas 1-5.
"""

from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
import tempfile
import time
from typing import Set, Tuple
import unittest

from catalogo_lotofacil_10000.leitor_experimental_5000 import (
    CAMINHO_BACKUP_5000,
    CAMINHO_CATALOGO_5000,
    CAMINHO_MANIFESTO_5000,
    HASH_DOCUMENTO_OFICIAL_J5000,
    HASH_FISICO_OFICIAL_J5000,
    HASH_JOGOS_OFICIAL_J5000,
    IDENTIFICADOR_CANONICO_J5000,
    ErroIntegridadeCatalogo5000,
    carregar_documento_catalogo_5000,
    obter_carteira_oficial_5000,
    obter_status_governanca_5000,
    restaurar_catalogo_5000_do_backup,
    verificar_integridade_catalogo_5000,
)
from lotofacil_modo4.etapa1_regras_oficiais import validar_aposta_lotofacil
from lotofacil_modo4.etapa2_funcao_objetivo import avaliar_carteira_etapa2
from lotofacil_modo4.promocao_producao import verificar_integridade_promocao

REPO = Path(__file__).resolve().parent.parent
ARQ_LEITOR_5000 = REPO / "catalogo_lotofacil_10000" / "leitor_experimental_5000.py"
ARQ_COPIA_ORIGEM = (
    CAMINHO_BACKUP_5000.parent
    / "origem_experimental_b32_seed2029"
    / "carteira_J5000_ciclo2_B32_seed2029.json"
)
SHA_ORIGEM_BINARIO = "44ba552b0fdcee3b3f66911a22cbe6f1a3934f10473f7c39e052934e3d46a3ac"
SHA_JOGOS_REFERENCIA_9D6C = "99852abc12e044b6a36353c5c62b66cf2d1e2a9a9d6c3954e1fdc5ab3c9dee7d"


def _sha256_arquivo(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 16), b""):
            h.update(bloco)
    return h.hexdigest()


def _max_consecutivas(jg: Tuple[int, ...]) -> int:
    run = 1
    mx = 1
    for i in range(1, len(jg)):
        if jg[i] == jg[i - 1] + 1:
            run += 1
            if run > mx:
                mx = run
        else:
            run = 1
    return mx


class TestLotofacilModo4Catalogo5000Isolado(unittest.TestCase):
    """Suite dedicada da instalacao experimental isolada de J=5.000 (Nivel 1)."""

    doc: dict = {}
    jogos: list = []

    @classmethod
    def setUpClass(cls) -> None:
        cls.doc = carregar_documento_catalogo_5000(auto_recuperar=False)
        cls.jogos = obter_carteira_oficial_5000(auto_recuperar=False)

    def test_01_desacoplamento_ast_leitor_experimental(self) -> None:
        """Condicao 4: leitor_experimental_5000.py nao importa leitor.py nem modulos da API."""
        tree = ast.parse(ARQ_LEITOR_5000.read_text(encoding="utf-8"))
        proibidos = {"leitor", "integracao_api", "api", "promocao_producao", "catalogo_lotofacil_10000"}
        encontrados = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    for parte in alias.name.split("."):
                        if parte in proibidos:
                            encontrados.add(alias.name)
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                for parte in mod.split("."):
                    if parte in proibidos:
                        encontrados.add(mod)
                for alias in node.names:
                    if alias.name in proibidos:
                        encontrados.add(f"{mod}.{alias.name}")
        self.assertEqual(encontrados, set(), f"Importacoes proibidas detectadas: {encontrados}")

    def test_02_triplo_hash_distinto_e_manifesto_fisico(self) -> None:
        """Condicao 2: valida os tres hashes distintos (fisico, jogos e documento) e o .sha256."""
        self.assertEqual(HASH_JOGOS_OFICIAL_J5000, SHA_JOGOS_REFERENCIA_9D6C)
        self.assertNotEqual(HASH_FISICO_OFICIAL_J5000, HASH_JOGOS_OFICIAL_J5000)
        self.assertNotEqual(HASH_FISICO_OFICIAL_J5000, HASH_DOCUMENTO_OFICIAL_J5000)
        self.assertNotEqual(HASH_JOGOS_OFICIAL_J5000, HASH_DOCUMENTO_OFICIAL_J5000)

        valido, rel = verificar_integridade_catalogo_5000()
        self.assertTrue(valido, f"Auditoria J=5.000 falhou: {rel}")
        self.assertEqual(rel["status_geral"], "INTEGRO")
        self.assertTrue(rel["hash_fisico_valido"])
        self.assertTrue(rel["hash_jogos_valido"])
        self.assertTrue(rel["hash_documento_valido"])
        self.assertTrue(rel["ordenacao_lexicografica_valida"])
        self.assertEqual(rel["total_jogos"], 5000)
        self.assertEqual(rel["jogos_unicos"], 5000)

        self.assertTrue(CAMINHO_MANIFESTO_5000.is_file())
        linha_sha = CAMINHO_MANIFESTO_5000.read_text(encoding="utf-8").strip()
        self.assertEqual(linha_sha, f"{HASH_FISICO_OFICIAL_J5000}  lotofacil_carteira_5000.json")

    def test_03_identidade_exata_conjunto_antes_e_depois_empacotamento(self) -> None:
        """Condicoes 1 e 3: copia binaria original preservada e conjunto exato de 5.000 bilhetes."""
        self.assertTrue(ARQ_COPIA_ORIGEM.is_file(), "Copia binaria da origem experimental ausente.")
        self.assertEqual(_sha256_arquivo(ARQ_COPIA_ORIGEM), SHA_ORIGEM_BINARIO)

        doc_orig = json.loads(ARQ_COPIA_ORIGEM.read_text(encoding="utf-8"))
        set_orig = {tuple(sorted(int(d) for d in g)) for g in doc_orig["jogos"]}
        set_novo = {tuple(int(d) for d in g) for g in self.jogos}

        self.assertEqual(len(doc_orig["jogos"]), 5000)
        self.assertEqual(len(set_orig), 5000)
        self.assertEqual(len(self.jogos), 5000)
        self.assertEqual(len(set_novo), 5000)
        self.assertEqual(set_novo, set_orig, "Conjunto de bilhetes divergiu apos empacotamento!")
        self.assertEqual(self.jogos, sorted(self.jogos))

    def test_04_esquema_oficial_v2_e_latencia_leitura(self) -> None:
        """Valida esquema 2.0 (20 chaves obrigatorias) e desempenho de leitura direta."""
        chaves_obrigatorias = {
            "identificador",
            "versao_formato",
            "modalidade",
            "modo",
            "quantidade_jogos",
            "tamanho_aposta",
            "pool",
            "fixas",
            "bloqueadas",
            "pesos",
            "algoritmo_utilizado",
            "semente",
            "b_cand_utilizado",
            "orcamento_max_avaliacoes",
            "sha256_jogos_canonicos",
            "sha256_documento_catalogo",
            "telemetria",
            "metricas_qualidade",
            "tripla_validacao",
            "jogos",
        }
        self.assertTrue(chaves_obrigatorias.issubset(set(self.doc.keys())))
        self.assertEqual(self.doc["identificador"], IDENTIFICADOR_CANONICO_J5000)
        self.assertEqual(self.doc["versao_formato"], "2.0")
        self.assertEqual(self.doc["modalidade"], "LOTOFACIL")
        self.assertEqual(self.doc["modo"], 4)
        self.assertEqual(self.doc["quantidade_jogos"], 5000)
        self.assertEqual(self.doc["tamanho_aposta"], 15)
        self.assertEqual(self.doc["pool"], list(range(1, 26)))
        self.assertEqual(self.doc["semente"], 2029)
        self.assertEqual(self.doc["b_cand_utilizado"], 32)
        self.assertEqual(self.doc["sha256_jogos_canonicos"], HASH_JOGOS_OFICIAL_J5000)
        self.assertEqual(self.doc["sha256_documento_catalogo"], HASH_DOCUMENTO_OFICIAL_J5000)

        t0 = time.perf_counter()
        carteira = obter_carteira_oficial_5000(auto_recuperar=False)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        self.assertEqual(len(carteira), 5000)
        self.assertLess(dt_ms, 500.0, f"Tempo de carregamento muito elevado: {dt_ms:.2f} ms")

    def test_05_regras_caixa_consecutivos_equilibrio_e_coberturas(self) -> None:
        """Valida regras da Caixa, consecutivos <= 6, SS_obs=0, pares [1748,1752] e t=1..4=100%."""
        cont_d = [0] * 26
        cont_pares = {}
        t1: Set[int] = set()
        t2: Set[Tuple[int, int]] = set()
        t3: Set[Tuple[int, int, int]] = set()
        t4: Set[Tuple[int, int, int, int]] = set()

        max_seq_global = 0
        for jg in self.jogos:
            val = validar_aposta_lotofacil(jg)
            self.assertEqual(len(val), 15)
            ms = _max_consecutivas(val)
            if ms > max_seq_global:
                max_seq_global = ms
            for d in val:
                cont_d[d] += 1
            t1.update(val)
            for i in range(15):
                a = val[i]
                for j in range(i + 1, 15):
                    b = val[j]
                    cont_pares[(a, b)] = cont_pares.get((a, b), 0) + 1
                    t2.add((a, b))
                    if len(t3) < 2300 or len(t4) < 12650:
                        for k in range(j + 1, 15):
                            c = val[k]
                            t3.add((a, b, c))
                            if len(t4) < 12650:
                                for l in range(k + 1, 15):
                                    t4.add((a, b, c, val[l]))

        self.assertLessEqual(max_seq_global, 6)
        self.assertEqual(min(cont_d[1:]), 3000)
        self.assertEqual(max(cont_d[1:]), 3000)
        self.assertEqual(len(t1), 25)
        self.assertEqual(len(t2), 300)
        self.assertEqual(len(t3), 2300)
        self.assertEqual(len(t4), 12650)
        self.assertEqual(len(cont_pares), 300)
        self.assertEqual(min(cont_pares.values()), 1748)
        self.assertEqual(max(cont_pares.values()), 1752)

    def test_06_tripla_validacao_pos_empacotamento_contra_etapa2(self) -> None:
        """Valida F_MODO4 diretamente pela Etapa 2 congelada sobre o JSON empacotado (<= 1e-12)."""
        av_e2 = avaliar_carteira_etapa2(self.jogos, pool=range(1, 26))
        f_e2 = float(av_e2["funcao_objetivo_F"])
        f_reg = float(self.doc["tripla_validacao"]["f_etapa2"])

        self.assertLessEqual(abs(f_e2 - f_reg), 1e-12)
        self.assertGreaterEqual(f_e2, 0.9650)
        self.assertAlmostEqual(f_e2, 0.9663477096285761, places=12)
        self.assertGreaterEqual(av_e2["componentes"]["probabilidade_conjunta"], 0.9867)
        self.assertGreaterEqual(av_e2["componentes"]["diversificacao_sobreposicao"], 0.9895)
        self.assertEqual(av_e2["componentes"]["cobertura_combinatoria"], 1.0)
        self.assertEqual(av_e2["componentes"]["distribuicao_dezenas"], 1.0)
        self.assertTrue(self.doc["tripla_validacao"]["aprovado_tolerancia_1e12"])

    def test_07_restauracao_exclusiva_via_custodia_j5000(self) -> None:
        """Condicao 5: simula corrupcao em destino isolado e valida auto-recuperacao pela custodia J=5.000."""
        self.assertTrue(CAMINHO_BACKUP_5000.is_file())
        self.assertEqual(_sha256_arquivo(CAMINHO_BACKUP_5000), HASH_FISICO_OFICIAL_J5000)

        with tempfile.TemporaryDirectory() as tmp:
            alvo_cat = Path(tmp) / "lotofacil_carteira_5000.json"
            alvo_man = Path(tmp) / "lotofacil_carteira_5000.json.sha256"

            # Corrupcao simulada
            alvo_cat.write_text('{"corrompido": true}\n', encoding="utf-8")
            val_corr, rel_corr = verificar_integridade_catalogo_5000(caminho_catalogo=alvo_cat)
            self.assertFalse(val_corr)
            self.assertEqual(rel_corr["status_geral"], "DIVERGENTE")

            with self.assertRaises(ErroIntegridadeCatalogo5000):
                carregar_documento_catalogo_5000(auto_recuperar=False, caminho_catalogo=alvo_cat)

            # Restauracao exclusiva pela custodia de J=5.000
            ok_rest = restaurar_catalogo_5000_do_backup(
                caminho_catalogo=alvo_cat,
                caminho_manifesto=alvo_man,
                caminho_backup=CAMINHO_BACKUP_5000,
            )
            self.assertTrue(ok_rest)
            val_pos, rel_pos = verificar_integridade_catalogo_5000(caminho_catalogo=alvo_cat)
            self.assertTrue(val_pos)
            self.assertEqual(rel_pos["status_geral"], "INTEGRO")
            self.assertEqual(_sha256_arquivo(alvo_cat), HASH_FISICO_OFICIAL_J5000)
            self.assertTrue(alvo_man.is_file())

    def test_08_governanca_off_standby_e_nao_regressao_rev4(self) -> None:
        """Condicoes 6 e 8: confirma OFF_STANDBY e integridade integral de rev4 e Etapas 1 a 5."""
        gov = obter_status_governanca_5000()
        self.assertEqual(gov["nivel_instalacao"], "NIVEL_1_EXPERIMENTAL_ISOLADO")
        self.assertEqual(gov["estado_operacional"], "OFF_STANDBY")
        self.assertFalse(gov["feature_flag_ativa"])
        self.assertFalse(gov["em_producao"])
        self.assertTrue(gov["desacoplado_de_leitor_oficial"])
        self.assertTrue(gov["integridade_confirmada"])

        integ = verificar_integridade_promocao()
        self.assertTrue(integ["integro"], f"Divergencias na promocao: {integ['divergencias']}")
        self.assertTrue(integ["integro_etapas_1_a_5"])
        self.assertTrue(integ["selo_lotomania_valido"])
        self.assertEqual(integ["divergencias"], [])
        self.assertEqual(integ["verificados_etapas_1_2_3"], 20)
        self.assertEqual(integ["verificados_etapa_4"], 4)
        self.assertEqual(integ["verificados_promocao"], 7)


if __name__ == "__main__":
    unittest.main()
