"""Acesso a dados de categorias."""

import uuid
from collections.abc import Sequence

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Categoria
from app.models.enums import TipoCategoria


class CategoriaRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def atualizar(self, categoria: Categoria) -> None:
        """Persiste as alterações de uma categoria já carregada."""
        await self._session.commit()

    async def excluir(self, categoria: Categoria) -> None:
        await self._session.delete(categoria)
        await self._session.commit()

    async def inserir(self, categoria: Categoria) -> Categoria:
        """Insere a categoria e a retorna."""
        self._session.add(categoria)
        await self._session.commit()
        return categoria

    async def listar_por_usuario(
        self, usuario_id: uuid.UUID, tipo: TipoCategoria | None = None
    ) -> Sequence[Categoria]:
        """Lista as categorias do usuário, ordenadas por nome, opcionalmente filtradas por tipo."""
        return await self._listar(select(Categoria).where(Categoria.usuario_id == usuario_id), tipo)

    async def listar_sistema(self, tipo: TipoCategoria | None = None) -> Sequence[Categoria]:
        """Lista as categorias padrão do sistema, ordenadas por nome."""
        return await self._listar(select(Categoria).where(Categoria.usuario_id.is_(None)), tipo)

    async def obter_por_id(self, id: uuid.UUID) -> Categoria | None:
        """Busca uma categoria pelo id."""
        return await self._session.get(Categoria, id)

    async def _listar(
        self, consulta: Select[tuple[Categoria]], tipo: TipoCategoria | None
    ) -> Sequence[Categoria]:
        if tipo is not None:
            consulta = consulta.where(Categoria.tipo == tipo)
        resultado = await self._session.scalars(consulta.order_by(Categoria.nome))
        return resultado.all()
