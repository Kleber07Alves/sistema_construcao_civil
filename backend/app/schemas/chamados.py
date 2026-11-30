"""Schemas da Central de Serviços (passo svc-1)."""
from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from ..models import PrioridadeChamado, StatusChamado, TipoChamado


class ChamadoCriar(BaseModel):
    titulo:     Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=160)]
    descricao:  Annotated[str, StringConstraints(strip_whitespace=True, min_length=10, max_length=4_000)]
    # `lgpd` só nasce pelo canal do titular (priv-8)
    tipo:       Literal["incidente", "requisicao", "duvida"]
    prioridade: PrioridadeChamado = PrioridadeChamado.media


class ChamadoAtualizar(BaseModel):
    status:         StatusChamado | None = None
    prioridade:     PrioridadeChamado | None = None
    responsavel_id: int | None = None
    solucao:        Annotated[str, StringConstraints(strip_whitespace=True, max_length=4_000)] | None = None


class ChamadoSaida(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id:                     int
    numero:                 str | None = None   # gerado após o flush; nulo só em linha incompleta
    titulo:                 str
    descricao:              str
    tipo:                   TipoChamado
    prioridade:             PrioridadeChamado
    status:                 StatusChamado
    aberto_em:              datetime = Field(validation_alias="criado_em")
    prazo_sla:              datetime
    resolvido_em:           datetime | None = None
    solucao:                str | None = None
    solicitante_id:         int | None = None
    responsavel_id:         int | None = None
    solicitacao_titular_id: int | None = None
    dentro_do_sla:          bool | None = None   # None para cancelado (fora de T-03/T-04)
