"""telas liberadas por usuário (Documentos, Preventivas, Diagramas, Inventário)

Cada conta começa com o que já via: supervisor → Documentos; quem atende a T.I → Preventivas e
Diagramas. Inventário era só do administrador, que continua vendo tudo.

Revision ID: d5f7b9c1e3a4
Revises: c4e6a8b0d2f3
Create Date: 2026-12-04 09:00:00
"""
import sqlalchemy as sa
from alembic import op

revision = "d5f7b9c1e3a4"
down_revision = "c4e6a8b0d2f3"
branch_labels = None
depends_on = None

usuarios = sa.table("usuarios", sa.column("id", sa.Integer), sa.column("papel", sa.String),
                    sa.column("setor", sa.String), sa.column("atende", sa.Boolean), sa.column("telas", sa.String))


def upgrade() -> None:
    with op.batch_alter_table("usuarios") as batch:
        batch.add_column(sa.Column("telas", sa.String(200), nullable=False, server_default=""))
    conn = op.get_bind()
    for id_, papel, setor, atende in conn.execute(
            sa.select(usuarios.c.id, usuarios.c.papel, usuarios.c.setor, usuarios.c.atende)).all():
        telas = []
        if papel == "supervisor":
            telas.append("documentos")
        if atende and setor == "T.I":
            telas += ["preventivas", "diagramas"]
        if telas:
            conn.execute(usuarios.update().where(usuarios.c.id == id_).values(telas=",".join(telas)))


def downgrade() -> None:
    with op.batch_alter_table("usuarios") as batch:
        batch.drop_column("telas")
