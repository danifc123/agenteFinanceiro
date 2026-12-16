"""Gravação em lote dos lançamentos importados."""

from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.lancamento import Lancamento


class ImportacaoRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def inserir_todos(self, lancamentos: Sequence[Lancamento]) -> None:
        """Insere receitas e despesas em uma única transação: ou entram todas, ou nenhuma."""
        self._session.add_all(lancamentos)
        await self._session.commit()
