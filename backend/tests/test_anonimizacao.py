"""
Job de retenção e anonimização de candidatos (achado A-18, passo priv-5).

Regras em docs/governanca/lgpd/05-retencao-descarte.md §4 (o que muda em cada campo) e
§8.2 (testes obrigatórios: vencido × no prazo, idempotência, valores da §4, e-mail sem
colisão, listagem e ranking com anonimizados).
"""
from __future__ import annotations

import logging
from datetime import date, datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.jobs import job_diario_retencao, scheduler
from app.models import BaseLegalCandidato, Candidato
from app.services.privacidade import (
    NOME_ANONIMIZADO,
    aplicar_retencao,
    anonimizar_candidato,
    faixa_experiencia,
    hoje,
    somar_meses,
)

# O job roda com o "hoje" real: o banco de testes é compartilhado, e um "hoje" no futuro
# anonimizaria o seed que os outros testes usam. As datas dos candidatos de teste são relativas.
DIA = hoje()
ONTEM = DIA.fromordinal(DIA.toordinal() - 1)
VENCIDO = somar_meses(DIA, -1)
FUTURO = somar_meses(DIA, 1)


@pytest.fixture
def db(client: TestClient):  # client cria as tabelas e o seed
    sessao = SessionLocal()
    try:
        yield sessao
    finally:
        sessao.rollback()
        sessao.close()


def _candidato(db, *, nome="Joana Teste", email="joana@example.com", coletado_em=date(2026, 11, 24),
               retencao_ate=None, consentimento=None, cargo="Pedreiro", habilidades="alvenaria, Concreto, futebol",
               experiencia=7.5, curriculo="Joana, pedreira em Contagem", resumo="Joana tem 7 anos de obra") -> Candidato:
    c = Candidato(
        nome=nome, email=email, cargo=cargo, habilidades=habilidades, experiencia_anos=experiencia,
        curriculo_texto=curriculo, resumo=resumo, coletado_em=coletado_em,
        retencao_ate=retencao_ate or somar_meses(coletado_em, 6),
        consentimento_banco_talentos_em=consentimento,
    )
    db.add(c)
    db.commit()
    db.refresh(c)
    return c


# -----------------------------------------------------------------------------
# Regras da §4
# -----------------------------------------------------------------------------

@pytest.mark.parametrize(
    ("anos", "faixa"),
    [(0, 1), (2, 1), (2.9, 1), (3, 4), (5, 4), (5.5, 4), (6, 8), (10, 8), (10.5, 12), (30, 12)],
)
def test_faixa_de_experiencia(anos: float, faixa: float):
    assert faixa_experiencia(anos) == faixa


def test_anonimizacao_aplica_a_secao_4(db):
    consentiu = datetime(2026, 11, 24, 12, 0, tzinfo=timezone.utc)
    c = _candidato(db, coletado_em=date(2026, 11, 24), consentimento=consentiu, retencao_ate=date(2027, 11, 24))
    agora = datetime(2027, 12, 1, 6, 0, tzinfo=timezone.utc)

    anonimizar_candidato(c, agora)
    db.commit()
    db.refresh(c)

    assert c.nome == NOME_ANONIMIZADO
    assert c.email == f"anonimizado-{c.id}@invalid"
    assert c.curriculo_texto is None
    assert c.resumo is None
    assert c.cargo == "pedreiro"                     # está na lista controlada
    assert c.habilidades == "alvenaria, concreto"    # "futebol" sai
    assert c.experiencia_anos == 8.0                 # 7,5 → faixa 6–10
    assert c.coletado_em == date(2026, 11, 1)        # primeiro dia do mês
    # prova de base e prazo fica
    assert c.base_legal is BaseLegalCandidato.procedimento_preliminar
    # prazo e consentimento ficam como prova, mas só com o mês (o dia revelaria a coleta — R-23)
    assert c.retencao_ate == date(2027, 11, 1)
    consentimento = c.consentimento_banco_talentos_em
    assert (consentimento.year, consentimento.month, consentimento.day, consentimento.hour, consentimento.minute) == (2026, 11, 1, 0, 0)
    assert c.anonimizado_em is not None


def test_candidato_sem_id_nao_e_anonimizado():
    with pytest.raises(ValueError):
        anonimizar_candidato(Candidato(nome="Sem Id", email="sem.id@example.com"))


def test_cargo_fora_da_lista_vira_nulo_e_nada_do_texto_livre_sobra(db):
    c = _candidato(db, cargo="Gerente da Construtora Silva", habilidades="liderança na Construtora Silva; alvenaria")
    anonimizar_candidato(c)
    db.commit()
    db.refresh(c)
    assert c.cargo is None
    assert c.habilidades == "alvenaria"
    valores = " ".join(str(v) for v in (c.nome, c.email, c.cargo, c.habilidades, c.curriculo_texto, c.resumo))
    assert "Joana" not in valores and "Silva" not in valores and "example.com" not in valores


def test_anonimizar_de_novo_nao_muda_nada(db):
    c = _candidato(db)
    primeira = datetime(2027, 6, 1, tzinfo=timezone.utc)
    anonimizar_candidato(c, primeira)
    db.commit()
    antes = (c.email, c.habilidades, c.experiencia_anos, c.coletado_em, c.anonimizado_em)
    anonimizar_candidato(c, datetime(2027, 7, 1, tzinfo=timezone.utc))
    db.commit()
    db.refresh(c)
    assert (c.email, c.habilidades, c.experiencia_anos, c.coletado_em, c.anonimizado_em) == antes


# -----------------------------------------------------------------------------
# Job (§8.2)
# -----------------------------------------------------------------------------

def test_vencido_e_anonimizado_e_no_prazo_nao(db):
    vencido = _candidato(db, email="vencido@example.com", retencao_ate=ONTEM)
    no_dia = _candidato(db, email="no.dia@example.com", retencao_ate=DIA)
    no_prazo = _candidato(db, email="no.prazo@example.com", retencao_ate=FUTURO)

    resultado = aplicar_retencao(db, DIA)

    for c in (vencido, no_dia, no_prazo):
        db.refresh(c)
    assert vencido.anonimizado_em is not None and vencido.nome == NOME_ANONIMIZADO
    assert no_dia.anonimizado_em is None and no_dia.email == "no.dia@example.com"   # no próprio dia ainda fica
    assert no_prazo.anonimizado_em is None and no_prazo.curriculo_texto is not None
    assert resultado["anonimizados"] >= 1


def test_job_e_idempotente(db):
    c = _candidato(db, email="idem@example.com", retencao_ate=VENCIDO)
    aplicar_retencao(db, DIA)
    db.refresh(c)
    antes = (c.nome, c.email, c.habilidades, c.experiencia_anos, c.coletado_em, c.anonimizado_em)

    segunda = aplicar_retencao(db, DIA)
    db.refresh(c)
    assert (c.nome, c.email, c.habilidades, c.experiencia_anos, c.coletado_em, c.anonimizado_em) == antes
    assert segunda == {"anonimizados": 0, "base_consentimento": 0}


def test_emails_anonimizados_nao_colidem(db):
    a = _candidato(db, email="mesmo@example.com", retencao_ate=VENCIDO)
    b = _candidato(db, email="mesmo@example.com", retencao_ate=VENCIDO)
    aplicar_retencao(db, DIA)
    db.refresh(a)
    db.refresh(b)
    assert a.email != b.email
    emails = [e for (e,) in db.query(Candidato.email).filter(Candidato.anonimizado_em.is_not(None))]
    assert len(emails) == len(set(emails))


def test_consentimento_troca_a_base_depois_da_janela_do_processo(db):
    consentiu = datetime(2026, 11, 24, 12, 0, tzinfo=timezone.utc)
    # janela do processo = coleta + 6 meses
    dentro = _candidato(db, email="dentro@example.com", coletado_em=somar_meses(DIA, -5),
                        consentimento=consentiu, retencao_ate=somar_meses(DIA, 7))
    depois = _candidato(db, email="depois@example.com", coletado_em=somar_meses(DIA, -7),
                        consentimento=consentiu, retencao_ate=somar_meses(DIA, 5))
    sem = _candidato(db, email="sem@example.com", coletado_em=somar_meses(DIA, -7), retencao_ate=FUTURO)

    resultado = aplicar_retencao(db, DIA)

    for c in (dentro, depois, sem):
        db.refresh(c)
    assert dentro.base_legal is BaseLegalCandidato.procedimento_preliminar   # janela ainda aberta
    assert depois.base_legal is BaseLegalCandidato.consentimento and depois.anonimizado_em is None
    assert sem.base_legal is BaseLegalCandidato.procedimento_preliminar and sem.anonimizado_em is None
    assert resultado["base_consentimento"] >= 1
    assert aplicar_retencao(db, DIA)["base_consentimento"] == 0


def test_seed_nao_e_anonimizado_hoje(db):
    aplicar_retencao(db, hoje())
    seed = db.query(Candidato).filter(Candidato.email.in_(["maria@email.com", "carlos@email.com"])).all()
    assert seed and all(c.anonimizado_em is None for c in seed)


def test_log_do_job_nao_tem_dados_pessoais(db, caplog):
    _candidato(db, nome="Rosa Sigilosa", email="rosa.sigilosa@example.com", retencao_ate=VENCIDO)
    with caplog.at_level(logging.INFO, logger="app.services.privacidade"):
        aplicar_retencao(db, DIA)
    texto = caplog.text
    assert "anonimizado" in texto
    assert "Rosa" not in texto and "rosa.sigilosa" not in texto


def test_job_agendado_e_falha_nao_derruba(monkeypatch, caplog):
    assert scheduler.get_job("aplicar_retencao_diario") is not None

    def explode(db, hoje_=None):
        raise RuntimeError("banco fora do ar")

    monkeypatch.setattr("app.jobs.aplicar_retencao", explode)
    with caplog.at_level(logging.ERROR, logger="app.jobs"):
        job_diario_retencao()  # não propaga
    assert "Falha ao aplicar a retenção" in caplog.text


# -----------------------------------------------------------------------------
# API com registros anonimizados
# -----------------------------------------------------------------------------

def test_listagem_detalhe_e_ranking_com_anonimizados(client: TestClient, headers, db):
    c = _candidato(db, nome="Para Anonimizar", email="para.anonimizar@example.com", retencao_ate=VENCIDO)
    aplicar_retencao(db, DIA)

    lista = client.get("/rh/candidatos", headers=headers)
    assert lista.status_code == 200
    # desde o priv-6 a listagem não mostra anonimizados (como o ranking); o detalhe ainda responde
    assert c.id not in {x["id"] for x in lista.json()}

    detalhe = client.get(f"/rh/candidatos/{c.id}", headers=headers)
    assert detalhe.status_code == 200 and detalhe.json()["curriculo_texto"] is None
    assert detalhe.json()["nome"] == NOME_ANONIMIZADO and detalhe.json()["resumo"] is None

    vaga_id = client.get("/rh/vagas", headers=headers).json()[0]["id"]
    ranking = client.get(f"/rh/vagas/{vaga_id}/ranking", headers=headers)
    assert ranking.status_code == 200
    ids = {item["candidato"]["id"] for item in ranking.json()}
    assert c.id not in ids and ids  # anonimizado fora; os demais continuam


def test_job_roda_as_3h_e_na_inicializacao(monkeypatch):
    import asyncio

    import app.main as principal

    gatilho = str(scheduler.get_job("aplicar_retencao_diario").trigger)
    assert "hour='3'" in gatilho and "minute='0'" in gatilho

    chamadas: list[str] = []
    monkeypatch.setattr(principal, "_executar_seed", lambda: chamadas.append("seed"))
    monkeypatch.setattr(principal, "job_diario_retencao", lambda: chamadas.append("retencao"))
    monkeypatch.setattr(principal, "job_mensal_expurgo_auditoria", lambda: chamadas.append("expurgo"))
    monkeypatch.setattr(principal, "iniciar_jobs", lambda: chamadas.append("jobs"))
    monkeypatch.setattr(principal, "parar_jobs", lambda: None)

    async def subir_e_descer():
        async with principal.lifespan(principal.app):
            pass

    asyncio.run(subir_e_descer())
    assert chamadas == ["seed", "retencao", "expurgo", "jobs"]  # expurgo da trilha também na subida (aud-2)

