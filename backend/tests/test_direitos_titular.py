"""
Direitos do titular — candidato (passo priv-6; achados A-18 e A-19; LGPD art. 18).

  • eliminação (VI)     → DELETE anonimiza (não apaga), idempotente;
  • correção (III)      → PUT com os campos permitidos; 409 se anonimizado;
  • acesso/portab. (II, V) → GET .../exportar em JSON para download, com registro na trilha;
  • revogação (IX)      → POST .../revogar-consentimento (lgpd/05 OT-03).
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.models import AuditLog, BaseLegalCandidato, Candidato, Usuario
from app.seed import EMAIL_RH_DEMO
from app.services.privacidade import NOME_ANONIMIZADO, hoje, somar_meses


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


def _eventos(ident: int, desde: int) -> list[AuditLog]:
    db = SessionLocal()
    try:
        return (db.query(AuditLog)
                .filter(AuditLog.entidade == "candidatos", AuditLog.registro_id == ident, AuditLog.id > desde)
                .order_by(AuditLog.id).all())
    finally:
        db.close()


def _no_banco(ident: int) -> Candidato:
    db = SessionLocal()
    try:
        return db.get(Candidato, ident)
    finally:
        db.close()


@pytest.fixture
def candidato(client: TestClient, headers_rh) -> dict:
    r = client.post("/rh/candidatos", json={
        "nome": "Titular Teste", "email": "titular.teste@example.com", "cargo": "Pedreiro",
        "experiencia_anos": 7, "habilidades": "alvenaria, concreto",
        "curriculo_texto": "Pedreiro com 7 anos em alvenaria", "consentimento_banco_talentos": True,
    }, headers=headers_rh)
    assert r.status_code == 201
    return r.json()


# -----------------------------------------------------------------------------
# Eliminação (art. 18 VI)
# -----------------------------------------------------------------------------

def test_excluir_anonimiza_e_nao_apaga(client: TestClient, headers_rh, candidato):
    rh = _id_usuario(EMAIL_RH_DEMO)
    ident = candidato["id"]
    desde = _marcador()
    assert client.delete(f"/rh/candidatos/{ident}", headers=headers_rh).status_code == 204

    c = _no_banco(ident)
    assert c is not None                                   # a linha fica como prova do atendimento
    assert c.anonimizado_em is not None and c.nome == NOME_ANONIMIZADO and c.curriculo_texto is None
    assert c.email == f"anonimizado-{ident}@invalid"
    eventos = _eventos(ident, desde)
    assert [(e.acao, e.usuario_id) for e in eventos] == [("alterar", rh), ("eliminacao_titular", rh)]

    # idempotente: nem nova alteração nem novo evento
    assert client.delete(f"/rh/candidatos/{ident}", headers=headers_rh).status_code == 204
    assert len(_eventos(ident, desde)) == 2


def test_anonimizado_sai_da_listagem_e_do_ranking_mas_o_detalhe_responde(client: TestClient, headers_rh, candidato):
    ident = candidato["id"]
    client.delete(f"/rh/candidatos/{ident}", headers=headers_rh)
    assert ident not in {c["id"] for c in client.get("/rh/candidatos", headers=headers_rh).json()}
    vaga_id = client.get("/rh/vagas", headers=headers_rh).json()[0]["id"]
    ranking = client.get(f"/rh/vagas/{vaga_id}/ranking", headers=headers_rh).json()
    assert ident not in {item["candidato"]["id"] for item in ranking}
    detalhe = client.get(f"/rh/candidatos/{ident}", headers=headers_rh)
    assert detalhe.status_code == 200 and detalhe.json()["nome"] == NOME_ANONIMIZADO


def test_excluir_inexistente_e_404(client: TestClient, headers_rh):
    assert client.delete("/rh/candidatos/999999", headers=headers_rh).status_code == 404


# -----------------------------------------------------------------------------
# Correção (art. 18 III)
# -----------------------------------------------------------------------------

def test_corrigir_altera_so_o_enviado_e_registra_nomes(client: TestClient, headers_rh, candidato):
    ident = candidato["id"]
    desde = _marcador()
    r = client.put(f"/rh/candidatos/{ident}", json={"nome": "  Titular Corrigido  ", "experiencia_anos": 9},
                   headers=headers_rh)
    assert r.status_code == 200
    assert r.json()["nome"] == "Titular Corrigido" and r.json()["experiencia_anos"] == 9
    assert r.json()["email"] == "titular.teste@example.com" and r.json()["cargo"] == "Pedreiro"
    eventos = _eventos(ident, desde)
    assert [(e.acao, e.campos) for e in eventos] == [("alterar", "experiencia_anos,nome,resumo")]
    assert "Corrigido" not in (eventos[0].campos or "")


@pytest.mark.parametrize("corpo", [
    {"email": "nao-e-email"},
    {"nome": ""},
    {"nome": None},
    {"email": None},
    {"experiencia_anos": -1},
    {"experiencia_anos": 200},
    {"cargo": "x" * 121},
])
def test_corrigir_com_dado_invalido_e_422(client: TestClient, headers_rh, candidato, corpo):
    assert client.put(f"/rh/candidatos/{candidato['id']}", json=corpo, headers=headers_rh).status_code == 422


def test_corrigir_ignora_base_legal_e_prazo(client: TestClient, headers_rh, candidato):
    ident = candidato["id"]
    antes = _no_banco(ident)
    r = client.put(f"/rh/candidatos/{ident}", json={
        "base_legal": "consentimento", "retencao_ate": "2099-01-01", "curriculo_texto": "forjado", "cargo": "Servente",
    }, headers=headers_rh)
    assert r.status_code == 200
    depois = _no_banco(ident)
    assert depois.cargo == "Servente"
    assert (depois.base_legal, depois.retencao_ate, depois.curriculo_texto) == (antes.base_legal, antes.retencao_ate, antes.curriculo_texto)


def test_corrigir_anonimizado_e_409(client: TestClient, headers_rh, candidato):
    ident = candidato["id"]
    client.delete(f"/rh/candidatos/{ident}", headers=headers_rh)
    assert client.put(f"/rh/candidatos/{ident}", json={"nome": "Volta"}, headers=headers_rh).status_code == 409
    assert _no_banco(ident).nome == NOME_ANONIMIZADO


# -----------------------------------------------------------------------------
# Acesso e portabilidade (art. 18 II e V)
# -----------------------------------------------------------------------------

def test_exportar_traz_tudo_como_anexo_e_registra(client: TestClient, headers_rh, candidato):
    rh = _id_usuario(EMAIL_RH_DEMO)
    ident = candidato["id"]
    desde = _marcador()
    r = client.get(f"/rh/candidatos/{ident}/exportar", headers=headers_rh)
    assert r.status_code == 200
    assert r.headers["content-disposition"] == f'attachment; filename="candidato-{ident}.json"'
    corpo = r.json()
    for campo in ("id", "nome", "email", "cargo", "experiencia_anos", "habilidades", "resumo", "curriculo_texto",
                  "coletado_em", "base_legal", "retencao_ate", "consentimento_banco_talentos_em",
                  "anonimizado_em", "exportado_em"):
        assert campo in corpo, campo
    assert corpo["nome"] == "Titular Teste" and "alvenaria" in corpo["curriculo_texto"]
    assert corpo["anonimizado_em"] is None
    assert [(e.acao, e.usuario_id) for e in _eventos(ident, desde)] == [("exportou_dados", rh)]


def test_exportar_anonimizado_traz_so_o_que_sobrou(client: TestClient, headers_rh, candidato):
    ident = candidato["id"]
    client.delete(f"/rh/candidatos/{ident}", headers=headers_rh)
    corpo = client.get(f"/rh/candidatos/{ident}/exportar", headers=headers_rh).json()
    assert corpo["nome"] == NOME_ANONIMIZADO and corpo["curriculo_texto"] is None and corpo["anonimizado_em"]


def test_exportar_operador_e_403_e_nao_registra(client: TestClient, headers_operador, candidato):
    desde = _marcador()
    assert client.get(f"/rh/candidatos/{candidato['id']}/exportar", headers=headers_operador).status_code == 403
    assert _eventos(candidato["id"], desde) == []


# -----------------------------------------------------------------------------
# Revogação do consentimento (art. 18 IX; art. 8º §5º)
# -----------------------------------------------------------------------------

def test_revogar_durante_o_processo_volta_o_prazo_para_6_meses(client: TestClient, headers_rh, candidato):
    ident = candidato["id"]
    assert candidato["retencao_ate"] == somar_meses(hoje(), 12).isoformat()
    r = client.post(f"/rh/candidatos/{ident}/revogar-consentimento", headers=headers_rh)
    assert r.status_code == 200
    assert r.json() == {"anonimizado": False, "retencao_ate": somar_meses(hoje(), 6).isoformat()}
    c = _no_banco(ident)
    assert c.consentimento_banco_talentos_em is None and c.anonimizado_em is None
    # sem consentimento, revogar de novo é 409
    assert client.post(f"/rh/candidatos/{ident}/revogar-consentimento", headers=headers_rh).status_code == 409


def test_revogar_depois_do_processo_anonimiza_na_hora(client: TestClient, headers_rh, candidato):
    ident = candidato["id"]
    db = SessionLocal()
    try:
        c = db.get(Candidato, ident)
        c.base_legal = BaseLegalCandidato.consentimento      # janela do processo já terminou (priv-5)
        db.commit()
    finally:
        db.close()
    r = client.post(f"/rh/candidatos/{ident}/revogar-consentimento", headers=headers_rh)
    assert r.status_code == 200 and r.json()["anonimizado"] is True
    assert _no_banco(ident).anonimizado_em is not None


def test_revogar_com_prazo_de_6_meses_ja_vencido_anonimiza(client: TestClient, headers_rh, candidato):
    ident = candidato["id"]
    db = SessionLocal()
    try:
        c = db.get(Candidato, ident)
        c.coletado_em = somar_meses(hoje(), -7)   # ainda procedimento_preliminar (o job não rodou)
        db.commit()
    finally:
        db.close()
    r = client.post(f"/rh/candidatos/{ident}/revogar-consentimento", headers=headers_rh)
    assert r.status_code == 200 and r.json()["anonimizado"] is True


def test_revogar_sem_consentimento_e_409(client: TestClient, headers_rh):
    ident = client.post("/rh/candidatos", json={"nome": "Sem Consent", "email": "sem.consent@example.com"},
                        headers=headers_rh).json()["id"]
    assert client.post(f"/rh/candidatos/{ident}/revogar-consentimento", headers=headers_rh).status_code == 409


def test_revogar_anonimizado_e_409(client: TestClient, headers_rh, candidato):
    ident = candidato["id"]
    client.delete(f"/rh/candidatos/{ident}", headers=headers_rh)
    assert client.post(f"/rh/candidatos/{ident}/revogar-consentimento", headers=headers_rh).status_code == 409


# -----------------------------------------------------------------------------
# Casos da revisão
# -----------------------------------------------------------------------------

def test_correcao_refaz_o_resumo(client: TestClient, headers_rh, candidato):
    ident = candidato["id"]
    assert "Titular Teste" in (candidato["resumo"] or "")
    client.put(f"/rh/candidatos/{ident}", json={"nome": "Nome Novo", "cargo": "Servente"}, headers=headers_rh)
    resumo = client.get(f"/rh/candidatos/{ident}/exportar", headers=headers_rh).json()["resumo"]
    assert "Titular Teste" not in resumo and "Nome Novo" in resumo and "Servente" in resumo


def test_put_vazio_nao_gera_evento(client: TestClient, headers_rh, candidato):
    desde = _marcador()
    assert client.put(f"/rh/candidatos/{candidato['id']}", json={}, headers=headers_rh).status_code == 200
    assert _eventos(candidato["id"], desde) == []


@pytest.mark.parametrize(("metodo", "caminho"), [
    ("PUT", "/rh/candidatos/999999"),
    ("GET", "/rh/candidatos/999999/exportar"),
    ("POST", "/rh/candidatos/999999/revogar-consentimento"),
])
def test_inexistente_e_404(client: TestClient, headers_rh, metodo, caminho):
    kwargs = {"json": {"nome": "X"}} if metodo == "PUT" else {}
    assert client.request(metodo, caminho, headers=headers_rh, **kwargs).status_code == 404


def test_revogacao_fica_na_trilha(client: TestClient, headers_rh, candidato):
    rh = _id_usuario(EMAIL_RH_DEMO)
    ident = candidato["id"]
    desde = _marcador()
    client.post(f"/rh/candidatos/{ident}/revogar-consentimento", headers=headers_rh)
    eventos = _eventos(ident, desde)
    assert [(e.acao, e.usuario_id) for e in eventos] == [("alterar", rh), ("revogacao_titular", rh)]
    assert eventos[0].campos == "consentimento_banco_talentos_em,retencao_ate"


def test_exportacao_nao_vai_para_cache(client: TestClient, headers_rh, candidato):
    r = client.get(f"/rh/candidatos/{candidato['id']}/exportar", headers=headers_rh)
    assert r.headers["cache-control"] == "no-store"

