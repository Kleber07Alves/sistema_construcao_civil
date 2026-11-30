"""
test_ip_cliente.py — IP do cliente atrás do proxy do Render (achado A-28).

No Render, o par direto da conexão é o proxy interno (rede privada). O IP real vem
num cabeçalho que a Cloudflare preenche (True-Client-IP), e só pode ser aceito
quando a conexão vem do proxy: de qualquer outra origem, o cliente o forjaria.
"""
from __future__ import annotations

import logging

import pytest
from fastapi.testclient import TestClient

from app import auth
from app.seed import EMAIL_RH_DEMO
from app.auth import _redes_confiaveis, resolver_ip
from app.database import SessionLocal
from app.main import app
from app.models import AuditLog
from app.routers.privacidade import limite_envios

CABECALHO = "true-client-ip"
REDES = _redes_confiaveis("10.0.0.0/8")
PROXY = "10.21.157.68"            # par direto quando a requisição passa pelo proxy do Render
ROTA = "/privacidade/solicitacoes"
PEDIDO = {
    "nome": "Titular Proxy", "email": "titular.proxy@example.com", "relacao": "candidato",
    "tipo": "acesso", "mensagem": "Quero saber quais dados meus vocês guardam.",
}


# ── Regra pura ──────────────────────────────────────────────────────────────

def test_cabecalho_vindo_do_proxy_confiavel_e_aceito():
    assert resolver_ip(PROXY, {CABECALHO: "198.51.100.7"}, CABECALHO, REDES) == "198.51.100.7"


def test_ipv6_do_cliente_e_normalizado():
    assert resolver_ip(PROXY, {CABECALHO: " 2001:DB8:0:0::1 "}, CABECALHO, REDES) == "2001:db8::1"


def test_cabecalho_de_conexao_direta_e_ignorado():
    """Quem não é o proxy pode mandar qualquer valor: vale o par direto."""
    assert resolver_ip("203.0.113.9", {CABECALHO: "198.51.100.7"}, CABECALHO, REDES) == "203.0.113.9"


@pytest.mark.parametrize("valor", ["", "abc", "198.51.100.7, 10.0.0.1", "198.51.100.7:443", "x" * 500,
                                   "fe80::1%eth0", "fe80::1%" + "a" * 100])
def test_valor_que_nao_e_um_ip_e_ignorado(valor):
    assert resolver_ip(PROXY, {CABECALHO: valor}, CABECALHO, REDES) == PROXY


def test_sem_cabecalho_volta_o_par_direto():
    assert resolver_ip(PROXY, {}, CABECALHO, REDES) == PROXY


def test_sem_configuracao_nunca_confia_em_cabecalho():
    assert resolver_ip(PROXY, {CABECALHO: "198.51.100.7"}, "", REDES) == PROXY
    assert resolver_ip(PROXY, {CABECALHO: "198.51.100.7"}, CABECALHO, ()) == PROXY


def test_par_que_nao_e_ip_volta_como_veio():
    assert resolver_ip("testclient", {CABECALHO: "198.51.100.7"}, CABECALHO, REDES) == "testclient"
    assert resolver_ip(None, {CABECALHO: "198.51.100.7"}, CABECALHO, REDES) is None


def test_x_forwarded_for_nao_e_usado_por_padrao():
    """O proxy do Render acrescenta ao X-Forwarded-For do cliente sem limpá-lo."""
    assert resolver_ip(PROXY, {"x-forwarded-for": "198.51.100.7"}, CABECALHO, REDES) == PROXY


@pytest.mark.parametrize("valor", ["abc", "10.0.0.0/33", "10.0.0.0/8, nada"])
def test_rede_invalida_impede_a_subida(valor):
    with pytest.raises(RuntimeError, match="IP_PROXIES_CONFIAVEIS"):
        _redes_confiaveis(valor)


def test_lista_de_redes_aceita_ip_e_rede():
    assert [str(r) for r in _redes_confiaveis(" 10.0.0.0/8 , 127.0.0.1,, ::1 ")] == ["10.0.0.0/8", "127.0.0.1/32", "::1/128"]


# ── Pela aplicação: canal do titular e trilha ───────────────────────────────

@pytest.fixture
def atras_do_proxy(client, monkeypatch):
    """Configuração do Render; `client` garante as tabelas criadas."""
    monkeypatch.setattr(auth, "_CABECALHO_IP", CABECALHO)
    monkeypatch.setattr(auth, "_REDES_PROXY", REDES)
    limite_envios.limpar()
    yield
    limite_envios.limpar()


def _cliente(par: str) -> TestClient:
    return TestClient(app, client=(par, 50000))  # sem `with`: não dispara o lifespan de novo


def test_limite_do_titular_e_por_cliente_e_nao_global(atras_do_proxy):
    proxy = _cliente(PROXY)
    for _ in range(5):
        assert proxy.post(ROTA, json=PEDIDO, headers={CABECALHO: "198.51.100.7"}).status_code == 201
    assert proxy.post(ROTA, json=PEDIDO, headers={CABECALHO: "198.51.100.7"}).status_code == 429
    # outra pessoa, pelo mesmo proxy, ainda consegue enviar
    assert proxy.post(ROTA, json=PEDIDO, headers={CABECALHO: "198.51.100.8"}).status_code == 201


def test_cabecalho_forjado_nao_contorna_o_limite(atras_do_proxy):
    direto = _cliente("203.0.113.9")
    for i in range(5):
        assert direto.post(ROTA, json=PEDIDO, headers={CABECALHO: f"198.51.100.{i}"}).status_code == 201
    assert direto.post(ROTA, json=PEDIDO, headers={CABECALHO: "198.51.100.99"}).status_code == 429


def _ultimo_ip(entidade: str, acao: str) -> str | None:
    db = SessionLocal()
    try:
        ultimo = (db.query(AuditLog).filter(AuditLog.entidade == entidade, AuditLog.acao == acao)
                  .order_by(AuditLog.id.desc()).first())
    finally:
        db.close()
    return ultimo.ip


def test_login_e_chamada_autenticada_gravam_o_ip_do_cliente(atras_do_proxy):
    proxy = _cliente(PROXY)
    cab = {CABECALHO: "198.51.100.61"}
    r = proxy.post("/auth/login", json={"email": EMAIL_RH_DEMO, "senha": "123456"}, headers=cab)
    assert r.status_code == 200, r.text
    assert _ultimo_ip("usuarios", "login") == "198.51.100.61"

    # usuario_atual → trilha de qualquer escrita autenticada
    token = {"Authorization": f"Bearer {r.json()['access_token']}", CABECALHO: "198.51.100.62"}
    r = proxy.post("/rh/candidatos", json={"nome": "Ivo Proxy", "email": "ivo.proxy@example.com"}, headers=token)
    assert r.status_code == 201, r.text
    assert _ultimo_ip("candidatos", "criar") == "198.51.100.62"


def test_aviso_sem_o_ip_quando_o_proxy_nao_manda_o_cabecalho(monkeypatch, caplog):
    monkeypatch.setattr(auth, "_avisado", False)
    with caplog.at_level(logging.WARNING, logger=auth.logger.name):
        assert resolver_ip(PROXY, {}, CABECALHO, REDES) == PROXY
        assert resolver_ip(PROXY, {}, CABECALHO, REDES) == PROXY
    assert caplog.text.count("Proxy confiável sem") == 1   # um aviso por processo
    assert PROXY not in caplog.text


def test_trilha_grava_o_ip_do_cliente(atras_do_proxy):
    r = _cliente(PROXY).post(ROTA, json=PEDIDO, headers={CABECALHO: "198.51.100.42"})
    assert r.status_code == 201
    db = SessionLocal()
    try:
        ultimo = db.query(AuditLog).filter(AuditLog.entidade == "solicitacoes_titular").order_by(AuditLog.id.desc()).first()
    finally:
        db.close()
    assert ultimo.ip == "198.51.100.42"
