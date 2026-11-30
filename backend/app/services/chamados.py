"""
chamados.py (services) — SLA da Central de Serviços (passo svc-1; COBIT APO09/DSS02).

Prazos de solução em horas corridas, do catálogo de serviços (docs/governanca/05-catalogo-servicos-sla.md
§5.2, passo gov-8; antes, premissa P-17). Chamado `lgpd` tem o prazo legal de 15 dias (LGPD art. 19,
II), igual ao `prazo_resposta` do pedido, até o fim do dia em Brasília.
"""
from __future__ import annotations

import logging
from datetime import date, datetime, time, timedelta, timezone
from typing import TYPE_CHECKING

from .privacidade import FUSO_NEGOCIO, hoje, somar_meses

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

    from ..models import Chamado, SolicitacaoTitular

logger = logging.getLogger(__name__)

PRAZO_POR_PRIORIDADE: dict[str, timedelta] = {
    "critica": timedelta(hours=8),
    "alta":    timedelta(hours=24),
    "media":   timedelta(days=3),
    "baixa":   timedelta(days=7),
}
RETENCAO_CHAMADOS_MESES = 24


def _utc(momento: datetime) -> datetime:
    """O SQLite devolve datas sem fuso; as gravações são em UTC."""
    return momento if momento.tzinfo else momento.replace(tzinfo=timezone.utc)


def fim_do_dia(dia: date) -> datetime:
    """23:59:59 de Brasília do dia, em UTC."""
    return datetime.combine(dia, time(23, 59, 59), tzinfo=FUSO_NEGOCIO).astimezone(timezone.utc)


def calcular_prazo(prioridade: str, aberto_em: datetime) -> datetime:
    return _utc(aberto_em) + PRAZO_POR_PRIORIDADE[str(getattr(prioridade, "value", prioridade))]


def dentro_do_sla(chamado: Chamado, agora: datetime | None = None) -> bool | None:
    """
    Resolvido: até o prazo. Aberto: o prazo ainda não venceu. Cancelado: None — não entra nos
    indicadores de SLA (BSC T-03/T-04), para um cancelamento não contar como resolução.
    """
    if getattr(chamado.status, "value", chamado.status) == "cancelado":
        return None
    referencia = chamado.resolvido_em or agora or datetime.now(timezone.utc)
    return _utc(referencia) <= _utc(chamado.prazo_sla)


def numero_chamado(chamado: Chamado) -> str:
    return f"CH-{hoje().year}-{chamado.id:06d}"


def abrir_chamado_lgpd(db: Session, solicitacao: SolicitacaoTitular) -> Chamado:
    """
    Chamado do pedido do titular (lgpd/01 §5). Título e descrição sem dado pessoal: só protocolo
    e tipo; nome, e-mail e mensagem ficam no pedido. Não faz commit.
    """
    from ..models import Chamado, PrioridadeChamado, TipoChamado

    tipo = getattr(solicitacao.tipo, "value", solicitacao.tipo)
    chamado = Chamado(
        titulo=f"Pedido do titular {solicitacao.protocolo} — {tipo}",
        descricao=f"Pedido do titular pela página /privacidade (protocolo {solicitacao.protocolo}). "
                  "Os dados do titular estão no pedido, não neste chamado.",
        tipo=TipoChamado.lgpd,
        prioridade=PrioridadeChamado.alta,
        prazo_sla=fim_do_dia(solicitacao.prazo_resposta),
        solicitacao_titular_id=solicitacao.id,
    )
    db.add(chamado)
    db.flush()
    chamado.numero = numero_chamado(chamado)
    return chamado


def expurgar_chamados(db: Session, hoje_: date | None = None) -> int:
    """Apaga chamados (não `lgpd`) encerrados há mais de 24 meses (OT-14). Log só com a contagem."""
    from ..models import Chamado, TipoChamado

    limite_dia = somar_meses(hoje_ or hoje(), -RETENCAO_CHAMADOS_MESES)
    limite = datetime.combine(limite_dia, time.min, tzinfo=FUSO_NEGOCIO).astimezone(timezone.utc)
    apagados = (db.query(Chamado)
                .filter(Chamado.tipo != TipoChamado.lgpd,
                        Chamado.resolvido_em.is_not(None), Chamado.resolvido_em < limite)
                .delete(synchronize_session=False))
    db.commit()
    if apagados:
        logger.info("Central de Serviços: %d chamado(s) encerrado(s) há mais de 24 meses eliminado(s).", apagados)
    return apagados


# =============================================================================
# Violação de SLA (svc-2) — COBIT APO09/MEA01
# =============================================================================

def verificar_sla(db: Session, agora: datetime | None = None) -> list[Chamado]:
    """
    Chamados não encerrados com o prazo vencido e ainda sem o evento `sla_violado` na trilha.
    Para cada um: envia um e-mail ao destinatário padrão (gestor), sem dados pessoais, e só então
    grava o evento (prova e marca de "já avisado": um aviso por chamado). Sem SMTP configurado,
    o aviso é só o log e o evento é gravado. Com SMTP configurado e falha no envio, o evento NÃO
    é gravado: o chamado volta na próxima execução (nova tentativa a cada hora).
    Devolve os chamados avisados nesta execução.
    """
    from ..config import settings
    from ..models import AcaoAuditoria, AuditLog, Chamado
    from ..models.chamados import STATUS_CHAMADO_ENCERRADOS
    from ..schemas import EmailAlerta
    from .auditoria import registrar_evento
    from .notifications import enviar_email_real

    agora = agora or datetime.now(timezone.utc)
    ja_avisados = (db.query(AuditLog.registro_id)
                   .filter(AuditLog.acao == AcaoAuditoria.sla_violado, AuditLog.entidade == "chamados",
                           AuditLog.registro_id.is_not(None)))   # um NULL tornaria o NOT IN sempre nulo
    vencidos = (db.query(Chamado)
                .filter(Chamado.status.not_in(list(STATUS_CHAMADO_ENCERRADOS)),
                        Chamado.prazo_sla < agora,
                        Chamado.id.not_in(ja_avisados.scalar_subquery()))
                .order_by(Chamado.prazo_sla)
                .all())
    avisados: list[Chamado] = []
    falhas = 0
    for chamado in vencidos:
        numero = chamado.numero
        enviado = enviar_email_real(EmailAlerta(
            assunto=f"SLA vencido — chamado {numero}",
            destinatario=settings.smtp_destinatario_padrao,
            # sem dados pessoais: número, tipo, prioridade e prazo (título e descrição não vão)
            corpo=(f"O chamado {numero} ({getattr(chamado.tipo, 'value', chamado.tipo)}, prioridade "
                   f"{getattr(chamado.prioridade, 'value', chamado.prioridade)}) passou do prazo de SLA em "
                   f"{_utc(chamado.prazo_sla).astimezone(FUSO_NEGOCIO):%d/%m/%Y %H:%M} (Brasília).\n"
                   "Veja a Central de Serviços (/chamados)."),
        ))
        if settings.smtp_configurado and not enviado:
            falhas += 1          # sem evento: nova tentativa na próxima execução
            continue
        registrar_evento(db, AcaoAuditoria.sla_violado, "chamados", chamado.id)   # faz commit
        avisados.append(chamado)
    if avisados:
        logger.warning("SLA: %d chamado(s) passaram do prazo e foram avisados.", len(avisados))
    if falhas:
        logger.error("SLA: %d aviso(s) não enviado(s) por falha no e-mail; nova tentativa na próxima hora.", falhas)
    return avisados

