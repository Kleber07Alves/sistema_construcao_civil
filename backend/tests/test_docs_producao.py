"""
Documentação da API fechada em produção e dependências de teste fora da imagem (passo ops-5; achado A-13).
"""
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import _rotas_de_documentacao

ROTAS = ("/docs", "/redoc", "/openapi.json")


def _app(ambiente: str) -> TestClient:
    mini = FastAPI(**_rotas_de_documentacao(ambiente))

    @mini.get("/ping")
    def ping():
        return {"ok": True}

    return TestClient(mini)


@pytest.mark.parametrize("rota", ROTAS)
def test_documentacao_fechada_em_producao(rota):
    c = _app("production")
    assert c.get(rota).status_code == 404
    assert c.get("/ping").status_code == 200          # o resto da API continua


@pytest.mark.parametrize("ambiente", ["development", "test"])
@pytest.mark.parametrize("rota", ROTAS)
def test_documentacao_disponivel_fora_de_producao(ambiente, rota):
    assert _app(ambiente).get(rota).status_code == 200


def test_app_real_de_teste_mantem_o_swagger(client: TestClient):
    assert client.get("/openapi.json").status_code == 200


def test_requirements_de_producao_sem_ferramentas_de_teste():
    pasta = Path(__file__).resolve().parents[1]
    producao = {
        linha.split("==")[0].split("[")[0].strip().lower()
        for linha in (pasta / "requirements.txt").read_text(encoding="utf-8").splitlines()
        if linha.strip() and not linha.lstrip().startswith(("#", "-"))
    }
    assert not producao & {"pytest", "httpx", "pip-audit"}, producao & {"pytest", "httpx", "pip-audit"}
    dev = (pasta / "requirements-dev.txt").read_text(encoding="utf-8")
    assert "-r requirements.txt" in dev and "pytest==" in dev and "httpx==" in dev
