
import logging
import logging.config
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from .config import settings
from .database import SessionLocal, engine
from .observabilidade import RegistroRequisicoes, descrever_erro
from .jobs import iniciar_jobs, job_diario_retencao, job_mensal_expurgo_auditoria, parar_jobs
from .models import Usuario
from .routers import auth, chamados, core, governanca, logistico, notificacoes, privacidade, rh
from .seed import EMAILS_DEMO, criar_dados_iniciais

# ── Logging centralizado ──────────────────────────────────────────────────────
logging.config.dictConfig(
    {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "default": {
                "format": "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
                "datefmt": "%Y-%m-%dT%H:%M:%S",
            }
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "formatter": "default",
            }
        },
        "root": {"level": "INFO", "handlers": ["console"]},
        # Silenciar loggers ruidosos de terceiros em produção
        "loggers": {
            "uvicorn.access": {"level": "WARNING"},
            "sqlalchemy.engine": {"level": "WARNING"},
            "apscheduler": {"level": "WARNING"},
        },
    }
)

logger = logging.getLogger(__name__)


# ── Seed isolado com tratamento de falha ───────────────────────────────────────
def _executar_seed() -> None:
    """
    Executa o seed em sessão isolada.

    Em produção o seed NÃO roda: os usuários de demonstração têm senha
    conhecida e dariam acesso total a um banco recém-criado (achado A-01).
    O primeiro gestor de produção deve ser criado manualmente.

    Falhas são LOGADAS mas não propagadas — o servidor sobe mesmo que o seed
    falhe (ex: tabelas inexistentes num deploy incompleto, spaCy ausente, etc.).
    O health endpoint continuará respondendo; o banco apenas ficará vazio
    até que o seed seja corrigido e o container reiniciado.
    """
    if settings.environment == "production":
        logger.info("Seed ignorado: dados de demonstração não são criados em produção.")
        _alertar_contas_demo_ativas()
        return

    db = SessionLocal()
    try:
        criar_dados_iniciais(db)
    except Exception as exc:
        db.rollback()
        logger.error(
            "Seed falhou — banco pode estar vazio: %s. "
            "Reinicie o container após verificar as migrations e dependências.",
            descrever_erro(exc),
        )
    finally:
        db.close()


def _alertar_contas_demo_ativas() -> None:
    """
    Avisa no log se um banco de produção semeado antes da correção do A-01
    ainda tem contas de demonstração ativas (senha pública). Não as altera:
    a desativação é decisão do gestor (PUT /core/usuarios/{id} com ativo=false).
    """
    db = SessionLocal()
    try:
        ativas = [
            email
            for (email,) in db.query(Usuario.email)
            .filter(Usuario.email.in_(EMAILS_DEMO), Usuario.ativo.is_(True))
            .all()
        ]
        if ativas:
            logger.warning(
                "Contas de demonstração ativas em produção (%s): desative-as "
                "(PUT /core/usuarios/{id} com ativo=false).",
                ", ".join(sorted(ativas)),
            )
    except Exception as exc:
        logger.warning("Não foi possível verificar contas de demonstração: %s", descrever_erro(exc))
    finally:
        db.close()


# ── Lifespan ──────────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Startup ───────────────────────────────────────────────────────────
    logger.info("Iniciando servidor — ambiente: %s", settings.environment)
    _executar_seed()
    # Retenção também na subida: no plano free do Render a instância dorme e o
    # cron das 03:00 pode não disparar; a função é idempotente (A-18).
    job_diario_retencao()
    job_mensal_expurgo_auditoria()  # idem para a trilha (24 meses; aud-2)
    iniciar_jobs()
    logger.info("Servidor pronto.")

    yield  # aplicação fica aqui enquanto está rodando

    # ── Shutdown ──────────────────────────────────────────────────────────
    logger.info("Encerrando servidor...")
    parar_jobs()


# ── Aplicação ─────────────────────────────────────────────────────────────────
def _rotas_de_documentacao(ambiente: str) -> dict[str, str | None]:
    """
    Swagger, ReDoc e o esquema OpenAPI só fora de produção (ops-5; A-13): em produção eles entregariam a
    qualquer pessoa o mapa completo da API (rotas, schemas, perfis). Localmente e nos testes continuam.
    """
    if ambiente == "production":
        return {"docs_url": None, "redoc_url": None, "openapi_url": None}
    return {"docs_url": "/docs", "redoc_url": "/redoc", "openapi_url": "/openapi.json"}


app = FastAPI(
    title="Sistema de Gestão — Construção Civil",
    description="MVP com Core, Logística, RH, Notificações, ML e NLP.",
    version="1.0.0",
    lifespan=lifespan,
    **_rotas_de_documentacao(settings.environment),
)

# Log de requisições sem dado pessoal (ops-1; A-11). Registrado ANTES do CORS para ficar por dentro dele:
# assim o 500 genérico que ele devolve também recebe os cabeçalhos de CORS.
app.add_middleware(RegistroRequisicoes)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(core.router)
app.include_router(logistico.router)
app.include_router(rh.router)
app.include_router(notificacoes.router)
app.include_router(privacidade.router)
app.include_router(chamados.router)
app.include_router(governanca.router)


@app.get("/health", tags=["Saúde"])
def health() -> dict[str, str]:
    """
    Vivacidade: o processo responde. Usado pelo Render e pelo Docker para reiniciar o serviço.
    Não toca o banco de propósito: banco fora do ar não se resolve reiniciando a API.
    """
    return {"status": "ok"}


@app.get("/health/pronto", tags=["Saúde"])
def health_pronto() -> JSONResponse:
    """
    Prontidão (ops-1; A-11): o processo responde E o banco aceita consulta. É o alvo do monitor
    externo de disponibilidade (T-05). Na falha, 503 sem detalhes; o log traz só o tipo do erro.
    """
    try:
        with engine.connect() as conexao:
            conexao.execute(text("SELECT 1"))
    except Exception as exc:  # noqa: BLE001 — qualquer falha de banco = indisponível
        logger.warning("Health: banco indisponível (%s).", type(exc).__name__)
        return JSONResponse(status_code=503, content={"status": "indisponivel", "banco": "falha"})
    return JSONResponse(content={"status": "ok", "banco": "ok"})