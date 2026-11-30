"""
privacidade.py (models) — Solicitações do titular (passo priv-8; achado A-19; lgpd/02 OT-12).

Qualquer titular (candidato, funcionário, contato de fornecedor) faz o pedido pela página pública
/privacidade. O pedido recebe protocolo e prazo de 15 dias (art. 19, II) e fica aqui até o RH ou o
encarregado atender. A conversão em chamado da Central de Serviços é do passo svc-1.
Base legal: cumprimento de obrigação legal (art. 7º II). Retenção: 5 anos depois de encerrado.
"""
from __future__ import annotations

from datetime import date, datetime
from enum import Enum

from sqlalchemy import Date, DateTime, Index, UniqueConstraint
from sqlalchemy import Enum as SQLEnum
from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base
from .rastreio import Rastreavel


class RelacaoTitular(str, Enum):
    candidato   = "candidato"
    funcionario = "funcionario"
    fornecedor  = "fornecedor"
    outro       = "outro"


class TipoSolicitacao(str, Enum):
    """Direitos do art. 18 e revisão de decisão automatizada (art. 20)."""
    acesso                  = "acesso"
    correcao                = "correcao"
    eliminacao              = "eliminacao"
    portabilidade           = "portabilidade"
    revogacao_consentimento = "revogacao_consentimento"
    revisao_decisao         = "revisao_decisao"
    informacao              = "informacao"
    outro                   = "outro"


class StatusSolicitacao(str, Enum):
    aberta         = "aberta"
    em_atendimento = "em_atendimento"
    atendida       = "atendida"
    recusada       = "recusada"


STATUS_ENCERRADOS = frozenset({StatusSolicitacao.atendida, StatusSolicitacao.recusada})


class SolicitacaoTitular(Rastreavel, Base):
    __tablename__ = "solicitacoes_titular"
    __table_args__ = (
        UniqueConstraint("protocolo", name="uq_solicitacoes_titular_protocolo"),
        Index("ix_solicitacoes_titular_status_prazo", "status", "prazo_resposta"),
    )
    # protocolo é gerado pelo sistema logo depois do 1º flush (precisa do id): não conta como
    # alteração de pessoa na trilha (aud-1/aud-2)
    __colunas_derivadas__ = frozenset({"protocolo"})

    id:             Mapped[int]               = mapped_column(Integer, primary_key=True)
    protocolo:      Mapped[str | None]        = mapped_column(String(20), nullable=True)  # gerado após o flush (ano + id)
    nome:           Mapped[str]               = mapped_column(String(160), nullable=False)
    email:          Mapped[str]               = mapped_column(String(180), nullable=False)
    relacao:        Mapped[RelacaoTitular]    = mapped_column(SQLEnum(RelacaoTitular, native_enum=False, length=20), nullable=False)
    tipo:           Mapped[TipoSolicitacao]   = mapped_column(SQLEnum(TipoSolicitacao, native_enum=False, length=30), nullable=False)
    mensagem:       Mapped[str]               = mapped_column(Text, nullable=False)
    status:         Mapped[StatusSolicitacao] = mapped_column(
        SQLEnum(StatusSolicitacao, native_enum=False, length=20), nullable=False, default=StatusSolicitacao.aberta
    )
    prazo_resposta: Mapped[date]              = mapped_column(Date, nullable=False)
    resposta:       Mapped[str | None]        = mapped_column(Text, nullable=True)
    encerrada_em:   Mapped[datetime | None]   = mapped_column(DateTime(timezone=True), nullable=True)
