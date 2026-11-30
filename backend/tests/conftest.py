"""
conftest.py — Fixtures de teste 

Estratégia:
  • DATABASE_URL é sobrescrito para SQLite (arquivo temporário) ANTES de
    qualquer importação de app.*. Isso força o engine em database.py a usar
    SQLite em vez de PostgreSQL, tornando os testes autônomos (sem Docker).
  • O TestClient é de escopo "session": o lifespan (criar_dados_iniciais +
    APScheduler) executa uma única vez, semeando o banco com dados demo.
  • `headers` (session-scoped) faz login uma vez com o gestor e reusa o
    token em todos os testes — evita N chamadas de autenticação.
"""
from __future__ import annotations

import http.cookiejar
import os
from pathlib import Path

# ──────────────────────────────────────────────────────────────────────────────
# Estas variáveis de ambiente devem ser definidas antes de qualquer
# importação de módulos do app, pois settings e engine são criados no momento
# da importação (module-level). pydantic-settings prioriza os.environ sobre
# o .env, portanto estes valores sobrescrevem o arquivo .env existente.
# ──────────────────────────────────────────────────────────────────────────────
_DB_FILE = Path(__file__).parent.parent / "test_construcao.db"

# Limpa banco de teste anterior (garante estado fresh entre execuções)
if _DB_FILE.exists():
    _DB_FILE.unlink()

os.environ["DATABASE_URL"] = f"sqlite:///{_DB_FILE}"
os.environ["ENVIRONMENT"]  = "test"
os.environ["JWT_SECRET"]   = "test_jwt_secret_key_for_pytest_only"
# Garante que nenhum teste envie e-mail real, mesmo com SMTP no .env local
# (smtp_configurado exige host, usuário e senha).
os.environ["SMTP_HOST"]     = ""
os.environ["SMTP_USER"]     = ""
os.environ["SMTP_PASSWORD"] = ""

# ── Importações do app (após setar os env vars) ────────────────────────────
import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine  # engine já aponta para SQLite
from app.main import app
from app.seed import EMAIL_GESTOR_DEMO, EMAIL_OPERADOR_DEMO, EMAIL_RH_DEMO


# =============================================================================
# Fixtures de escopo de sessão
# =============================================================================

@pytest.fixture(scope="session")
def client():
    """
    Cria o TestClient uma única vez por sessão de testes.

    Sequência:
      1. Base.metadata.create_all — cria as tabelas no SQLite
      2. TestClient(app).__enter__ — dispara o lifespan:
           • criar_dados_iniciais() semeia gestor, obras, fornecedores, pedidos…
           • iniciar_jobs() inicia o APScheduler (cron às 7h, não dispara em testes)
      3. yield — testes rodam
      4. TestClient.__exit__ — para o APScheduler via parar_jobs()
      5. Base.metadata.drop_all — remove as tabelas
      6. DB file é removido no finalizer
    """
    Base.metadata.create_all(bind=engine)

    with TestClient(app) as c:
        # O login grava o cookie de sessão (A-20). Este cliente é compartilhado por todos os
        # testes, que se autenticam pelo Bearer: guardar o cookie faria um teste "sem token"
        # passar autenticado. Os testes do cookie usam um cliente próprio (test_sessao_cookie.py).
        c.cookies.jar.set_policy(_NuncaGuardarCookies())
        yield c

    Base.metadata.drop_all(bind=engine)
    # Fecha as conexões do pool antes de apagar o arquivo: no Windows o SQLite
    # aberto impede o unlink (PermissionError WinError 32).
    engine.dispose()
    if _DB_FILE.exists():
        _DB_FILE.unlink()


class _NuncaGuardarCookies(http.cookiejar.DefaultCookiePolicy):
    def set_ok(self, cookie, request):
        return False


def _login(client: TestClient, email: str) -> dict[str, str]:
    """Autentica um usuário do seed e retorna o header Authorization Bearer."""
    r = client.post("/auth/login", json={"email": email, "senha": "123456"})
    assert r.status_code == 200, (
        f"Login de {email} falhou ({r.status_code}): {r.text}\n"
        "Verifique se criar_dados_iniciais() semeou corretamente."
    )
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(scope="session")
def headers(client: TestClient) -> dict[str, str]:
    """Header do gestor (seed), reusado em todos os testes."""
    return _login(client, EMAIL_GESTOR_DEMO)


@pytest.fixture(scope="session")
def headers_operador(client: TestClient) -> dict[str, str]:
    """Header do operador (seed) — testes de permissão por perfil (A-05)."""
    return _login(client, EMAIL_OPERADOR_DEMO)


@pytest.fixture(scope="session")
def headers_rh(client: TestClient) -> dict[str, str]:
    """Header do perfil rh (seed) — testes de permissão por perfil (A-05)."""
    return _login(client, EMAIL_RH_DEMO)