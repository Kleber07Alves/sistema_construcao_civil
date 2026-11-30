"""trilha de auditoria (achado A-04, passo aud-2)

Revision ID: d5a2e9b04c17
Revises: c3d8f1e27a64
Create Date: 2026-11-24

"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "d5a2e9b04c17"
down_revision: Union[str, None] = "c3d8f1e27a64"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "audit_log",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("ocorrido_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("usuario_id", sa.Integer(), nullable=True),
        sa.Column("acao", sa.String(length=20), nullable=False),
        sa.Column("entidade", sa.String(length=40), nullable=False),
        sa.Column("registro_id", sa.Integer(), nullable=True),
        sa.Column("campos", sa.Text(), nullable=True),
        sa.Column("ip", sa.String(length=45), nullable=True),
        sa.ForeignKeyConstraint(["usuario_id"], ["usuarios.id"], name="fk_audit_log_usuario_id"),
    )
    op.create_index("ix_audit_log_ocorrido_em", "audit_log", ["ocorrido_em"])
    op.create_index("ix_audit_log_usuario_id", "audit_log", ["usuario_id"])
    op.create_index("ix_audit_log_entidade_registro", "audit_log", ["entidade", "registro_id"])


def downgrade() -> None:
    op.drop_index("ix_audit_log_entidade_registro", table_name="audit_log")
    op.drop_index("ix_audit_log_usuario_id", table_name="audit_log")
    op.drop_index("ix_audit_log_ocorrido_em", table_name="audit_log")
    op.drop_table("audit_log")
