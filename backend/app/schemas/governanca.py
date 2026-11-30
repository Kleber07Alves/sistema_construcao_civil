"""Schemas do painel de governança (passo svc-4; docs/governanca/02-bsc.md §7)."""
from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel

# `acompanhamento`: extensão do §7 para indicadores sem meta numérica (P-02, P-04, T-04).
Situacao = Literal["na_meta", "fora_da_meta", "sem_dados", "acompanhamento"]


class Periodo(BaseModel):
    inicio: date
    fim:    date


class Indicador(BaseModel):
    id:          str
    nome:        str
    perspectiva: str
    valor:       float | None          # None quando sem_dados — nunca vira zero
    meta:        str
    unidade:     str
    situacao:    Situacao
    periodo:     Periodo
    detalhe:     dict[str, Any] | None = None


class PainelIndicadores(BaseModel):
    periodo:     Periodo
    gerado_em:   datetime
    indicadores: list[Indicador]


# ─── Trilha de auditoria (aud-4): só leitura, só gestor ─────────────────────────
class EventoAuditoria(BaseModel):
    id:           int
    ocorrido_em:  datetime
    usuario_id:   int | None
    usuario_nome: str | None          # None = evento do sistema (job, falha de login sem conta)
    acao:         str
    entidade:     str
    registro_id:  int | None
    campos:       list[str]           # só nomes de campos; a trilha nunca guarda valores
    ip:           str | None


class PaginaAuditoria(BaseModel):
    total:      int
    pagina:     int
    por_pagina: int
    periodo:    Periodo
    itens:      list[EventoAuditoria]
