"""
Consulta da trilha de auditoria (passo aud-4; achado A-04; ISO 27001 8.15; COBIT MEA04/DSS05).

Os eventos de teste usam uma entidade-marcador própria e datas em 2036: o banco de testes é
compartilhado e a trilha recebe eventos de todos os outros testes.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.models import AuditLog, Usuario
from app.services.privacidade import hoje

ROTA = "/governanca/auditoria"
MARCA = "teste_aud4"
BASE = datetime(2036, 5, 10, 12, 0, tzinfo=timezone.utc)
PERIODO = {"inicio": "2036-05-01", "fim": "2036-05-31"}


def _gestor_id() -> int:
    db = SessionLocal()
    try:
        return db.query(Usuario.id).filter(Usuario.perfil == "gestor").order_by(Usuario.id).first()[0]
    finally:
        db.close()


@pytest.fixture(scope="module")
def eventos(client: TestClient):
    """7 eventos: 5 'alterar' (registro 1..5, um por hora), 1 'excluir' do gestor, 1 de sistema às 02:00 UTC de 01/06."""
    gestor = _gestor_id()
    db = SessionLocal()
    try:
        for n in range(1, 6):
            db.add(AuditLog(ocorrido_em=BASE + timedelta(hours=n), usuario_id=None, acao="alterar",
                            entidade=MARCA, registro_id=n, campos="email,nome"))
        db.add(AuditLog(ocorrido_em=BASE, usuario_id=gestor, acao="excluir", entidade=MARCA, registro_id=99,
                        ip="203.0.113.7"))
        # 01/06 02:00 UTC = 31/05 23:00 em Brasília: pertence a maio
        db.add(AuditLog(ocorrido_em=datetime(2036, 6, 1, 2, 0, tzinfo=timezone.utc), usuario_id=None,
                        acao="login_falhou", entidade=MARCA))
        db.commit()
    finally:
        db.close()
    return gestor


def _consulta(client, headers, **params) -> dict:
    r = client.get(ROTA, params={**PERIODO, "entidade": MARCA, **params}, headers=headers)
    assert r.status_code == 200, r.text
    return r.json()


# -----------------------------------------------------------------------------
# Filtros, ordem e paginação
# -----------------------------------------------------------------------------

def test_lista_o_periodo_do_mais_recente_ao_mais_antigo(client: TestClient, headers, eventos):
    corpo = _consulta(client, headers)
    assert corpo["total"] == 7
    instantes = [i["ocorrido_em"] for i in corpo["itens"]]
    assert instantes == sorted(instantes, reverse=True)
    assert corpo["itens"][0]["acao"] == "login_falhou"      # 01/06 02:00 UTC ainda é maio em Brasília


def test_fuso_de_brasilia_no_limite_do_periodo(client: TestClient, headers, eventos):
    junho = client.get(ROTA, params={"inicio": "2036-06-01", "fim": "2036-06-30", "entidade": MARCA},
                       headers=headers).json()
    assert junho["total"] == 0


@pytest.mark.parametrize(("filtro", "esperado"), [
    ({"acao": "alterar"}, 5),
    ({"acao": "excluir"}, 1),
    ({"registro_id": 3}, 1),
])
def test_cada_filtro_restringe(client: TestClient, headers, eventos, filtro, esperado):
    assert _consulta(client, headers, **filtro)["total"] == esperado


def test_filtro_por_usuario_e_nome_do_autor(client: TestClient, headers, eventos):
    corpo = _consulta(client, headers, usuario_id=eventos)
    assert corpo["total"] == 1
    item = corpo["itens"][0]
    assert item["usuario_id"] == eventos and item["usuario_nome"]
    assert item["ip"] == "203.0.113.7"


def test_evento_do_sistema_sem_autor(client: TestClient, headers, eventos):
    item = _consulta(client, headers, acao="login_falhou")["itens"][0]
    assert item["usuario_id"] is None and item["usuario_nome"] is None


def test_paginacao(client: TestClient, headers, eventos):
    p1 = _consulta(client, headers, por_pagina=3, pagina=1)
    p3 = _consulta(client, headers, por_pagina=3, pagina=3)
    assert (p1["total"], len(p1["itens"]), p1["pagina"], p1["por_pagina"]) == (7, 3, 1, 3)
    assert len(p3["itens"]) == 1
    todos = {i["id"] for p in (1, 2, 3) for i in _consulta(client, headers, por_pagina=3, pagina=p)["itens"]}
    assert len(todos) == 7                                      # páginas sem repetição nem buraco


def test_campos_sao_so_nomes(client: TestClient, headers, eventos):
    item = _consulta(client, headers, registro_id=1)["itens"][0]
    assert item["campos"] == ["email", "nome"]
    assert _consulta(client, headers, acao="excluir")["itens"][0]["campos"] == []


# -----------------------------------------------------------------------------
# A consulta é registrada (ISO 27001 8.15)
# -----------------------------------------------------------------------------

def test_a_propria_consulta_fica_na_trilha(client: TestClient, headers, eventos):
    corpo = client.get(ROTA, params={"acao": "consultou_auditoria"}, headers=headers).json()
    assert corpo["total"] >= 1
    primeiro = corpo["itens"][0]                                # a consulta atual, gravada antes da leitura
    assert primeiro["acao"] == "consultou_auditoria"
    assert primeiro["usuario_id"] == eventos and primeiro["entidade"] == "audit_log"


def test_periodo_padrao_sao_os_ultimos_30_dias(client: TestClient, headers):
    corpo = client.get(ROTA, headers=headers).json()
    assert corpo["periodo"] == {"inicio": (hoje() - timedelta(days=29)).isoformat(), "fim": hoje().isoformat()}


# -----------------------------------------------------------------------------
# Validação, imutabilidade e acesso
# -----------------------------------------------------------------------------

@pytest.mark.parametrize("params", [
    {"acao": "apagar_tudo"},
    {"inicio": "2036-05-31", "fim": "2036-05-01"},
    {"inicio": "2034-01-01", "fim": "2036-01-01"},
    {"inicio": "9999-12-31", "fim": "9999-12-31"},
    {"por_pagina": 101},
    {"por_pagina": 0},
    {"pagina": 0},
    {"pagina": 100_001},                         # OFFSET fora de um bigint no Postgres
    {"fim": "0001-01-05"},                       # início padrão (fim − 29 dias) antes do ano 1
])
def test_parametros_invalidos_sao_422(client: TestClient, headers, params):
    assert client.get(ROTA, params=params, headers=headers).status_code == 422


@pytest.mark.parametrize("metodo", ["post", "put", "patch", "delete"])
def test_trilha_nao_tem_rota_de_escrita(client: TestClient, headers, metodo):
    assert getattr(client, metodo)(ROTA, headers=headers).status_code == 405


def test_so_o_gestor_consulta(client: TestClient, headers_operador, headers_rh):
    assert client.get(ROTA, headers=headers_operador).status_code == 403
    assert client.get(ROTA, headers=headers_rh).status_code == 403
    assert client.get(ROTA).status_code in (401, 403)


def test_recusa_nao_grava_consulta(client: TestClient, headers_rh):
    """Quem é barrado não gera evento `consultou_auditoria` (o evento é de leitura autorizada)."""
    db = SessionLocal()
    try:
        antes = db.query(AuditLog).filter(AuditLog.acao == "consultou_auditoria").count()
        client.get(ROTA, headers=headers_rh)
        db.expire_all()
        assert db.query(AuditLog).filter(AuditLog.acao == "consultou_auditoria").count() == antes
    finally:
        db.close()
