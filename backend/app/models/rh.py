# backend/app/models/rh.py
from __future__ import annotations
from datetime import date, datetime
from enum import Enum

from sqlalchemy import Date, DateTime, Float, ForeignKey
from sqlalchemy import Enum as SQLEnum
from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..database import Base
from .rastreio import Rastreavel  # data e autor (A-04)
from ..services.privacidade import PRAZO_CANDIDATO_MESES, hoje, somar_meses


class StatusVaga(str, Enum):
    aberta    = "aberta"
    pausada   = "pausada"
    encerrada = "encerrada"


class DecisaoSelecao(str, Enum):
    """Decisão humana sobre o candidato numa vaga (priv-7; LGPD art. 20)."""
    aprovado  = "aprovado"
    reprovado = "reprovado"


class BaseLegalCandidato(str, Enum):
    """Hipótese legal do tratamento (LGPD art. 7º) — docs/governanca/lgpd/02-inventario-dados.md."""
    procedimento_preliminar = "procedimento_preliminar"  # art. 7º V
    consentimento           = "consentimento"            # art. 7º I (banco de talentos)


def _retencao_padrao(context) -> date:
    """Coleta + 6 meses quando o cadastro não informa o prazo (seed, testes, cargas antigas)."""
    coletado_em = context.get_current_parameters().get("coletado_em") or hoje()
    return somar_meses(coletado_em, PRAZO_CANDIDATO_MESES)


class Vaga(Rastreavel, Base):
    __tablename__ = "vagas"

    id:          Mapped[int]        = mapped_column(Integer, primary_key=True, index=True)
    titulo:      Mapped[str]        = mapped_column(String(160), nullable=False)
    tipo_obra:   Mapped[str]        = mapped_column(String(120), nullable=False)
    requisitos:  Mapped[str]        = mapped_column(Text, nullable=False)
    habilidades: Mapped[str]        = mapped_column(Text, nullable=False)
    status:      Mapped[StatusVaga] = mapped_column(SQLEnum(StatusVaga), default=StatusVaga.aberta)


class Candidato(Rastreavel, Base):
    __tablename__ = "candidatos"

    id:               Mapped[int]        = mapped_column(Integer, primary_key=True, index=True)
    nome:             Mapped[str]        = mapped_column(String(160), nullable=False)
    email:            Mapped[str]        = mapped_column(String(180), nullable=False)
    cargo:            Mapped[str | None] = mapped_column(String(120), nullable=True)
    experiencia_anos: Mapped[float]      = mapped_column(Float, default=0.0)
    habilidades:      Mapped[str]        = mapped_column(Text, default="")
    curriculo_texto:  Mapped[str | None] = mapped_column(Text, nullable=True)
    resumo:           Mapped[str | None] = mapped_column(Text, nullable=True)

    # Base legal e retenção (achado A-18; docs/governanca/lgpd/05-retencao-descarte.md §8.1).
    # native_enum=False: VARCHAR no banco, sem CREATE TYPE no Postgres.
    coletado_em:      Mapped[date]       = mapped_column(Date, nullable=False, default=hoje)
    base_legal:       Mapped[BaseLegalCandidato] = mapped_column(
        SQLEnum(BaseLegalCandidato, native_enum=False, length=30),
        nullable=False,
        default=BaseLegalCandidato.procedimento_preliminar,
    )
    consentimento_banco_talentos_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    retencao_ate:     Mapped[date]       = mapped_column(Date, nullable=False, default=_retencao_padrao)
    anonimizado_em:   Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    decisoes: Mapped[list[DecisaoCandidato]] = relationship(
        back_populates="candidato", order_by="DecisaoCandidato.id"
    )


class DecisaoCandidato(Rastreavel, Base):
    """
    Decisão humana registrada (A-16; LGPD art. 20; lgpd/02 OT-13). O ranking é só sugestão:
    `score_no_momento` guarda o que o sistema sugeriu, `decisao` o que a pessoa decidiu e
    `criado_por_id` (Rastreavel) quem decidiu. `revisao_de_id` liga a revisão a pedido do titular
    à decisão revista. A justificativa (texto livre) é apagada na anonimização (lgpd/05 §4).
    """
    __tablename__ = "decisoes_candidato"

    id:               Mapped[int]            = mapped_column(Integer, primary_key=True)
    candidato_id:     Mapped[int]            = mapped_column(ForeignKey("candidatos.id"), nullable=False, index=True)
    vaga_id:          Mapped[int]            = mapped_column(ForeignKey("vagas.id"), nullable=False, index=True)
    decisao:          Mapped[DecisaoSelecao] = mapped_column(SQLEnum(DecisaoSelecao, native_enum=False, length=20), nullable=False)
    score_no_momento: Mapped[float]          = mapped_column(Float, nullable=False)
    justificativa:    Mapped[str | None]     = mapped_column(Text, nullable=True)
    revisao_de_id:    Mapped[int | None]     = mapped_column(ForeignKey("decisoes_candidato.id"), nullable=True)

    candidato: Mapped[Candidato] = relationship(back_populates="decisoes")
