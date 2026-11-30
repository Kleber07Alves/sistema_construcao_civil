import logging

from apscheduler.schedulers.background import BackgroundScheduler

from .database import SessionLocal
from .observabilidade import descrever_erro
from .services.logistico_ml import recalcular_alertas
from .services.auditoria import expurgar_auditoria
from datetime import datetime

from .config import settings
from .services.chamados import expurgar_chamados, verificar_sla
from .services.privacidade import aplicar_retencao, expurgar_solicitacoes

logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler(timezone="America/Sao_Paulo")


def job_diario_alertas() -> None:
    """Recalcula os alertas logísticos. Sem este except, o APScheduler registraria o traceback inteiro (A-25)."""
    db = SessionLocal()
    try:
        recalcular_alertas(db)
    except Exception as exc:
        db.rollback()
        logger.error("Falha ao recalcular os alertas logísticos: %s", descrever_erro(exc))
    finally:
        db.close()


def job_diario_retencao() -> None:
    """Anonimiza candidatos com prazo vencido (A-18; lgpd/05 §8.2). Erros vão para o log, sem dados pessoais."""
    db = SessionLocal()
    try:
        aplicar_retencao(db)
    except Exception as exc:
        db.rollback()
        logger.error("Falha ao aplicar a retenção de candidatos: %s", descrever_erro(exc))
    finally:
        db.close()


def job_mensal_expurgo_auditoria() -> None:
    """Elimina eventos da trilha com mais de 24 meses (A-04; lgpd/05 §7) e solicitações do
    titular encerradas há mais de 5 anos (priv-8; OT-12)."""
    db = SessionLocal()
    try:
        try:
            expurgar_solicitacoes(db)
        except Exception as exc:
            db.rollback()
            logger.error("Falha ao expurgar as solicitações do titular: %s", descrever_erro(exc))
        try:
            expurgar_chamados(db)
        except Exception as exc:
            db.rollback()
            logger.error("Falha ao expurgar os chamados: %s", descrever_erro(exc))
        expurgar_auditoria(db)
    except Exception as exc:
        db.rollback()
        logger.error("Falha ao expurgar a trilha de auditoria: %s", descrever_erro(exc))
    finally:
        db.close()


def job_horario_sla() -> None:
    """Avisa chamados que passaram do prazo de SLA (svc-2; APO09). Erros vão para o log."""
    db = SessionLocal()
    try:
        verificar_sla(db)
    except Exception as exc:
        db.rollback()
        logger.error("Falha ao verificar o SLA dos chamados: %s", descrever_erro(exc))
    finally:
        db.close()


def iniciar_jobs() -> None:
    if scheduler.running:
        return
    scheduler.add_job(job_diario_alertas, "cron", hour=7, minute=0, id="recalcular_alertas_diario", replace_existing=True)
    scheduler.add_job(job_diario_retencao, "cron", hour=3, minute=0, id="aplicar_retencao_diario", replace_existing=True)
    # misfire/coalesce cobrem só atraso com o processo vivo. A instância que dormiu (Render free)
    # é coberta pela chamada na subida do app (main.py, lifespan) — não remover.
    scheduler.add_job(job_mensal_expurgo_auditoria, "cron", day=1, hour=4, minute=0, id="expurgar_auditoria_mensal",
                      replace_existing=True, misfire_grace_time=24 * 3600, coalesce=True)
    # A cada hora; também logo na subida (a instância do Render free dorme e um intervalo de 1 h
    # poderia nunca chegar). Nos testes o job fica PAUSADO (next_run_time=None no APScheduler 3),
    # para não concorrer com o SQLite; os testes chamam job_horario_sla/verificar_sla direto.
    agora = datetime.now(scheduler.timezone) if settings.environment != "test" else None
    scheduler.add_job(job_horario_sla, "interval", hours=1, id="verificar_sla_horario", replace_existing=True,
                      next_run_time=agora, coalesce=True, misfire_grace_time=300)
    scheduler.start()


def parar_jobs() -> None:
    if scheduler.running:
        scheduler.shutdown()
