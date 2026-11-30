"""
test_upload.py — Upload de currículo seguro (achado A-08).

Os PDFs são gerados no próprio teste com PyMuPDF (dependência do projeto).
"""
from __future__ import annotations

import fitz
import pytest
from fastapi.testclient import TestClient

from app.routers.rh import TAMANHO_MAX_CURRICULO

# E-mail VÁLIDO (parte local curta, domínio longo) com mais de 180 caracteres:
# testa o limite da coluna, não as regras do EmailStr.
EMAIL_LONGO = "nome@" + ".".join(["d" * 50] * 4) + ".com"

ROTA = "/rh/candidatos/upload"


def _pdf(texto: str | None) -> bytes:
    doc = fitz.open()
    pagina = doc.new_page()
    if texto:
        pagina.insert_text((72, 72), texto)
    conteudo = doc.tobytes()
    doc.close()
    return conteudo


def _enviar(client: TestClient, headers, conteudo: bytes, *, nome="Paula Upload",
            email="paula.upload@example.com", arquivo="curriculo.pdf"):
    return client.post(
        ROTA,
        data={"nome": nome, "email": email},
        files={"arquivo": (arquivo, conteudo, "application/pdf")},
        headers=headers,
    )


def test_pdf_valido_e_aceito_e_resposta_nao_traz_curriculo(client: TestClient, headers):
    r = _enviar(client, headers, _pdf("Eletricista com 5 anos de experiencia em instalacoes prediais."))

    assert r.status_code == 201, r.text
    corpo = r.json()
    assert "curriculo_texto" not in corpo
    assert corpo["nome"] == "Paula Upload"

    detalhe = client.get(f"/rh/candidatos/{corpo['id']}", headers=headers).json()
    assert "Eletricista" in detalhe["curriculo_texto"]


def test_arquivo_renomeado_para_pdf_e_recusado(client: TestClient, headers):
    r = _enviar(client, headers, b"MZ\x90\x00 executavel disfarcado", arquivo="curriculo.pdf")
    assert r.status_code == 400
    assert "não é um PDF válido" in r.json()["detail"]


def test_extensao_diferente_de_pdf_e_recusada(client: TestClient, headers):
    r = _enviar(client, headers, _pdf("texto"), arquivo="curriculo.docx")
    assert r.status_code == 400


def test_arquivo_acima_do_limite_recebe_413(client: TestClient, headers):
    grande = b"%PDF-" + b"0" * TAMANHO_MAX_CURRICULO
    r = _enviar(client, headers, grande)
    assert r.status_code == 413


def test_arquivo_no_limite_nao_e_barrado_pelo_tamanho(client: TestClient, headers):
    # Exatamente no limite: passa do tamanho e cai na extração (não é um PDF de verdade).
    no_limite = b"%PDF-" + b"0" * (TAMANHO_MAX_CURRICULO - 5)
    r = _enviar(client, headers, no_limite)
    assert r.status_code == 400
    assert "extrair texto" in r.json()["detail"]


def test_pdf_sem_texto_recebe_400(client: TestClient, headers):
    r = _enviar(client, headers, _pdf(None))
    assert r.status_code == 400
    assert "extrair texto" in r.json()["detail"]


@pytest.mark.parametrize("email", ["nao-e-email", "", "   "])
def test_email_invalido_recebe_422(client: TestClient, headers, email: str):
    r = _enviar(client, headers, _pdf("texto qualquer"), email=email)
    assert r.status_code == 422


def test_nome_vazio_recebe_422(client: TestClient, headers):
    r = _enviar(client, headers, _pdf("texto qualquer"), nome="   ")
    assert r.status_code == 422


def test_email_e_normalizado_como_no_login(client: TestClient, headers):
    r = _enviar(client, headers, _pdf("Pedreiro"), email="  Joao.Upload@EXAMPLE.COM ")
    assert r.status_code == 201, r.text
    assert r.json()["email"] == "Joao.Upload@example.com"


def test_nome_de_arquivo_vazio_e_recusado_pelo_fastapi(client: TestClient, headers):
    # Sem filename a parte multipart vira campo de texto: o FastAPI responde 422
    # antes da rota. O `or ""` na rota fica como defesa extra.
    r = _enviar(client, headers, _pdf("texto"), arquivo="")
    assert r.status_code == 422


def test_arquivo_sem_extensao_e_recusado(client: TestClient, headers):
    r = _enviar(client, headers, _pdf("texto"), arquivo="curriculo")
    assert r.status_code == 400


@pytest.mark.parametrize(
    ("nome", "email"),
    [
        ("x" * 161, "nome.longo@example.com"),
        ("Nome Ok", EMAIL_LONGO),
    ],
)
def test_upload_recusa_campos_maiores_que_a_coluna(client: TestClient, headers, nome: str, email: str):
    r = _enviar(client, headers, _pdf("texto"), nome=nome, email=email)
    assert r.status_code == 422


# =============================================================================
# Paridade com o cadastro JSON (mesmo schema)
# =============================================================================

def test_email_longo_e_valido_para_o_emailstr():
    from pydantic import EmailStr, TypeAdapter

    assert len(EMAIL_LONGO) > 180
    TypeAdapter(EmailStr).validate_python(EMAIL_LONGO)  # não levanta


@pytest.mark.parametrize(
    "payload",
    [
        {"nome": "   ", "email": "json.vazio@example.com"},
        {"nome": "x" * 161, "email": "json.longo@example.com"},
        {"nome": "Nome Ok", "email": EMAIL_LONGO},
        {"nome": "Nome Ok", "email": "json.cargo@example.com", "cargo": "c" * 121},
    ],
)
def test_cadastro_json_aplica_as_mesmas_regras(client: TestClient, headers, payload: dict):
    assert client.post("/rh/candidatos", json=payload, headers=headers).status_code == 422


def test_cadastro_json_remove_espacos_do_nome(client: TestClient, headers):
    r = client.post("/rh/candidatos", json={"nome": "  Ana Espaços  ", "email": "ana.espacos@example.com"}, headers=headers)
    assert r.status_code == 201
    assert r.json()["nome"] == "Ana Espaços"
