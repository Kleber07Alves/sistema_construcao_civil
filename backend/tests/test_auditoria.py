"""
Trilha de auditoria (achado A-04, passo aud-2).

Regras: lgpd/02 OT-11 (usuário, ação, entidade, id, nomes dos campos, IP, horário) e
lgpd/05 §4 e §7 (nunca valores; retenção de 24 meses com expurgo mensal).
"""
from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.jobs import scheduler
from app.limite_login import limite_login
from app.models import AuditLog, Candidato, Usuario
from app.seed import EMAIL_GESTOR_DEMO, EMAIL_RH_DEMO
from app.services.auditoria import PRAZO_AUDITORIA_MESES, expurgar_auditoria, registrar_evento
from app.services.privacidade import aplicar_retencao, hoje, somar_meses

BACKEND = Path(__file__).resolve().parents[1]
VAGA = {"titulo": "Vaga Auditoria", "tipo_obra": "residencial", "requisitos": "alvenaria", "habilidades": "alvenaria"}


def _id_usuario(email: str) -> int:
    db = SessionLocal()
    try:
        return db.query(Usuario.id).filter(Usuario.email == email).scalar()
    finally:
        db.close()


def _marcador() -> int:
    """Último id da trilha: o SQLite reaproveita ids de registros apagados, então cada teste
    olha só os eventos que ele mesmo gerou."""
    db = SessionLocal()
    try:
        return db.query(AuditLog.id).order_by(AuditLog.id.desc()).limit(1).scalar() or 0
    finally:
        db.close()


def _eventos(entidade: str, registro_id: int | None = None, acao: str | None = None, desde: int = 0) -> list[AuditLog]:
    db = SessionLocal()
    try:
        q = db.query(AuditLog).filter(AuditLog.entidade == entidade, AuditLog.id > desde)
        if registro_id is not None:
            q = q.filter(AuditLog.registro_id == registro_id)
        if acao is not None:
            q = q.filter(AuditLog.acao == acao)
        return q.order_by(AuditLog.id).all()
    finally:
        db.close()


@pytest.fixture(autouse=True)
def _sem_bloqueio_de_login():
    limite_login.limpar()
    yield
    limite_login.limpar()


# -----------------------------------------------------------------------------
# Escrita via API
# -----------------------------------------------------------------------------

def test_criar_alterar_excluir_vaga(client: TestClient, headers, headers_rh):
    gestor, rh = _id_usuario(EMAIL_GESTOR_DEMO), _id_usuario(EMAIL_RH_DEMO)
    desde = _marcador()
    vaga_id = client.post("/rh/vagas", json=VAGA, headers=headers).json()["id"]
    assert client.put(f"/rh/vagas/{vaga_id}", json={"status": "pausada", "titulo": "Outro"}, headers=headers_rh).status_code == 200
    assert client.delete(f"/rh/vagas/{vaga_id}", headers=headers).status_code == 204

    eventos = _eventos("vagas", vaga_id, desde=desde)
    assert [(e.acao, e.usuario_id) for e in eventos] == [("criar", gestor), ("alterar", rh), ("excluir", gestor)]
    assert eventos[0].campos is None and eventos[2].campos is None
    assert eventos[1].campos == "status,titulo"           # só nomes, em ordem
    assert all(e.ip == "testclient" and e.ocorrido_em is not None for e in eventos)


def test_exclusao_de_candidato_deixa_registro(client: TestClient, headers_rh):
    rh = _id_usuario(EMAIL_RH_DEMO)
    desde = _marcador()
    ident = client.post("/rh/candidatos", json={"nome": "Sera Excluido", "email": "sera.excluido@example.com"},
                        headers=headers_rh).json()["id"]
    assert client.delete(f"/rh/candidatos/{ident}", headers=headers_rh).status_code == 204
    # desde o priv-6 a eliminação é anonimização: um "alterar" com os campos anonimizados
    eventos = _eventos("candidatos", ident, desde=desde)
    assert [(e.acao, e.usuario_id) for e in eventos] == [("criar", rh), ("alterar", rh), ("eliminacao_titular", rh)]
    assert "anonimizado_em" in eventos[1].campos.split(",")


def test_nenhum_valor_pessoal_vai_para_a_trilha(client: TestClient, headers_rh):
    marcas = {"nome": "Zuleica Marcadora", "email": "zuleica.marcadora@example.com",
              "curriculo_texto": "Pedreira com experiencia em alvenaria estrutural XPTOVALOR"}
    desde = _marcador()
    ident = client.post("/rh/candidatos", json={**marcas, "consentimento_banco_talentos": True},
                        headers=headers_rh).json()["id"]
    db = SessionLocal()
    try:
        c = db.get(Candidato, ident)
        c.cargo = "Pedreiro Marcado XPTOCARGO"
        db.commit()
        linhas = db.query(AuditLog).all()
    finally:
        db.close()
    texto = " ".join(str(getattr(l, col)) for l in linhas for col in ("acao", "entidade", "campos", "ip"))
    for valor in ("Zuleica", "zuleica.marcadora", "XPTOVALOR", "XPTOCARGO"):
        assert valor not in texto
    # prova do consentimento: quem cadastrou e quando (versão do termo fica para o lgpd-4)
    criacao = _eventos("candidatos", ident, "criar", desde=desde)
    assert len(criacao) == 1 and criacao[0].usuario_id == _id_usuario(EMAIL_RH_DEMO)


def test_put_sem_mudanca_e_recalculo_nao_geram_alteracao(client: TestClient, headers):
    desde = _marcador()
    vaga_id = client.post("/rh/vagas", json=VAGA, headers=headers).json()["id"]
    client.put(f"/rh/vagas/{vaga_id}", json={"titulo": VAGA["titulo"]}, headers=headers)
    assert [e.acao for e in _eventos("vagas", vaga_id, desde=desde)] == ["criar"]

    antes = len(_eventos("pedidos", acao="alterar")) + len(_eventos("fornecedores", acao="alterar"))
    assert client.post("/logistico/recalcular-alertas", headers=headers).status_code == 200
    depois = len(_eventos("pedidos", acao="alterar")) + len(_eventos("fornecedores", acao="alterar"))
    assert depois == antes


def test_rollback_nao_deixa_evento(client: TestClient):
    desde = _marcador()
    db = SessionLocal()
    try:
        c = Candidato(nome="Desfeito", email="desfeito@example.com")
        db.add(c)
        db.flush()          # o evento é inserido aqui, na mesma transação
        ident = c.id
        db.rollback()
    finally:
        db.close()
    assert _eventos("candidatos", ident, desde=desde) == []


def test_anonimizacao_pelo_job_fica_registrada_como_sistema(client: TestClient, headers_rh):
    ident = client.post("/rh/candidatos", json={"nome": "Vai Anonimizar", "email": "vai.anon@example.com"},
                        headers=headers_rh).json()["id"]
    db = SessionLocal()
    try:
        db.get(Candidato, ident).retencao_ate = somar_meses(hoje(), -1)
        db.commit()
        aplicar_retencao(db, hoje())
    finally:
        db.close()
    alteracoes = _eventos("candidatos", ident, "alterar")
    anonimizacao = alteracoes[-1]
    assert anonimizacao.usuario_id is None and anonimizacao.ip is None
    assert "anonimizado_em" in anonimizacao.campos.split(",") and "nome" in anonimizacao.campos.split(",")


# -----------------------------------------------------------------------------
# Login
# -----------------------------------------------------------------------------

def test_login_com_sucesso_e_falhas(client: TestClient):
    gestor = _id_usuario(EMAIL_GESTOR_DEMO)
    antes = _eventos("usuarios")[-1].id if _eventos("usuarios") else 0

    assert client.post("/auth/login", json={"email": EMAIL_GESTOR_DEMO, "senha": "123456"}).status_code == 200
    assert client.post("/auth/login", json={"email": EMAIL_GESTOR_DEMO, "senha": "errada"}).status_code == 401
    assert client.post("/auth/login", json={"email": "ninguem.aqui@example.com", "senha": "x"}).status_code == 401

    novos = [e for e in _eventos("usuarios") if e.id > antes and e.acao.startswith("login")]
    # na falha, quem tentou é desconhecido: autor nulo; a conta-alvo é o objeto
    assert [(e.acao, e.usuario_id, e.registro_id) for e in novos] == [
        ("login", gestor, gestor),
        ("login_falhou", None, gestor),
        ("login_falhou", None, None),
    ]
    assert all(e.ip == "testclient" and e.campos is None for e in novos)
    db = SessionLocal()
    try:
        texto = " ".join(str(v) for l in db.query(AuditLog).all() for v in (l.campos, l.ip, l.entidade))
    finally:
        db.close()
    assert "ninguem.aqui" not in texto


def test_login_bloqueado_nao_gera_evento(client: TestClient):
    email = "bloqueio.auditoria@example.com"
    for _ in range(5):
        client.post("/auth/login", json={"email": email, "senha": "x"})
    antes = len(_eventos("usuarios", acao="login_falhou"))
    assert client.post("/auth/login", json={"email": email, "senha": "x"}).status_code == 429
    assert len(_eventos("usuarios", acao="login_falhou")) == antes


# -----------------------------------------------------------------------------
# Retenção (24 meses)
# -----------------------------------------------------------------------------

def test_expurgo_apaga_so_o_que_passou_de_24_meses(client: TestClient):
    dia = hoje()
    # meia-noite de Brasília, gravada em UTC como faz o app (o SQLite descarta o fuso)
    limite = datetime.combine(somar_meses(dia, -PRAZO_AUDITORIA_MESES), datetime.min.time(),
                              tzinfo=timezone(timedelta(hours=-3))).astimezone(timezone.utc)
    db = SessionLocal()
    try:
        velho = AuditLog(ocorrido_em=limite - timedelta(minutes=1), acao="login", entidade="teste_expurgo")
        no_limite = AuditLog(ocorrido_em=limite + timedelta(minutes=1), acao="login", entidade="teste_expurgo")
        db.add_all([velho, no_limite])
        db.commit()
        ids = (velho.id, no_limite.id)
        total_antes = db.query(AuditLog).count()

        apagados = expurgar_auditoria(db, dia)
        assert apagados >= 1
        restantes = {e.id for e in db.query(AuditLog).filter(AuditLog.entidade == "teste_expurgo")}
        assert ids[0] not in restantes and ids[1] in restantes
        assert db.query(AuditLog).count() == total_antes - apagados
        assert expurgar_auditoria(db, dia) == 0     # idempotente
    finally:
        db.close()


def test_expurgo_agendado_no_dia_1_as_4h():
    gatilho = str(scheduler.get_job("expurgar_auditoria_mensal").trigger)
    assert "day='1'" in gatilho and "hour='4'" in gatilho and "minute='0'" in gatilho


def test_registrar_evento_avulso(client: TestClient):
    db = SessionLocal()
    try:
        registrar_evento(db, "login", "usuarios", 1, 1, "203.0.113.9")
        e = db.query(AuditLog).order_by(AuditLog.id.desc()).first()
        assert (e.acao, e.entidade, e.registro_id, e.usuario_id, e.ip) == ("login", "usuarios", 1, 1, "203.0.113.9")
    finally:
        db.close()


# -----------------------------------------------------------------------------
# Migração Alembic real (subprocesso) em SQLite temporário
# -----------------------------------------------------------------------------

def _alembic(db: Path, *args: str) -> None:
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{db.as_posix()}", "ENVIRONMENT": "test"}
    r = subprocess.run([sys.executable, "-m", "alembic", *args], cwd=BACKEND, env=env,
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr


def test_migracao_cria_e_remove_a_tabela(tmp_path: Path):
    db = tmp_path / "auditoria.db"
    _alembic(db, "upgrade", "001")
    _alembic(db, "stamp", "adc70d0a3759")       # adc70d0a3759 não roda em SQLite (ALTER COLUMN)
    _alembic(db, "upgrade", "d5a2e9b04c17")
    with sqlite3.connect(db) as con:
        colunas = {l[1]: l[3] for l in con.execute("PRAGMA table_info(audit_log)")}
        assert set(colunas) == {"id", "ocorrido_em", "usuario_id", "acao", "entidade", "registro_id", "campos", "ip"}
        assert colunas["ocorrido_em"] == colunas["acao"] == colunas["entidade"] == 1
        indices = {l[1] for l in con.execute("PRAGMA index_list(audit_log)")}
        assert {"ix_audit_log_ocorrido_em", "ix_audit_log_usuario_id", "ix_audit_log_entidade_registro"} <= indices
        assert [r[2] for r in con.execute("PRAGMA foreign_key_list(audit_log)")] == ["usuarios"]
    _alembic(db, "downgrade", "c3d8f1e27a64")
    with sqlite3.connect(db) as con:
        assert con.execute("SELECT name FROM sqlite_master WHERE name = 'audit_log'").fetchone() is None


# -----------------------------------------------------------------------------
# Casos da revisão (1º ciclo)
# -----------------------------------------------------------------------------

def test_login_de_conta_inativa_gera_login_falhou(client: TestClient):
    from app.auth import criar_hash_senha

    db = SessionLocal()
    try:
        inativo = Usuario(nome="Inativo", email="inativo.auditoria@example.com",
                          senha_hash=criar_hash_senha("senha-de-teste-123"), perfil="operador", ativo=False)
        db.add(inativo)
        db.commit()
        ident = inativo.id
    finally:
        db.close()
    desde = _marcador()
    r = client.post("/auth/login", json={"email": "inativo.auditoria@example.com", "senha": "senha-de-teste-123"})
    assert r.status_code == 401
    assert [(e.acao, e.usuario_id) for e in _eventos("usuarios", ident, desde=desde)] == [("login_falhou", None)]


def test_acao_fora_do_vocabulario_e_recusada(client: TestClient):
    db = SessionLocal()
    try:
        with pytest.raises(ValueError):
            registrar_evento(db, "apagar_tudo", "usuarios")
    finally:
        db.close()


def test_falha_no_expurgo_nao_derruba_o_job(monkeypatch, caplog):
    import logging

    from app.jobs import job_mensal_expurgo_auditoria

    def explode(db, hoje_=None):
        raise RuntimeError("banco fora do ar")

    monkeypatch.setattr("app.jobs.expurgar_auditoria", explode)
    with caplog.at_level(logging.ERROR, logger="app.jobs"):
        job_mensal_expurgo_auditoria()
    assert "Falha ao expurgar a trilha" in caplog.text


def test_expurgo_tolera_atraso_do_scheduler():
    # A instância que dormiu é coberta pela chamada no lifespan (test_anonimizacao.py).
    job = scheduler.get_job("expurgar_auditoria_mensal")
    assert job.misfire_grace_time >= 3600 and job.coalesce is True

