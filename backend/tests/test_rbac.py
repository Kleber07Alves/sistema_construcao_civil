"""
test_rbac.py — Controle de acesso por perfil em todos os endpoints
(achado A-05; valida também a correção do A-02 em candidatos e ranking).

A matriz abaixo espelha a coluna "Atual" do RBAC em
docs/governanca/03-modelo-governanca.md (§8). Para cada endpoint × perfil:

  • perfil sem permissão → 403;
  • perfil com permissão → nunca 401/403.

As requisições usam corpo vazio e ids inexistentes: o FastAPI responde 403
antes de validar o corpo, e o perfil permitido recebe 422/404 sem alterar dados.
Exceções executadas de fato pelo perfil permitido (efeito idempotente):
listagens GET (200), POST /logistico/recalcular-alertas (recalcula pedidos
pendentes) e POST /notificacoes/enviar-alertas-simulados (só simula: o conftest
desliga o SMTP). Ao incluir um endpoint sem corpo e sem id, confira se ele
cria dados no banco compartilhado da sessão.

Desvios conhecidos do RBAC-alvo entram em DESVIOS_CONHECIDOS e rodam como
xfail estrito: quando a correção chega, o teste vira "XPASS" e falha, obrigando
a mover a regra para a MATRIZ (foi o caso do A-02, corrigido em `priv-1`).
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

G, O, R = "gestor", "operador", "rh"
TODOS = {G, O, R}
ID = 999_999  # id inexistente

# (método, caminho, perfis permitidos)
# Rotas públicas que dividem o caminho com rotas protegidas (o titular não tem conta).
PUBLICAS_POR_METODO = {("POST", "/privacidade/solicitacoes")}

MATRIZ: list[tuple[str, str, set[str]]] = [
    # Sessão (A-20): qualquer usuário logado
    ("GET",    "/auth/sessao",                 TODOS),
    ("POST",   "/auth/logout",                 TODOS),
    # Core — usuários
    ("GET",    "/core/usuarios",               {G}),
    ("POST",   "/core/usuarios",               {G}),
    ("GET",    f"/core/usuarios/{ID}",         {G}),
    ("PUT",    f"/core/usuarios/{ID}",         {G}),
    ("DELETE", f"/core/usuarios/{ID}",         {G}),
    # Core — obras
    ("GET",    "/core/obras",                  TODOS),
    ("GET",    f"/core/obras/{ID}",            TODOS),
    ("POST",   "/core/obras",                  {G, O}),
    ("PUT",    f"/core/obras/{ID}",            {G, O}),
    ("DELETE", f"/core/obras/{ID}",            {G}),
    # Logístico
    ("GET",    "/logistico/fornecedores",      TODOS),
    ("POST",   "/logistico/fornecedores",      {G, O}),
    ("PUT",    f"/logistico/fornecedores/{ID}", {G, O}),
    ("DELETE", f"/logistico/fornecedores/{ID}", {G}),
    ("POST",   "/logistico/historico",         {G, O}),
    ("GET",    "/logistico/pedidos",           TODOS),
    ("POST",   "/logistico/pedidos",           {G, O}),
    ("DELETE", f"/logistico/pedidos/{ID}",     {G, O}),
    ("PUT",    f"/logistico/pedidos/{ID}/entregar", {G, O}),
    ("POST",   "/logistico/recalcular-alertas", {G, O}),
    ("GET",    "/logistico/alertas",           TODOS),
    ("GET",    "/logistico/dashboard",         TODOS),
    # RH
    ("GET",    "/rh/vagas",                    TODOS),
    ("POST",   "/rh/vagas",                    {G, R}),
    ("PUT",    f"/rh/vagas/{ID}",              {G, R}),
    ("DELETE", f"/rh/vagas/{ID}",              {G, R}),
    ("GET",    "/rh/candidatos",               {G, R}),  # A-02 corrigido em priv-1
    ("GET",    f"/rh/candidatos/{ID}",         {G, R}),  # detalhe com currículo (priv-2)
    ("POST",   "/rh/candidatos",               {G, R}),
    ("POST",   "/rh/candidatos/upload",        {G, R}),
    ("DELETE", f"/rh/candidatos/{ID}",         {G, R}),  # anonimiza (priv-6)
    ("PUT",    f"/rh/candidatos/{ID}",         {G, R}),  # correção (priv-6)
    ("GET",    f"/rh/candidatos/{ID}/exportar", {G, R}),  # portabilidade (priv-6)
    ("POST",   f"/rh/candidatos/{ID}/revogar-consentimento", {G, R}),  # priv-6
    ("POST",   f"/rh/vagas/{ID}/candidatos/{ID}/decisao", {G, R}),  # decisão humana (priv-7)
    ("GET",    f"/rh/candidatos/{ID}/decisoes", {G, R}),  # priv-7
    # Canal do titular (priv-8) — o POST é público e fica fora da matriz
    ("GET",    "/privacidade/solicitacoes",    {G, R}),
    ("PUT",    f"/privacidade/solicitacoes/{ID}", {G, R}),
    # Central de Serviços (svc-1): todos abrem e consultam; o filtro por linha é testado em test_chamados
    ("POST",   "/chamados",                    TODOS),
    ("GET",    "/chamados",                    TODOS),
    ("GET",    f"/chamados/{ID}",              TODOS),
    ("PUT",    f"/chamados/{ID}",              TODOS),
    # Governança (svc-4): indicadores do BSC só para o gestor
    ("GET",    "/governanca/indicadores",      {G}),
    ("GET",    "/governanca/auditoria",        {G}),
    ("GET",    f"/rh/vagas/{ID}/ranking",      {G, R}),  # A-02 corrigido em priv-1
    # Notificações
    ("GET",    "/notificacoes/alertas-email",  {G, O}),
    ("POST",   "/notificacoes/enviar-alertas-simulados", {G, O}),
]

# Desvios do RBAC-alvo ainda não corrigidos: (método, caminho, perfil) → motivo.
# Vazio desde priv-1 (A-02). Ao registrar um desvio novo, ele roda como xfail estrito.
DESVIOS_CONHECIDOS: dict[tuple[str, str, str], str] = {}

_FIXTURE_DO_PERFIL = {G: "headers", O: "headers_operador", R: "headers_rh"}


def _chamar(client: TestClient, metodo: str, caminho: str, headers: dict[str, str] | None):
    kwargs: dict = {"headers": headers or {}}
    if metodo in ("POST", "PUT"):
        kwargs["json"] = {}
    return client.request(metodo, caminho, **kwargs)


def _casos_negados():
    for metodo, caminho, permitidos in MATRIZ:
        for perfil in sorted(TODOS - permitidos):
            yield pytest.param(metodo, caminho, perfil, id=f"{perfil}-{metodo}-{caminho}")
    # Desvios: hoje permitidos, mas o alvo é negar.
    for (metodo, caminho, perfil), motivo in DESVIOS_CONHECIDOS.items():
        yield pytest.param(
            metodo, caminho, perfil,
            id=f"{perfil}-{metodo}-{caminho}-alvo",
            marks=pytest.mark.xfail(strict=True, reason=motivo),
        )


def _casos_permitidos():
    for metodo, caminho, permitidos in MATRIZ:
        for perfil in sorted(permitidos):
            yield pytest.param(metodo, caminho, perfil, id=f"{perfil}-{metodo}-{caminho}")


@pytest.mark.parametrize(("metodo", "caminho", "perfil"), list(_casos_negados()))
def test_perfil_sem_permissao_recebe_403(
    request: pytest.FixtureRequest, client: TestClient, metodo: str, caminho: str, perfil: str
):
    headers = request.getfixturevalue(_FIXTURE_DO_PERFIL[perfil])
    r = _chamar(client, metodo, caminho, headers)
    assert r.status_code == 403, f"{perfil} {metodo} {caminho} → {r.status_code}: {r.text}"


@pytest.mark.parametrize(("metodo", "caminho", "perfil"), list(_casos_permitidos()))
def test_perfil_com_permissao_nao_e_barrado(
    request: pytest.FixtureRequest, client: TestClient, metodo: str, caminho: str, perfil: str
):
    headers = request.getfixturevalue(_FIXTURE_DO_PERFIL[perfil])
    r = _chamar(client, metodo, caminho, headers)
    assert r.status_code not in (401, 403), f"{perfil} {metodo} {caminho} → {r.status_code}: {r.text}"


@pytest.mark.parametrize(
    ("metodo", "caminho"),
    [pytest.param(m, c, id=f"{m}-{c}") for m, c, _ in MATRIZ],
)
def test_sem_token_e_barrado(client: TestClient, metodo: str, caminho: str):
    r = _chamar(client, metodo, caminho, None)
    assert r.status_code in (401, 403), f"sem token {metodo} {caminho} → {r.status_code}"


def test_matriz_cobre_todas_as_rotas_protegidas(client: TestClient):
    """Uma rota nova sem linha na MATRIZ quebra este teste — força decidir o perfil."""
    publicas = {"/auth/login", "/health", "/health/pronto", "/docs", "/redoc", "/openapi.json", "/docs/oauth2-redirect"}
    # Pela especificação OpenAPI, não por app.routes: desde o FastAPI 0.16x os routers
    # incluídos viram objetos _IncludedRouter sem path/methods, e a varredura antiga só
    # enxergava as rotas do próprio app (/health), passando sem checar nada.
    # (Nenhuma rota usa include_in_schema=False; se usar, ela precisa entrar aqui.)
    caminhos = client.app.openapi()["paths"]
    rotas = {
        (metodo.upper(), caminho)
        for caminho, operacoes in caminhos.items()
        if caminho not in publicas
        for metodo in operacoes
        if (metodo.upper(), caminho) not in PUBLICAS_POR_METODO
    }
    assert len(rotas) >= 40, f"varredura de rotas encontrou só {len(rotas)}: a forma de listar rotas mudou?"
    na_matriz = {(m, c.replace(str(ID), "{x}")) for m, c, _ in MATRIZ}
    rotas_norm = {(m, _normalizar(p)) for m, p in rotas}
    faltando = sorted(rotas_norm - na_matriz)
    assert not faltando, f"Rotas sem regra de perfil na MATRIZ: {faltando}"


def _normalizar(caminho: str) -> str:
    """Troca parâmetros de caminho ({vaga_id}, {pedido_id}…) por {x}."""
    import re

    return re.sub(r"\{[^}]+\}", "{x}", caminho)
