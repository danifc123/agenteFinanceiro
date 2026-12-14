"""Acesso a dados das mensagens do chat. Toda consulta é restrita ao dono (usuario_id)."""

import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import MensagemChat
from app.models.base import agora_utc
from app.models.enums import PapelChat


class MensagemChatRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def adicionar_par(self, usuario_id: uuid.UUID, pergunta: str, resposta: str) -> None:
        """Grava pergunta e resposta na mesma transação (nunca uma sem a outra).

        Os dois usam o mesmo instante; a ordem dentro do par vem do papel (usuário antes).
        """
        agora = agora_utc()
        self._session.add_all(
            [
                MensagemChat(
                    usuario_id=usuario_id,
                    papel=PapelChat.Usuario,
                    conteudo=pergunta,
                    criado_em=agora,
                ),
                MensagemChat(
                    usuario_id=usuario_id,
                    papel=PapelChat.Assistente,
                    conteudo=resposta,
                    criado_em=agora,
                ),
            ]
        )
        await self._session.commit()

    async def ultimas(self, usuario_id: uuid.UUID, limite: int) -> Sequence[MensagemChat]:
        """As `limite` mensagens mais recentes do usuário, em ordem cronológica."""
        consulta = (
            select(MensagemChat)
            .where(MensagemChat.usuario_id == usuario_id)
            .order_by(MensagemChat.criado_em.desc(), MensagemChat.papel.desc())
            .limit(limite)
        )
        recentes = (await self._session.scalars(consulta)).all()
        return list(reversed(recentes))

    async def apagar_anteriores_a(self, instante: datetime) -> int:
        """Apaga, de todos os usuários, as mensagens criadas antes de `instante` (retenção)."""
        resultado = await self._session.execute(
            delete(MensagemChat).where(MensagemChat.criado_em < instante)
        )
        await self._session.commit()
        return resultado.rowcount or 0

    async def apagar_do_usuario(self, usuario_id: uuid.UUID) -> int:
        """Apaga todo o histórico do usuário; devolve quantas mensagens saíram."""
        resultado = await self._session.execute(
            delete(MensagemChat).where(MensagemChat.usuario_id == usuario_id)
        )
        await self._session.commit()
        return resultado.rowcount or 0
