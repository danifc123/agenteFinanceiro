"""Model de uma mensagem do chat com o assistente (uma conversa contínua por usuário)."""

import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, DataHoraColumn, IntEnumColumn, agora_utc
from app.models.enums import PapelChat


class MensagemChat(Base):
    """Pergunta do usuário ou resposta do assistente. Apagada após 12 meses (retenção)."""

    __tablename__ = "MensagensChat"

    conteudo: Mapped[str] = mapped_column("Conteudo", Text)
    criado_em: Mapped[datetime] = mapped_column(
        "CriadoEm", DataHoraColumn, default=agora_utc, index=True
    )
    id: Mapped[uuid.UUID] = mapped_column("Id", Uuid, primary_key=True, default=uuid.uuid4)
    papel: Mapped[PapelChat] = mapped_column("Papel", IntEnumColumn(PapelChat))
    usuario_id: Mapped[uuid.UUID] = mapped_column(
        "UsuarioId", Uuid, ForeignKey("Usuarios.Id", ondelete="CASCADE"), index=True
    )
