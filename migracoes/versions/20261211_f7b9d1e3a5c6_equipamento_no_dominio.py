"""inventário: marca se o computador já está no domínio

Revision ID: f7b9d1e3a5c6
Revises: e6a8c0d2f4b5
Create Date: 2026-12-11 09:00:00
"""
import sqlalchemy as sa
from alembic import op

revision = "f7b9d1e3a5c6"
down_revision = "e6a8c0d2f4b5"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("equipamentos") as batch:
        batch.add_column(sa.Column("no_dominio", sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade() -> None:
    with op.batch_alter_table("equipamentos") as batch:
        batch.drop_column("no_dominio")
