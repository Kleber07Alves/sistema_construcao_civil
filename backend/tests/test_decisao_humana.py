"""
Decisão humana registrada sobre o candidato (achado A-16, passo priv-7; LGPD art. 20).

O ranking é sugestão; quem aprova ou reprova é uma pessoa, e a decisão fica registrada com
responsável, data, score do momento e justificativa (lgpd/02 OT-13). Na anonimização, a
justificativa sai e a decisão fica (lgpd/05 §4).
"""
from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.models import AuditLog, DecisaoCandidato, Usuario
from app.seed import EMAIL_RH_DEMO

BACKEND = Path(__file__).resolve().parents[1]
JUSTIFICATIVA = "Experiência compatível com a obra e boa entrevista técnica."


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


@pytest.fixture
def vaga(client: TestClient, headers_rh) -> int:
    r = client.post("/rh/vagas", json={"titulo": "Pedreiro Decisao", "tipo_obra": "residencial",
                                       "requisitos": "alvenaria", "habilidades": "alvenaria, concreto"},
                    headers=headers_rh)
    return r.json()["id"]


@pytest.fixture
def candidato(client: TestClient, headers_rh) -> int:
    r = client.post("/rh/candidatos", json={"nome": "Decidido Teste", "email": "decidido@example.com",
                                            "habilidades": "alvenaria", "experiencia_anos": 4},
                    headers=headers_rh)
    return r.json()["id"]


def _decidir(client, headers, vaga, candidato, **corpo):
    payload = {"decisao": "aprovado", "justificativa": JUSTIFICATIVA, **corpo}
    return client.post(f"/rh/vagas/{vaga}/candidatos/{candidato}/decisao", json=payload, headers=headers)


# -----------------------------------------------------------------------------
# Registro
# -----------------------------------------------------------------------------

def test_registra_decisao_com_responsavel_data_e_score_do_ranking(client: TestClient, headers_rh, vaga, candidato):
    rh = _id_usuario(EMAIL_RH_DEMO)
    ranking = client.get(f"/rh/vagas/{vaga}/ranking", headers=headers_rh).json()
    score = next(i["score"] for i in ranking if i["candidato"]["id"] == candidato)

    r = _decidir(client, headers_rh, vaga, candidato)
    assert r.status_code == 201
    corpo = r.json()
    assert corpo["decisao"] == "aprovado" and corpo["justificativa"] == JUSTIFICATIVA
    assert corpo["responsavel_id"] == rh and corpo["decidido_em"]
    assert corpo["score_no_momento"] == score
    assert (corpo["candidato_id"], corpo["vaga_id"], corpo["revisao_de_id"]) == (candidato, vaga, None)


@pytest.mark.parametrize("corpo", [
    {"justificativa": "curta"},
    {"justificativa": "   " + "x" * 5 + "   "},
    {"justificativa": "x" * 2001},
    {"decisao": "talvez"},
    {"justificativa": None},
])
def test_dados_invalidos_sao_422(client: TestClient, headers_rh, vaga, candidato, corpo):
    assert _decidir(client, headers_rh, vaga, candidato, **corpo).status_code == 422


def test_sem_justificativa_e_422(client: TestClient, headers_rh, vaga, candidato):
    r = client.post(f"/rh/vagas/{vaga}/candidatos/{candidato}/decisao", json={"decisao": "reprovado"}, headers=headers_rh)
    assert r.status_code == 422


def test_inexistentes_sao_404_e_anonimizado_409(client: TestClient, headers_rh, vaga, candidato):
    assert _decidir(client, headers_rh, 999999, candidato).status_code == 404
    assert _decidir(client, headers_rh, vaga, 999999).status_code == 404
    client.delete(f"/rh/candidatos/{candidato}", headers=headers_rh)
    assert _decidir(client, headers_rh, vaga, candidato).status_code == 409


def test_operador_nao_decide(client: TestClient, headers_operador, vaga, candidato):
    assert _decidir(client, headers_operador, vaga, candidato).status_code == 403


# -----------------------------------------------------------------------------
# Revisão a pedido do titular (art. 20) e ranking
# -----------------------------------------------------------------------------

def test_revisao_vira_a_decisao_atual_do_ranking(client: TestClient, headers_rh, vaga, candidato):
    r = client.get(f"/rh/vagas/{vaga}/ranking", headers=headers_rh)
    assert r.headers["x-apoio-decisao"].startswith("score e sugestao")
    assert next(i for i in r.json() if i["candidato"]["id"] == candidato)["decisao_atual"] is None

    primeira = _decidir(client, headers_rh, vaga, candidato, decisao="reprovado").json()
    revisao = _decidir(client, headers_rh, vaga, candidato, decisao="aprovado", revisao_de_id=primeira["id"])
    assert revisao.status_code == 201 and revisao.json()["revisao_de_id"] == primeira["id"]

    item = next(i for i in client.get(f"/rh/vagas/{vaga}/ranking", headers=headers_rh).json()
                if i["candidato"]["id"] == candidato)
    assert item["decisao_atual"] == "aprovado"


def test_revisao_de_outro_candidato_ou_vaga_e_422(client: TestClient, headers_rh, vaga, candidato):
    outro = client.post("/rh/candidatos", json={"nome": "Outro Decidido", "email": "outro.decidido@example.com"},
                        headers=headers_rh).json()["id"]
    decisao_do_outro = _decidir(client, headers_rh, vaga, outro).json()["id"]
    assert _decidir(client, headers_rh, vaga, candidato, revisao_de_id=decisao_do_outro).status_code == 422
    assert _decidir(client, headers_rh, vaga, candidato, revisao_de_id=999999).status_code == 422


def test_segunda_decisao_sem_vinculo_e_409(client: TestClient, headers_rh, vaga, candidato):
    """Duplo clique ou 2º avaliador não troca a decisão em silêncio: precisa ser revisão."""
    _decidir(client, headers_rh, vaga, candidato, decisao="reprovado")
    r = _decidir(client, headers_rh, vaga, candidato, decisao="aprovado")
    assert r.status_code == 409
    item = next(i for i in client.get(f"/rh/vagas/{vaga}/ranking", headers=headers_rh).json()
                if i["candidato"]["id"] == candidato)
    assert item["decisao_atual"] == "reprovado"


def test_revisao_de_decisao_ja_revista_e_422(client: TestClient, headers_rh, vaga, candidato):
    """Sem árvore: a revisão aponta sempre para a decisão atual."""
    primeira = _decidir(client, headers_rh, vaga, candidato, decisao="reprovado").json()["id"]
    segunda = _decidir(client, headers_rh, vaga, candidato, decisao="aprovado", revisao_de_id=primeira).json()["id"]
    assert _decidir(client, headers_rh, vaga, candidato, decisao="reprovado", revisao_de_id=primeira).status_code == 422
    assert _decidir(client, headers_rh, vaga, candidato, decisao="reprovado", revisao_de_id=segunda).status_code == 201


def test_mesmo_candidato_em_outra_vaga_tem_cadeia_propria(client: TestClient, headers_rh, vaga, candidato):
    outra_vaga = client.post("/rh/vagas", json={"titulo": "Outra", "tipo_obra": "x", "requisitos": "alvenaria",
                                                "habilidades": "alvenaria"}, headers=headers_rh).json()["id"]
    assert _decidir(client, headers_rh, vaga, candidato).status_code == 201
    assert _decidir(client, headers_rh, outra_vaga, candidato).status_code == 201


# -----------------------------------------------------------------------------
# Leitura, exportação, anonimização e vaga
# -----------------------------------------------------------------------------

def test_listar_decisoes_registra_acesso(client: TestClient, headers_rh, vaga, candidato):
    _decidir(client, headers_rh, vaga, candidato)
    desde = _marcador()
    r = client.get(f"/rh/candidatos/{candidato}/decisoes", headers=headers_rh)
    assert r.status_code == 200 and len(r.json()) == 1
    db = SessionLocal()
    try:
        eventos = [(e.acao, e.registro_id) for e in db.query(AuditLog).filter(AuditLog.id > desde)]
    finally:
        db.close()
    assert eventos == [("listou_decisoes", candidato)]


def test_exportacao_inclui_as_decisoes(client: TestClient, headers_rh, vaga, candidato):
    _decidir(client, headers_rh, vaga, candidato)
    decisoes = client.get(f"/rh/candidatos/{candidato}/exportar", headers=headers_rh).json()["decisoes"]
    assert len(decisoes) == 1 and decisoes[0]["justificativa"] == JUSTIFICATIVA


def test_anonimizacao_apaga_a_justificativa_e_mantem_a_decisao(client: TestClient, headers_rh, vaga, candidato):
    rh = _id_usuario(EMAIL_RH_DEMO)
    ident = _decidir(client, headers_rh, vaga, candidato, decisao="reprovado").json()["id"]
    client.delete(f"/rh/candidatos/{candidato}", headers=headers_rh)
    db = SessionLocal()
    try:
        d = db.get(DecisaoCandidato, ident)
        assert d.justificativa is None
        assert (d.decisao.value, d.vaga_id, d.criado_por_id) == ("reprovado", vaga, rh)
        alteracao = (db.query(AuditLog)
                     .filter(AuditLog.entidade == "decisoes_candidato", AuditLog.registro_id == ident,
                             AuditLog.acao == "alterar").one())
        assert alteracao.campos == "justificativa"
    finally:
        db.close()


def test_vaga_com_decisao_nao_e_excluida(client: TestClient, headers_rh, vaga, candidato):
    _decidir(client, headers_rh, vaga, candidato)
    assert client.delete(f"/rh/vagas/{vaga}", headers=headers_rh).status_code == 409
    vaga_sem_decisao = client.post("/rh/vagas", json={"titulo": "Sem Decisao", "tipo_obra": "x", "requisitos": "x",
                                                      "habilidades": "x"}, headers=headers_rh).json()["id"]
    assert client.delete(f"/rh/vagas/{vaga_sem_decisao}", headers=headers_rh).status_code == 204


def test_criacao_fica_na_trilha_e_l05_e_100(client: TestClient, headers_rh, vaga, candidato):
    desde = _marcador()
    ident = _decidir(client, headers_rh, vaga, candidato).json()["id"]
    db = SessionLocal()
    try:
        evento = (db.query(AuditLog)
                  .filter(AuditLog.id > desde, AuditLog.entidade == "decisoes_candidato", AuditLog.acao == "criar").one())
        assert evento.registro_id == ident and evento.usuario_id == _id_usuario(EMAIL_RH_DEMO)
        total = db.query(DecisaoCandidato).count()
        com_responsavel = db.query(DecisaoCandidato).filter(DecisaoCandidato.criado_por_id.is_not(None)).count()
        assert total > 0 and com_responsavel == total      # indicador L-05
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
    db = tmp_path / "decisoes.db"
    _alembic(db, "upgrade", "001")
    _alembic(db, "stamp", "adc70d0a3759")       # adc70d0a3759 não roda em SQLite (ALTER COLUMN)
    _alembic(db, "upgrade", "e8b1f4c2d730")
    with sqlite3.connect(db) as con:
        colunas = {l[1]: l[3] for l in con.execute("PRAGMA table_info(decisoes_candidato)")}
        assert {"candidato_id", "vaga_id", "decisao", "score_no_momento", "justificativa", "revisao_de_id",
                "criado_em", "criado_por_id"} <= colunas.keys()
        assert colunas["justificativa"] == 0 and colunas["decisao"] == 1
        fks = sorted(r[2] for r in con.execute("PRAGMA foreign_key_list(decisoes_candidato)"))
        assert fks == ["candidatos", "decisoes_candidato", "usuarios", "usuarios", "vagas"]
    _alembic(db, "downgrade", "d5a2e9b04c17")
    with sqlite3.connect(db) as con:
        assert con.execute("SELECT name FROM sqlite_master WHERE name = 'decisoes_candidato'").fetchone() is None
