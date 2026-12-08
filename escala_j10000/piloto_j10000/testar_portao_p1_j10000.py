# -*- coding: utf-8 -*-
"""
SUITE DE VALIDACAO DO PORTAO P1 (EXCLUSIVAMENTE EM SCRATCH/ESCALA_J10000/PILOTO_J10000/)
=======================================================================================
Valida integralmente o motor isolado Ciclo 2 sob trava fail-closed MAX_J_AUTORIZADO = 500:
  - Teste 0: Trava fail-closed J <= 500 (construtor, carregamento, mutacao e CLI) com
    testes negativos obrigatorios para J=501, J=5.000 e J=10.000;
  - Parte A: Casos-limite dirigidos nas 6 componentes (colisoes/cancelamentos S_div_est,
    min_cov4 <= 2 com fallback exato, SS_obs != 0, duplicata, d_h14 > 0), rollback integral
    de 30 itens com proibicao irreversivel de retomada e 3 injecoes deliberadas de falha;
  - Parte B: 1.200 trocas acopladas segregadas (J=250 e J=500 x 3 sementes x 200 trocas),
    comparando cada troca contra `avaliar_carteira_etapa2` congelada (<= 1e-12) e
    recomputacao independente de todas as 25 estruturas mutaveis;
  - Parte C: Determinismo entre processos independentes com PYTHONHASHSEED=1 vs 42
    em J=250 e J=500 verificando todos os 5 eixos;
  - Parte D: AST zero `assert`, execucao dual `python` e `python -O`, telemetria Windows
    GetProcessMemoryInfo sem tracemalloc e custodia inalterada da Etapa 2 e da selagem 7/7.
"""
from __future__ import annotations

import ast
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import time
from typing import Any, Dict, List, Tuple

DIR_PILOTO = Path(__file__).resolve().parent
DIR_J10K = DIR_PILOTO.parent
REPO_ROOT = Path(r"C:\Users\Luis Brun\Desktop\GitHub\B2B LOTERIAS")
ARQ_ETAPA2 = REPO_ROOT / "lotofacil_modo4" / "etapa2_funcao_objetivo.py"
ARQ_SELADOR = DIR_J10K / "congelar_especificacao_j10000.py"
ARQ_MOTOR = DIR_PILOTO / "motor_ciclo2_j10000.py"
OUT_JSON = DIR_PILOTO / "relatorio_portao_p1_j10000.json"

if str(DIR_PILOTO) not in sys.path:
    sys.path.insert(0, str(DIR_PILOTO))
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import motor_ciclo2_j10000 as mmod  # noqa: E402
from lotofacil_modo4.etapa2_funcao_objetivo import avaliar_carteira_etapa2  # noqa: E402

POOL_25 = tuple(range(1, 26))
TOL_1E12 = 1e-12


def exigir(cond: bool, msg: str) -> None:
    if not cond:
        raise RuntimeError(f"PORTAO P1 FALHOU: {msg}")


def sha256_arquivo(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def avaliar_etapa2_simples(jogos: List[Tuple[int, ...]]) -> Dict[str, Any]:
    return avaliar_carteira_etapa2(jogos, pool=POOL_25)


def auditar_ast_zero_assert(scripts: List[Path]) -> Dict[str, Any]:
    rel: Dict[str, Any] = {}
    for arq in scripts:
        tree = ast.parse(arq.read_text(encoding="utf-8"), filename=str(arq))
        linhas = [int(getattr(n, "lineno", -1)) for n in ast.walk(tree) if isinstance(n, ast.Assert)]
        exigir(len(linhas) == 0, f"Instrucao `assert` proibida em {arq.name}: {linhas}")
        rel[arq.name] = {
            "caminho": str(arq),
            "sha256": sha256_arquivo(arq),
            "total_instrucoes_assert": 0,
            "zero_assert_ok": True,
        }
    return {"todos_zero_assert_ok": True, "arquivos": rel}


def verificar_selagem_j10000_intacta() -> Dict[str, Any]:
    cmd = [sys.executable] + ([] if __debug__ else ["-O"]) + [str(ARQ_SELADOR), "--verificar"]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    exigir(proc.returncode == 0, f"Verificacao da selagem falhou: {proc.stderr}")
    dados = json.loads(proc.stdout)
    exigir(dados.get("verificacao_integridade_7_arquivos_ok") is True, "Selagem 7/7 nao ok")
    return dados


def teste0_trava_fail_closed_j500() -> Dict[str, Any]:
    resultados: Dict[str, Any] = {}
    for j_invalido in (501, 5_000, 10_000):
        # 1) Via construtor
        bloq_ctor = False
        msg_ctor = ""
        try:
            mmod.MotorCiclo2J10000(j_invalido)
        except RuntimeError as exc:
            bloq_ctor = "ESCALA_BLOQUEADA_PORTAO_P1" in str(exc)
            msg_ctor = str(exc)
        exigir(bloq_ctor, f"Construtor nao bloqueou J={j_invalido}")

        # 2) Via parametro externo CLI do runner
        cmd = [sys.executable] + ([] if __debug__ else ["-O"]) + [str(Path(__file__).resolve()), "--teste-escala", str(j_invalido)]
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        bloq_cli = (proc.returncode != 0) and ("ESCALA_BLOQUEADA_PORTAO_P1" in (proc.stdout + proc.stderr))
        exigir(bloq_cli, f"CLI runner nao bloqueou J={j_invalido}: rc={proc.returncode}, out={proc.stdout}, err={proc.stderr}")

        resultados[f"J_{j_invalido}"] = {
            "construtor_bloqueado_fail_closed": bloq_ctor,
            "cli_runner_bloqueado_fail_closed": bloq_cli,
            "mensagem_construtor": msg_ctor,
        }

    # 3) Tentativa de contorno via mutacao pos-construcao e carregamento alternativo
    m_mut = mmod.MotorCiclo2J10000(10)
    m_mut.j_alvo = 10_000
    bloq_mut_f1 = False
    try:
        m_mut.executar_fase1_construtiva_auxiliar(semente=1)
    except RuntimeError as exc:
        bloq_mut_f1 = "ESCALA_BLOQUEADA_PORTAO_P1" in str(exc)
    exigir(bloq_mut_f1, "Mutacao pos-construcao nao bloqueada na Fase 1")

    bloq_carregar = False
    try:
        m_mut2 = mmod.MotorCiclo2J10000(500)
        m_mut2.carregar_carteira_existente([(1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 15, 16, 17)] * 501)
    except RuntimeError as exc:
        bloq_carregar = "ESCALA_BLOQUEADA_PORTAO_P1" in str(exc)
    exigir(bloq_carregar, "carregar_carteira_existente nao bloqueou 501 jogos")

    resultados["contorno_mutacao_pos_construcao_bloqueado"] = bloq_mut_f1
    resultados["contorno_carregar_501_bloqueado"] = bloq_carregar
    resultados["todos_testes_negativos_escala_ok"] = True
    return resultados


def _procurar_troca_por_condicao(
    motor: mmod.MotorCiclo2J10000,
    rng: random.Random,
    cond_fn,
    max_tent: int = 80_000,
) -> Tuple[int, int, int, int, Dict[str, Any]]:
    j = len(motor.jogos)
    for _ in range(max_tent):
        idx_i = rng.randrange(j)
        mi = motor.masks[idx_i]
        jz_i = motor.jogos_z[idx_i]
        zu = jz_i[rng.randrange(15)]
        fora_i = [z for z in range(25) if not (mi & mmod._BITS_Z[z])]
        zv = fora_i[rng.randrange(len(fora_i))]
        lj = motor.listas_por_z[zv]
        if not lj:
            continue
        idx_j = lj[rng.randrange(len(lj))]
        if idx_j == idx_i:
            continue
        if motor.masks[idx_j] & mmod._BITS_Z[zu]:
            continue
        prev = motor.prever_troca_acoplada_O1(idx_i, idx_j, zu, zv)
        if not prev["valida"]:
            continue
        if cond_fn(motor, idx_i, idx_j, zu, zv, prev):
            return idx_i, idx_j, zu, zv, prev
    raise RuntimeError("Nao foi possivel localizar troca para o caso-limite solicitado.")


def _comparar_previsao_com_etapa2(
    motor: mmod.MotorCiclo2J10000,
    idx_i: int,
    idx_j: int,
    zu: int,
    zv: int,
    prev: Dict[str, Any],
    ev_antes: Dict[str, Any],
) -> Dict[str, Any]:
    """Avalia a carteira candidata pos-troca na Etapa 2 congelada sem mutar `motor` e mede divergencias."""
    old_zi = motor.jogos_z[idx_i]
    old_zj = motor.jogos_z[idx_j]
    new_jgi = tuple(z + 1 for z in sorted([*(z for z in old_zi if z != zu), zv]))
    new_jgj = tuple(z + 1 for z in sorted([*(z for z in old_zj if z != zv), zu]))
    jogos_cand = list(motor.jogos)
    jogos_cand[idx_i] = new_jgi
    jogos_cand[idx_j] = new_jgj

    ev_depois = avaliar_etapa2_simples(jogos_cand)
    div_f = abs(prev["F_previsto"] - ev_depois["funcao_objetivo_F"])
    divs_comp: Dict[str, float] = {}
    for nome, d_pred in prev["deltas_componentes"].items():
        d_real = ev_depois["componentes"][nome] - ev_antes["componentes"][nome]
        divs_comp[nome] = abs(d_pred - d_real)

    return {
        "div_F": div_f,
        "max_div_comp": max(divs_comp.values()),
        "divs_componentes": divs_comp,
        "ev_depois": ev_depois,
    }


def parte_a_casos_limite_rollback_e_fault_injection() -> Dict[str, Any]:
    rng = random.Random(202605)
    out: Dict[str, Any] = {}

    # 1) Teste S_dist: rejeicao explicita quando SS_obs != 0
    m_ss = mmod.MotorCiclo2J10000(50)
    m_ss.executar_fase1_construtiva_auxiliar(semente=77, b_cand_total=16)
    # Forcar SS_obs != 0 se por acaso terminar em 0 (via 1-swap simples se necessario)
    av_ss = m_ss.avaliar_carteira_oficial()
    if abs(av_ss["ss_obs"]) <= 1e-12:
        # Aplicar 1-swap valido que altera u_z
        for idx in range(50):
            mi = m_ss.masks[idx]
            zu = m_ss.jogos_z[idx][0]
            feito = False
            for zv in range(25):
                if mi & mmod._BITS_Z[zv]:
                    continue
                nm = (mi ^ mmod._BITS_Z[zu]) | mmod._BITS_Z[zv]
                if nm in m_ss.jogos_set or mmod.tem_consecutivas_acima_de_6(nm):
                    continue
                if all((nm & m_ss.masks[k]).bit_count() <= 13 for k in range(50) if k != idx):
                    m_ss._aplicar_troca_simples(idx, zu, zv)
                    feito = True
                    break
            if feito:
                break
    exigir(m_ss.avaliar_carteira_oficial()["ss_obs"] > 0.0, "Nao conseguiu estado SS_obs > 0 para teste")
    rej_ss = m_ss.prever_troca_acoplada_O1(0, 1, 0, 1)
    exigir(
        (not rej_ss["valida"]) and rej_ss["motivo_rejeicao"] == "PRECONDICAO_SS_OBS_NAO_ZERO",
        f"Falha no bloqueio SS_obs != 0: {rej_ss}",
    )
    out["s_dist_rejeicao_ss_obs_nao_zero_ok"] = True

    # 2) Teste S_cov / S_cb com min_cov4 <= 2 (desativacao automatica do atalho O(1))
    m_cov = mmod.MotorCiclo2J10000(50)
    m_cov.executar_fase1_construtiva_auxiliar(semente=88, b_cand_total=16)
    m_cov.executar_fase2a_equilibrio_ss0(semente=88)
    exigir(m_cov.qtd_cov4_le_2 > 0, "Esperava-se qtd_cov4_le_2 > 0 em J=50")
    ev_cov_antes = avaliar_etapa2_simples(m_cov.jogos)
    ci, cj, czu, czv, prev_cov = _procurar_troca_por_condicao(
        m_cov, rng, lambda m, i, j2, u, v, pr: (not pr["atalho_cov_O1_ativo"])
    )
    cmp_cov = _comparar_previsao_com_etapa2(m_cov, ci, cj, czu, czv, prev_cov, ev_cov_antes)
    exigir(
        cmp_cov["div_F"] <= TOL_1E12 and cmp_cov["max_div_comp"] <= TOL_1E12,
        f"Fallback cov4 <= 2 divergiu: {cmp_cov}",
    )
    out["s_cov_s_cb_fallback_min_cov4_le_2"] = {
        "J": 50,
        "qtd_cov4_le_2": m_cov.qtd_cov4_le_2,
        "atalho_cov_O1_ativo": prev_cov["atalho_cov_O1_ativo"],
        "div_F": cmp_cov["div_F"],
        "max_div_comp": cmp_cov["max_div_comp"],
        "aprovado": True,
    }

    # 3) Casos-limite S_div_est (colisao saida 2->0, colisao entrada 0->2, cancelamento 1->1),
    #    duplicata, d_h14 > 0, fronteira F_MODO4, rollback integral e 3 injecoes de falha em J=250
    m250 = mmod.MotorCiclo2J10000(250)
    m250.executar_fase1_construtiva_auxiliar(semente=2029, b_cand_total=32)
    m250.executar_fase2a_equilibrio_ss0(semente=2029)
    ev_250 = avaliar_etapa2_simples(m250.jogos)

    # 3a) Colisao de saida: sig_i_old == sig_j_old com sig_dict[sig] == 2 e novas assinaturas distintas dela
    def cond_col_saida(m, i, j2, u, v, pr):
        so_i, so_j = m.perfis_sig[i], m.perfis_sig[j2]
        if so_i != so_j or m.sig_dict.get(so_i, 0) != 2:
            return False
        nzi = tuple(sorted([*(z for z in m.jogos_z[i] if z != u), v]))
        nzj = tuple(sorted([*(z for z in m.jogos_z[j2] if z != v), u]))
        sn_i, _, _ = mmod.extrair_assinatura_linha_coluna(tuple(z + 1 for z in nzi))
        sn_j, _, _ = mmod.extrair_assinatura_linha_coluna(tuple(z + 1 for z in nzj))
        return sn_i != so_i and sn_j != so_i

    # 3b) Colisao de entrada: sig_i_new == sig_j_new com sig_dict[sig_new] == 0
    def cond_col_entrada(m, i, j2, u, v, pr):
        nzi = tuple(sorted([*(z for z in m.jogos_z[i] if z != u), v]))
        nzj = tuple(sorted([*(z for z in m.jogos_z[j2] if z != v), u]))
        sn_i, _, _ = mmod.extrair_assinatura_linha_coluna(tuple(z + 1 for z in nzi))
        sn_j, _, _ = mmod.extrair_assinatura_linha_coluna(tuple(z + 1 for z in nzj))
        return sn_i == sn_j and m.sig_dict.get(sn_i, 0) == 0

    # 3c) Cancelamento cruzado: sig_i_new == sig_j_old com sig_dict[sig_j_old] == 1 e sig_i_old != sig_j_old
    def cond_cancelamento(m, i, j2, u, v, pr):
        so_i, so_j = m.perfis_sig[i], m.perfis_sig[j2]
        if so_i == so_j or m.sig_dict.get(so_j, 0) != 1:
            return False
        nzi = tuple(sorted([*(z for z in m.jogos_z[i] if z != u), v]))
        sn_i, _, _ = mmod.extrair_assinatura_linha_coluna(tuple(z + 1 for z in nzi))
        return sn_i == so_j

    casos_sig: Dict[str, Any] = {}
    for nome_c, fn_c in (
        ("colisao_saida_2_para_0", cond_col_saida),
        ("colisao_entrada_0_para_2", cond_col_entrada),
        ("cancelamento_cruzado_1", cond_cancelamento),
    ):
        ti, tj, tu, tv, tprev = _procurar_troca_por_condicao(m250, rng, fn_c, max_tent=120_000)
        tcmp = _comparar_previsao_com_etapa2(m250, ti, tj, tu, tv, tprev, ev_250)
        exigir(
            tcmp["div_F"] <= TOL_1E12 and tcmp["max_div_comp"] <= TOL_1E12,
            f"Caso S_div_est {nome_c} divergiu: {tcmp}",
        )
        casos_sig[nome_c] = {
            "d_sigs": tprev["d_sigs"],
            "div_F": tcmp["div_F"],
            "max_div_comp": tcmp["max_div_comp"],
            "aprovado": True,
        }
    out["s_div_est_casos_limite"] = casos_sig

    # 4) Rejeicao de duplicata e rejeicao de d_h14 > 0 (e inclusao direta p14 > 0)
    # Encontrar dois bilhetes i, j com intersecao 13 (diferenca simetrica {u1, u2} em i e {v1, v2} em j)
    # Trocar u1 -> v1 em i (e v1 -> u1 em j) transforma intersecao entre i e j ou com terceiro!
    # Mais direto: procurar um par (i, j, u, v) onde mi_new tem intersecao 14 com algum k existente.
    rej_p14_ok = False
    for idx_i in range(250):
        mi = m250.masks[idx_i]
        # Procurar k com intersecao 13 com i
        for k in range(250):
            if k == idx_i or (mi & m250.masks[k]).bit_count() != 13:
                continue
            only_i = [z for z in range(25) if (mi & mmod._BITS_Z[z]) and not (m250.masks[k] & mmod._BITS_Z[z])]
            only_k = [z for z in range(25) if (m250.masks[k] & mmod._BITS_Z[z]) and not (mi & mmod._BITS_Z[z])]
            zu, zv = only_i[0], only_k[0]
            nm_i = (mi ^ mmod._BITS_Z[zu]) | mmod._BITS_Z[zv]
            if nm_i in m250.jogos_set or mmod.tem_consecutivas_acima_de_6(nm_i):
                continue
            # Achar parceiro j != k com zv e sem zu
            for idx_j in m250.listas_por_z[zv]:
                if idx_j == idx_i or idx_j == k or (m250.masks[idx_j] & mmod._BITS_Z[zu]):
                    continue
                nm_j = (m250.masks[idx_j] ^ mmod._BITS_Z[zv]) | mmod._BITS_Z[zu]
                if nm_j == nm_i or nm_j in m250.jogos_set or mmod.tem_consecutivas_acima_de_6(nm_j):
                    continue
                pr14 = m250.prever_troca_acoplada_O1(idx_i, idx_j, zu, zv)
                if (not pr14["valida"]) and pr14["motivo_rejeicao"] == "VIOLACAO_INVARIANTE_PARES_14":
                    rej_p14_ok = True
                    break
            if rej_p14_ok:
                break
        if rej_p14_ok:
            break
    exigir(rej_p14_ok, "Nao conseguiu testar rejeicao de d_h14 > 0")

    # Teste de injecao direta de inclusao com intersecao 14 no motor (fail-closed)
    m_inj14 = mmod.MotorCiclo2J10000(10)
    b0 = (0, 1, 3, 4, 6, 7, 9, 10, 12, 13, 15, 16, 18, 19, 21)
    b1_inter14 = (0, 1, 3, 4, 6, 7, 9, 10, 12, 13, 15, 16, 18, 19, 22)
    m_inj14._adicionar_jogo_interno(b0, mmod.mascara_z(b0))
    bloq_incl14 = False
    try:
        m_inj14._adicionar_jogo_interno(b1_inter14, mmod.mascara_z(b1_inter14))
    except RuntimeError as exc:
        bloq_incl14 = "VIOLACAO_INVARIANTE_PARES_14_NA_INCLUSAO" in str(exc)
    exigir(bloq_incl14, "Inclusao direta com intersecao 14 nao foi bloqueada")

    # Teste de rejeicao de duplicata no guarda-corpo
    m_dup = mmod.MotorCiclo2J10000(250)
    m_dup.carregar_carteira_existente(m250.jogos)
    # Construir situacao de duplicata: trocar par onde nm_i == mj_old (impossivel pois mi tem zu e mj tem zv),
    # ou criar uma carteira sintetica de 5 jogos onde nm_i ja existe!
    # Mais direto: em m250, procurar (i, j, u, v) onde nm_i == nm_j (isto ocorre se i e j diferem apenas por u e v -> inter 14, nao existe),
    # ou testar duplicata direta na inclusao:
    bloq_dup_incl = False
    try:
        m_inj14._adicionar_jogo_interno(b0, mmod.mascara_z(b0))
    except RuntimeError as exc:
        bloq_dup_incl = "Duplicata" in str(exc)
    exigir(bloq_dup_incl, "Duplicata na inclusao nao foi bloqueada")

    out["invariante_pares14_e_duplicata"] = {
        "rejeicao_troca_d_h14_positivo_ok": rej_p14_ok,
        "bloqueio_inclusao_intersecao_14_ok": bloq_incl14,
        "bloqueio_duplicata_ok": bloq_dup_incl,
    }

    # 5) Fault injection #1: divergencias deliberadas +2e-12 e +1e-6 em F_previsto devem ser DETECTADAS
    fi, fj, fu, fv, fprev_limpo = _procurar_troca_por_condicao(m250, rng, lambda m, i, j2, u, v, pr: True)
    cmp_limpo = _comparar_previsao_com_etapa2(m250, fi, fj, fu, fv, fprev_limpo, ev_250)
    exigir(cmp_limpo["div_F"] <= TOL_1E12, "Previsao limpa divergiu > 1e-12")

    fprev_2e12 = m250.prever_troca_acoplada_O1(fi, fj, fu, fv, perturbar_F_teste=2e-12)
    cmp_2e12 = _comparar_previsao_com_etapa2(m250, fi, fj, fu, fv, fprev_2e12, ev_250)
    det_2e12 = cmp_2e12["div_F"] > TOL_1E12

    fprev_1e6 = m250.prever_troca_acoplada_O1(fi, fj, fu, fv, perturbar_F_teste=1e-6)
    cmp_1e6 = _comparar_previsao_com_etapa2(m250, fi, fj, fu, fv, fprev_1e6, ev_250)
    det_1e6 = cmp_1e6["div_F"] > TOL_1E12
    exigir(det_2e12 and det_1e6, "Injecao deliberada de falha em F_previsto nao foi detectada!")

    out["fault_injection_guardrail_O1"] = {
        "div_F_limpo": cmp_limpo["div_F"],
        "div_F_injetado_2e12": cmp_2e12["div_F"],
        "detectado_e_rejeitado_2e12": det_2e12,
        "div_F_injetado_1e6": cmp_1e6["div_F"],
        "detectado_e_rejeitado_1e6": det_1e6,
    }

    # 6) Rollback integral de 30 itens + proibicao irreversivel de retomada +
    #    Fault injection #2 (corrupcao em u_mat e sig_dict preservando masks) +
    #    Fault injection #3 (truncamento incorreto de log_trocas)
    rng_snap = random.Random(999)
    snap_ok = m250.capturar_snapshot_30_itens(rng_snap)
    # Aplicar 5 trocas reais validas
    for stp in range(5):
        ti, tj, tu, tv, _ = _procurar_troca_por_condicao(m250, rng, lambda m, i, j2, u, v, pr: True)
        m250.aplicar_troca_acoplada_confirmada("2C_TESTE", stp, ti, tj, tu, tv)
    exigir(len(m250.log_trocas) == snap_ok["log_trocas_len"] + 5, "Log de trocas nao avancou em 5")

    # Testar Fault Injection #2 (u_mat corrompido com masks intactas) em clone
    m_fi_umat = mmod.MotorCiclo2J10000(250)
    m_fi_umat.carregar_carteira_existente(m250.jogos)
    m_fi_umat.log_trocas = list(m250.log_trocas)
    det_corrup_umat = False
    try:
        m_fi_umat.restaurar_snapshot_30_itens_e_encerrar_2c(snap_ok, "TESTE_FI_UMAT", corrupcao_teste="u_mat_auxiliar")
    except RuntimeError as exc:
        det_corrup_umat = "REPROVADO_INTEGRIDADE_ROLLBACK" in str(exc)
    exigir(det_corrup_umat, "Corrupcao em u_mat com masks intactas nao foi detectada no rollback!")

    m_fi_sig = mmod.MotorCiclo2J10000(250)
    m_fi_sig.carregar_carteira_existente(m250.jogos)
    m_fi_sig.log_trocas = list(m250.log_trocas)
    det_corrup_sig = False
    try:
        m_fi_sig.restaurar_snapshot_30_itens_e_encerrar_2c(snap_ok, "TESTE_FI_SIG", corrupcao_teste="sig_dict_auxiliar")
    except RuntimeError as exc:
        det_corrup_sig = "REPROVADO_INTEGRIDADE_ROLLBACK" in str(exc)
    exigir(det_corrup_sig, "Corrupcao em sig_dict com masks intactas nao foi detectada no rollback!")

    # Testar Fault Injection #3 (truncamento incorreto de log_trocas)
    m_fi_log = mmod.MotorCiclo2J10000(250)
    m_fi_log.carregar_carteira_existente(m250.jogos)
    m_fi_log.log_trocas = list(m250.log_trocas)
    det_corrup_log = False
    try:
        m_fi_log.restaurar_snapshot_30_itens_e_encerrar_2c(
            snap_ok, "TESTE_FI_LOG", corrupcao_teste="log_trocas_truncamento_errado"
        )
    except RuntimeError as exc:
        det_corrup_log = "REPROVADO_INTEGRIDADE_ROLLBACK" in str(exc)
    exigir(det_corrup_log, "Truncamento incorreto do log_trocas nao foi detectado no rollback!")

    # Executar rollback limpo em m250 e confirmar bloqueio irreversivel de retomada
    rb_res = m250.restaurar_snapshot_30_itens_e_encerrar_2c(snap_ok, "TESTE_ROLLBACK_LIMPO")
    aud_pos_rb = m250.recomputar_e_auditar_estado_interno()
    exigir(aud_pos_rb["estado_interno_ok"], f"Estado interno inconsistente pos-rollback: {aud_pos_rb}")

    retomada_bloqueada = False
    try:
        m250.executar_fase2_refinamento_ciclo2(semente=2029)
    except RuntimeError as exc:
        retomada_bloqueada = "FASE2C_BLOQUEADA_APOS_ROLLBACK" in str(exc)
    exigir(retomada_bloqueada, "Retomada da Fase 2C pos-rollback nao foi bloqueada!")

    out["rollback_30_itens_e_fault_injection"] = {
        "rollback_limpo": rb_res,
        "estado_interno_recomputado_ok": aud_pos_rb["estado_interno_ok"],
        "retomada_fase2c_bloqueada_irreversivelmente": retomada_bloqueada,
        "fault_injection_corrupcao_u_mat_detectada": det_corrup_umat,
        "fault_injection_corrupcao_sig_dict_detectada": det_corrup_sig,
        "fault_injection_log_truncamento_detectada": det_corrup_log,
    }
    return out


def executar_bloco_equivalencia_200_trocas(j_escala: int, semente: int) -> Dict[str, Any]:
    """
    Executa 1 bloco independente (instancia limpa) com exatamente 200 trocas acopladas
    avaliadas contra `avaliar_carteira_etapa2` congelada (<= 1e-12) e recomputacao completa
    de todas as 25 estruturas mutaveis, exercitando trocas aceitas, rejeitadas e 1 rollback.
    """
    t0 = time.perf_counter()
    motor = mmod.MotorCiclo2J10000(j_escala)
    motor.executar_fase1_construtiva_auxiliar(semente=semente, b_cand_total=32)
    motor.executar_fase2a_equilibrio_ss0(semente=semente)

    sha_inicial = mmod.sha256_jogos_canonicos(motor.jogos)
    ev_atual = avaliar_etapa2_simples(motor.jogos)
    f_inicial = float(ev_atual["funcao_objetivo_F"])
    aud_ini = motor.recomputar_e_auditar_estado_interno()
    exigir(aud_ini["estado_interno_ok"], f"Estado inicial invalido J={j_escala} seed={semente}: {aud_ini}")

    rng = random.Random(semente * 1009 + j_escala)
    h_ops = hashlib.sha256()

    max_div_f = 0.0
    max_div_comp = {k: 0.0 for k in mmod._PESOS_OFICIAIS_ETAPA2}
    n_aceitas = 0
    n_rejeitadas = 0
    n_revertidas = 0
    erros_estado = 0
    snap_rollback = None
    trocas_desde_snap = 0

    for passo in range(1, 201):
        # Capturar snapshot no passo 180 para testar rollback controlado no passo 195
        if passo == 180:
            snap_rollback = motor.capturar_snapshot_30_itens(rng)
            trocas_desde_snap = 0

        idx_i, idx_j, zu, zv, prev = _procurar_troca_por_condicao(
            motor, rng, lambda m, i, j2, u, v, pr: True, max_tent=20_000
        )
        cmp = _comparar_previsao_com_etapa2(motor, idx_i, idx_j, zu, zv, prev, ev_atual)
        if cmp["div_F"] > max_div_f:
            max_div_f = cmp["div_F"]
        for cname, cdiv in cmp["divs_componentes"].items():
            if cdiv > max_div_comp[cname]:
                max_div_comp[cname] = cdiv

        exigir(
            cmp["div_F"] <= TOL_1E12 and cmp["max_div_comp"] <= TOL_1E12,
            f"Divergencia > 1e-12 em J={j_escala} seed={semente} passo={passo}: {cmp}",
        )

        # Alternar criterios realistas: aceitar se melhora nucleo ou passos pares, rejeitar se piora F abaixo do piso dinamico
        piso_dinamico = f_inicial - 5e-5
        aceitar = (prev["F_previsto"] >= piso_dinamico) and ((passo % 3) != 0)
        if passo == 195 and snap_rollback is not None and trocas_desde_snap > 0:
            # Executar rollback controlado do bloco 180..194
            rb = motor.restaurar_snapshot_30_itens_e_encerrar_2c(snap_rollback, f"ROLLBACK_CONTROLADO_P1_J{j_escala}_S{semente}")
            n_revertidas += trocas_desde_snap
            ev_atual = avaliar_etapa2_simples(motor.jogos)
            aud_rb = motor.recomputar_e_auditar_estado_interno()
            if not aud_rb["estado_interno_ok"]:
                erros_estado += 1
            # Para concluir os 5 passos restantes de comparacao sem violar a trava de retomada da 2C,
            # os passos 195..200 avaliam previsoes somente leitura (rejeitadas sem mutacao).
            h_ops.update(f"RB:{passo}:{rb['hash_pos_rollback']}\n".encode("ascii"))
            n_rejeitadas += 1
            continue

        if aceitar and not motor.fase2c_encerrada_por_rollback:
            motor.aplicar_troca_acoplada_confirmada("P1_B", passo, idx_i, idx_j, zu, zv)
            ev_atual = cmp["ev_depois"]
            n_aceitas += 1
            if snap_rollback is not None:
                trocas_desde_snap += 1
            aud_pos = motor.recomputar_e_auditar_estado_interno()
            if not aud_pos["estado_interno_ok"]:
                erros_estado += 1
            h_ops.update(f"A:{passo}:{idx_i}:{idx_j}:{zu}:{zv}\n".encode("ascii"))
        else:
            n_rejeitadas += 1
            h_ops.update(f"R:{passo}:{idx_i}:{idx_j}:{zu}:{zv}\n".encode("ascii"))

    # Tripla validacao final do bloco (motor vs etapa2 congelada vs validador Fraction)
    av_motor = motor.avaliar_carteira_oficial()
    av_etapa2 = avaliar_etapa2_simples(motor.jogos)
    av_frac = mmod.validar_carteira_independente_fraction(motor.jogos)
    div_tripla_f = max(
        abs(av_motor["funcao_objetivo_F"] - av_etapa2["funcao_objetivo_F"]),
        abs(av_frac["funcao_objetivo_F"] - av_etapa2["funcao_objetivo_F"]),
        abs(av_motor["funcao_objetivo_F"] - av_frac["funcao_objetivo_F"]),
    )
    exigir(div_tripla_f <= TOL_1E12, f"Tripla validacao divergiu em J={j_escala} seed={semente}: {div_tripla_f}")
    exigir(erros_estado == 0, f"Erros de estado interno em J={j_escala} seed={semente}: {erros_estado}")
    exigir(av_frac["pares_14"] == 0 and av_frac["pares_15"] == 0, "pares_14 != 0 ao final do bloco")
    exigir(abs(av_frac["ss_obs"]) <= TOL_1E12, "SS_obs != 0 ao final do bloco")

    aprovado = (
        max_div_f <= TOL_1E12
        and max(max_div_comp.values()) <= TOL_1E12
        and div_tripla_f <= TOL_1E12
        and erros_estado == 0
        and n_aceitas > 0
        and n_rejeitadas > 0
        and n_revertidas > 0
    )
    return {
        "escala_J": j_escala,
        "semente": semente,
        "tempo_s": round(time.perf_counter() - t0, 3),
        "sha256_carteira_inicial": sha_inicial,
        "F_inicial": f_inicial,
        "sha256_carteira_final": mmod.sha256_jogos_canonicos(motor.jogos),
        "F_final": float(av_etapa2["funcao_objetivo_F"]),
        "n_trocas_avaliadas": 200,
        "n_trocas_aceitas": n_aceitas,
        "n_trocas_rejeitadas": n_rejeitadas,
        "n_trocas_revertidas_rollback": n_revertidas,
        "sha256_sequencia_operacoes": h_ops.hexdigest(),
        "max_div_F_vs_etapa2": max_div_f,
        "max_div_por_componente": max_div_comp,
        "div_tripla_validacao_final": div_tripla_f,
        "erros_estado_interno": erros_estado,
        "pares_14_final": av_frac["pares_14"],
        "ss_obs_final": av_frac["ss_obs"],
        "aprovado": aprovado,
    }


def _rodar_worker_determinismo(j_escala: int, semente: int) -> Dict[str, Any]:
    mmod.validar_escala_p1(j_escala, "worker_determinismo")
    motor = mmod.MotorCiclo2J10000(j_escala)
    motor.executar_fase1_construtiva_auxiliar(semente=semente, b_cand_total=32)
    motor.executar_fase2_refinamento_ciclo2(
        semente=semente,
        max_tentativas_2b=2_000,
        max_verif_exatas_2b=120,
        max_tentativas_2c=2_000,
        max_verif_exatas_2c=120,
        cv300_alvo_2b_pct=0.20,
        piso_F_guardrail=0.9650,
    )
    av_m = motor.avaliar_carteira_oficial()
    av_e2 = avaliar_etapa2_simples(motor.jogos)
    av_fr = mmod.validar_carteira_independente_fraction(motor.jogos)
    return {
        "escala_J": j_escala,
        "semente": semente,
        "pythonhashseed": os.environ.get("PYTHONHASHSEED"),
        "debug_flag": bool(__debug__),
        "sha256_carteira": mmod.sha256_jogos_canonicos(motor.jogos),
        "jogos_canonicos": [list(jg) for jg in sorted(motor.jogos)],
        "F_MODO4": av_e2["funcao_objetivo_F"],
        "componentes": av_e2["componentes"],
        "cov_p2": av_fr["cov_p2_float"],
        "var_dep": av_fr["var_dep_float"],
        "cv300_pct": av_fr["cv300_pct"],
        "pares_13": av_fr["pares_13"],
        "pares_14": av_fr["pares_14"],
        "assinaturas_distintas": av_fr["assinaturas_distintas"],
        "log_trocas_len": len(motor.log_trocas),
        "sha256_log_trocas": mmod.sha256_log_trocas(motor.log_trocas),
        "chave_desempate_sha256": motor.chave_desempate_sha256(av_m),
    }


def parte_c_determinismo_inter_processos() -> Dict[str, Any]:
    res: Dict[str, Any] = {}
    for j_escala in (250, 500):
        saidas: List[Dict[str, Any]] = []
        for hseed in ("1", "42"):
            env = dict(os.environ)
            env["PYTHONHASHSEED"] = hseed
            cmd = (
                [sys.executable]
                + ([] if __debug__ else ["-O"])
                + [str(Path(__file__).resolve()), "--worker-determinismo", str(j_escala), "101"]
            )
            proc = subprocess.run(cmd, capture_output=True, text=True, env=env, check=False)
            exigir(proc.returncode == 0, f"Worker determinismo J={j_escala} hseed={hseed} falhou: {proc.stderr}")
            saidas.append(json.loads(proc.stdout))

        a, b = saidas[0], saidas[1]
        checks = {
            "1_mesma_carteira_canonica": a["jogos_canonicos"] == b["jogos_canonicos"],
            "2_mesmo_sha256_carteira": a["sha256_carteira"] == b["sha256_carteira"],
            "3_mesmas_metricas_completas": (
                a["F_MODO4"] == b["F_MODO4"]
                and a["componentes"] == b["componentes"]
                and a["cov_p2"] == b["cov_p2"]
                and a["var_dep"] == b["var_dep"]
                and a["cv300_pct"] == b["cv300_pct"]
                and a["pares_13"] == b["pares_13"]
                and a["assinaturas_distintas"] == b["assinaturas_distintas"]
            ),
            "4_mesma_sequencia_trocas_sha256": (
                a["log_trocas_len"] == b["log_trocas_len"] and a["sha256_log_trocas"] == b["sha256_log_trocas"]
            ),
            "5_mesma_chave_desempate": a["chave_desempate_sha256"] == b["chave_desempate_sha256"],
        }
        exigir(all(checks.values()), f"Quebra de determinismo inter-processos em J={j_escala}: {checks}")
        res[f"J{j_escala}_seed101_PYTHONHASHSEED_1_vs_42"] = {
            "checks_5_eixos": checks,
            "sha256_carteira": a["sha256_carteira"],
            "F_MODO4": a["F_MODO4"],
            "log_trocas_len": a["log_trocas_len"],
            "sha256_log_trocas": a["sha256_log_trocas"],
            "chave_desempate_sha256": a["chave_desempate_sha256"],
            "aprovado": True,
        }
    return res


def main() -> int:
    # Guarda fail-closed de argumentos externos CLI ANTES de qualquer execucao
    args = sys.argv[1:]
    if "--teste-escala" in args:
        idx = args.index("--teste-escala")
        exigir(idx + 1 < len(args), "ESCALA_BLOQUEADA_PORTAO_P1 (CLI): argumento ausente")
        j_req = int(args[idx + 1])
        mmod.validar_escala_p1(j_req, "CLI --teste-escala")
        print(json.dumps({"escala_aceita": j_req}))
        return 0

    if "--worker-determinismo" in args:
        idx = args.index("--worker-determinismo")
        exigir(idx + 2 < len(args), "ESCALA_BLOQUEADA_PORTAO_P1 (worker): argumentos ausentes")
        j_req = int(args[idx + 1])
        s_req = int(args[idx + 2])
        mmod.validar_escala_p1(j_req, "CLI --worker-determinismo")
        print(json.dumps(_rodar_worker_determinismo(j_req, s_req)))
        return 0

    t0 = time.perf_counter()
    mem_baseline = mmod.medir_memoria_processo_windows()
    exigir(ARQ_ETAPA2.is_file(), f"etapa2 congelada nao encontrada: {ARQ_ETAPA2}")
    sha_etapa2_antes = sha256_arquivo(ARQ_ETAPA2)
    selagem_antes = verificar_selagem_j10000_intacta()

    ast_res = auditar_ast_zero_assert([ARQ_MOTOR, Path(__file__).resolve()])
    t0_res = teste0_trava_fail_closed_j500()
    pa_res = parte_a_casos_limite_rollback_e_fault_injection()
    mem_pos_pa = mmod.medir_memoria_processo_windows()

    # Parte B: 6 blocos segregados independentes (J=250 e J=500 x seeds 101, 202, 303 x 200 trocas = 1.200 trocas)
    blocos_pb: List[Dict[str, Any]] = []
    for j_escala in (250, 500):
        for semente in (101, 202, 303):
            blocos_pb.append(executar_bloco_equivalencia_200_trocas(j_escala, semente))
    exigir(len(blocos_pb) == 6 and all(b["aprovado"] for b in blocos_pb), "Parte B nao atingiu 6/6 aprovados")
    exigir(sum(b["n_trocas_avaliadas"] for b in blocos_pb) == 1_200, "Total de trocas Parte B != 1.200")
    mem_pos_pb = mmod.medir_memoria_processo_windows()

    pc_res = parte_c_determinismo_inter_processos()
    mem_final = mmod.medir_memoria_processo_windows()

    sha_etapa2_depois = sha256_arquivo(ARQ_ETAPA2)
    exigir(sha_etapa2_antes == sha_etapa2_depois, "Hash de etapa2_funcao_objetivo.py mudou!")
    selagem_depois = verificar_selagem_j10000_intacta()
    exigir(selagem_antes["hashes_sha256"] == selagem_depois["hashes_sha256"], "Selagem 7/7 mudou!")

    modo_exec = "python" if __debug__ else "python -O"
    chave_exec = "execucao_python" if __debug__ else "execucao_python_O"

    execucoes_previas: Dict[str, Any] = {}
    if OUT_JSON.is_file():
        try:
            prev = json.loads(OUT_JSON.read_text(encoding="utf-8"))
            if isinstance(prev.get("execucoes_validadas"), dict):
                execucoes_previas = prev["execucoes_validadas"]
        except Exception:
            execucoes_previas = {}

    dt = round(time.perf_counter() - t0, 3)
    execucoes_previas[chave_exec] = {
        "modo": modo_exec,
        "debug_flag": bool(__debug__),
        "python_version": sys.version.split()[0],
        "executado_em_utc": datetime.now(timezone.utc).isoformat(),
        "tempo_total_s": dt,
        "todos_testes_p1_aprovados": True,
        "memoria_pico_ws_mb": mem_final.get("peak_working_set_mb"),
    }

    saida = {
        "etapa": "PORTAO_P1_VALIDACAO_MOTOR_ISOLADO_CICLO2_J10000",
        "clausula_limite_epistemologico_p1": (
            "A aprovacao integral do Portao P1 comprova exclusivamente correcao tecnica interna, "
            "equivalencia do guarda-corpo O(1), integridade de rollback e determinismo nas escalas "
            "J=250 e J=500. NAO demonstra cumprimento de M01..M11 em J=10.000, superioridade sobre "
            "J=5.000 nem ganho de assertividade."
        ),
        "escopo_governanca": {
            "max_j_autorizado_p1": mmod.MAX_J_AUTORIZADO,
            "carteira_J10000_gerada": False,
            "piloto_p2_executado": False,
            "alteracoes_no_repositorio": False,
            "alteracoes_na_especificacao_selada": False,
            "api_porta_8000_tocada": False,
            "tracemalloc_ativo": False,
            "sha256_etapa2_antes": sha_etapa2_antes,
            "sha256_etapa2_depois": sha_etapa2_depois,
            "etapa2_inalterada": sha_etapa2_antes == sha_etapa2_depois,
            "especificacao_selada_7_de_7_intacta": True,
        },
        "auditoria_ast_zero_assert": ast_res,
        "teste0_trava_fail_closed_j500": t0_res,
        "parte_a_casos_limite_rollback_fault_injection": pa_res,
        "parte_b_equivalencia_1200_trocas_segregadas": {
            "total_trocas_avaliadas": sum(b["n_trocas_avaliadas"] for b in blocos_pb),
            "blocos_aprovados": f"{sum(1 for b in blocos_pb if b['aprovado'])}/{len(blocos_pb)}",
            "max_div_F_global": max(b["max_div_F_vs_etapa2"] for b in blocos_pb),
            "blocos_individuais": blocos_pb,
        },
        "parte_c_determinismo_inter_processos": pc_res,
        "telemetria_memoria_windows": {
            "baseline": mem_baseline,
            "pos_parte_a": mem_pos_pa,
            "pos_parte_b_1200_trocas": mem_pos_pb,
            "final": mem_final,
        },
        "execucoes_validadas": execucoes_previas,
    }
    OUT_JSON.write_text(json.dumps(saida, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(
        json.dumps(
            {
                "arquivo_salvo": str(OUT_JSON),
                "modo": modo_exec,
                "debug_flag": bool(__debug__),
                "tempo_total_s": dt,
                "ast_zero_assert_ok": ast_res["todos_zero_assert_ok"],
                "trava_j500_testes_negativos_ok": t0_res["todos_testes_negativos_escala_ok"],
                "parte_b_blocos": saida["parte_b_equivalencia_1200_trocas_segregadas"]["blocos_aprovados"],
                "parte_b_total_trocas": saida["parte_b_equivalencia_1200_trocas_segregadas"]["total_trocas_avaliadas"],
                "parte_b_max_div_F": saida["parte_b_equivalencia_1200_trocas_segregadas"]["max_div_F_global"],
                "determinismo_J250_ok": pc_res["J250_seed101_PYTHONHASHSEED_1_vs_42"]["aprovado"],
                "determinismo_J500_ok": pc_res["J500_seed101_PYTHONHASHSEED_1_vs_42"]["aprovado"],
                "etapa2_inalterada": True,
                "selagem_7_de_7_intacta": True,
                "peak_ws_mb": mem_final.get("peak_working_set_mb"),
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
