"""comentário da avaliação: obrigatório para "Regular" e "Ruim"

Revision ID: b3d5f7a9c1e2
Revises: a8d0f2b4c6e7
Create Date: 2026-12-02 15:00:00
"""
import sqlalchemy as sa
from alembic import op

revision = "b3d5f7a9c1e2"
down_revision = "a8d0f2b4c6e7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("chamados") as t:
        t.add_column(sa.Column("avaliacao_comentario", sa.Text(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("chamados") as t:
        t.drop_column("avaliacao_comentario")
