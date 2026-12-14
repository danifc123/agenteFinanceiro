"""Acesso a dados da meta de aposentadoria."""

import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import ErroNegocio
from app.models import MetaAposentadoria


class MetaRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def atualizar(self, meta: MetaAposentadoria) -> None:
        """Persiste as alterações de uma meta já carregada."""
        await self._session.commit()

    async def excluir(self, meta: MetaAposentadoria) -> None:
        await self._session.delete(meta)
        await self._session.commit()

    async def inserir(self, meta: MetaAposentadoria) -> MetaAposentadoria:
        """Insere a meta. A unicidade por usuário é garantida também pelo banco."""
        self._session.add(meta)
        try:
            await self._session.commit()
        except IntegrityError:
            await self._session.rollback()
            raise ErroNegocio("Já existe uma meta; só é permitida uma meta por usuário.") from None
        return meta

    async def obter_por_usuario(self, usuario_id: uuid.UUID) -> MetaAposentadoria | None:
        """Busca a meta do usuário (nunca de outro)."""
        return await self._session.scalar(
            select(MetaAposentadoria).where(MetaAposentadoria.usuario_id == usuario_id)
        )
