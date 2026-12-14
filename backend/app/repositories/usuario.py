"""Acesso a dados de usuários."""

import uuid
from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Usuario


class UsuarioRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def atualizar(self, usuario: Usuario) -> None:
        """Persiste as alterações de um usuário já carregado."""
        await self._session.commit()

    async def inserir(self, usuario: Usuario) -> Usuario:
        """Insere o usuário e o retorna."""
        self._session.add(usuario)
        await self._session.commit()
        return usuario

    async def listar_todos(self) -> Sequence[Usuario]:
        """Lista todos os usuários, ordenados por nome."""
        resultado = await self._session.scalars(select(Usuario).order_by(Usuario.nome))
        return resultado.all()

    async def obter_por_email(self, email: str) -> Usuario | None:
        """Busca um usuário pelo e-mail, sem diferenciar maiúsculas (contas antigas as têm)."""
        return await self._session.scalar(
            select(Usuario).where(func.lower(Usuario.email) == email.strip().lower())
        )

    async def obter_por_id(self, id: uuid.UUID) -> Usuario | None:
        """Busca um usuário pelo id."""
        return await self._session.get(Usuario, id)
