from __future__ import annotations
from datetime import date
from enum import Enum

from sqlalchemy import Date, Float, ForeignKey, Integer, String, Text
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..database import Base
from .rastreio import Rastreavel  # data e autor (A-04)
from .core import Obra, Prioridade


class StatusPedido(str, Enum):
    pendente = "pendente"
    entregue = "entregue"
    atrasado = "atrasado"


class NivelAlerta(str, Enum):
    vermelho = "vermelho"
    amarelo  = "amarelo"
    verde    = "verde"


class Fornecedor(Rastreavel, Base):
    __tablename__ = "fornecedores"
    # recalculadas por services/logistico_ml.py (não contam como alteração de pessoa — A-04)
    __colunas_derivadas__ = frozenset({"media_atraso_dias", "desvio_atraso_dias", "taxa_atraso", "total_pedidos"})


    id:                 Mapped[int]        = mapped_column(Integer, primary_key=True, index=True)
    nome:               Mapped[str]        = mapped_column(String(160), nullable=False)
    contato:            Mapped[str]        = mapped_column(String(180), nullable=False)
    media_atraso_dias:  Mapped[float]      = mapped_column(Float, default=0.0)
    taxa_atraso:        Mapped[float]      = mapped_column(Float, default=0.0)
    total_pedidos:      Mapped[int]        = mapped_column(Integer, default=0)
    desvio_atraso_dias: Mapped[float]      = mapped_column(Float, default=0.0)
    observacao:         Mapped[str | None] = mapped_column(Text, nullable=True)

    # ── Relacionamentos ────────────────────────────────────────────────────
    historicos: Mapped[list[HistoricoEntrega]] = relationship(
        "HistoricoEntrega", back_populates="fornecedor"
    )
    
    pedidos: Mapped[list[Pedido]] = relationship(
        "Pedido", back_populates="fornecedor"
    )


class HistoricoEntrega(Rastreavel, Base):
    __tablename__ = "historico_entregas"

    id:             Mapped[int]  = mapped_column(Integer, primary_key=True, index=True)
    fornecedor_id:  Mapped[int]  = mapped_column(ForeignKey("fornecedores.id"), nullable=False)
    dias_atraso:    Mapped[int]  = mapped_column(Integer, nullable=False)
    tipo_insumo:    Mapped[str]  = mapped_column(String(100), nullable=False)
    mes_referencia: Mapped[date] = mapped_column(Date, nullable=False)

    fornecedor: Mapped[Fornecedor] = relationship("Fornecedor", back_populates="historicos")


class Pedido(Rastreavel, Base):
    __tablename__ = "pedidos"
    # recalculadas por services/logistico_ml.py (não contam como alteração de pessoa — A-04)
    __colunas_derivadas__ = frozenset({"prob_atraso", "nivel_alerta", "texto_alerta"})


    id:                Mapped[int]          = mapped_column(Integer, primary_key=True, index=True)
    data_pedido:       Mapped[date]         = mapped_column(Date, nullable=False)
    data_prevista:     Mapped[date]         = mapped_column(Date, nullable=False)
    data_real_entrega: Mapped[date | None]  = mapped_column(Date, nullable=True)
    tipo_insumo:       Mapped[str]          = mapped_column(String(100), nullable=False)
    fornecedor_id:     Mapped[int]          = mapped_column(ForeignKey("fornecedores.id"), nullable=False)
    obra_id:           Mapped[int]          = mapped_column(ForeignKey("obras.id"), nullable=False)
    prioridade:        Mapped[Prioridade]   = mapped_column(SQLEnum(Prioridade), default=Prioridade.media)
    status:            Mapped[StatusPedido] = mapped_column(SQLEnum(StatusPedido), default=StatusPedido.pendente)
    observacao:        Mapped[str | None]   = mapped_column(Text, nullable=True)
    prob_atraso:       Mapped[float]        = mapped_column(Float, default=0.0)
    nivel_alerta:      Mapped[NivelAlerta]  = mapped_column(SQLEnum(NivelAlerta), default=NivelAlerta.verde)
    texto_alerta:      Mapped[str]          = mapped_column(String(255), default="")

    # ── Relacionamentos ────────────────────────────────────────────────────
    obra: Mapped[Obra] = relationship("Obra", back_populates="pedidos")

    
    fornecedor: Mapped[Fornecedor] = relationship("Fornecedor", back_populates="pedidos")