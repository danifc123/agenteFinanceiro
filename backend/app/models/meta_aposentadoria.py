"""Model da meta de aposentadoria do usuário."""

import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, ForeignKey, Integer, Numeric, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, DataHoraColumn, agora_utc


class MetaAposentadoria(Base):
    """Uma meta por usuário. A idade atual não é guardada: é calculada da data de nascimento."""

    __tablename__ = "MetasAposentadoria"

    atualizado_em: Mapped[datetime] = mapped_column(
        "AtualizadoEm", DataHoraColumn, default=agora_utc, onupdate=agora_utc
    )
    data_nascimento: Mapped[date] = mapped_column("DataNascimento", Date)
    id: Mapped[uuid.UUID] = mapped_column("Id", Uuid, primary_key=True, default=uuid.uuid4)
    idade_desejada: Mapped[int] = mapped_column("IdadeDesejada", Integer)
    # Renda mensal desejada na aposentadoria, em reais.
    renda_mensal_desejada: Mapped[Decimal] = mapped_column("RendaMensalDesejada", Numeric(18, 2))
    usuario_id: Mapped[uuid.UUID] = mapped_column(
        "UsuarioId", Uuid, ForeignKey("Usuarios.Id", ondelete="CASCADE"), unique=True
    )
