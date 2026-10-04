"""Model de usuário do sistema."""

import uuid
from datetime import datetime

from sqlalchemy import Index, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, DataHoraColumn, IntEnumColumn, agora_utc
from app.models.enums import TipoUsuario


class Usuario(Base):
    __tablename__ = "Usuarios"
    __table_args__ = (Index("IX_Usuarios_Email", "Email", unique=True),)

    data_criacao: Mapped[datetime] = mapped_column("DataCriacao", DataHoraColumn, default=agora_utc)
    email: Mapped[str] = mapped_column("Email", String(256))
    id: Mapped[uuid.UUID] = mapped_column("Id", Uuid, primary_key=True, default=uuid.uuid4)
    nome: Mapped[str] = mapped_column("Nome", String(200))
    senha_hash: Mapped[str] = mapped_column("SenhaHash", Text)
    tipo_usuario: Mapped[TipoUsuario] = mapped_column(
        "TipoUsuario", IntEnumColumn(TipoUsuario), default=TipoUsuario.Normal
    )
