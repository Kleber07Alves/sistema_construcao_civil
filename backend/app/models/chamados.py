"""
chamados.py (models) — Central de Serviços (passo svc-1; COBIT DSS02/APO09; ITIL 4).

Qualquer usuário abre chamado (incidente, requisição, dúvida); o gestor trata. Pedidos do titular
(priv-8) entram como chamado `lgpd`, ligado ao pedido por id: nome, e-mail e mensagem do titular
ficam só no pedido (minimização). Retenção: 24 meses após encerrado (lgpd/02 OT-14); o chamado
`lgpd` some junto com o pedido (ON DELETE CASCADE), que tem 5 anos.
"""
from __future__ import annotations

from datetime import datetime
from enum import Enum

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base
from .rastreio import Rastreavel


class TipoChamado(str, Enum):
    incidente  = "incidente"
    requisicao = "requisicao"
    duvida     = "duvida"
    lgpd       = "lgpd"        # só nasce pelo canal do titular (priv-8)


class PrioridadeChamado(str, Enum):
    baixa   = "baixa"
    media   = "media"
    alta    = "alta"
    critica = "critica"


class StatusChamado(str, Enum):
    aberto         = "aberto"
    em_atendimento = "em_atendimento"
    aguardando     = "aguardando"
    resolvido      = "resolvido"
    cancelado      = "cancelado"


STATUS_CHAMADO_ENCERRADOS = frozenset({StatusChamado.resolvido, StatusChamado.cancelado})


class Chamado(Rastreavel, Base):
    __tablename__ = "chamados"
    __table_args__ = (
        UniqueConstraint("numero", name="uq_chamados_numero"),
        UniqueConstraint("solicitacao_titular_id", name="uq_chamados_solicitacao_titular_id"),
        Index("ix_chamados_status_prazo", "status", "prazo_sla"),
    )
    # número gerado pelo sistema logo depois do 1º flush (precisa do id): não é alteração de pessoa
    __colunas_derivadas__ = frozenset({"numero"})

    id:             Mapped[int]               = mapped_column(Integer, primary_key=True)
    numero:         Mapped[str | None]        = mapped_column(String(20), nullable=True)
    titulo:         Mapped[str]               = mapped_column(String(160), nullable=False)
    descricao:      Mapped[str]               = mapped_column(Text, nullable=False)
    tipo:           Mapped[TipoChamado]       = mapped_column(SQLEnum(TipoChamado, native_enum=False, length=20), nullable=False)
    prioridade:     Mapped[PrioridadeChamado] = mapped_column(SQLEnum(PrioridadeChamado, native_enum=False, length=20), nullable=False)
    status:         Mapped[StatusChamado]     = mapped_column(
        SQLEnum(StatusChamado, native_enum=False, length=20), nullable=False, default=StatusChamado.aberto
    )
    prazo_sla:      Mapped[datetime]          = mapped_column(DateTime(timezone=True), nullable=False)
    resolvido_em:   Mapped[datetime | None]   = mapped_column(DateTime(timezone=True), nullable=True)
    solucao:        Mapped[str | None]        = mapped_column(Text, nullable=True)
    solicitante_id: Mapped[int | None]        = mapped_column(ForeignKey("usuarios.id", name="fk_chamados_solicitante_id"), nullable=True, index=True)
    responsavel_id: Mapped[int | None]        = mapped_column(ForeignKey("usuarios.id", name="fk_chamados_responsavel_id"), nullable=True)
    solicitacao_titular_id: Mapped[int | None] = mapped_column(
        ForeignKey("solicitacoes_titular.id", name="fk_chamados_solicitacao_titular_id", ondelete="CASCADE"), nullable=True
    )

    @property
    def dentro_do_sla(self) -> bool | None:
        from ..services.chamados import dentro_do_sla
        return dentro_do_sla(self)
