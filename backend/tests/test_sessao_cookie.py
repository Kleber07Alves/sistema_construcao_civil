"""
test_sessao_cookie.py — Sessão em cookie HttpOnly (achado A-20).

O navegador passa a se autenticar por um cookie que o JavaScript não lê. Métodos
que alteram dados, quando autenticados pelo cookie, exigem o cabeçalho
X-Requisicao (proteção contra CSRF). O Bearer continua valendo para clientes de API.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from http.cookies import SimpleCookie

import pytest
import jwt
from fastapi.testclient import TestClient

from app.auth import CABECALHO_CSRF, COOKIE_SESSAO, VALOR_CSRF
from app.config import settings
from app.database import SessionLocal
from app.limite_login import limite_login
from app.main import app
from app.models import AuditLog
from app.seed import EMAIL_RH_DEMO

CSRF = {CABECALHO_CSRF: VALOR_CSRF}
LOGIN = {"email": EMAIL_RH_DEMO, "senha": "123456"}


@pytest.fixture
def navegador(client):
    """Cliente que guarda cookies, como o navegador (`client` garante as tabelas)."""
    limite_login.limpar()  # vários logins com a mesma conta neste arquivo
    yield TestClient(app)  # sem `with`: não dispara o lifespan de novo
    limite_login.limpar()


def _set_cookie(resposta) -> SimpleCookie:
    cabecalhos = [v for k, v in resposta.headers.multi_items() if k.lower() == "set-cookie"]
    assert len(cabecalhos) == 1, cabecalhos
    biscoito = SimpleCookie()
    biscoito.load(cabecalhos[0])
    return biscoito, cabecalhos[0].lower()


# ── Atributos do cookie ─────────────────────────────────────────────────────

def test_login_grava_cookie_httponly_no_modo_local(navegador, monkeypatch):
    monkeypatch.setattr(settings, "cookie_sessao_entre_sites", False)
    r = navegador.post("/auth/login", json=LOGIN)
    assert r.status_code == 200
    biscoito, bruto = _set_cookie(r)
    assert COOKIE_SESSAO in biscoito
    assert "httponly" in bruto
    assert "samesite=lax" in bruto
    assert "secure" not in bruto and "partitioned" not in bruto
    assert int(biscoito[COOKIE_SESSAO]["max-age"]) == settings.access_token_expire_minutes * 60


def test_login_grava_cookie_entre_sites_secure_none_partitioned(navegador, monkeypatch):
    monkeypatch.setattr(settings, "cookie_sessao_entre_sites", True)
    _, bruto = _set_cookie(navegador.post("/auth/login", json=LOGIN))
    for atributo in ("httponly", "secure", "samesite=none", "partitioned", "path=/"):
        assert atributo in bruto, atributo


@pytest.mark.parametrize(("ambiente", "esperado"), [("production", True), ("development", False), ("test", False)])
def test_modo_automatico_segue_o_ambiente(monkeypatch, ambiente, esperado):
    monkeypatch.setattr(settings, "cookie_sessao_entre_sites", None)
    monkeypatch.setattr(settings, "environment", ambiente)
    assert settings.cookie_entre_sites is esperado


@pytest.mark.parametrize("valor", ["a; Domain=evil.example", "a\r\nSet-Cookie: x=1", "a b", "a,b"])
def test_valor_fora_do_formato_do_jwt_nao_vira_cabecalho(valor):
    """O Set-Cookie é montado à mão (Partitioned): nada de atributo ou cabeçalho injetado."""
    from app.auth import gravar_cookie_sessao
    from starlette.responses import Response

    with pytest.raises(ValueError):
        gravar_cookie_sessao(Response(), valor)


# ── Autenticação pelo cookie ────────────────────────────────────────────────

def test_sessao_pelo_cookie_devolve_nome_e_perfil(navegador):
    assert navegador.post("/auth/login", json=LOGIN).status_code == 200
    r = navegador.get("/auth/sessao")
    assert r.status_code == 200
    assert r.json()["perfil"] == "rh"
    assert set(r.json()) == {"nome", "perfil"}


def test_sem_cookie_nem_bearer_da_401(navegador):
    assert navegador.get("/auth/sessao").status_code == 401


@pytest.mark.parametrize("valor", ["", "lixo", "a.b.c"])
def test_cookie_invalido_da_401(navegador, valor):
    navegador.cookies.set(COOKIE_SESSAO, valor)
    assert navegador.get("/auth/sessao").status_code == 401


def test_cookie_expirado_da_401(navegador):
    vencido = jwt.encode({"sub": "1", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
                         settings.jwt_secret, algorithm=settings.jwt_algorithm)
    navegador.cookies.set(COOKIE_SESSAO, vencido)
    assert navegador.get("/auth/sessao").status_code == 401


# ── CSRF ────────────────────────────────────────────────────────────────────

def test_escrita_pelo_cookie_sem_o_cabecalho_e_recusada(navegador):
    navegador.post("/auth/login", json=LOGIN)
    r = navegador.post("/rh/candidatos", json={"nome": "Csrf Sem", "email": "csrf.sem@example.com"})
    assert r.status_code == 403
    assert "cabeçalho" in r.json()["detail"]


def test_escrita_pelo_cookie_com_valor_errado_e_recusada(navegador):
    navegador.post("/auth/login", json=LOGIN)
    r = navegador.post("/rh/candidatos", json={"nome": "Csrf Errado", "email": "csrf.errado@example.com"},
                       headers={CABECALHO_CSRF: "outro"})
    assert r.status_code == 403


def test_escrita_pelo_cookie_com_o_cabecalho_passa(navegador):
    navegador.post("/auth/login", json=LOGIN)
    r = navegador.post("/rh/candidatos", json={"nome": "Csrf Com", "email": "csrf.com@example.com"}, headers=CSRF)
    assert r.status_code == 201, r.text


def test_leitura_pelo_cookie_nao_exige_o_cabecalho(navegador):
    navegador.post("/auth/login", json=LOGIN)
    assert navegador.get("/rh/vagas").status_code == 200


def test_bearer_nao_exige_o_cabecalho(client, headers_rh):
    r = client.post("/rh/candidatos", json={"nome": "Bearer Ok", "email": "bearer.ok@example.com"}, headers=headers_rh)
    assert r.status_code == 201, r.text


def test_bearer_tem_precedencia_sobre_o_cookie(navegador, headers):
    """Cookie do RH + Bearer do gestor: vale o Bearer, também numa escrita sem o cabeçalho de CSRF."""
    navegador.post("/auth/login", json=LOGIN)
    assert navegador.get("/auth/sessao", headers=headers).json()["perfil"] == "gestor"
    r = navegador.post("/core/obras", json={"nome": "Obra Bearer", "endereco": "Rua X", "status": "planejada"},
                       headers=headers)
    assert r.status_code not in (401, 403), r.text


def test_bearer_invalido_nao_cai_no_cookie(navegador):
    """Bearer presente e inválido: 401, mesmo com cookie válido (sem 'tentar o outro')."""
    navegador.post("/auth/login", json=LOGIN)
    assert navegador.get("/auth/sessao", headers={"Authorization": "Bearer lixo"}).status_code == 401


def test_login_recusado_nao_grava_cookie(navegador):
    r = navegador.post("/auth/login", json={"email": EMAIL_RH_DEMO, "senha": "errada-123456"})
    assert r.status_code == 401
    assert "set-cookie" not in {k.lower() for k in r.headers.keys()}


@pytest.mark.parametrize(("metodo", "caminho"), [("DELETE", "/rh/candidatos/999999"), ("PUT", "/rh/vagas/999999"),
                                                 ("PUT", "/logistico/pedidos/999999/entregar")])
def test_outros_metodos_de_escrita_pelo_cookie_sem_o_cabecalho(navegador, metodo, caminho):
    navegador.post("/auth/login", json=LOGIN)
    assert navegador.request(metodo, caminho, json={}).status_code == 403


# ── Logout ──────────────────────────────────────────────────────────────────

def test_logout_apaga_o_cookie_e_registra(navegador):
    navegador.post("/auth/login", json=LOGIN)
    r = navegador.post("/auth/logout", headers=CSRF)
    assert r.status_code == 204
    biscoito, bruto = _set_cookie(r)
    assert biscoito[COOKIE_SESSAO].value == "" and "max-age=0" in bruto and "httponly" in bruto
    assert navegador.get("/auth/sessao").status_code == 401

    db = SessionLocal()
    try:
        ultimo = db.query(AuditLog).filter(AuditLog.acao == "logout").order_by(AuditLog.id.desc()).first()
    finally:
        db.close()
    assert ultimo is not None and ultimo.entidade == "usuarios"


def test_logout_com_sessao_vencida_apaga_o_cookie_mesmo_assim(navegador):
    vencido = jwt.encode({"sub": "1", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
                         settings.jwt_secret, algorithm=settings.jwt_algorithm)
    navegador.cookies.set(COOKIE_SESSAO, vencido)
    r = navegador.post("/auth/logout", headers=CSRF)
    assert r.status_code == 401
    _, bruto = _set_cookie(r)
    assert "max-age=0" in bruto


@pytest.mark.parametrize(("valor", "esperado"), [("", None), ("  ", None), ("true", True), ("false", False)])
def test_variavel_vazia_e_automatico(valor, esperado):
    from app.config import Settings
    assert Settings(cookie_sessao_entre_sites=valor).cookie_sessao_entre_sites is esperado


def test_logout_pelo_cookie_sem_o_cabecalho_e_recusado(navegador):
    navegador.post("/auth/login", json=LOGIN)
    assert navegador.post("/auth/logout").status_code == 403
    assert navegador.get("/auth/sessao").status_code == 200
