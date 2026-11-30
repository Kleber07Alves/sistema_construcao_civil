"""
Aviso de violação de SLA (passo svc-2; COBIT APO09/MEA01; BSC T-03).

Chamado não encerrado com prazo vencido → um evento `sla_violado` na trilha (uma vez por chamado)
e um e-mail ao destinatário padrão, sem dados pessoais. Sem SMTP, fica só o log.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.jobs import job_horario_sla, scheduler
from app.models import AuditLog, Chamado, SolicitacaoTitular
from app.services.chamados import abrir_chamado_lgpd, verificar_sla
from app.services.privacidade import hoje

AGORA = datetime.now(timezone.utc)


@pytest.fixture
def emails(monkeypatch):
    enviados = []
    monkeypatch.setattr("app.services.notifications.enviar_email_real", lambda email: enviados.append(email) or True)
    return enviados


def _chamado(db, *, prazo, status="aberto", titulo="Erro na tela", tipo="incidente") -> int:
    c = Chamado(titulo=titulo, descricao="descricao do chamado", tipo=tipo, prioridade="alta",
                status=status, prazo_sla=prazo)
    db.add(c)
    db.flush()
    c.numero = f"CH-TESTE-{c.id:06d}"
    db.commit()
    return c.id


def _eventos(db, ident: int) -> list[AuditLog]:
    return (db.query(AuditLog)
            .filter(AuditLog.acao == "sla_violado", AuditLog.entidade == "chamados", AuditLog.registro_id == ident)
            .all())


def test_vencido_gera_um_evento_e_um_email(client: TestClient, emails):
    db = SessionLocal()
    try:
        vencido = _chamado(db, prazo=AGORA - timedelta(hours=1))
        no_prazo = _chamado(db, prazo=AGORA + timedelta(hours=5))
        avisados = {c.id for c in verificar_sla(db, AGORA)}
        assert vencido in avisados and no_prazo not in avisados
        assert len(_eventos(db, vencido)) == 1 and _eventos(db, no_prazo) == []
        email = next(e for e in emails if f"CH-TESTE-{vencido:06d}" in e.assunto)
        assert email.destinatario and "passou do prazo" in email.corpo
    finally:
        db.close()


def test_segunda_execucao_nao_avisa_de_novo(client: TestClient, emails):
    db = SessionLocal()
    try:
        ident = _chamado(db, prazo=AGORA - timedelta(hours=2))
        verificar_sla(db, AGORA)
        antes = len(emails)
        assert ident not in {c.id for c in verificar_sla(db, AGORA + timedelta(hours=1))}
        assert len(_eventos(db, ident)) == 1 and len(emails) == antes
    finally:
        db.close()


@pytest.mark.parametrize("status", ["resolvido", "cancelado"])
def test_encerrado_nao_e_avisado(client: TestClient, emails, status):
    db = SessionLocal()
    try:
        ident = _chamado(db, prazo=AGORA - timedelta(days=1), status=status)
        assert ident not in {c.id for c in verificar_sla(db, AGORA)}
        assert _eventos(db, ident) == []
    finally:
        db.close()


def test_email_do_chamado_lgpd_nao_leva_dado_do_titular(client: TestClient, emails):
    db = SessionLocal()
    try:
        s = SolicitacaoTitular(nome="Rosa Sigilo", email="rosa.sigilo@example.com", relacao="candidato",
                               tipo="acesso", mensagem="mensagem com dado de saude", prazo_resposta=hoje())
        db.add(s)
        db.flush()
        s.protocolo = f"LGPD-TESTE-{s.id:06d}"
        c = abrir_chamado_lgpd(db, s)
        c.prazo_sla = AGORA - timedelta(minutes=5)
        db.commit()
        numero = c.numero
        verificar_sla(db, AGORA)
    finally:
        db.close()
    email = next(e for e in emails if e.assunto.endswith(f"chamado {numero}"))
    texto = f"{email.assunto} {email.corpo}"
    for dado in ("Rosa", "rosa.sigilo", "saude", "acesso"):
        assert dado not in texto


def test_sem_smtp_so_registra_no_log(client: TestClient, caplog):
    # sem monkeypatch: o SMTP dos testes não está configurado (enviar_email_real devolve False)
    db = SessionLocal()
    try:
        ident = _chamado(db, prazo=AGORA - timedelta(minutes=30))
        with caplog.at_level(logging.WARNING, logger="app.services.chamados"):
            verificar_sla(db, AGORA)
        assert len(_eventos(db, ident)) == 1
        assert "passaram do prazo" in caplog.text
    finally:
        db.close()


def test_job_agendado_de_hora_em_hora_e_falha_nao_derruba(client: TestClient, monkeypatch, caplog):  # client sobe o scheduler
    job = scheduler.get_job("verificar_sla_horario")
    assert job is not None and "interval[1:00:00]" in str(job.trigger)

    def explode(db):
        raise RuntimeError("banco fora do ar")

    monkeypatch.setattr("app.jobs.verificar_sla", explode)
    with caplog.at_level(logging.ERROR, logger="app.jobs"):
        job_horario_sla()
    assert "Falha ao verificar o SLA" in caplog.text


def test_falha_no_envio_nao_marca_e_tenta_de_novo(client: TestClient, monkeypatch, caplog):
    from app.config import Settings

    monkeypatch.setattr(Settings, "smtp_configurado", property(lambda self: True))
    resultados = iter([False, True])
    enviados = []
    monkeypatch.setattr("app.services.notifications.enviar_email_real",
                        lambda email: enviados.append(email.assunto) or next(resultados, True))
    db = SessionLocal()
    try:
        ident = _chamado(db, prazo=AGORA - timedelta(minutes=10))
        numero = db.get(Chamado, ident).numero
        # só este chamado vencido (os de outros testes já foram avisados ou estão encerrados)
        for c in db.query(Chamado).filter(Chamado.id != ident, Chamado.status.not_in(["resolvido", "cancelado"])):
            c.status = "cancelado"
        db.commit()
        with caplog.at_level(logging.ERROR, logger="app.services.chamados"):
            assert verificar_sla(db, AGORA) == []                  # 1ª: e-mail falhou
        assert _eventos(db, ident) == [] and "não enviado" in caplog.text
        assert [c.id for c in verificar_sla(db, AGORA)] == [ident]  # 2ª: enviou e marcou
        assert len(_eventos(db, ident)) == 1
        assert enviados == [f"SLA vencido — chamado {numero}"] * 2
    finally:
        db.close()

