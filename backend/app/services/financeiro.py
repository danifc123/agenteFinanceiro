"""Regras de negócio do módulo financeiro: lançamentos (receitas/despesas) e resumo mensal."""

import calendar
import uuid
from collections.abc import Sequence
from datetime import UTC, date, datetime, time
from decimal import Decimal

from app.exceptions import ErroNegocio, NaoEncontrado
from app.models import Despesa, Receita
from app.models.enums import TipoLancamento
from app.models.lancamento import Lancamento
from app.repositories.categoria import CategoriaRepository
from app.repositories.financeiro import LancamentoRepository
from app.schemas.financeiro import LancamentoRequest, ResumoMensalResponse


class DashboardService:
    def __init__(
        self,
        receitas: LancamentoRepository[Receita],
        despesas: LancamentoRepository[Despesa],
    ) -> None:
        self._despesas = despesas
        self._receitas = receitas

    async def resumo_mensal(
        self, usuario_id: uuid.UUID, ultimos_meses: int = 12, hoje: date | None = None
    ) -> list[ResumoMensalResponse]:
        """Totaliza receitas, despesas e economia por mês, em ordem cronológica.

        Considera lançamentos desde (hoje - N meses) sem limite superior, para permitir
        previsões e planejamentos. Meses sem nenhum lançamento são omitidos.
        """
        inicio = subtrair_meses(hoje or datetime.now(UTC).date(), ultimos_meses)
        desde = datetime.combine(inicio, time.min, tzinfo=UTC)
        receitas = await self._receitas.somar_por_mes(usuario_id, desde)
        despesas = await self._despesas.somar_por_mes(usuario_id, desde)
        despesas_fixas = await self._despesas.somar_por_mes(usuario_id, desde, TipoLancamento.Fixo)
        despesas_variaveis = await self._despesas.somar_por_mes(
            usuario_id, desde, TipoLancamento.Variavel
        )

        return [
            ResumoMensalResponse(
                ano=ano,
                mes=mes,
                total_receitas=receitas.get((ano, mes), Decimal(0)),
                total_despesas=despesas.get((ano, mes), Decimal(0)),
                total_despesas_fixas=despesas_fixas.get((ano, mes), Decimal(0)),
                total_despesas_variaveis=despesas_variaveis.get((ano, mes), Decimal(0)),
                economizado=receitas.get((ano, mes), Decimal(0))
                - despesas.get((ano, mes), Decimal(0)),
            )
            for ano, mes in sorted(receitas.keys() | despesas.keys())
        ]


class LancamentoService[T: Lancamento]:
    """CRUD de lançamentos de um usuário; serve tanto para receitas quanto para despesas."""

    def __init__(self, repo: LancamentoRepository[T], categorias: CategoriaRepository) -> None:
        self._categorias = categorias
        self._repo = repo

    async def atualizar(
        self, id: uuid.UUID, usuario_id: uuid.UUID, request: LancamentoRequest
    ) -> T:
        """Atualiza um lançamento do usuário."""
        lancamento = await self.obter(id, usuario_id)
        await self._validar_categoria(usuario_id, request.categoria_id)

        lancamento.categoria_id = request.categoria_id
        lancamento.data = request.data
        lancamento.descricao = request.descricao
        lancamento.tipo = request.tipo
        lancamento.valor = request.valor
        await self._repo.atualizar(lancamento)
        return lancamento

    async def criar(self, usuario_id: uuid.UUID, request: LancamentoRequest) -> T:
        """Cria um lançamento para o usuário."""
        await self._validar_categoria(usuario_id, request.categoria_id)
        lancamento = self._repo.modelo(
            id=uuid.uuid4(),
            categoria_id=request.categoria_id,
            data=request.data,
            descricao=request.descricao,
            tipo=request.tipo,
            usuario_id=usuario_id,
            valor=request.valor,
        )
        return await self._repo.inserir(lancamento)

    async def excluir(self, id: uuid.UUID, usuario_id: uuid.UUID) -> None:
        """Exclui um lançamento do usuário."""
        await self._repo.excluir(await self.obter(id, usuario_id))

    async def listar(
        self,
        usuario_id: uuid.UUID,
        data_inicio: datetime | None = None,
        data_fim: datetime | None = None,
    ) -> Sequence[T]:
        """Lista os lançamentos do usuário no período, do mais recente ao mais antigo."""
        return await self._repo.listar_por_usuario(usuario_id, data_inicio, data_fim)

    async def obter(self, id: uuid.UUID, usuario_id: uuid.UUID) -> T:
        """Retorna um lançamento do usuário; os de terceiros são tratados como inexistentes."""
        lancamento = await self._repo.obter_por_id(id)
        if lancamento is None or lancamento.usuario_id != usuario_id:
            raise NaoEncontrado("Lançamento não encontrado.")
        return lancamento

    async def _validar_categoria(
        self, usuario_id: uuid.UUID, categoria_id: uuid.UUID | None
    ) -> None:
        """Aceita apenas categorias do sistema ou do próprio usuário."""
        if categoria_id is None:
            return
        categoria = await self._categorias.obter_por_id(categoria_id)
        if categoria is None or categoria.usuario_id not in (None, usuario_id):
            raise ErroNegocio("Categoria inválida.")


def subtrair_meses(data: date, meses: int) -> date:
    """Subtrai meses de uma data, ajustando o dia quando o mês de destino for mais curto."""
    ano, mes_base = divmod(data.year * 12 + data.month - 1 - meses, 12)
    mes = mes_base + 1
    return date(ano, mes, min(data.day, calendar.monthrange(ano, mes)[1]))
