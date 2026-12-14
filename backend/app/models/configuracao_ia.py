"""Model da configuração de IA do usuário (provedor próprio, chave cifrada)."""

import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, DataHoraColumn, IntEnumColumn, agora_utc
from app.models.enums import TipoProvedorIA


class ConfiguracaoIA(Base):
    """Uma configuração de IA por usuário. A chave nunca é guardada em texto puro."""

    __tablename__ = "ConfiguracoesIA"

    atualizado_em: Mapped[datetime] = mapped_column(
        "AtualizadoEm", DataHoraColumn, default=agora_utc, onupdate=agora_utc
    )
    # Token Fernet da chave de API (ver app.ia.criptografia).
    chave_criptografada: Mapped[str] = mapped_column("ChaveCriptografada", Text)
    # Últimos 4 caracteres da chave, só para o usuário reconhecê-la na tela.
    chave_final4: Mapped[str] = mapped_column("ChaveFinal4", String(4))
    consentimento_em: Mapped[datetime] = mapped_column(
        "ConsentimentoEm", DataHoraColumn, default=agora_utc
    )
    criado_em: Mapped[datetime] = mapped_column("CriadoEm", DataHoraColumn, default=agora_utc)
    # Só preenchido no provedor genérico (endereço HTTPS informado pelo usuário).
    endereco_base: Mapped[str | None] = mapped_column("EnderecoBase", String(2000))
    id: Mapped[uuid.UUID] = mapped_column("Id", Uuid, primary_key=True, default=uuid.uuid4)
    modelo: Mapped[str] = mapped_column("Modelo", String(200))
    provedor: Mapped[TipoProvedorIA] = mapped_column("Provedor", IntEnumColumn(TipoProvedorIA))
    usuario_id: Mapped[uuid.UUID] = mapped_column(
        "UsuarioId", Uuid, ForeignKey("Usuarios.Id", ondelete="CASCADE"), unique=True
    )
