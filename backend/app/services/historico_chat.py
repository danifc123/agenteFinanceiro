"""Consulta e remoção do histórico do chat do próprio usuário."""

import uuid
from collections.abc import Sequence

from app.models import MensagemChat
from app.repositories.mensagem_chat import MensagemChatRepository

LIMITE_PADRAO = 200
LIMITE_MAXIMO = 500


class HistoricoChatService:
    def __init__(self, repo: MensagemChatRepository) -> None:
        self._repo = repo

    async def apagar(self, usuario_id: uuid.UUID) -> None:
        """Apaga todo o histórico do usuário (idempotente)."""
        await self._repo.apagar_do_usuario(usuario_id)

    async def listar(self, usuario_id: uuid.UUID, limite: int) -> Sequence[MensagemChat]:
        """As `limite` mensagens mais recentes do usuário, da mais antiga para a mais nova."""
        return await self._repo.ultimas(usuario_id, limite)
