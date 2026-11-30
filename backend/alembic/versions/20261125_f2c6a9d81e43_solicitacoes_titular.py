"""solicitações do titular (achado A-19, passo priv-8)

Revision ID: f2c6a9d81e43
Revises: e8b1f4c2d730
Create Date: 2026-11-25

"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "f2c6a9d81e43"
down_revision: Union[str, None] = "e8b1f4c2d730"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "solicitacoes_titular",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("protocolo", sa.String(length=20), nullable=True),
        sa.Column("nome", sa.String(length=160), nullable=False),
        sa.Column("email", sa.String(length=180), nullable=False),
        sa.Column("relacao", sa.String(length=20), nullable=False),
        sa.Column("tipo", sa.String(length=30), nullable=False),
        sa.Column("mensagem", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("prazo_resposta", sa.Date(), nullable=False),
        sa.Column("resposta", sa.Text(), nullable=True),
        sa.Column("encerrada_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("criado_por_id", sa.Integer(), nullable=True),
        sa.Column("atualizado_por_id", sa.Integer(), nullable=True),
        sa.UniqueConstraint("protocolo", name="uq_solicitacoes_titular_protocolo"),
        sa.ForeignKeyConstraint(["criado_por_id"], ["usuarios.id"], name="fk_solicitacoes_titular_criado_por_id"),
        sa.ForeignKeyConstraint(["atualizado_por_id"], ["usuarios.id"], name="fk_solicitacoes_titular_atualizado_por_id"),
    )
    op.create_index("ix_solicitacoes_titular_status_prazo", "solicitacoes_titular", ["status", "prazo_resposta"])


def downgrade() -> None:
    op.drop_index("ix_solicitacoes_titular_status_prazo", table_name="solicitacoes_titular")
    op.drop_table("solicitacoes_titular")
