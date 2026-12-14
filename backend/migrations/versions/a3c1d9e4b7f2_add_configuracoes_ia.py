"""add configuracoes ia

Revision ID: a3c1d9e4b7f2
Revises: e7257719262e
Create Date: 2026-12-14 12:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

import app.models.base
from app.models.enums import TipoProvedorIA

# revision identifiers, used by Alembic.
revision: str = 'a3c1d9e4b7f2'
down_revision: str | Sequence[str] | None = 'e7257719262e'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('ConfiguracoesIA',
    sa.Column('AtualizadoEm', sa.DateTime(timezone=True), nullable=False),
    sa.Column('ChaveCriptografada', sa.Text(), nullable=False),
    sa.Column('ChaveFinal4', sa.String(length=4), nullable=False),
    sa.Column('ConsentimentoEm', sa.DateTime(timezone=True), nullable=False),
    sa.Column('CriadoEm', sa.DateTime(timezone=True), nullable=False),
    sa.Column('EnderecoBase', sa.String(length=2000), nullable=True),
    sa.Column('Id', sa.Uuid(), nullable=False),
    sa.Column('Modelo', sa.String(length=200), nullable=False),
    sa.Column('Provedor', app.models.base.IntEnumColumn(TipoProvedorIA), nullable=False),
    sa.Column('UsuarioId', sa.Uuid(), nullable=False),
    sa.ForeignKeyConstraint(['UsuarioId'], ['Usuarios.Id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('Id'),
    sa.UniqueConstraint('UsuarioId')
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('ConfiguracoesIA')
