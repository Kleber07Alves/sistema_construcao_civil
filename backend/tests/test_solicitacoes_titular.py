"""
Canal do titular: solicitações pela página pública /privacidade (passo priv-8; achado A-19;
LGPD arts. 18 e 19; lgpd/02 OT-12).
"""
from __future__ import annotations

import os
import re
import sqlite3
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.models import AuditLog, SolicitacaoTitular, StatusSolicitacao
from app.routers.privacidade import limite_envios
from app.services.privacidade import expurgar_solicitacoes, hoje

BACKEND = Path(__file__).resolve().parents[1]
ROTA = "/privacidade/solicitacoes"
PEDIDO = {
    "nome": "Titular Pedido", "email": "titular.pedido@example.com", "relacao": "candidato",
    "tipo": "acesso", "mensagem": "Quero saber quais dados meus vocês guardam.",
}


@pytest.fixture(autouse=True)
def _limite_zerado():
    limite_envios.limpar()
    yield
    limite_envios.limpar()


def _no_banco(protocolo: str) -> SolicitacaoTitular | None:
    db = SessionLocal()
    try:
        return db.query(SolicitacaoTitular).filter(SolicitacaoTitular.protocolo == protocolo).one_or_none()
    finally:
        db.close()


def _marcador() -> int:
    db = SessionLocal()
    try:
        return db.query(AuditLog.id).order_by(AuditLog.id.desc()).limit(1).scalar() or 0
    finally:
        db.close()


# -----------------------------------------------------------------------------
# Envio público
# -----------------------------------------------------------------------------

def test_envio_publico_devolve_protocolo_e_prazo_sem_os_dados(client: TestClient):
    desde = _marcador()
    r = client.post(ROTA, json=PEDIDO)
    assert r.status_code == 201
    corpo = r.json()
    assert set(corpo) == {"protocolo", "prazo_resposta"}          # nada do que foi enviado volta
    assert re.fullmatch(rf"LGPD-{hoje().year}-\d{{6}}", corpo["protocolo"])
    assert corpo["prazo_resposta"] == (hoje() + timedelta(days=15)).isoformat()

    s = _no_banco(corpo["protocolo"])
    assert s.status == StatusSolicitacao.aberta and s.criado_por_id is None and s.email == PEDIDO["email"]
    db = SessionLocal()
    try:
        eventos = (db.query(AuditLog)
                   .filter(AuditLog.id > desde, AuditLog.entidade == "solicitacoes_titular").all())
        # só o "criar": gravar o protocolo logo depois não é alteração de pessoa
        assert [(e.acao, e.ip, e.usuario_id) for e in eventos] == [("criar", "testclient", None)]
    finally:
        db.close()


@pytest.mark.parametrize("campo,valor", [
    ("email", "nao-e-email"),
    ("tipo", "apagar_tudo"),
    ("relacao", "vizinho"),
    ("mensagem", "curta"),
    ("mensagem", "x" * 2001),
    ("nome", ""),
    ("nome", "x" * 161),
])
def test_dados_invalidos_sao_422(client: TestClient, campo, valor):
    assert client.post(ROTA, json={**PEDIDO, campo: valor}).status_code == 422


def test_sexto_envio_do_mesmo_ip_em_uma_hora_e_429(client: TestClient):
    for _ in range(5):
        assert client.post(ROTA, json=PEDIDO).status_code == 201
    r = client.post(ROTA, json=PEDIDO)
    assert r.status_code == 429 and int(r.headers["retry-after"]) > 0


def test_armadilha_preenchida_nao_grava(client: TestClient):
    db = SessionLocal()
    try:
        antes = db.query(SolicitacaoTitular).count()
    finally:
        db.close()
    r = client.post(ROTA, json={**PEDIDO, "apelido_extra": "robo"})
    assert r.status_code == 202
    # mesmo formato da resposta real: o robô não percebe a armadilha
    assert re.fullmatch(rf"LGPD-{hoje().year}-\d{{6}}", r.json()["protocolo"])
    assert r.json()["prazo_resposta"] == (hoje() + timedelta(days=15)).isoformat()
    db = SessionLocal()
    try:
        assert db.query(SolicitacaoTitular).count() == antes
    finally:
        db.close()


# -----------------------------------------------------------------------------
# Gestão (gestor, rh)
# -----------------------------------------------------------------------------

def test_listagem_so_para_gestor_e_rh_e_registra_acesso(client: TestClient, headers, headers_rh, headers_operador):
    protocolo = client.post(ROTA, json=PEDIDO).json()["protocolo"]
    assert client.get(ROTA).status_code in (401, 403)
    assert client.get(ROTA, headers=headers_operador).status_code == 403
    desde = _marcador()
    r = client.get(ROTA, headers=headers_rh)
    assert r.status_code == 200 and protocolo in {s["protocolo"] for s in r.json()}
    db = SessionLocal()
    try:
        assert [e.acao for e in db.query(AuditLog).filter(AuditLog.id > desde)] == ["listou_solicitacoes"]
    finally:
        db.close()
    abertas = client.get(ROTA, params={"status": "aberta"}, headers=headers).json()
    assert abertas and all(s["status"] == "aberta" for s in abertas)


def test_fluxo_de_status(client: TestClient, headers_rh):
    protocolo = client.post(ROTA, json=PEDIDO).json()["protocolo"]
    ident = _no_banco(protocolo).id
    rota = f"{ROTA}/{ident}"

    assert client.put(rota, json={"status": "em_atendimento"}, headers=headers_rh).status_code == 200
    assert client.put(rota, json={"status": "recusada"}, headers=headers_rh).status_code == 422   # recusa sem motivo
    r = client.put(rota, json={"status": "atendida", "resposta": "Dados enviados por e-mail."}, headers=headers_rh)
    assert r.status_code == 200 and r.json()["encerrada_em"] and r.json()["resposta"]
    assert client.put(rota, json={"status": "aberta"}, headers=headers_rh).status_code == 409    # não reabre
    assert client.put(f"{ROTA}/999999", json={"status": "atendida"}, headers=headers_rh).status_code == 404


def test_recusa_com_motivo(client: TestClient, headers):
    ident = _no_banco(client.post(ROTA, json=PEDIDO).json()["protocolo"]).id
    r = client.put(f"{ROTA}/{ident}", json={"status": "recusada", "resposta": "Não localizamos dados seus."}, headers=headers)
    assert r.status_code == 200 and r.json()["status"] == "recusada"


# -----------------------------------------------------------------------------
# Retenção (OT-12: 5 anos depois de encerrada)
# -----------------------------------------------------------------------------

def test_expurgo_apaga_so_encerradas_ha_mais_de_5_anos(client: TestClient):
    agora = datetime.now(timezone.utc)
    db = SessionLocal()
    try:
        def nova(encerrada_em):
            s = SolicitacaoTitular(nome="X", email="x@example.com", relacao="outro", tipo="outro",
                                   mensagem="mensagem de teste", prazo_resposta=hoje(), encerrada_em=encerrada_em,
                                   status="atendida" if encerrada_em else "aberta")
            db.add(s)
            return s
        velha = nova(agora - timedelta(days=365 * 5 + 10))
        recente = nova(agora - timedelta(days=365 * 4))
        aberta_antiga = nova(None)
        db.commit()
        ids = (velha.id, recente.id, aberta_antiga.id)
        assert expurgar_solicitacoes(db) >= 1
        restantes = {s.id for s in db.query(SolicitacaoTitular).filter(SolicitacaoTitular.id.in_(ids))}
        assert restantes == {ids[1], ids[2]}
        assert expurgar_solicitacoes(db) == 0
    finally:
        db.close()


def test_job_mensal_chama_o_expurgo(monkeypatch):
    import app.jobs as jobs

    chamadas = []
    monkeypatch.setattr(jobs, "expurgar_auditoria", lambda db: chamadas.append("auditoria"))
    monkeypatch.setattr(jobs, "expurgar_solicitacoes", lambda db: chamadas.append("solicitacoes"))
    jobs.job_mensal_expurgo_auditoria()
    assert chamadas == ["solicitacoes", "auditoria"]


# -----------------------------------------------------------------------------
# Migração Alembic real (subprocesso) em SQLite temporário
# -----------------------------------------------------------------------------

def _alembic(db: Path, *args: str) -> None:
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{db.as_posix()}", "ENVIRONMENT": "test"}
    r = subprocess.run([sys.executable, "-m", "alembic", *args], cwd=BACKEND, env=env,
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr


def test_migracao_cria_e_remove_a_tabela(tmp_path: Path):
    db = tmp_path / "solicitacoes.db"
    _alembic(db, "upgrade", "001")
    _alembic(db, "stamp", "adc70d0a3759")       # adc70d0a3759 não roda em SQLite (ALTER COLUMN)
    _alembic(db, "upgrade", "f2c6a9d81e43")
    with sqlite3.connect(db) as con:
        colunas = {l[1] for l in con.execute("PRAGMA table_info(solicitacoes_titular)")}
        assert {"protocolo", "nome", "email", "relacao", "tipo", "mensagem", "status", "prazo_resposta",
                "resposta", "encerrada_em", "criado_em", "criado_por_id"} <= colunas
        indices = {l[1] for l in con.execute("PRAGMA index_list(solicitacoes_titular)")}
        assert "ix_solicitacoes_titular_status_prazo" in indices
    _alembic(db, "downgrade", "e8b1f4c2d730")
    with sqlite3.connect(db) as con:
        assert con.execute("SELECT name FROM sqlite_master WHERE name = 'solicitacoes_titular'").fetchone() is None


# -----------------------------------------------------------------------------
# Casos da revisão
# -----------------------------------------------------------------------------

def test_recusa_aproveita_resposta_ja_gravada(client: TestClient, headers_rh):
    ident = _no_banco(client.post(ROTA, json=PEDIDO).json()["protocolo"]).id
    rota = f"{ROTA}/{ident}"
    assert client.put(rota, json={"status": "em_atendimento", "resposta": "Não há cadastro com este e-mail."},
                      headers=headers_rh).status_code == 200
    assert client.put(rota, json={"status": "recusada"}, headers=headers_rh).status_code == 200


def test_operador_nao_atualiza_e_filtro_invalido_e_422(client: TestClient, headers, headers_operador):
    ident = _no_banco(client.post(ROTA, json=PEDIDO).json()["protocolo"]).id
    assert client.put(f"{ROTA}/{ident}", json={"status": "atendida"}, headers=headers_operador).status_code == 403
    assert client.get(ROTA, params={"status": "talvez"}, headers=headers).status_code == 422


def test_falha_num_expurgo_nao_impede_o_outro(monkeypatch, caplog):
    import logging

    import app.jobs as jobs

    chamadas = []

    def explode(db):
        raise RuntimeError("falhou")

    monkeypatch.setattr(jobs, "expurgar_solicitacoes", explode)
    monkeypatch.setattr(jobs, "expurgar_auditoria", lambda db: chamadas.append("auditoria"))
    with caplog.at_level(logging.ERROR, logger="app.jobs"):
        jobs.job_mensal_expurgo_auditoria()
    assert chamadas == ["auditoria"] and "solicitações do titular" in caplog.text

