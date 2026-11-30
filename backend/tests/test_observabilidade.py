"""
Health com banco e log de requisições sem dado pessoal (passo ops-1; achado A-11; ISO 27002 8.15/8.16).
"""
from __future__ import annotations

import logging

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError

import app.main as principal
from app.auth import criar_hash_senha
from app.database import SessionLocal, engine
from app.models import Usuario
from app.observabilidade import CABECALHO_ID, RegistroRequisicoes

LOGGER = "app.requisicoes"


def _linhas(caplog) -> list[str]:
    return [r.getMessage() for r in caplog.records if r.name == LOGGER]


# -----------------------------------------------------------------------------
# Health
# -----------------------------------------------------------------------------

def test_health_continua_leve(client: TestClient):
    assert client.get("/health").json() == {"status": "ok"}


def test_health_pronto_testa_o_banco(client: TestClient):
    r = client.get("/health/pronto")
    assert r.status_code == 200 and r.json() == {"status": "ok", "banco": "ok"}


def test_health_pronto_503_sem_detalhes_quando_o_banco_cai(client: TestClient, monkeypatch, caplog):
    class BancoFora:
        def connect(self):
            raise ConnectionError("senha=segredo host=banco-interno")

    monkeypatch.setattr(principal, "engine", BancoFora())
    caplog.set_level(logging.INFO)
    r = client.get("/health/pronto")
    assert r.status_code == 503 and r.json() == {"status": "indisponivel", "banco": "falha"}
    assert "segredo" not in r.text and "banco-interno" not in r.text
    registros = " ".join(rec.getMessage() for rec in caplog.records)
    assert "ConnectionError" in registros and "segredo" not in registros
    assert any("rota=/health/pronto status=503" in m for m in _linhas(caplog))   # falha do health é registrada


def test_health_com_sucesso_nao_polui_o_log(client: TestClient, caplog):
    caplog.set_level(logging.INFO, logger=LOGGER)
    client.get("/health")
    client.get("/health/pronto")
    assert not any("rota=/health" in m for m in _linhas(caplog))


# -----------------------------------------------------------------------------
# Log de requisições
# -----------------------------------------------------------------------------

def test_log_usa_o_modelo_da_rota_sem_ids_nem_query(client: TestClient, headers, caplog):
    caplog.set_level(logging.INFO, logger=LOGGER)
    r = client.get("/rh/candidatos/987654?busca=fulana%40exemplo.com", headers=headers)
    assert r.status_code == 404
    [linha] = [m for m in _linhas(caplog) if "rota=/rh/candidatos/" in m]
    assert "rota=/rh/candidatos/{candidato_id}" in linha and "status=404" in linha and "metodo=GET" in linha
    assert "987654" not in linha and "fulana" not in linha and "exemplo.com" not in linha
    assert "testclient" not in linha                         # sem IP/host do cliente


def test_caminho_desconhecido_nao_vai_para_o_log(client: TestClient, caplog):
    caplog.set_level(logging.INFO, logger=LOGGER)
    client.get("/nao-existe/joao.silva@exemplo.com")
    linhas = _linhas(caplog)
    assert any("rota=- status=404" in m for m in linhas)
    assert not any("joao.silva" in m for m in linhas)


def test_id_da_requisicao_na_resposta_e_no_log(client: TestClient, caplog):
    caplog.set_level(logging.INFO, logger=LOGGER)
    r = client.get("/nao-existe")
    rid = r.headers[CABECALHO_ID]
    assert len(rid) == 32 and any(f"id={rid}" in m for m in _linhas(caplog))


@pytest.mark.parametrize(("enviado", "reaproveita"), [
    ("abc12345-proxy-id", True),
    ("curto", False),
    ("tem espaco 123456", False),
    ("x" * 65, False),
    ("abc12345\nfalso=1", False),           # tentativa de injetar linha no log
])
def test_id_recebido_so_e_aceito_se_seguro(client: TestClient, enviado, reaproveita):
    try:
        r = client.get("/health", headers={CABECALHO_ID: enviado})
    except Exception:                      # o cliente HTTP pode recusar cabeçalho com quebra de linha
        assert not reaproveita
        return
    assert (r.headers[CABECALHO_ID] == enviado) is reaproveita


def test_erro_nao_tratado_vira_500_generico_sem_a_mensagem(caplog):
    mini = FastAPI()

    @mini.get("/explode/{x}")
    def explode(x: int):
        raise ValueError("falhou para maria@exemplo.com")

    mini.add_middleware(RegistroRequisicoes)
    caplog.set_level(logging.INFO, logger=LOGGER)
    with TestClient(mini, raise_server_exceptions=False) as c:
        r = c.get("/explode/42")
    assert r.status_code == 500
    corpo = r.json()
    assert corpo["request_id"] == r.headers[CABECALHO_ID] and "maria" not in r.text
    linhas = _linhas(caplog)
    assert any("tipo=ValueError" in m and "rota=/explode/{x}" in m and "em=test_observabilidade.py:" in m
               and ":explode" in m for m in linhas)
    assert not any("maria" in m or "42" in m.split("rota=")[1].split()[0] for m in linhas)


# -----------------------------------------------------------------------------
# Erro de banco sem valores
# -----------------------------------------------------------------------------

def test_erro_de_sql_nao_expoe_os_parametros():
    """Cobre o trecho de parâmetros do SQLAlchemy. O DETAIL do Postgres não é coberto (ver database.py)."""
    assert engine.hide_parameters is True
    db = SessionLocal()
    try:
        email = db.query(Usuario.email).first()[0]
        db.add(Usuario(nome="Duplicado Secreto", email=email, senha_hash=criar_hash_senha("senha-de-teste-123"),
                       perfil="operador", ativo=True))
        with pytest.raises(IntegrityError) as erro:
            db.commit()
    finally:
        db.rollback()
        db.close()
    mensagem = str(erro.value)
    assert email not in mensagem and "Duplicado Secreto" not in mensagem


def test_regex_recusa_quebra_de_linha_e_espaco():
    from starlette.datastructures import Headers

    from app.observabilidade import id_da_requisicao
    for ruim in ("abc12345\nfalso=1", "abc12345\r\n", "abc 12345", "abc12345\t"):
        assert id_da_requisicao(Headers({CABECALHO_ID: ruim})) != ruim
    assert id_da_requisicao(Headers({CABECALHO_ID: "abc12345-ok"})) == "abc12345-ok"


def test_500_generico_sai_com_cors_na_ordem_do_app():
    """Mesma ordem de main.py: RegistroRequisicoes registrado antes do CORS (fica por dentro dele)."""
    from fastapi.middleware.cors import CORSMiddleware

    mini = FastAPI()

    @mini.get("/explode")
    def explode():
        raise RuntimeError("x")

    mini.add_middleware(RegistroRequisicoes)
    mini.add_middleware(CORSMiddleware, allow_origins=["http://front.exemplo"], allow_credentials=True,
                        allow_methods=["*"], allow_headers=["*"])
    with TestClient(mini, raise_server_exceptions=False) as c:
        r = c.get("/explode", headers={"Origin": "http://front.exemplo"})
    assert r.status_code == 500
    assert r.headers.get("access-control-allow-origin") == "http://front.exemplo"


def test_ordem_real_dos_middlewares():
    from fastapi.middleware.cors import CORSMiddleware

    classes = [m.cls for m in principal.app.user_middleware]
    assert classes.index(CORSMiddleware) < classes.index(RegistroRequisicoes)   # CORS por fora
