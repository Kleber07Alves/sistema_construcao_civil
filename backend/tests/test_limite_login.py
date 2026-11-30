"""
test_limite_login.py — Limite de tentativas de login e política de senha (achado A-06).
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.limite_login import BLOQUEIO_S, MAX_FALHAS, LimiteTentativas, limite_login
from app.schemas.core import TAMANHO_MIN_SENHA


class RelogioFalso:
    def __init__(self) -> None:
        self.agora = 1_000.0

    def __call__(self) -> float:
        return self.agora

    def avancar(self, segundos: float) -> None:
        self.agora += segundos


@pytest.fixture
def relogio() -> RelogioFalso:
    return RelogioFalso()


@pytest.fixture
def limite(relogio: RelogioFalso) -> LimiteTentativas:
    return LimiteTentativas(max_falhas=5, janela_s=900, bloqueio_s=900, relogio=relogio)


# =============================================================================
# Unidade
# =============================================================================

def _falhar(limite: LimiteTentativas, email: str, vezes: int) -> list[int]:
    return [limite.tentativa(email) for _ in range(vezes)]


def test_cinco_tentativas_passam_e_a_sexta_bloqueia(limite: LimiteTentativas):
    assert _falhar(limite, "a@example.com", 5) == [0] * 5
    assert limite.tentativa("a@example.com") == 900


def test_bloqueio_expira(limite: LimiteTentativas, relogio: RelogioFalso):
    _falhar(limite, "a@example.com", 6)

    relogio.avancar(899)
    assert limite.tentativa("a@example.com") == 1
    relogio.avancar(1)
    assert limite.tentativa("a@example.com") == 0


def test_tentativas_antigas_saem_da_janela(limite: LimiteTentativas, relogio: RelogioFalso):
    _falhar(limite, "a@example.com", 5)
    relogio.avancar(901)

    assert limite.tentativa("a@example.com") == 0


def test_sucesso_zera_o_contador(limite: LimiteTentativas):
    _falhar(limite, "a@example.com", 4)
    limite.registrar_sucesso("a@example.com")

    assert _falhar(limite, "a@example.com", 5) == [0] * 5


def test_chave_ignora_maiusculas_e_espacos(limite: LimiteTentativas):
    _falhar(limite, " A@Example.com ", 5)
    assert limite.tentativa("a@example.com") > 0


def test_contas_sao_independentes(limite: LimiteTentativas):
    _falhar(limite, "a@example.com", 6)
    assert limite.tentativa("b@example.com") == 0


def test_tentativas_simultaneas_nao_passam_do_limite(limite: LimiteTentativas):
    # Revisão do seg-4: checar e contar precisam ser atômicos.
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=40) as pool:
        resultados = list(pool.map(lambda _: limite.tentativa("a@example.com"), range(40)))

    assert resultados.count(0) == 5


def test_poda_por_quantidade_de_chaves(relogio: RelogioFalso):
    limite = LimiteTentativas(max_falhas=5, janela_s=900, bloqueio_s=900, limite_chaves=3, relogio=relogio)
    for i in range(4):
        limite.tentativa(f"antigo{i}@example.com")
    relogio.avancar(901)
    # Isola o gatilho por quantidade: a poda por tempo acabou de "rodar".
    limite._ultima_poda = relogio.agora

    limite.tentativa("novo@example.com")  # 4 chaves > 3 → poda as vencidas
    assert set(limite._tentativas) == {"novo@example.com"}


def test_poda_por_tempo_mesmo_com_poucas_chaves(limite: LimiteTentativas, relogio: RelogioFalso):
    limite.tentativa("antigo@example.com")
    relogio.avancar(901)

    limite.tentativa("novo@example.com")
    assert set(limite._tentativas) == {"novo@example.com"}


def test_log_do_bloqueio_nao_expoe_email(limite: LimiteTentativas, caplog: pytest.LogCaptureFixture):
    with caplog.at_level("WARNING", logger="app.limite_login"):
        _falhar(limite, "pessoa.real@example.com", 6)

    assert any("bloqueado" in r.getMessage() for r in caplog.records)
    assert all("pessoa.real" not in r.getMessage() for r in caplog.records)


# =============================================================================
# Integração pela API
# =============================================================================

@pytest.fixture(autouse=True)
def _limite_limpo():
    limite_login.limpar()
    yield
    limite_login.limpar()


@pytest.fixture
def usuario_teste(client: TestClient, headers: dict[str, str]) -> dict[str, str]:
    dados = {"email": "bloqueio.login@example.com", "senha": "senha-correta-2026"}
    r = client.post(
        "/core/usuarios",
        json={"nome": "Teste Bloqueio", "perfil": "operador", **dados},
        headers=headers,
    )
    assert r.status_code in (201, 400), r.text  # 400 = já criado por outro teste
    return dados


def _login(client: TestClient, email: str, senha: str):
    return client.post("/auth/login", json={"email": email, "senha": senha})


def test_api_bloqueia_apos_falhas_mesmo_com_senha_certa(client: TestClient, usuario_teste):
    for _ in range(MAX_FALHAS):
        assert _login(client, usuario_teste["email"], "senha-errada-xx").status_code == 401

    r = _login(client, usuario_teste["email"], usuario_teste["senha"])
    assert r.status_code == 429
    assert 0 < int(r.headers["Retry-After"]) <= BLOQUEIO_S
    assert "access_token" not in r.text


def test_api_bloqueio_nao_afeta_outra_conta(client: TestClient, usuario_teste):
    for _ in range(MAX_FALHAS):
        _login(client, usuario_teste["email"], "senha-errada-xx")

    assert _login(client, "gestor@empresa.com", "123456").status_code == 200


def test_api_email_inexistente_tambem_bloqueia(client: TestClient):
    for _ in range(MAX_FALHAS):
        assert _login(client, "nao.existe@example.com", "qualquer-senha").status_code == 401
    assert _login(client, "nao.existe@example.com", "qualquer-senha").status_code == 429


def test_api_login_correto_zera_falhas(client: TestClient, usuario_teste):
    for _ in range(MAX_FALHAS - 1):
        _login(client, usuario_teste["email"], "senha-errada-xx")
    assert _login(client, usuario_teste["email"], usuario_teste["senha"]).status_code == 200

    for _ in range(MAX_FALHAS - 1):
        _login(client, usuario_teste["email"], "senha-errada-xx")
    assert _login(client, usuario_teste["email"], usuario_teste["senha"]).status_code == 200


# =============================================================================
# Política de senha
# =============================================================================

def test_api_recusa_senha_curta_na_criacao(client: TestClient, headers):
    r = client.post(
        "/core/usuarios",
        json={
            "nome": "Senha Curta",
            "email": "senha.curta@example.com",
            "perfil": "rh",
            "senha": "x" * (TAMANHO_MIN_SENHA - 1),
        },
        headers=headers,
    )
    assert r.status_code == 422


def test_api_recusa_senha_curta_na_alteracao(client: TestClient, headers, usuario_teste):
    usuarios = client.get("/core/usuarios", headers=headers).json()
    alvo = next(u for u in usuarios if u["email"] == usuario_teste["email"])

    r = client.put(f"/core/usuarios/{alvo['id']}", json={"senha": "curta"}, headers=headers)
    assert r.status_code == 422
