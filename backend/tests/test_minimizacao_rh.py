"""
test_minimizacao_rh.py — Cada resposta do RH traz só o necessário (achado A-14,
LGPD art. 6º III): o texto do currículo sai apenas no detalhe do candidato.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.models import Candidato

CAMPOS_RANKING = {"id", "nome", "cargo", "experiencia_anos"}


@pytest.fixture(scope="module")
def candidato_com_curriculo(client: TestClient, headers: dict[str, str]) -> dict:
    r = client.post(
        "/rh/candidatos",
        json={
            "nome": "Marina Minimização",
            "email": "marina.minimizacao@example.com",
            "cargo": "Pedreira",
            "experiencia_anos": 4,
            "habilidades": "alvenaria, reboco",
            "curriculo_texto": "Texto integral do currículo de teste.",
        },
        headers=headers,
    )
    assert r.status_code == 201, r.text
    return r.json()


def test_criacao_nao_devolve_curriculo(candidato_com_curriculo: dict):
    assert "curriculo_texto" not in candidato_com_curriculo
    assert candidato_com_curriculo["nome"] == "Marina Minimização"


def test_listagem_nao_devolve_curriculo(client: TestClient, headers, candidato_com_curriculo):
    r = client.get("/rh/candidatos", headers=headers)
    assert r.status_code == 200
    assert r.json(), "a listagem deveria ter candidatos"
    assert all("curriculo_texto" not in c for c in r.json())


def test_ranking_devolve_so_o_que_a_tela_usa(client: TestClient, headers, candidato_com_curriculo):
    vaga_id = client.get("/rh/vagas", headers=headers).json()[0]["id"]

    r = client.get(f"/rh/vagas/{vaga_id}/ranking", headers=headers)

    assert r.status_code == 200
    assert r.json()
    for item in r.json():
        assert set(item["candidato"]) == CAMPOS_RANKING
        assert {"score", "motivos"} <= set(item)


@pytest.mark.parametrize("fixture_perfil", ["headers", "headers_rh"])
def test_detalhe_devolve_curriculo(
    request: pytest.FixtureRequest, client: TestClient, candidato_com_curriculo, fixture_perfil: str
):
    r = client.get(
        f"/rh/candidatos/{candidato_com_curriculo['id']}",
        headers=request.getfixturevalue(fixture_perfil),
    )
    assert r.status_code == 200
    assert r.json()["curriculo_texto"] == "Texto integral do currículo de teste."


def test_detalhe_negado_ao_operador(client: TestClient, headers_operador, candidato_com_curriculo):
    r = client.get(f"/rh/candidatos/{candidato_com_curriculo['id']}", headers=headers_operador)
    assert r.status_code == 403
    assert "curriculo" not in r.text.lower()


def test_detalhe_inexistente_retorna_404(client: TestClient, headers):
    assert client.get("/rh/candidatos/999999", headers=headers).status_code == 404


def test_candidato_sem_resumo_nem_curriculo_nao_quebra_listagem(client: TestClient, headers):
    # Linha gravada fora da API (carga manual/migração) com colunas opcionais nulas
    # e e-mail sem validação, como o upload aceita.
    db = SessionLocal()
    try:
        db.add(Candidato(nome="Registro Antigo", email="sem-validacao", resumo=None, curriculo_texto=None))
        db.commit()
    finally:
        db.close()

    r = client.get("/rh/candidatos", headers=headers)
    assert r.status_code == 200
    antigo = next(c for c in r.json() if c["nome"] == "Registro Antigo")
    assert antigo["resumo"] is None

    detalhe = client.get(f"/rh/candidatos/{antigo['id']}", headers=headers)
    assert detalhe.status_code == 200
    assert detalhe.json()["curriculo_texto"] is None

    vaga_id = client.get("/rh/vagas", headers=headers).json()[0]["id"]
    assert client.get(f"/rh/vagas/{vaga_id}/ranking", headers=headers).status_code == 200
