"""guias ITIL e governança (Preventivas → ITIL)

Revision ID: e6a8c0d2f4b5
Revises: d5f7b9c1e3a4
Create Date: 2026-12-08 09:00:00
"""
import sqlalchemy as sa
from alembic import op

revision = "e6a8c0d2f4b5"
down_revision = "d5f7b9c1e3a4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "guias_itil",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("titulo", sa.String(150), nullable=False),
        sa.Column("categoria", sa.String(40), nullable=False),
        sa.Column("resumo", sa.String(300)),
        sa.Column("conteudo", sa.Text()),
        sa.Column("nome", sa.String(255)),
        sa.Column("tipo", sa.String(100)),
        sa.Column("tamanho", sa.Integer()),
        sa.Column("arquivo", sa.String(100), unique=True),
        sa.Column("autor_id", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="SET NULL")),
        sa.Column("criado_em", sa.DateTime(), nullable=False),
        sa.Column("atualizado_em", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_guias_itil_categoria", "guias_itil", ["categoria"])


def downgrade() -> None:
    op.drop_index("ix_guias_itil_categoria", table_name="guias_itil")
    op.drop_table("guias_itil")
