"""
test_nlp_fallback.py — Triagem de currículo sem o modelo spaCy (achados A-21 e A-27).

Sem o pt_core_news_sm, o NLP cai no spacy.blank("pt"). Antes da correção, esse
pipeline não segmentava sentenças: doc.sents lançava ValueError e o cadastro de
candidato devolvia 500. Estes testes simulam a ausência do modelo (e do próprio
spaCy) e conferem que a triagem continua funcionando.
"""
from __future__ import annotations

import builtins
import logging

import pytest
import spacy
from fastapi.testclient import TestClient

from app.services import rh_nlp

CURRICULO = (
    "Pedreiro com 8 anos de experiência\n"
    "Atuei em obras residenciais. Executei alvenaria estrutural e revestimento cerâmico.\n"
    "Curso de NR-35 para trabalho em altura."
)


@pytest.fixture
def sem_modelo(monkeypatch):
    """Simula o ambiente sem o pt_core_news_sm, com o singleton zerado."""
    carregar = spacy.load

    def falso(nome, *args, **kwargs):
        if nome == "pt_core_news_sm":
            raise OSError("modelo ausente (simulado)")
        return carregar(nome, *args, **kwargs)

    monkeypatch.setattr(spacy, "load", falso)
    monkeypatch.setattr(rh_nlp, "_NLP", None)
    monkeypatch.setattr(rh_nlp, "_NLP_INICIALIZADO", False)
    yield
    # o monkeypatch restaura o singleton; o próximo uso recarrega o modelo real


@pytest.fixture
def sem_spacy(monkeypatch):
    """Simula o spaCy não instalado: o import dentro do _get_nlp falha."""
    importar = builtins.__import__

    def falso(nome, *args, **kwargs):
        if nome == "spacy" or nome.startswith("spacy."):
            raise ImportError("spaCy ausente (simulado)")
        return importar(nome, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", falso)
    monkeypatch.setattr(rh_nlp, "_NLP", None)
    monkeypatch.setattr(rh_nlp, "_NLP_INICIALIZADO", False)


def _conferir_triagem(dados: rh_nlp.DadosCurriculo) -> None:
    assert dados.cargo == "pedreiro"
    assert dados.experiencia_anos == 8.0
    assert {"alvenaria", "revestimento", "NR-35", "trabalho em altura"} <= set(dados.habilidades)
    assert "pedreiro" in dados.resumo


def test_sem_modelo_usa_blank_que_segmenta_sentencas(sem_modelo):
    nlp = rh_nlp._get_nlp()
    assert nlp is not None
    assert "sentencizer" in nlp.pipe_names
    assert len(list(nlp(CURRICULO).sents)) >= 2


def test_sem_modelo_a_triagem_funciona(sem_modelo):
    _conferir_triagem(rh_nlp.processar_curriculo("Ana", CURRICULO))


def test_sem_spacy_a_triagem_funciona_por_regex(sem_spacy):
    assert rh_nlp._get_nlp() is None
    _conferir_triagem(rh_nlp.processar_curriculo("Ana", CURRICULO))


def test_cargo_sem_segmentacao_usa_as_primeiras_linhas(sem_modelo):
    """Pipeline sem nenhum segmentador (o caso que quebrava): olha as 3 primeiras linhas."""
    doc = spacy.blank("pt")(CURRICULO)
    assert not doc.has_annotation("SENT_START")
    assert rh_nlp._extrair_cargo_spacy(doc, CURRICULO) == "pedreiro"


def test_falha_do_nlp_cai_na_regex_sem_vazar_o_curriculo(monkeypatch, caplog):
    def quebra(_texto):
        raise ValueError("Pedreiro com 8 anos XPTOSEGREDO")

    monkeypatch.setattr(rh_nlp, "_get_nlp", lambda: quebra)
    with caplog.at_level(logging.WARNING, logger=rh_nlp.logger.name):
        dados = rh_nlp.processar_curriculo("Ana", CURRICULO + " XPTOSEGREDO")

    _conferir_triagem(dados)
    assert "regex" in caplog.text
    assert "XPTOSEGREDO" not in caplog.text


def test_modelo_incompativel_cai_no_blank(monkeypatch):
    """Modelo instalado, mas que não carrega por outro motivo (config incompatível)."""
    def incompativel(nome, *args, **kwargs):
        raise ValueError("config incompatível (simulado)")

    monkeypatch.setattr(spacy, "load", incompativel)
    monkeypatch.setattr(rh_nlp, "_NLP", None)
    monkeypatch.setattr(rh_nlp, "_NLP_INICIALIZADO", False)
    assert "sentencizer" in rh_nlp._get_nlp().pipe_names
    _conferir_triagem(rh_nlp.processar_curriculo("Ana", CURRICULO))


def test_upload_de_pdf_sem_modelo_responde_201(sem_modelo, client: TestClient, headers_rh):
    """Caminho do upload, que processa o currículo em outra thread (asyncio.to_thread)."""
    import fitz

    doc = fitz.open()
    doc.new_page().insert_text((72, 72), CURRICULO)
    pdf = doc.tobytes()
    doc.close()
    r = client.post(
        "/rh/candidatos/upload",
        data={"nome": "Rui Semmodelo", "email": "rui.semmodelo@example.com"},
        files={"arquivo": ("curriculo.pdf", pdf, "application/pdf")},
        headers=headers_rh,
    )
    assert r.status_code == 201, r.text
    assert r.json()["cargo"] == "pedreiro"


def test_cadastro_de_candidato_sem_modelo_responde_201(sem_modelo, client: TestClient, headers_rh):
    r = client.post(
        "/rh/candidatos",
        json={"nome": "Nina Semmodelo", "email": "nina.semmodelo@example.com", "curriculo_texto": CURRICULO},
        headers=headers_rh,
    )
    assert r.status_code == 201, r.text
    assert r.json()["cargo"] == "pedreiro"
