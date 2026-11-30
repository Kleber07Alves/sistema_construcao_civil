"""central de serviços: chamados (passo svc-1; COBIT DSS02/APO09)

Revision ID: a7d3e5f19b28
Revises: f2c6a9d81e43
Create Date: 2026-11-25

"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "a7d3e5f19b28"
down_revision: Union[str, None] = "f2c6a9d81e43"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "chamados",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("numero", sa.String(length=20), nullable=True),
        sa.Column("titulo", sa.String(length=160), nullable=False),
        sa.Column("descricao", sa.Text(), nullable=False),
        sa.Column("tipo", sa.String(length=20), nullable=False),
        sa.Column("prioridade", sa.String(length=20), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("prazo_sla", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolvido_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("solucao", sa.Text(), nullable=True),
        sa.Column("solicitante_id", sa.Integer(), nullable=True),
        sa.Column("responsavel_id", sa.Integer(), nullable=True),
        sa.Column("solicitacao_titular_id", sa.Integer(), nullable=True),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("criado_por_id", sa.Integer(), nullable=True),
        sa.Column("atualizado_por_id", sa.Integer(), nullable=True),
        sa.UniqueConstraint("numero", name="uq_chamados_numero"),
        sa.UniqueConstraint("solicitacao_titular_id", name="uq_chamados_solicitacao_titular_id"),
        sa.ForeignKeyConstraint(["solicitante_id"], ["usuarios.id"], name="fk_chamados_solicitante_id"),
        sa.ForeignKeyConstraint(["responsavel_id"], ["usuarios.id"], name="fk_chamados_responsavel_id"),
        sa.ForeignKeyConstraint(["solicitacao_titular_id"], ["solicitacoes_titular.id"],
                                name="fk_chamados_solicitacao_titular_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["criado_por_id"], ["usuarios.id"], name="fk_chamados_criado_por_id"),
        sa.ForeignKeyConstraint(["atualizado_por_id"], ["usuarios.id"], name="fk_chamados_atualizado_por_id"),
    )
    op.create_index("ix_chamados_status_prazo", "chamados", ["status", "prazo_sla"])
    op.create_index("ix_chamados_solicitante_id", "chamados", ["solicitante_id"])


def downgrade() -> None:
    op.drop_index("ix_chamados_solicitante_id", table_name="chamados")
    op.drop_index("ix_chamados_status_prazo", table_name="chamados")
    op.drop_table("chamados")
