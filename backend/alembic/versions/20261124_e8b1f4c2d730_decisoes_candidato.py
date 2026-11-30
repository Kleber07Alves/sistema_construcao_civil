"""decisão humana sobre o candidato (achado A-16, passo priv-7)

Revision ID: e8b1f4c2d730
Revises: d5a2e9b04c17
Create Date: 2026-11-24

"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "e8b1f4c2d730"
down_revision: Union[str, None] = "d5a2e9b04c17"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "decisoes_candidato",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("candidato_id", sa.Integer(), nullable=False),
        sa.Column("vaga_id", sa.Integer(), nullable=False),
        sa.Column("decisao", sa.String(length=20), nullable=False),
        sa.Column("score_no_momento", sa.Float(), nullable=False),
        sa.Column("justificativa", sa.Text(), nullable=True),
        sa.Column("revisao_de_id", sa.Integer(), nullable=True),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("criado_por_id", sa.Integer(), nullable=True),
        sa.Column("atualizado_por_id", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(["candidato_id"], ["candidatos.id"], name="fk_decisoes_candidato_candidato_id"),
        sa.ForeignKeyConstraint(["vaga_id"], ["vagas.id"], name="fk_decisoes_candidato_vaga_id"),
        sa.ForeignKeyConstraint(["revisao_de_id"], ["decisoes_candidato.id"], name="fk_decisoes_candidato_revisao_de_id"),
        sa.ForeignKeyConstraint(["criado_por_id"], ["usuarios.id"], name="fk_decisoes_candidato_criado_por_id"),
        sa.ForeignKeyConstraint(["atualizado_por_id"], ["usuarios.id"], name="fk_decisoes_candidato_atualizado_por_id"),
    )
    op.create_index("ix_decisoes_candidato_candidato_id", "decisoes_candidato", ["candidato_id"])
    op.create_index("ix_decisoes_candidato_vaga_id", "decisoes_candidato", ["vaga_id"])


def downgrade() -> None:
    op.drop_index("ix_decisoes_candidato_vaga_id", table_name="decisoes_candidato")
    op.drop_index("ix_decisoes_candidato_candidato_id", table_name="decisoes_candidato")
    op.drop_table("decisoes_candidato")
