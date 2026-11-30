"""
test_token.py — Emissão e validação do JWT com PyJWT (achados A-07 e A-20).
"""
from __future__ import annotations

import base64
import json
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient

from app.auth import criar_token
from app.config import settings
from app.database import SessionLocal
from app.models import Usuario

ROTA_PROTEGIDA = "/core/obras"


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _token(payload: dict, segredo: str | None = None, algoritmo: str | None = None) -> str:
    return jwt.encode(payload, segredo or settings.jwt_secret, algorithm=algoritmo or settings.jwt_algorithm)


def _daqui(minutos: int) -> datetime:
    return datetime.now(timezone.utc) + timedelta(minutes=minutos)


def _id_do_gestor() -> int:
    db = SessionLocal()
    try:
        return db.query(Usuario).filter(Usuario.email == "gestor@empresa.com").one().id
    finally:
        db.close()


def test_login_emite_token_com_id_e_sem_email(client: TestClient):
    r = client.post("/auth/login", json={"email": "gestor@empresa.com", "senha": "123456"})
    assert r.status_code == 200
    token = r.json()["access_token"]

    payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    assert payload["sub"] == str(_id_do_gestor())
    assert "exp" in payload
    # O conteúdo do JWT é legível no navegador: não pode levar o e-mail.
    corpo = token.split(".")[1]
    assert "gestor@empresa.com" not in base64.urlsafe_b64decode(corpo + "==").decode()


def test_token_valido_acessa_rota_protegida(client: TestClient):
    token = _token({"sub": str(_id_do_gestor()), "exp": _daqui(5)})
    assert client.get(ROTA_PROTEGIDA, headers=_bearer(token)).status_code == 200


@pytest.mark.parametrize(
    "token",
    [
        pytest.param(lambda: _token({"sub": str(_id_do_gestor()), "exp": _daqui(-1)}), id="expirado"),
        pytest.param(lambda: _token({"sub": str(_id_do_gestor()), "exp": _daqui(5)}, segredo="x" * 40), id="assinatura-errada"),
        pytest.param(lambda: _token({"exp": _daqui(5)}), id="sem-sub"),
        pytest.param(lambda: _token({"sub": str(_id_do_gestor())}), id="sem-exp"),
        pytest.param(lambda: _token({"sub": "999999", "exp": _daqui(5)}), id="usuario-inexistente"),
        pytest.param(lambda: _token({"sub": "99999999999", "exp": _daqui(5)}), id="id-fora-da-faixa"),
        pytest.param(lambda: _token({"sub": "0", "exp": _daqui(5)}), id="id-zero"),
        pytest.param(lambda: _token({"sub": "gestor@empresa.com", "exp": _daqui(5)}), id="token-antigo-com-email"),
        pytest.param(lambda: "nao.e.um.jwt", id="malformado"),
    ],
)
def test_token_invalido_recebe_401(client: TestClient, token):
    r = client.get(ROTA_PROTEGIDA, headers=_bearer(token()))
    assert r.status_code == 401
    assert r.json()["detail"] == "Token inválido ou expirado."


def test_token_com_alg_none_e_recusado(client: TestClient):
    cabecalho = base64.urlsafe_b64encode(json.dumps({"alg": "none", "typ": "JWT"}).encode()).rstrip(b"=")
    corpo = base64.urlsafe_b64encode(
        json.dumps({"sub": str(_id_do_gestor()), "exp": int(_daqui(5).timestamp())}).encode()
    ).rstrip(b"=")
    token = f"{cabecalho.decode()}.{corpo.decode()}."

    assert client.get(ROTA_PROTEGIDA, headers=_bearer(token)).status_code == 401


def test_usuario_desativado_perde_acesso_com_token_valido(client: TestClient):
    db = SessionLocal()
    try:
        usuario = Usuario(nome="Temporário", email="temporario.token@example.com", senha_hash="x", perfil="operador")
        db.add(usuario)
        db.commit()
        db.refresh(usuario)
        token = criar_token(usuario)

        assert client.get(ROTA_PROTEGIDA, headers=_bearer(token)).status_code == 200

        usuario.ativo = False
        db.commit()
        assert client.get(ROTA_PROTEGIDA, headers=_bearer(token)).status_code == 401
    finally:
        db.close()


def test_algoritmo_fora_da_lista_impede_a_inicializacao(monkeypatch: pytest.MonkeyPatch):
    import importlib

    import app.auth as modulo_auth

    original = settings.jwt_algorithm
    try:
        monkeypatch.setattr(settings, "jwt_algorithm", "none")
        with pytest.raises(RuntimeError, match="JWT_ALGORITHM inválido"):
            importlib.reload(modulo_auth)

        monkeypatch.setattr(settings, "jwt_algorithm", "HS512")
        importlib.reload(modulo_auth)  # algoritmo HMAC permitido: importa sem erro
    finally:
        monkeypatch.setattr(settings, "jwt_algorithm", original)
        importlib.reload(modulo_auth)
