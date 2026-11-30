"""
Base legal e retenção de candidatos (achado A-18, passo priv-4).

Regras em docs/governanca/lgpd/05-retencao-descarte.md §3 e §8.1:
coleta + 6 meses; com consentimento para banco de talentos, o maior entre isso e
consentimento + 12 meses; base legal "procedimento_preliminar" (art. 7º V).
"""
from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import fitz
import pytest
from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.models import BaseLegalCandidato, Candidato
from app.services.privacidade import calcular_retencao, hoje, registrar_tratamento, somar_meses

BACKEND = Path(__file__).resolve().parents[1]
REVISAO_INICIAL = "001"
REVISAO_ANTERIOR = "adc70d0a3759"
REVISAO_NOVA = "b7e4c2a91d05"
COLUNAS_NOVAS = {"coletado_em", "base_legal", "consentimento_banco_talentos_em", "retencao_ate", "anonimizado_em"}


# -----------------------------------------------------------------------------
# Regras de prazo
# -----------------------------------------------------------------------------

@pytest.mark.parametrize(
    ("inicio", "meses", "esperado"),
    [
        (date(2026, 1, 15), 6, date(2026, 7, 15)),
        (date(2026, 8, 31), 6, date(2027, 2, 28)),   # mês de destino mais curto
        (date(2027, 8, 31), 6, date(2028, 2, 29)),   # ano bissexto
        (date(2026, 11, 24), 6, date(2027, 5, 24)),  # virada de ano
        (date(2026, 12, 31), 12, date(2027, 12, 31)),
        (date(2028, 2, 29), 12, date(2029, 2, 28)),
        (date(2026, 3, 31), 1, date(2026, 4, 30)),
        (date(2026, 5, 10), 0, date(2026, 5, 10)),
    ],
)
def test_somar_meses(inicio: date, meses: int, esperado: date):
    assert somar_meses(inicio, meses) == esperado


def test_retencao_sem_consentimento_e_coleta_mais_6_meses():
    assert calcular_retencao(date(2026, 11, 24)) == date(2027, 5, 24)


def test_retencao_com_consentimento_e_o_maior_prazo():
    # consentimento no dia da coleta: +12 vence +6
    assert calcular_retencao(date(2026, 11, 24), date(2026, 11, 24)) == date(2027, 11, 24)
    # consentimento antigo (anterior à coleta): o prazo do processo seletivo prevalece
    assert calcular_retencao(date(2026, 11, 24), date(2025, 1, 10)) == date(2027, 5, 24)


def test_registrar_tratamento_preenche_os_campos():
    agora = datetime(2026, 8, 31, 15, 0, tzinfo=timezone.utc)

    sem = Candidato(nome="Sem Consentimento", email="sem@example.com")
    registrar_tratamento(sem, False, agora)
    assert sem.coletado_em == date(2026, 8, 31)
    assert sem.base_legal is BaseLegalCandidato.procedimento_preliminar
    assert sem.consentimento_banco_talentos_em is None
    assert sem.retencao_ate == date(2027, 2, 28)

    com = Candidato(nome="Com Consentimento", email="com@example.com")
    registrar_tratamento(com, True, agora)
    assert com.base_legal is BaseLegalCandidato.procedimento_preliminar
    assert com.consentimento_banco_talentos_em == agora
    assert com.retencao_ate == date(2027, 8, 31)


def test_coleta_usa_a_data_de_brasilia_perto_da_meia_noite_utc():
    # 01/09 01:30 UTC = 31/08 22:30 em Brasília: a coleta é 31/08, não 01/09
    agora = datetime(2026, 9, 1, 1, 30, tzinfo=timezone.utc)
    candidato = Candidato(nome="Noturno", email="noturno@example.com")
    registrar_tratamento(candidato, True, agora)
    assert candidato.coletado_em == date(2026, 8, 31)
    assert candidato.retencao_ate == date(2027, 8, 31)
    assert candidato.consentimento_banco_talentos_em == agora


# -----------------------------------------------------------------------------
# Modelo: defaults para quem grava fora da API (seed, cargas, testes)
# -----------------------------------------------------------------------------

def test_candidato_sem_campos_novos_recebe_defaults(client: TestClient):  # client cria as tabelas
    db = SessionLocal()
    try:
        candidato = Candidato(nome="Carga Manual", email="carga@example.com")
        db.add(candidato)
        db.commit()
        db.refresh(candidato)
        assert candidato.coletado_em == hoje()
        assert candidato.base_legal is BaseLegalCandidato.procedimento_preliminar
        assert candidato.retencao_ate == somar_meses(hoje(), 6)
        assert candidato.consentimento_banco_talentos_em is None
        assert candidato.anonimizado_em is None
    finally:
        db.close()


def test_default_da_retencao_usa_a_data_de_coleta_informada(client: TestClient):
    db = SessionLocal()
    try:
        candidato = Candidato(nome="Coleta Antiga", email="antiga@example.com", coletado_em=date(2026, 8, 31))
        db.add(candidato)
        db.commit()
        db.refresh(candidato)
        assert candidato.retencao_ate == date(2027, 2, 28)
    finally:
        db.close()


def test_seed_tem_base_legal_e_retencao_em_todos_os_candidatos(client: TestClient):
    db = SessionLocal()
    try:
        # só o seed: o banco de testes é compartilhado com candidatos criados (e anonimizados) por outros testes
        candidatos = db.query(Candidato).filter(Candidato.email.in_(["maria@email.com", "carlos@email.com"])).all()
        assert candidatos
        for c in candidatos:
            assert c.base_legal is BaseLegalCandidato.procedimento_preliminar
            assert c.retencao_ate == somar_meses(c.coletado_em, 6)
    finally:
        db.close()


# -----------------------------------------------------------------------------
# API
# -----------------------------------------------------------------------------

def _pdf(texto: str) -> bytes:
    doc = fitz.open()
    doc.new_page().insert_text((72, 72), texto)
    conteudo = doc.tobytes()
    doc.close()
    return conteudo


def _upload(client: TestClient, headers, email: str, **extra):
    return client.post(
        "/rh/candidatos/upload",
        data={"nome": "Retencao Upload", "email": email, **extra},
        files={"arquivo": ("cv.pdf", _pdf("Pedreiro com 5 anos de experiencia em alvenaria"), "application/pdf")},
        headers=headers,
    )


def _no_banco(candidato_id: int) -> Candidato:
    db = SessionLocal()
    try:
        return db.get(Candidato, candidato_id)
    finally:
        db.close()


def _confere_sem_consentimento(corpo: dict):
    dia = hoje()
    assert corpo["coletado_em"] == dia.isoformat()
    assert corpo["base_legal"] == "procedimento_preliminar"
    assert corpo["retencao_ate"] == somar_meses(dia, 6).isoformat()
    assert corpo["consentimento_banco_talentos_em"] is None
    gravado = _no_banco(corpo["id"])
    assert gravado.retencao_ate == somar_meses(dia, 6)
    assert gravado.consentimento_banco_talentos_em is None


def _confere_com_consentimento(corpo: dict):
    dia = hoje()
    assert corpo["base_legal"] == "procedimento_preliminar"
    assert corpo["retencao_ate"] == somar_meses(dia, 12).isoformat()
    assert corpo["consentimento_banco_talentos_em"] is not None
    gravado = _no_banco(corpo["id"])
    assert gravado.retencao_ate == somar_meses(dia, 12)
    assert gravado.consentimento_banco_talentos_em is not None


def test_cadastro_json_sem_consentimento(client: TestClient, headers):
    r = client.post("/rh/candidatos", json={"nome": "Retencao Json", "email": "ret.json@example.com"}, headers=headers)
    assert r.status_code == 201
    _confere_sem_consentimento(r.json())


def test_cadastro_json_com_consentimento(client: TestClient, headers):
    r = client.post(
        "/rh/candidatos",
        json={"nome": "Retencao Json", "email": "ret.json2@example.com", "consentimento_banco_talentos": True},
        headers=headers,
    )
    assert r.status_code == 201
    _confere_com_consentimento(r.json())


def test_upload_sem_consentimento(client: TestClient, headers):
    r = _upload(client, headers, "ret.upload@example.com")
    assert r.status_code == 201
    _confere_sem_consentimento(r.json())


def test_upload_com_consentimento(client: TestClient, headers):
    r = _upload(client, headers, "ret.upload2@example.com", consentimento_banco_talentos="true")
    assert r.status_code == 201
    _confere_com_consentimento(r.json())


def test_upload_com_consentimento_invalido_recebe_422(client: TestClient, headers):
    assert _upload(client, headers, "ret.upload3@example.com", consentimento_banco_talentos="talvez").status_code == 422


def test_listagem_e_detalhe_mostram_base_legal_e_retencao(client: TestClient, headers):
    lista = client.get("/rh/candidatos", headers=headers).json()
    assert lista and all({"coletado_em", "base_legal", "retencao_ate"} <= c.keys() for c in lista)
    detalhe = client.get(f"/rh/candidatos/{lista[0]['id']}", headers=headers).json()
    assert {"coletado_em", "base_legal", "retencao_ate", "consentimento_banco_talentos_em"} <= detalhe.keys()
    # anonimizado_em é controle interno (priv-5), não sai na API
    assert "anonimizado_em" not in detalhe


def test_cliente_nao_escolhe_base_legal_nem_prazo(client: TestClient, headers):
    r = client.post(
        "/rh/candidatos",
        json={
            "nome": "Tenta Forjar",
            "email": "forja@example.com",
            "base_legal": "consentimento",
            "retencao_ate": "2099-01-01",
            "coletado_em": "2000-01-01",
        },
        headers=headers,
    )
    assert r.status_code == 201
    _confere_sem_consentimento(r.json())


# -----------------------------------------------------------------------------
# Migração Alembic real (subprocesso) em SQLite temporário
# -----------------------------------------------------------------------------

def _alembic(db: Path, *args: str) -> None:
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{db.as_posix()}", "ENVIRONMENT": "test"}
    resultado = subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd=BACKEND, env=env, capture_output=True, text=True, timeout=120,
    )
    assert resultado.returncode == 0, resultado.stderr


def _colunas(con: sqlite3.Connection) -> dict[str, int]:
    """nome da coluna → notnull"""
    return {linha[1]: linha[3] for linha in con.execute("PRAGMA table_info(candidatos)")}


def test_migracao_preenche_existentes_e_volta(tmp_path: Path):
    db = tmp_path / "migracao.db"
    # A adc70d0a3759 usa ALTER COLUMN, que o SQLite não tem (só roda no Postgres; validada
    # à parte em Docker). Ela só torna curriculo_texto/resumo opcionais, o que não afeta
    # esta migração: cria-se o schema inicial e marca-se a revisão anterior como aplicada.
    _alembic(db, "upgrade", REVISAO_INICIAL)
    _alembic(db, "stamp", REVISAO_ANTERIOR)

    with sqlite3.connect(db) as con:
        con.execute(
            "INSERT INTO candidatos (nome, email, cargo, experiencia_anos, habilidades, curriculo_texto, resumo) "
            "VALUES ('Antigo', 'antigo@example.com', 'Pedreiro', 3, 'alvenaria', 'texto', 'resumo')"
        )

    _alembic(db, "upgrade", REVISAO_NOVA)  # revisão explícita: depois dela vieram outras (aud-1)
    dia = hoje()
    with sqlite3.connect(db) as con:
        colunas = _colunas(con)
        assert COLUNAS_NOVAS <= colunas.keys()
        assert colunas["coletado_em"] == colunas["base_legal"] == colunas["retencao_ate"] == 1
        assert colunas["consentimento_banco_talentos_em"] == colunas["anonimizado_em"] == 0
        linha = con.execute(
            "SELECT nome, coletado_em, base_legal, retencao_ate, consentimento_banco_talentos_em, anonimizado_em "
            "FROM candidatos"
        ).fetchone()
        assert linha == ("Antigo", dia.isoformat(), "procedimento_preliminar", somar_meses(dia, 6).isoformat(), None, None)
        with pytest.raises(sqlite3.IntegrityError):
            con.execute(
                "INSERT INTO candidatos (nome, email, experiencia_anos, habilidades, curriculo_texto, resumo) "
                "VALUES ('X', 'x@example.com', 0, '', 't', 'r')"
            )
        versao = con.execute("SELECT version_num FROM alembic_version").fetchone()[0]
        assert versao == REVISAO_NOVA

    _alembic(db, "downgrade", REVISAO_ANTERIOR)
    with sqlite3.connect(db) as con:
        colunas = _colunas(con)
        assert not (COLUNAS_NOVAS & colunas.keys())
        assert con.execute("SELECT nome, email, cargo FROM candidatos").fetchall() == [
            ("Antigo", "antigo@example.com", "Pedreiro")
        ]
        assert con.execute("SELECT version_num FROM alembic_version").fetchone()[0] == REVISAO_ANTERIOR
