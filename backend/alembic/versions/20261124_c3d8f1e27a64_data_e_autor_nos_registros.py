"""data e autor nos registros (achado A-04, passo aud-1)

Revision ID: c3d8f1e27a64
Revises: b7e4c2a91d05
Create Date: 2026-11-24

"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "c3d8f1e27a64"
down_revision: Union[str, None] = "b7e4c2a91d05"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TABELAS = ("usuarios", "obras", "fornecedores", "historico_entregas", "pedidos", "vagas", "candidatos")


def _recriar() -> str:
    return "always" if op.get_bind().dialect.name == "sqlite" else "auto"


def upgrade() -> None:
    for tabela in TABELAS:
        with op.batch_alter_table(tabela, recreate=_recriar()) as batch:
            batch.add_column(sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))
            batch.add_column(sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))
            batch.add_column(sa.Column("criado_por_id", sa.Integer(), nullable=True))
            batch.add_column(sa.Column("atualizado_por_id", sa.Integer(), nullable=True))
            batch.create_foreign_key(f"fk_{tabela}_criado_por_id", "usuarios", ["criado_por_id"], ["id"])
            batch.create_foreign_key(f"fk_{tabela}_atualizado_por_id", "usuarios", ["atualizado_por_id"], ["id"])


def downgrade() -> None:
    for tabela in reversed(TABELAS):
        with op.batch_alter_table(tabela, recreate=_recriar()) as batch:
            batch.drop_constraint(f"fk_{tabela}_atualizado_por_id", type_="foreignkey")
            batch.drop_constraint(f"fk_{tabela}_criado_por_id", type_="foreignkey")
            batch.drop_column("atualizado_por_id")
            batch.drop_column("criado_por_id")
            batch.drop_column("atualizado_em")
            batch.drop_column("criado_em")
