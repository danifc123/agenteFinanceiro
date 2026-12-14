"""add mensagens chat

Revision ID: c4d7a2e8f9b1
Revises: b8e2f6a1c3d5
Create Date: 2026-12-14 15:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'c4d7a2e8f9b1'
down_revision: str | Sequence[str] | None = 'b8e2f6a1c3d5'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('MensagensChat',
    sa.Column('Conteudo', sa.Text(), nullable=False),
    sa.Column('CriadoEm', sa.DateTime(timezone=True), nullable=False),
    sa.Column('Id', sa.Uuid(), nullable=False),
    sa.Column('Papel', sa.Integer(), nullable=False),
    sa.Column('UsuarioId', sa.Uuid(), nullable=False),
    sa.ForeignKeyConstraint(['UsuarioId'], ['Usuarios.Id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('Id')
    )
    op.create_index(op.f('ix_MensagensChat_CriadoEm'), 'MensagensChat', ['CriadoEm'], unique=False)
    op.create_index(op.f('ix_MensagensChat_UsuarioId'), 'MensagensChat', ['UsuarioId'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_MensagensChat_UsuarioId'), table_name='MensagensChat')
    op.drop_index(op.f('ix_MensagensChat_CriadoEm'), table_name='MensagensChat')
    op.drop_table('MensagensChat')
