from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import settings


def _engine_kwargs() -> dict:
    """
    Retorna os kwargs do SQLAlchemy engine adequados para cada cenário.

    A decisão é feita sobre o URL, não sobre a variável de ambiente,
    porque em testes podemos usar SQLite independente do ENVIRONMENT.
    """
    url = settings.database_url

    # SQLite (usado em testes com banco em memória ou arquivo temporário)
    if url.startswith("sqlite"):
        return {
            "connect_args": {"check_same_thread": False},
            # SQLite não suporta pool de conexões real
        }

    # connect_timeout: /health/pronto é pública; com o banco travado ou acordando, não segura
    # thread e conexão do pool até o timeout do TCP (ops-1)
    if settings.environment == "production":
        return {
            "connect_args": {"connect_timeout": 10},
            "pool_pre_ping": True,    # verifica conexões mortas antes de usar
            "pool_size": 10,           # conexões permanentes no pool
            "max_overflow": 20,        # conexões extras permitidas sob carga
            "pool_timeout": 30,        # segundos para aguardar conexão disponível
            "pool_recycle": 1800,      # recicla conexões a cada 30 min (evita timeout do Postgres)
        }

    
    return {"pool_pre_ping": True, "connect_args": {"connect_timeout": 10}}


# hide_parameters: tira do erro o trecho "[parameters: ...]" que o SQLAlchemy acrescenta (e-mail, nome,
# currículo) (ops-1; A-11). ATENÇÃO: não esconde a mensagem do próprio driver — no Postgres, uma violação de
# unicidade traz "DETAIL: Key (email)=(...)". Por isso nenhum log registra a mensagem de um erro: só o tipo e
# o local, via descrever_erro (app/observabilidade.py), com guarda em tests/test_logs_sem_dados.py (A-25).
engine = create_engine(settings.database_url, hide_parameters=True, **_engine_kwargs())

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    """
    Dependency FastAPI — fornece uma sessão de banco por request.
    A sessão é fechada automaticamente ao fim do request, com ou sem erro.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()