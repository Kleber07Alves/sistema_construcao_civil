"""
rastreio.py — Data e autor em cada registro (achado A-04, passo aud-1).

`Rastreavel` acrescenta `criado_em`, `atualizado_em`, `criado_por_id` e `atualizado_por_id`.
O autor vem da sessão da requisição: `usuario_atual` (auth.py) grava o id em
`db.info["usuario_id"]` e o listener `before_flush` abaixo preenche os campos. Os routers
não precisam fazer nada. Sessões sem usuário (seed, jobs, CLI) gravam autor nulo.

O log de eventos (exclusões, login, campos alterados) é do passo aud-2.
"""
from __future__ import annotations

from datetime import datetime, timezone

from typing import ClassVar

from sqlalchemy import DateTime, ForeignKey, Integer, event, func, inspect
from sqlalchemy.orm import Mapped, Session, declared_attr, mapped_column

CHAVE_USUARIO = "usuario_id"


def _agora() -> datetime:
    return datetime.now(timezone.utc)


class Rastreavel:
    """
    Mixin de data e autor. FK sem ondelete: usuários só são desativados, nunca apagados.

    `__colunas_derivadas__`: colunas que o sistema recalcula sozinho (ex.: risco do pedido em
    recalcular_alertas). Se só elas mudaram, não é uma alteração de pessoa: autor e data ficam.
    """

    __colunas_derivadas__: ClassVar[frozenset[str]] = frozenset()

    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_agora, server_default=func.now()
    )
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_agora, server_default=func.now()
    )

    @declared_attr
    def criado_por_id(cls) -> Mapped[int | None]:
        return mapped_column(Integer, ForeignKey("usuarios.id"), nullable=True)

    @declared_attr
    def atualizado_por_id(cls) -> Mapped[int | None]:
        return mapped_column(Integer, ForeignKey("usuarios.id"), nullable=True)


@event.listens_for(Session, "before_flush")
def _preencher_rastreio(session: Session, _flush_context, _instances) -> None:
    usuario_id = session.info.get(CHAVE_USUARIO)
    agora = _agora()
    for obj in session.new:
        if isinstance(obj, Rastreavel):
            # mesmo instante nas duas: "nunca alterado" = criado_em == atualizado_em
            obj.criado_em = obj.criado_em or agora
            obj.atualizado_em = obj.atualizado_em or obj.criado_em
            if obj.criado_por_id is None:
                obj.criado_por_id = usuario_id
            if obj.atualizado_por_id is None:
                obj.atualizado_por_id = usuario_id
    for obj in session.dirty:
        # is_modified: objetos só "tocados" (sem mudança de coluna) não contam como alteração.
        if isinstance(obj, Rastreavel) and _alteracao_de_pessoa(obj):
            obj.atualizado_em = agora
            obj.atualizado_por_id = usuario_id


def _alteracao_de_pessoa(obj: Rastreavel) -> bool:
    """Alguma coluna mudou fora das derivadas? (objetos só "tocados" não contam)."""
    estado = inspect(obj)
    mudaram = {a.key for a in estado.attrs if a.history.has_changes()}
    return bool(mudaram - obj.__colunas_derivadas__ - {"atualizado_em", "atualizado_por_id"})
