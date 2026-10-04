"""add tipo to lancamento

Revision ID: e7257719262e
Revises: ff6730d876ff
Create Date: 2026-10-03 02:33:40.392711

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

import app.models.base
from app.models.enums import TipoLancamento

# revision identifiers, used by Alembic.
revision: str = 'e7257719262e'
down_revision: str | Sequence[str] | None = 'ff6730d876ff'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        'Despesas', sa.Column('Tipo', app.models.base.IntEnumColumn(TipoLancamento), nullable=True)
    )
    op.add_column(
        'Receitas', sa.Column('Tipo', app.models.base.IntEnumColumn(TipoLancamento), nullable=True)
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('Receitas', 'Tipo')
    op.drop_column('Despesas', 'Tipo')
