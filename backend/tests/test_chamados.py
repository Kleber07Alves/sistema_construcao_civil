"""
Central de Serviços (passo svc-1; COBIT DSS02/APO09; ITIL 4; BSC T-03, T-04, L-01).
"""
from __future__ import annotations

import os
import re
import sqlite3
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.models import Chamado, SolicitacaoTitular, Usuario
from app.routers.privacidade import limite_envios
from app.seed import EMAIL_GESTOR_DEMO, EMAIL_OPERADOR_DEMO, EMAIL_RH_DEMO
from app.services.chamados import calcular_prazo, dentro_do_sla, expurgar_chamados, fim_do_dia
from app.services.privacidade import expurgar_solicitacoes, hoje

BACKEND = Path(__file__).resolve().parents[1]
CHAMADO = {"titulo": "Erro ao abrir pedidos", "descricao": "A tela de pedidos mostra erro 500 ao filtrar.", "tipo": "incidente"}
PEDIDO = {"nome": "Titular Chamado", "email": "titular.chamado@example.com", "relacao": "candidato",
          "tipo": "acesso", "mensagem": "Quero saber quais dados meus vocês guardam."}


@pytest.fixture(autouse=True)
def _limite_zerado():
    limite_envios.limpar()
    yield
    limite_envios.limpar()


def _id(email: str) -> int:
    db = SessionLocal()
    try:
        return db.query(Usuario.id).filter(Usuario.email == email).scalar()
    finally:
        db.close()


def _abrir(client, headers, **extra):
    r = client.post("/chamados", json={**CHAMADO, **extra}, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()


def _chamado_do_pedido(protocolo: str) -> Chamado:
    db = SessionLocal()
    try:
        s = db.query(SolicitacaoTitular).filter(SolicitacaoTitular.protocolo == protocolo).one()
        return db.query(Chamado).filter(Chamado.solicitacao_titular_id == s.id).one()
    finally:
        db.close()


# -----------------------------------------------------------------------------
# SLA
# -----------------------------------------------------------------------------

@pytest.mark.parametrize(("prioridade", "horas"), [("critica", 8), ("alta", 24), ("media", 72), ("baixa", 168)])
def test_prazo_por_prioridade(prioridade, horas):
    aberto = datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc)
    assert calcular_prazo(prioridade, aberto) == aberto + timedelta(hours=horas)


def test_dentro_do_sla_antes_e_depois():
    c = Chamado(prazo_sla=datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc))
    assert dentro_do_sla(c, datetime(2026, 11, 25, 11, 59, tzinfo=timezone.utc)) is True
    assert dentro_do_sla(c, datetime(2026, 11, 25, 12, 1, tzinfo=timezone.utc)) is False
    c.resolvido_em = datetime(2026, 11, 25, 11, 0)          # sem fuso, como o SQLite devolve
    assert dentro_do_sla(c, datetime(2027, 1, 1, tzinfo=timezone.utc)) is True


# -----------------------------------------------------------------------------
# Abertura e visibilidade
# -----------------------------------------------------------------------------

def test_todos_abrem_e_o_numero_e_o_prazo_saem_certos(client: TestClient, headers, headers_operador, headers_rh):
    for h, email in ((headers, EMAIL_GESTOR_DEMO), (headers_operador, EMAIL_OPERADOR_DEMO), (headers_rh, EMAIL_RH_DEMO)):
        c = _abrir(client, h, prioridade="alta")
        assert re.fullmatch(rf"CH-{hoje().year}-\d{{6}}", c["numero"])
        assert c["solicitante_id"] == _id(email) and c["status"] == "aberto" and c["dentro_do_sla"] is True
        aberto = datetime.fromisoformat(c["aberto_em"])
        prazo = datetime.fromisoformat(c["prazo_sla"])
        assert abs((prazo - aberto) - timedelta(hours=24)) < timedelta(seconds=2)


@pytest.mark.parametrize("corpo", [
    {"tipo": "lgpd"}, {"tipo": "outro"}, {"prioridade": "urgentissima"},
    {"titulo": "ab"}, {"descricao": "curta"}, {"descricao": "x" * 4001},
])
def test_abertura_invalida_e_422(client: TestClient, headers, corpo):
    assert client.post("/chamados", json={**CHAMADO, **corpo}, headers=headers).status_code == 422


def test_operador_so_ve_os_proprios(client: TestClient, headers, headers_operador):
    do_gestor = _abrir(client, headers)
    do_operador = _abrir(client, headers_operador)
    ids = {c["id"] for c in client.get("/chamados", headers=headers_operador).json()}
    assert do_operador["id"] in ids and do_gestor["id"] not in ids
    assert client.get(f"/chamados/{do_gestor['id']}", headers=headers_operador).status_code == 404
    assert client.put(f"/chamados/{do_gestor['id']}", json={"status": "em_atendimento"},
                      headers=headers_operador).status_code == 404
    todos = {c["id"] for c in client.get("/chamados", headers=headers).json()}
    assert {do_gestor["id"], do_operador["id"]} <= todos


# -----------------------------------------------------------------------------
# Tratamento
# -----------------------------------------------------------------------------

def test_so_o_gestor_trata_chamado_comum(client: TestClient, headers, headers_operador):
    c = _abrir(client, headers_operador)
    assert client.put(f"/chamados/{c['id']}", json={"status": "em_atendimento"}, headers=headers_operador).status_code == 403
    r = client.put(f"/chamados/{c['id']}", json={"status": "em_atendimento", "responsavel_id": _id(EMAIL_GESTOR_DEMO)},
                   headers=headers)
    assert r.status_code == 200 and r.json()["responsavel_id"] == _id(EMAIL_GESTOR_DEMO)


def test_encerrar_exige_solucao_e_nao_reabre(client: TestClient, headers):
    c = _abrir(client, headers)
    rota = f"/chamados/{c['id']}"
    assert client.put(rota, json={"status": "resolvido"}, headers=headers).status_code == 422
    r = client.put(rota, json={"status": "resolvido", "solucao": "Índice recriado no banco."}, headers=headers)
    assert r.status_code == 200 and r.json()["resolvido_em"] and r.json()["dentro_do_sla"] is True
    assert client.put(rota, json={"status": "aberto"}, headers=headers).status_code == 409


def test_responsavel_inexistente_e_422(client: TestClient, headers):
    c = _abrir(client, headers)
    assert client.put(f"/chamados/{c['id']}", json={"responsavel_id": 999999}, headers=headers).status_code == 422


def test_mudar_prioridade_recalcula_o_prazo(client: TestClient, headers):
    c = _abrir(client, headers, prioridade="baixa")
    r = client.put(f"/chamados/{c['id']}", json={"prioridade": "critica"}, headers=headers).json()
    aberto = datetime.fromisoformat(r["aberto_em"])
    assert abs((datetime.fromisoformat(r["prazo_sla"]) - aberto) - timedelta(hours=8)) < timedelta(seconds=2)


def test_filtro_fora_do_sla(client: TestClient, headers):
    c = _abrir(client, headers)
    db = SessionLocal()
    try:
        db.get(Chamado, c["id"]).prazo_sla = datetime.now(timezone.utc) - timedelta(hours=1)
        db.commit()
    finally:
        db.close()
    fora = {x["id"] for x in client.get("/chamados", params={"fora_do_sla": "true"}, headers=headers).json()}
    dentro = {x["id"] for x in client.get("/chamados", params={"fora_do_sla": "false"}, headers=headers).json()}
    assert c["id"] in fora and c["id"] not in dentro


# -----------------------------------------------------------------------------
# Integração com o canal do titular (priv-8)
# -----------------------------------------------------------------------------

def test_pedido_do_titular_vira_chamado_lgpd_sem_dado_pessoal(client: TestClient):
    protocolo = client.post("/privacidade/solicitacoes", json=PEDIDO).json()["protocolo"]
    c = _chamado_do_pedido(protocolo)
    assert c.tipo.value == "lgpd" and c.solicitante_id is None and c.status.value == "aberto"
    texto = f"{c.titulo} {c.descricao}"
    assert protocolo in texto
    for dado in ("Titular Chamado", "titular.chamado", "Quero saber"):
        assert dado not in texto
    # prazo legal: fim do dia do prazo de resposta (15 dias), em Brasília
    assert c.prazo_sla.replace(tzinfo=timezone.utc) == fim_do_dia(hoje() + timedelta(days=15))


def test_rh_ve_e_acompanha_o_lgpd_mas_so_encerra_pelo_pedido(client: TestClient, headers_rh, headers_operador):
    protocolo = client.post("/privacidade/solicitacoes", json=PEDIDO).json()["protocolo"]
    c = _chamado_do_pedido(protocolo)
    assert c.id in {x["id"] for x in client.get("/chamados", params={"tipo": "lgpd"}, headers=headers_rh).json()}
    assert client.get(f"/chamados/{c.id}", headers=headers_operador).status_code == 404
    rota = f"/chamados/{c.id}"
    assert client.put(rota, json={"responsavel_id": _id(EMAIL_RH_DEMO)}, headers=headers_rh).status_code == 200
    assert client.put(rota, json={"status": "resolvido", "solucao": "x" * 20}, headers=headers_rh).status_code == 409
    # qualquer status: o chamado lgpd acompanha o pedido
    assert client.put(rota, json={"status": "aguardando"}, headers=headers_rh).status_code == 409
    # a prioridade não muda o prazo legal
    prazo_antes = c.prazo_sla
    assert client.put(rota, json={"prioridade": "baixa"}, headers=headers_rh).status_code == 200
    assert _chamado_do_pedido(protocolo).prazo_sla == prazo_antes


def test_andamento_do_pedido_atualiza_o_chamado(client: TestClient, headers_rh):
    protocolo = client.post("/privacidade/solicitacoes", json=PEDIDO).json()["protocolo"]
    db = SessionLocal()
    try:
        sid = db.query(SolicitacaoTitular.id).filter(SolicitacaoTitular.protocolo == protocolo).scalar()
    finally:
        db.close()
    client.put(f"/privacidade/solicitacoes/{sid}", json={"status": "em_atendimento"}, headers=headers_rh)
    assert _chamado_do_pedido(protocolo).status.value == "em_atendimento"
    client.put(f"/privacidade/solicitacoes/{sid}", json={"status": "atendida", "resposta": "Enviamos seus dados a maria@x"},
               headers=headers_rh)
    c = _chamado_do_pedido(protocolo)
    assert c.status.value == "resolvido" and c.resolvido_em and "maria" not in (c.solucao or "")


# -----------------------------------------------------------------------------
# Indicadores do BSC
# -----------------------------------------------------------------------------

def test_indicadores_t03_t04_l01_sao_calculaveis(client: TestClient, headers):
    c = _abrir(client, headers)
    client.put(f"/chamados/{c['id']}", json={"status": "resolvido", "solucao": "Ajustado."}, headers=headers)
    db = SessionLocal()
    try:
        # T-03/T-04 contam só os resolvidos: cancelados ficam fora
        resolvidos = db.query(Chamado).filter(Chamado.status == "resolvido").all()
        t03 = sum(dentro_do_sla(x) for x in resolvidos) / len(resolvidos)
        t04 = sum(((x.resolvido_em - x.criado_em).total_seconds() for x in resolvidos), 0.0) / len(resolvidos)
        lgpd = [x for x in resolvidos if x.tipo.value == "lgpd"]
        assert 0 <= t03 <= 1 and t04 >= 0
        assert all(dentro_do_sla(x) for x in lgpd)   # L-01: todos os pedidos encerrados no prazo de 15 dias
    finally:
        db.close()


# -----------------------------------------------------------------------------
# Retenção
# -----------------------------------------------------------------------------

def test_expurgo_de_24_meses_e_cascata_do_pedido(client: TestClient):
    agora = datetime.now(timezone.utc)
    db = SessionLocal()
    try:
        def novo(resolvido_em, tipo="incidente", solicitacao_id=None):
            c = Chamado(titulo="t", descricao="descricao", tipo=tipo, prioridade="media", status="resolvido",
                        prazo_sla=agora, resolvido_em=resolvido_em, solicitacao_titular_id=solicitacao_id)
            db.add(c)
            return c
        velho = novo(agora - timedelta(days=365 * 2 + 30))
        recente = novo(agora - timedelta(days=200))
        s = SolicitacaoTitular(nome="X", email="x@example.com", relacao="outro", tipo="outro", mensagem="mensagem teste",
                               prazo_resposta=hoje(), status="atendida", encerrada_em=agora - timedelta(days=365 * 5 + 30))
        db.add(s)
        db.flush()
        lgpd_velho = novo(agora - timedelta(days=365 * 5 + 30), tipo="lgpd", solicitacao_id=s.id)
        db.commit()
        ids = (velho.id, recente.id, lgpd_velho.id)

        assert expurgar_chamados(db) >= 1
        restantes = {c.id for c in db.query(Chamado).filter(Chamado.id.in_(ids))}
        assert restantes == {ids[1], ids[2]}          # o lgpd segue o pedido, não os 24 meses
        expurgar_solicitacoes(db)
        assert db.get(Chamado, ids[2]) is None              # foi junto com o pedido
    finally:
        db.close()


def test_job_mensal_chama_os_tres_expurgos(monkeypatch):
    import app.jobs as jobs

    chamadas = []
    monkeypatch.setattr(jobs, "expurgar_solicitacoes", lambda db: chamadas.append("solicitacoes"))
    monkeypatch.setattr(jobs, "expurgar_chamados", lambda db: chamadas.append("chamados"))
    monkeypatch.setattr(jobs, "expurgar_auditoria", lambda db: chamadas.append("auditoria"))
    jobs.job_mensal_expurgo_auditoria()
    assert chamadas == ["solicitacoes", "chamados", "auditoria"]


# -----------------------------------------------------------------------------
# Migração Alembic real (subprocesso) em SQLite temporário
# -----------------------------------------------------------------------------

def _alembic(db: Path, *args: str) -> None:
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{db.as_posix()}", "ENVIRONMENT": "test"}
    r = subprocess.run([sys.executable, "-m", "alembic", *args], cwd=BACKEND, env=env,
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr


def test_migracao_cria_e_remove_a_tabela(tmp_path: Path):
    db = tmp_path / "chamados.db"
    _alembic(db, "upgrade", "001")
    _alembic(db, "stamp", "adc70d0a3759")       # adc70d0a3759 não roda em SQLite (ALTER COLUMN)
    _alembic(db, "upgrade", "a7d3e5f19b28")
    with sqlite3.connect(db) as con:
        colunas = {l[1] for l in con.execute("PRAGMA table_info(chamados)")}
        assert {"numero", "tipo", "prioridade", "status", "prazo_sla", "resolvido_em", "solucao",
                "solicitante_id", "responsavel_id", "solicitacao_titular_id", "criado_em"} <= colunas
        fks = {(r[2], r[6]) for r in con.execute("PRAGMA foreign_key_list(chamados)")}
        assert ("solicitacoes_titular", "CASCADE") in fks
    _alembic(db, "downgrade", "f2c6a9d81e43")
    with sqlite3.connect(db) as con:
        assert con.execute("SELECT name FROM sqlite_master WHERE name = 'chamados'").fetchone() is None


# -----------------------------------------------------------------------------
# Casos da revisão
# -----------------------------------------------------------------------------

def test_rh_nao_ve_nem_trata_chamado_comum(client: TestClient, headers, headers_rh):
    do_gestor = _abrir(client, headers)
    assert do_gestor["id"] not in {c["id"] for c in client.get("/chamados", headers=headers_rh).json()}
    assert client.get(f"/chamados/{do_gestor['id']}", headers=headers_rh).status_code == 404
    assert client.put(f"/chamados/{do_gestor['id']}", json={"prioridade": "alta"}, headers=headers_rh).status_code == 404
    proprio = _abrir(client, headers_rh)
    assert client.get(f"/chamados/{proprio['id']}", headers=headers_rh).status_code == 200
    assert client.put(f"/chamados/{proprio['id']}", json={"status": "em_atendimento"}, headers=headers_rh).status_code == 403


def test_cancelado_exige_solucao_e_fica_fora_do_sla(client: TestClient, headers):
    c = _abrir(client, headers)
    rota = f"/chamados/{c['id']}"
    assert client.put(rota, json={"status": "cancelado"}, headers=headers).status_code == 422
    r = client.put(rota, json={"status": "cancelado", "solucao": "Chamado duplicado."}, headers=headers)
    assert r.status_code == 200 and r.json()["resolvido_em"] and r.json()["dentro_do_sla"] is None
    for valor in ("true", "false"):
        ids = {x["id"] for x in client.get("/chamados", params={"fora_do_sla": valor}, headers=headers).json()}
        assert c["id"] not in ids


def test_responsavel_precisa_estar_ativo_e_poder_tratar(client: TestClient, headers):
    from app.auth import criar_hash_senha

    c = _abrir(client, headers)
    rota = f"/chamados/{c['id']}"
    # rh não trata chamado comum; operador não trata nenhum
    assert client.put(rota, json={"responsavel_id": _id(EMAIL_RH_DEMO)}, headers=headers).status_code == 422
    assert client.put(rota, json={"responsavel_id": _id(EMAIL_OPERADOR_DEMO)}, headers=headers).status_code == 422
    db = SessionLocal()
    try:
        inativo = Usuario(nome="Gestor Inativo", email="gestor.inativo@example.com",
                          senha_hash=criar_hash_senha("senha-de-teste-123"), perfil="gestor", ativo=False)
        db.add(inativo)
        db.commit()
        inativo_id = inativo.id
    finally:
        db.close()
    assert client.put(rota, json={"responsavel_id": inativo_id}, headers=headers).status_code == 422
    assert client.put(rota, json={"responsavel_id": _id(EMAIL_GESTOR_DEMO)}, headers=headers).status_code == 200
