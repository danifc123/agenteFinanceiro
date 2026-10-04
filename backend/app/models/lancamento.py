"""Models de lançamento financeiro: receita (entrada) e despesa (saída)."""

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import ForeignKey, Numeric, String, Uuid
from sqlalchemy.orm import Mapped, declared_attr, mapped_column, relationship

from app.models.base import Base, DataHoraColumn, IntEnumColumn, agora_utc
from app.models.categoria import Categoria
from app.models.enums import TipoLancamento


class Lancamento(Base):
    """Estrutura comum de receitas e despesas (tabelas separadas, colunas idênticas)."""

    __abstract__ = True

    categoria_id: Mapped[uuid.UUID | None] = mapped_column(
        "CategoriaId", Uuid, ForeignKey("Categorias.Id", ondelete="SET NULL"), index=True
    )
    data: Mapped[datetime] = mapped_column("Data", DataHoraColumn)
    data_criacao: Mapped[datetime] = mapped_column("DataCriacao", DataHoraColumn, default=agora_utc)
    descricao: Mapped[str] = mapped_column("Descricao", String(500))
    id: Mapped[uuid.UUID] = mapped_column("Id", Uuid, primary_key=True, default=uuid.uuid4)
    # Nulo = lançamento antigo, anterior a este campo (tratado como Variável na camada de serviço).
    tipo: Mapped[TipoLancamento | None] = mapped_column(
        "Tipo", IntEnumColumn(TipoLancamento), nullable=True, default=None
    )
    usuario_id: Mapped[uuid.UUID] = mapped_column(
        "UsuarioId", Uuid, ForeignKey("Usuarios.Id", ondelete="CASCADE"), index=True
    )
    valor: Mapped[Decimal] = mapped_column("Valor", Numeric(18, 2))

    @declared_attr
    def categoria(cls) -> Mapped[Categoria | None]:  # noqa: N805
        return relationship(Categoria, lazy="joined")

    @property
    def categoria_nome(self) -> str | None:
        """Nome da categoria associada, quando houver."""
        return self.categoria.nome if self.categoria else None


class Despesa(Lancamento):
    __tablename__ = "Despesas"


class Receita(Lancamento):
    __tablename__ = "Receitas"
