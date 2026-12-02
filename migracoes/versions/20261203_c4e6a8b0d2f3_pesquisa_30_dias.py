"""pesquisa de satisfação: aberta por 30 dias (antes, 7); a que estiver aberta é prorrogada

Revision ID: c4e6a8b0d2f3
Revises: b3d5f7a9c1e2
Create Date: 2026-12-03 09:00:00
"""
from datetime import date, timedelta

import sqlalchemy as sa
from alembic import op

revision = "c4e6a8b0d2f3"
down_revision = "b3d5f7a9c1e2"
branch_labels = None
depends_on = None

pesquisas = sa.table("pesquisas", sa.column("id", sa.Integer), sa.column("aberta_em", sa.DateTime),
                     sa.column("encerra_em", sa.Date), sa.column("encerrada_em", sa.DateTime))


def upgrade() -> None:
    conn = op.get_bind()
    abertas = conn.execute(sa.select(pesquisas.c.id, pesquisas.c.aberta_em).where(
        pesquisas.c.encerrada_em.is_(None), pesquisas.c.encerra_em >= date.today())).all()
    for id_, aberta_em in abertas:
        conn.execute(pesquisas.update().where(pesquisas.c.id == id_)
                     .values(encerra_em=aberta_em.date() + timedelta(days=29)))


def downgrade() -> None:
    pass        # o prazo prorrogado fica como está
