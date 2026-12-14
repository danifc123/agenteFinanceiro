"""add metas aposentadoria

Revision ID: b8e2f6a1c3d5
Revises: a3c1d9e4b7f2
Create Date: 2026-12-14 14:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'b8e2f6a1c3d5'
down_revision: str | Sequence[str] | None = 'a3c1d9e4b7f2'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('MetasAposentadoria',
    sa.Column('AtualizadoEm', sa.DateTime(timezone=True), nullable=False),
    sa.Column('DataNascimento', sa.Date(), nullable=False),
    sa.Column('Id', sa.Uuid(), nullable=False),
    sa.Column('IdadeDesejada', sa.Integer(), nullable=False),
    sa.Column('RendaMensalDesejada', sa.Numeric(precision=18, scale=2), nullable=False),
    sa.Column('UsuarioId', sa.Uuid(), nullable=False),
    sa.ForeignKeyConstraint(['UsuarioId'], ['Usuarios.Id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('Id'),
    sa.UniqueConstraint('UsuarioId')
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('MetasAposentadoria')
