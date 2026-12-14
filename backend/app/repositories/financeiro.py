"""Acesso a dados de lançamentos financeiros (receitas e despesas)."""

import uuid
from collections.abc import Sequence
from datetime import datetime
from decimal import Decimal

from sqlalchemy import extract, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import TipoLancamento
from app.models.lancamento import Lancamento


class LancamentoRepository[T: Lancamento]:
    """Repositório genérico: Receita e Despesa compartilham a mesma estrutura."""

    def __init__(self, session: AsyncSession, modelo: type[T]) -> None:
        self._modelo = modelo
        self._session = session

    async def atualizar(self, lancamento: T) -> None:
        """Persiste as alterações de um lançamento já carregado."""
        await self._session.commit()
        await self._session.refresh(lancamento, ["categoria"])

    async def excluir(self, lancamento: T) -> None:
        await self._session.delete(lancamento)
        await self._session.commit()

    async def inserir(self, lancamento: T) -> T:
        """Insere o lançamento e o retorna já com a categoria carregada."""
        self._session.add(lancamento)
        await self._session.commit()
        await self._session.refresh(lancamento, ["categoria"])
        return lancamento

    async def listar_por_usuario(
        self,
        usuario_id: uuid.UUID,
        data_inicio: datetime | None = None,
        data_fim: datetime | None = None,
        limite: int | None = None,
    ) -> Sequence[T]:
        """Lista os lançamentos do usuário no período (inclusivo), do mais recente ao antigo.

        `limite` corta no banco (usado no chat, para não carregar um histórico inteiro).
        """
        consulta = select(self._modelo).where(self._modelo.usuario_id == usuario_id)
        if data_inicio is not None:
            consulta = consulta.where(self._modelo.data >= data_inicio)
        if data_fim is not None:
            consulta = consulta.where(self._modelo.data <= data_fim)
        consulta = consulta.order_by(self._modelo.data.desc(), self._modelo.id)
        if limite is not None:
            consulta = consulta.limit(limite)
        resultado = await self._session.scalars(consulta)
        return resultado.all()

    @property
    def modelo(self) -> type[T]:
        """Classe do model (Receita ou Despesa) atendida por este repositório."""
        return self._modelo

    async def obter_por_id(self, id: uuid.UUID) -> T | None:
        """Busca um lançamento pelo id (com a categoria)."""
        return await self._session.get(self._modelo, id)

    async def somar_por_mes(
        self, usuario_id: uuid.UUID, desde: datetime, tipo: TipoLancamento | None = None
    ) -> dict[tuple[int, int], Decimal]:
        """Soma os valores por (ano, mês) a partir de `desde`, agregando no banco.

        `tipo=None` soma tudo. Filtrando por `Variavel`, lançamentos antigos sem classificação
        (tipo nulo) contam como variável, que é o caso mais comum.
        """
        ano = extract("year", self._modelo.data)
        mes = extract("month", self._modelo.data)
        consulta = (
            select(ano, mes, func.sum(self._modelo.valor))
            .where(self._modelo.usuario_id == usuario_id, self._modelo.data >= desde)
            .group_by(ano, mes)
        )
        if tipo is TipoLancamento.Variavel:
            consulta = consulta.where(
                (self._modelo.tipo == tipo) | (self._modelo.tipo.is_(None))
            )
        elif tipo is not None:
            consulta = consulta.where(self._modelo.tipo == tipo)
        resultado = await self._session.execute(consulta)
        return {(int(a), int(m)): Decimal(total) for a, m, total in resultado.all()}
