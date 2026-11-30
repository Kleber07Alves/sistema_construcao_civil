"""
test_seed.py — Seed restrito a ambientes fora de produção (achado A-01)
e criação do primeiro gestor em banco sem seed.
"""
from __future__ import annotations

import logging
import sys

import pytest
from fastapi.testclient import TestClient

from app import criar_gestor, main
from app.criar_gestor import criar_gestor_inicial
from app.database import SessionLocal
from app.models import PerfilUsuario
from app.seed import EMAIL_GESTOR_DEMO


def _espionar_seed(monkeypatch: pytest.MonkeyPatch) -> list[object]:
    chamadas: list[object] = []
    monkeypatch.setattr(main, "criar_dados_iniciais", lambda db: chamadas.append(db))
    return chamadas


# =============================================================================
# Seed por ambiente
# =============================================================================

def test_seed_nao_roda_em_producao(monkeypatch: pytest.MonkeyPatch, client: TestClient):
    chamadas = _espionar_seed(monkeypatch)
    monkeypatch.setattr(main.settings, "environment", "production")

    main._executar_seed()

    assert chamadas == []


@pytest.mark.parametrize("ambiente", ["development", "test"])
def test_seed_roda_fora_de_producao(monkeypatch: pytest.MonkeyPatch, ambiente: str):
    chamadas = _espionar_seed(monkeypatch)
    monkeypatch.setattr(main.settings, "environment", ambiente)

    main._executar_seed()

    assert len(chamadas) == 1


def test_producao_avisa_contas_demo_ativas(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, client: TestClient
):
    # O banco de teste foi semeado: as contas demo existem e estão ativas,
    # como num banco de produção semeado antes da correção.
    _espionar_seed(monkeypatch)
    monkeypatch.setattr(main.settings, "environment", "production")

    with caplog.at_level(logging.WARNING, logger="app.main"):
        main._executar_seed()

    avisos = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
    assert any(EMAIL_GESTOR_DEMO in msg for msg in avisos)


def test_producao_sem_contas_demo_nao_avisa(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, client: TestClient
):
    _espionar_seed(monkeypatch)
    monkeypatch.setattr(main.settings, "environment", "production")
    monkeypatch.setattr(main, "EMAILS_DEMO", ("nao.existe@example.com",))

    with caplog.at_level(logging.WARNING, logger="app.main"):
        main._executar_seed()

    assert not [r for r in caplog.records if r.levelno == logging.WARNING]


# =============================================================================
# Criação do primeiro gestor
# =============================================================================

def test_criar_gestor_inicial_permite_login(client: TestClient):
    db = SessionLocal()
    try:
        usuario = criar_gestor_inicial(db, "Gestor Produção", "gestor.prod@example.com", "senha-forte-2026")
    finally:
        db.close()

    assert usuario.perfil == PerfilUsuario.gestor
    assert usuario.ativo is True

    r = client.post("/auth/login", json={"email": "gestor.prod@example.com", "senha": "senha-forte-2026"})
    assert r.status_code == 200
    assert r.json()["perfil"] == "gestor"


def test_criar_gestor_normaliza_email_como_o_login(client: TestClient):
    db = SessionLocal()
    try:
        criar_gestor_inicial(db, "  Gestor Caixa  ", " Gestor.Caixa@EXAMPLE.COM ", "senha-forte-2026")
    finally:
        db.close()

    r = client.post("/auth/login", json={"email": "Gestor.Caixa@EXAMPLE.COM", "senha": "senha-forte-2026"})
    assert r.status_code == 200


@pytest.mark.parametrize(
    ("nome", "email", "senha", "mensagem"),
    [
        ("Gestor", "gestor.curta@example.com", "curta", "12 caracteres"),
        ("Gestor", EMAIL_GESTOR_DEMO, "senha-forte-2026", "já cadastrado"),
        ("Gestor", "nao-e-email", "senha-forte-2026", "E-mail inválido"),
        ("   ", "gestor.sem.nome@example.com", "senha-forte-2026", "nome é obrigatório"),
    ],
)
def test_criar_gestor_rejeita_dados_invalidos(
    client: TestClient, nome: str, email: str, senha: str, mensagem: str
):
    db = SessionLocal()
    try:
        with pytest.raises(ValueError, match=mensagem):
            criar_gestor_inicial(db, nome, email, senha)
    finally:
        db.close()


# =============================================================================
# Comando de linha (python -m app.criar_gestor)
# =============================================================================

def _argv(monkeypatch: pytest.MonkeyPatch, email: str) -> None:
    monkeypatch.setattr(sys, "argv", ["criar_gestor", "--nome", "Gestor CLI", "--email", email])


def test_cli_cria_gestor_com_senha_do_ambiente(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], client: TestClient
):
    _argv(monkeypatch, "gestor.cli@example.com")
    monkeypatch.setenv("GESTOR_SENHA", "senha-forte-2026")

    assert criar_gestor.main() == 0
    assert "Gestor criado: gestor.cli@example.com" in capsys.readouterr().out


def test_cli_recusa_senhas_diferentes(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], client: TestClient
):
    _argv(monkeypatch, "gestor.cli.digitacao@example.com")
    monkeypatch.delenv("GESTOR_SENHA", raising=False)
    respostas = iter(["senha-forte-2026", "senha-forte-2027"])
    monkeypatch.setattr(criar_gestor.getpass, "getpass", lambda prompt="": next(respostas))

    assert criar_gestor.main() == 1
    assert "não conferem" in capsys.readouterr().err


def test_cli_retorna_erro_para_email_invalido(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], client: TestClient
):
    _argv(monkeypatch, "nao-e-email")
    monkeypatch.setenv("GESTOR_SENHA", "senha-forte-2026")

    assert criar_gestor.main() == 1
    assert "E-mail inválido" in capsys.readouterr().err
