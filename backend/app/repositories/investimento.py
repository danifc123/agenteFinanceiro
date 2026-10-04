"""Acesso a dados de investimento: carteiras modelo e planos."""

import uuid
from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import CarteiraModelo, PlanoInvestimento
from app.models.enums import ObjetivoInvestimento, PerfilRisco

_SEM_LIMITE = 10**9


class CarteiraModeloRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def obter_compativel(
        self, perfil_risco: PerfilRisco, objetivo: ObjetivoInvestimento, prazo_anos: int
    ) -> CarteiraModelo | None:
        """Retorna a carteira do perfil/objetivo cuja faixa de prazo contém `prazo_anos`.

        Havendo mais de uma, prefere a de menor prazo mínimo e, em seguida, a de menor prazo máximo.
        """
        consulta = (
            select(CarteiraModelo)
            .where(
                CarteiraModelo.perfil_risco == perfil_risco,
                CarteiraModelo.objetivo == objetivo,
                CarteiraModelo.prazo_min_anos <= prazo_anos,
                (CarteiraModelo.prazo_max_anos.is_(None))
                | (CarteiraModelo.prazo_max_anos >= prazo_anos),
            )
            .order_by(
                CarteiraModelo.prazo_min_anos,
                func.coalesce(CarteiraModelo.prazo_max_anos, _SEM_LIMITE),
            )
            .limit(1)
        )
        return await self._session.scalar(consulta)


class PlanoInvestimentoRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def inserir(self, plano: PlanoInvestimento) -> PlanoInvestimento:
        """Insere o plano e o retorna."""
        self._session.add(plano)
        await self._session.commit()
        return plano

    async def listar_por_usuario(self, usuario_id: uuid.UUID) -> Sequence[PlanoInvestimento]:
        """Lista os planos do usuário, do mais recente ao mais antigo."""
        consulta = (
            select(PlanoInvestimento)
            .where(PlanoInvestimento.usuario_id == usuario_id)
            .order_by(PlanoInvestimento.criado_em.desc())
        )
        resultado = await self._session.scalars(consulta)
        return resultado.all()

    async def obter_por_id(self, id: uuid.UUID, usuario_id: uuid.UUID) -> PlanoInvestimento | None:
        """Busca um plano pelo id, restrito ao dono."""
        consulta = select(PlanoInvestimento).where(
            PlanoInvestimento.id == id, PlanoInvestimento.usuario_id == usuario_id
        )
        return await self._session.scalar(consulta)
