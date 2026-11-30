"""
observabilidade.py — Log de requisições sem dado pessoal (passo ops-1; achado A-11; ISO 27002 8.15/8.16).

Uma linha por requisição: id, método, MODELO da rota (ex.: /rh/candidatos/{candidato_id}), status e
duração. Fica de fora tudo o que pode identificar alguém ou carregar dado pessoal:
  • o caminho real (ids) e a query string (filtros, e-mails digitados em buscas);
  • o IP (a trilha de auditoria já guarda o IP dos eventos que precisam dele, com retenção própria);
  • corpo, cabeçalhos e cookies.

Erro não tratado: o log traz o TIPO da exceção, o id da requisição e o ponto do código (arquivo:linha:
função), nunca a mensagem (um erro de banco ou de validação pode citar valores). O cliente recebe um 500 genérico com o mesmo id, para o
usuário informar no chamado e a TI achar a linha do log.

É um middleware ASGI puro (não BaseHTTPMiddleware) para não interferir em respostas em fluxo.
"""
from __future__ import annotations

import json
import logging
import re
import sysconfig
import time
import traceback
import uuid

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

logger = logging.getLogger("app.requisicoes")

CABECALHO_ID = "X-Request-ID"
_ID_VALIDO = re.compile(r"^[A-Za-z0-9-]{8,64}$")   # id vindo de fora só se for seguro para o log
ROTAS_SILENCIOSAS = frozenset({"/health", "/health/pronto"})   # monitor externo: só registra falhas


def id_da_requisicao(cabecalhos: Headers) -> str:
    """Reaproveita o id do proxy/cliente se for seguro (sem quebra de linha nem espaço); senão gera um."""
    recebido = cabecalhos.get(CABECALHO_ID, "")
    return recebido if _ID_VALIDO.fullmatch(recebido) else uuid.uuid4().hex


def modelo_da_rota(scope: Scope) -> str:
    """Caminho com parâmetros no lugar dos valores; '-' quando nenhuma rota casou (404)."""
    rota = scope.get("route")
    return getattr(rota, "path", None) or "-"


_STDLIB = sysconfig.get_paths()["stdlib"].replace("\\", "/").lower()


def _eh_do_projeto(caminho: str) -> bool:
    """Código do projeto: nem pacote instalado (site-packages) nem biblioteca padrão do Python."""
    caminho = caminho.replace("\\", "/").lower()
    return "site-packages" not in caminho and not caminho.startswith(_STDLIB) and not caminho.startswith("<")


def onde(exc: BaseException) -> str:
    """
    Arquivo:linha:função do erro — localiza sem carregar valores. Prefere o último quadro do código do
    projeto: um erro de banco ou de SMTP nasce dentro da biblioteca, mas o que a TI precisa é o ponto do app.
    """
    quadros = traceback.extract_tb(exc.__traceback__)
    if not quadros:
        return "-"
    do_projeto = [q for q in quadros if q.filename and _eh_do_projeto(q.filename)]
    q = do_projeto[-1] if do_projeto else quadros[-1]
    arquivo = q.filename.replace("\\", "/").rsplit("/app/", 1)[-1].rsplit("/", 2)[-1] if q.filename else "-"
    return f"{arquivo}:{q.lineno}:{q.name}"


def descrever_erro(exc: BaseException) -> str:
    """
    Descrição de erro segura para QUALQUER log da aplicação (A-25): tipo e ponto do código, nunca a
    mensagem — a mensagem pode trazer e-mail (SMTP), valores de SQL (DETAIL do Postgres) ou texto do
    arquivo enviado (PDF). Use `logger.error("...: %s", descrever_erro(exc))`, não `logger.exception`.
    """
    # causa explícita (raise ... from) ou implícita (erro dentro de um except), só o tipo
    causa = exc.__cause__ if exc.__cause__ is not None else (None if exc.__suppress_context__ else exc.__context__)
    extra = f" (causa: {type(causa).__name__})" if causa is not None else ""
    return f"{type(exc).__name__}{extra} em {onde(exc)}"


class RegistroRequisicoes:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        rid = id_da_requisicao(Headers(scope=scope))
        inicio = time.perf_counter()
        status: int | None = None          # None = nenhuma resposta começou (ex.: cliente desconectou)
        iniciada = False

        async def enviar(mensagem: Message) -> None:
            nonlocal status, iniciada
            if mensagem["type"] == "http.response.start":
                status = mensagem["status"]
                iniciada = True
                MutableHeaders(scope=mensagem).append(CABECALHO_ID, rid)
            await send(mensagem)

        try:
            await self.app(scope, receive, enviar)
        except Exception as exc:  # noqa: BLE001 — último recurso: registra sem a mensagem
            status = 500
            logger.error("erro id=%s metodo=%s rota=%s tipo=%s em=%s",
                         rid, scope.get("method"), modelo_da_rota(scope), type(exc).__name__, onde(exc))
            if not iniciada:
                corpo = json.dumps({"detail": "Erro interno. Informe este código ao suporte.", "request_id": rid})
                await send({"type": "http.response.start", "status": 500,
                            "headers": [(b"content-type", b"application/json"),
                                        (CABECALHO_ID.lower().encode(), rid.encode())]})
                await send({"type": "http.response.body", "body": corpo.encode()})
        finally:
            rota = modelo_da_rota(scope)
            if not (rota in ROTAS_SILENCIOSAS and status is not None and status < 400):
                ms = round((time.perf_counter() - inicio) * 1000)
                nivel = logging.WARNING if status is not None and status >= 500 else logging.INFO
                logger.log(nivel, "req id=%s metodo=%s rota=%s status=%s ms=%s",
                           rid, scope.get("method"), rota, "-" if status is None else status, ms)
