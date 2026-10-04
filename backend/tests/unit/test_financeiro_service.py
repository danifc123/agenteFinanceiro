import uuid
from datetime import UTC, date, datetime
from decimal import Decimal
from unittest.mock import AsyncMock

import pytest

from app.exceptions import ErroNegocio, NaoEncontrado
from app.models import Categoria, Despesa, Receita
from app.models.enums import TipoCategoria, TipoLancamento
from app.repositories.categoria import CategoriaRepository
from app.repositories.financeiro import LancamentoRepository
from app.schemas.financeiro import LancamentoRequest
from app.services.financeiro import DashboardService, LancamentoService, subtrair_meses

USUARIO_ID = uuid.uuid4()
OUTRO_USUARIO_ID = uuid.uuid4()


def _despesa(usuario_id: uuid.UUID = USUARIO_ID) -> Despesa:
    return Despesa(
        id=uuid.uuid4(),
        usuario_id=usuario_id,
        valor=Decimal("50.00"),
        data=datetime(2026, 3, 1, tzinfo=UTC),
        descricao="Almoço",
    )


def _request(categoria_id: uuid.UUID | None = None) -> LancamentoRequest:
    return LancamentoRequest(
        valor=Decimal("80.00"),
        data=datetime(2026, 3, 10, tzinfo=UTC),
        descricao="Jantar",
        categoria_id=categoria_id,
    )


@pytest.fixture
def repo() -> AsyncMock:
    mock = AsyncMock(spec=LancamentoRepository)
    mock.modelo = Despesa
    mock.inserir.side_effect = lambda lancamento: lancamento
    return mock


@pytest.fixture
def categorias() -> AsyncMock:
    return AsyncMock(spec=CategoriaRepository)


@pytest.fixture
def service(repo: AsyncMock, categorias: AsyncMock) -> LancamentoService:
    return LancamentoService(repo, categorias)


# region criar
async def test_deveria_criar_lancamento_do_usuario_quando_nao_houver_categoria(
    service: LancamentoService, repo: AsyncMock
):
    # Arrange / Act
    lancamento = await service.criar(USUARIO_ID, _request())

    # Assert
    assert isinstance(lancamento, Despesa)
    assert lancamento.usuario_id == USUARIO_ID
    assert lancamento.valor == Decimal("80.00")
    repo.inserir.assert_awaited_once()


async def test_deveria_aceitar_categoria_do_sistema_quando_criar_lancamento(
    service: LancamentoService, categorias: AsyncMock
):
    # Arrange
    categoria_id = uuid.uuid4()
    categorias.obter_por_id.return_value = Categoria(
        id=categoria_id, nome="Lazer", tipo=TipoCategoria.Despesa, usuario_id=None
    )

    # Act
    lancamento = await service.criar(USUARIO_ID, _request(categoria_id))

    # Assert
    assert lancamento.categoria_id == categoria_id


async def test_deveria_lancar_erro_negocio_quando_categoria_for_de_outro_usuario(
    service: LancamentoService, categorias: AsyncMock, repo: AsyncMock
):
    # Arrange
    categoria_id = uuid.uuid4()
    categorias.obter_por_id.return_value = Categoria(
        id=categoria_id, nome="Privada", tipo=TipoCategoria.Despesa, usuario_id=OUTRO_USUARIO_ID
    )

    # Act / Assert
    with pytest.raises(ErroNegocio, match="Categoria inválida"):
        await service.criar(USUARIO_ID, _request(categoria_id))
    repo.inserir.assert_not_awaited()


async def test_deveria_lancar_erro_negocio_quando_categoria_nao_existir(
    service: LancamentoService, categorias: AsyncMock
):
    # Arrange
    categorias.obter_por_id.return_value = None

    # Act / Assert
    with pytest.raises(ErroNegocio, match="Categoria inválida"):
        await service.criar(USUARIO_ID, _request(uuid.uuid4()))


# endregion


# region obter
async def test_deveria_lancar_nao_encontrado_quando_lancamento_for_de_outro_usuario(
    service: LancamentoService, repo: AsyncMock
):
    # Arrange
    repo.obter_por_id.return_value = _despesa(OUTRO_USUARIO_ID)

    # Act / Assert
    with pytest.raises(NaoEncontrado):
        await service.obter(uuid.uuid4(), USUARIO_ID)


async def test_deveria_lancar_nao_encontrado_quando_lancamento_nao_existir(
    service: LancamentoService, repo: AsyncMock
):
    # Arrange
    repo.obter_por_id.return_value = None

    # Act / Assert
    with pytest.raises(NaoEncontrado):
        await service.obter(uuid.uuid4(), USUARIO_ID)


# endregion


# region atualizar
async def test_deveria_atualizar_campos_quando_lancamento_pertencer_ao_usuario(
    service: LancamentoService, repo: AsyncMock
):
    # Arrange
    despesa = _despesa()
    repo.obter_por_id.return_value = despesa

    # Act
    resultado = await service.atualizar(despesa.id, USUARIO_ID, _request())

    # Assert
    assert resultado.descricao == "Jantar"
    assert resultado.valor == Decimal("80.00")
    repo.atualizar.assert_awaited_once_with(despesa)


async def test_deveria_lancar_nao_encontrado_quando_atualizar_lancamento_de_outro_usuario(
    service: LancamentoService, repo: AsyncMock
):
    # Arrange
    repo.obter_por_id.return_value = _despesa(OUTRO_USUARIO_ID)

    # Act / Assert
    with pytest.raises(NaoEncontrado):
        await service.atualizar(uuid.uuid4(), USUARIO_ID, _request())
    repo.atualizar.assert_not_awaited()


# endregion


# region excluir
async def test_deveria_excluir_lancamento_quando_pertencer_ao_usuario(
    service: LancamentoService, repo: AsyncMock
):
    # Arrange
    despesa = _despesa()
    repo.obter_por_id.return_value = despesa

    # Act
    await service.excluir(despesa.id, USUARIO_ID)

    # Assert
    repo.excluir.assert_awaited_once_with(despesa)


async def test_deveria_lancar_nao_encontrado_quando_excluir_lancamento_de_outro_usuario(
    service: LancamentoService, repo: AsyncMock
):
    # Arrange
    repo.obter_por_id.return_value = _despesa(OUTRO_USUARIO_ID)

    # Act / Assert
    with pytest.raises(NaoEncontrado):
        await service.excluir(uuid.uuid4(), USUARIO_ID)
    repo.excluir.assert_not_awaited()


# endregion


# region dashboard
@pytest.fixture
def receitas() -> AsyncMock:
    return AsyncMock(spec=LancamentoRepository)


@pytest.fixture
def despesas() -> AsyncMock:
    return AsyncMock(spec=LancamentoRepository)


async def test_deveria_combinar_receitas_e_despesas_por_mes_em_ordem_cronologica(
    receitas: AsyncMock, despesas: AsyncMock
):
    # Arrange
    receitas.somar_por_mes.return_value = {
        (2026, 2): Decimal("500.00"),
        (2026, 1): Decimal("1000.00"),
    }
    despesas.somar_por_mes.return_value = {
        (2026, 3): Decimal("200.00"),
        (2026, 1): Decimal("300.00"),
    }
    service = DashboardService(receitas, despesas)

    # Act
    resumo = await service.resumo_mensal(USUARIO_ID, 12, hoje=date(2026, 3, 15))

    # Assert
    assert [(r.ano, r.mes) for r in resumo] == [(2026, 1), (2026, 2), (2026, 3)]
    assert [r.total_receitas for r in resumo] == [Decimal("1000.00"), Decimal("500.00"), 0]
    assert [r.total_despesas for r in resumo] == [Decimal("300.00"), 0, Decimal("200.00")]
    assert [r.economizado for r in resumo] == [
        Decimal("700.00"),
        Decimal("500.00"),
        Decimal("-200.00"),
    ]


async def test_deveria_buscar_lancamentos_a_partir_de_n_meses_antes_de_hoje(
    receitas: AsyncMock, despesas: AsyncMock
):
    # Arrange
    receitas.somar_por_mes.return_value = {}
    despesas.somar_por_mes.return_value = {}
    service = DashboardService(receitas, despesas)

    # Act
    await service.resumo_mensal(USUARIO_ID, 6, hoje=date(2026, 3, 15))

    # Assert
    esperado = datetime(2025, 9, 15, tzinfo=UTC)
    receitas.somar_por_mes.assert_awaited_once_with(USUARIO_ID, esperado)
    despesas.somar_por_mes.assert_any_await(USUARIO_ID, esperado)
    despesas.somar_por_mes.assert_any_await(USUARIO_ID, esperado, TipoLancamento.Fixo)
    despesas.somar_por_mes.assert_any_await(USUARIO_ID, esperado, TipoLancamento.Variavel)


async def test_deveria_separar_despesas_fixas_e_variaveis_no_resumo_mensal(
    receitas: AsyncMock, despesas: AsyncMock
):
    # Arrange
    receitas.somar_por_mes.return_value = {}

    def _por_tipo(_usuario_id: uuid.UUID, _desde: datetime, tipo: TipoLancamento | None = None):
        if tipo is TipoLancamento.Fixo:
            return {(2026, 3): Decimal("150.00")}
        if tipo is TipoLancamento.Variavel:
            return {(2026, 3): Decimal("50.00")}
        return {(2026, 3): Decimal("200.00")}

    despesas.somar_por_mes.side_effect = _por_tipo
    service = DashboardService(receitas, despesas)

    # Act
    resumo = await service.resumo_mensal(USUARIO_ID, 1, hoje=date(2026, 3, 15))

    # Assert
    assert resumo[0].total_despesas == Decimal("200.00")
    assert resumo[0].total_despesas_fixas == Decimal("150.00")
    assert resumo[0].total_despesas_variaveis == Decimal("50.00")


async def test_deveria_retornar_lista_vazia_quando_nao_houver_lancamentos(
    receitas: AsyncMock, despesas: AsyncMock
):
    # Arrange
    receitas.somar_por_mes.return_value = {}
    despesas.somar_por_mes.return_value = {}

    # Act
    resumo = await DashboardService(receitas, despesas).resumo_mensal(USUARIO_ID)

    # Assert
    assert resumo == []


@pytest.mark.parametrize(
    ("origem", "meses", "esperado"),
    [
        (date(2026, 3, 15), 1, date(2026, 2, 15)),
        (date(2026, 3, 31), 1, date(2026, 2, 28)),
        (date(2026, 1, 10), 2, date(2025, 11, 10)),
        (date(2024, 3, 31), 1, date(2024, 2, 29)),
        (date(2026, 3, 15), 12, date(2025, 3, 15)),
    ],
)
def test_deveria_subtrair_meses_ajustando_o_dia_quando_mes_destino_for_mais_curto(
    origem: date, meses: int, esperado: date
):
    # Arrange / Act
    resultado = subtrair_meses(origem, meses)

    # Assert
    assert resultado == esperado


# endregion


# region receita
def test_deveria_ter_receita_com_a_mesma_estrutura_de_despesa():
    # Arrange / Act / Assert
    assert {c.name for c in Receita.__table__.columns} == {
        c.name for c in Despesa.__table__.columns
    }


# endregion
