"""
Registro de acesso a dados pessoais de candidatos (achado A-14, passo aud-3).

Cada leitura bem-sucedida vai para a trilha (audit_log) com usuário, IP e o registro lido,
sem nenhum valor. Alimenta o indicador L-04 do BSC (acessos a currículo por usuário).
"""
from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy import event

from app.database import SessionLocal, engine
from app.models import AuditLog, Usuario
from app.seed import EMAIL_GESTOR_DEMO, EMAIL_RH_DEMO


def _id_usuario(email: str) -> int:
    db = SessionLocal()
    try:
        return db.query(Usuario.id).filter(Usuario.email == email).scalar()
    finally:
        db.close()


def _marcador() -> int:
    db = SessionLocal()
    try:
        return db.query(AuditLog.id).order_by(AuditLog.id.desc()).limit(1).scalar() or 0
    finally:
        db.close()


def _novos(desde: int) -> list[AuditLog]:
    db = SessionLocal()
    try:
        return db.query(AuditLog).filter(AuditLog.id > desde).order_by(AuditLog.id).all()
    finally:
        db.close()


def _um_candidato(client: TestClient, headers) -> int:
    return client.get("/rh/candidatos", headers=headers).json()[0]["id"]


def test_detalhe_registra_visualizacao_do_curriculo(client: TestClient, headers_rh):
    rh = _id_usuario(EMAIL_RH_DEMO)
    ident = _um_candidato(client, headers_rh)
    desde = _marcador()
    assert client.get(f"/rh/candidatos/{ident}", headers=headers_rh).status_code == 200
    eventos = _novos(desde)
    assert [(e.acao, e.entidade, e.registro_id, e.usuario_id, e.ip, e.campos) for e in eventos] == [
        ("visualizou_curriculo", "candidatos", ident, rh, "testclient", None)
    ]


def test_listagem_e_ranking_registram_acesso(client: TestClient, headers):
    gestor = _id_usuario(EMAIL_GESTOR_DEMO)
    vaga_id = client.get("/rh/vagas", headers=headers).json()[0]["id"]
    desde = _marcador()
    assert client.get("/rh/candidatos", headers=headers).status_code == 200
    assert client.get(f"/rh/vagas/{vaga_id}/ranking", headers=headers).status_code == 200
    assert [(e.acao, e.entidade, e.registro_id, e.usuario_id) for e in _novos(desde)] == [
        ("listou_candidatos", "candidatos", None, gestor),
        ("viu_ranking", "vagas", vaga_id, gestor),
    ]


def test_falhas_nao_registram_acesso(client: TestClient, headers, headers_operador):
    ident = _um_candidato(client, headers)          # preparação (gera um evento de listagem)
    vaga_id = client.get("/rh/vagas", headers=headers).json()[0]["id"]
    desde = _marcador()
    assert client.get("/rh/candidatos/999999", headers=headers).status_code == 404
    assert client.get("/rh/vagas/999999/ranking", headers=headers).status_code == 404
    assert client.get("/rh/candidatos", headers=headers_operador).status_code == 403
    assert client.get(f"/rh/candidatos/{ident}", headers=headers_operador).status_code == 403
    assert client.get(f"/rh/vagas/{vaga_id}/ranking", headers=headers_operador).status_code == 403
    assert client.get("/rh/candidatos").status_code in (401, 403)
    assert _novos(desde) == []


def test_indicador_l04_contagem_por_usuario(client: TestClient, headers, headers_rh):
    gestor, rh = _id_usuario(EMAIL_GESTOR_DEMO), _id_usuario(EMAIL_RH_DEMO)
    ident = _um_candidato(client, headers)
    desde = _marcador()
    for _ in range(3):
        client.get(f"/rh/candidatos/{ident}", headers=headers_rh)
    client.get(f"/rh/candidatos/{ident}", headers=headers)
    db = SessionLocal()
    try:
        from sqlalchemy import func
        contagem = dict(
            db.query(AuditLog.usuario_id, func.count())
            .filter(AuditLog.id > desde, AuditLog.acao == "visualizou_curriculo")
            .group_by(AuditLog.usuario_id)
        )
    finally:
        db.close()
    assert contagem == {rh: 3, gestor: 1}


def test_registro_nao_multiplica_consultas_da_listagem(client: TestClient, headers):
    """O commit do registro vem antes da consulta: sem N recargas de candidatos expirados."""
    consultas: list[str] = []

    def contar(_conn, _cursor, statement, *_args):
        if statement.lstrip().upper().startswith("SELECT"):
            consultas.append(statement)

    total = len(client.get("/rh/candidatos", headers=headers).json())
    assert total >= 2
    event.listen(engine, "before_cursor_execute", contar)
    try:
        assert client.get("/rh/candidatos", headers=headers).status_code == 200
    finally:
        event.remove(engine, "before_cursor_execute", contar)
    selects_de_candidato = [s for s in consultas if "FROM candidatos" in s]
    assert len(selects_de_candidato) == 1, selects_de_candidato


def test_toda_acao_cabe_na_coluna():
    """O SQLite dos testes não aplica o tamanho do VARCHAR; o Postgres recusaria (erro 500 na leitura)."""
    from app.models import AcaoAuditoria

    limite = AuditLog.__table__.c.acao.type.length
    assert max(map(len, AcaoAuditoria.TODAS)) <= limite

