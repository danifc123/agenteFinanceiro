"""Model de categoria. Categorias do sistema têm usuario_id nulo; as demais são do usuário."""

import uuid

from sqlalchemy import ForeignKey, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, IntEnumColumn
from app.models.enums import TipoCategoria


class Categoria(Base):
    __tablename__ = "Categorias"

    id: Mapped[uuid.UUID] = mapped_column("Id", Uuid, primary_key=True, default=uuid.uuid4)
    nome: Mapped[str] = mapped_column("Nome", String(100))
    tipo: Mapped[TipoCategoria] = mapped_column("Tipo", IntEnumColumn(TipoCategoria))
    usuario_id: Mapped[uuid.UUID | None] = mapped_column(
        "UsuarioId", Uuid, ForeignKey("Usuarios.Id", ondelete="CASCADE"), index=True
    )
