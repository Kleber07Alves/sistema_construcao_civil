"""base legal e retenção de candidatos (achado A-18, passo priv-4)

Revision ID: b7e4c2a91d05
Revises: adc70d0a3759
Create Date: 2026-11-24

"""
from __future__ import annotations

import calendar
from datetime import date, datetime, timedelta, timezone
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "b7e4c2a91d05"
down_revision: Union[str, None] = "adc70d0a3759"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_PRAZO_MESES = 6


def _somar_meses(data: date, meses: int) -> date:
    indice = data.month - 1 + meses
    ano, mes = data.year + indice // 12, indice % 12 + 1
    return date(ano, mes, min(data.day, calendar.monthrange(ano, mes)[1]))


def upgrade() -> None:
    op.add_column("candidatos", sa.Column("coletado_em", sa.Date(), nullable=True))
    op.add_column("candidatos", sa.Column("base_legal", sa.String(length=30), nullable=True))
    op.add_column(
        "candidatos",
        sa.Column("consentimento_banco_talentos_em", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column("candidatos", sa.Column("retencao_ate", sa.Date(), nullable=True))
    op.add_column("candidatos", sa.Column("anonimizado_em", sa.DateTime(timezone=True), nullable=True))

    hoje = datetime.now(timezone(timedelta(hours=-3))).date()  # data de Brasília, como o app
    candidatos = sa.table(
        "candidatos",
        sa.column("coletado_em", sa.Date()),
        sa.column("base_legal", sa.String()),
        sa.column("retencao_ate", sa.Date()),
    )
    op.get_bind().execute(
        candidatos.update()
        .where(candidatos.c.coletado_em.is_(None))
        .values(
            coletado_em=hoje,
            base_legal="procedimento_preliminar",
            retencao_ate=_somar_meses(hoje, _PRAZO_MESES),
        )
    )

    # batch: o SQLite não altera NOT NULL com ALTER COLUMN (recria a tabela); no Postgres vira ALTER simples.
    with op.batch_alter_table("candidatos") as batch:
        batch.alter_column("coletado_em", existing_type=sa.Date(), nullable=False)
        batch.alter_column("base_legal", existing_type=sa.String(length=30), nullable=False)
        batch.alter_column("retencao_ate", existing_type=sa.Date(), nullable=False)


def downgrade() -> None:
    with op.batch_alter_table("candidatos") as batch:
        batch.drop_column("anonimizado_em")
        batch.drop_column("retencao_ate")
        batch.drop_column("consentimento_banco_talentos_em")
        batch.drop_column("base_legal")
        batch.drop_column("coletado_em")
