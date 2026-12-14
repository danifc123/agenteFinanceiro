"""Acesso a dados da configuração de IA."""

import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import ErroNegocio
from app.models import ConfiguracaoIA


class ConfiguracaoIARepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def atualizar(self, configuracao: ConfiguracaoIA) -> None:
        """Persiste as alterações de uma configuração já carregada."""
        await self._session.commit()

    async def excluir(self, configuracao: ConfiguracaoIA) -> None:
        """Apaga a linha, e com ela a chave cifrada."""
        await self._session.delete(configuracao)
        await self._session.commit()

    async def inserir(self, configuracao: ConfiguracaoIA) -> ConfiguracaoIA:
        """Insere a configuração. A unicidade por usuário é garantida também pelo banco."""
        self._session.add(configuracao)
        try:
            await self._session.commit()
        except IntegrityError:
            await self._session.rollback()
            raise ErroNegocio(
                "Já existe uma configuração de IA; só é permitida uma configuração por usuário."
            ) from None
        return configuracao

    async def obter_por_usuario(self, usuario_id: uuid.UUID) -> ConfiguracaoIA | None:
        """Busca a configuração do usuário (nunca de outro)."""
        return await self._session.scalar(
            select(ConfiguracaoIA).where(ConfiguracaoIA.usuario_id == usuario_id)
        )
