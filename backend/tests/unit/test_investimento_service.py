import uuid
from decimal import Decimal
from unittest.mock import AsyncMock

import pytest

from app.exceptions import ErroNegocio, NaoEncontrado
from app.models import CarteiraModelo, CarteiraModeloClasse, PlanoInvestimento
from app.models.enums import ClasseAtivo, ObjetivoInvestimento, PerfilRisco
from app.repositories.investimento import CarteiraModeloRepository, PlanoInvestimentoRepository
from app.schemas.investimento import PlanoInvestimentoCreateRequest, RecomendacaoRequest
from app.services.investimento import InvestimentoService, PlanoInvestimentoService

USUARIO_ID = uuid.uuid4()


def _carteira() -> CarteiraModelo:
    carteira = CarteiraModelo(
        id=uuid.uuid4(),
        nome="Médio prazo moderado",
        descricao="Carteira equilibrada.",
        perfil_risco=PerfilRisco.Moderado,
        objetivo=ObjetivoInvestimento.MedioPrazo,
        prazo_min_anos=3,
        prazo_max_anos=7,
    )
    carteira.classes = [
        CarteiraModeloClasse(classe_ativo=ClasseAtivo.AcoesBrasil, percentual=Decimal("15.00")),
        CarteiraModeloClasse(classe_ativo=ClasseAtivo.PosFixadoCDI, percentual=Decimal("40.00")),
        CarteiraModeloClasse(classe_ativo=ClasseAtivo.IPCA, percentual=Decimal("30.00")),
        CarteiraModeloClasse(classe_ativo=ClasseAtivo.PreFixado, percentual=Decimal("15.00")),
    ]
    return carteira


def _recomendacao(**campos) -> RecomendacaoRequest:
    padrao = {
        "perfil_risco": PerfilRisco.Moderado,
        "objetivo": ObjetivoInvestimento.MedioPrazo,
        "prazo_anos": 5,
        "valor_inicial": Decimal("1000"),
        "aporte_mensal": Decimal("200"),
    }
    return RecomendacaoRequest(**{**padrao, **campos})


@pytest.fixture
def carteiras() -> AsyncMock:
    return AsyncMock(spec=CarteiraModeloRepository)


@pytest.fixture
def investimento(carteiras: AsyncMock) -> InvestimentoService:
    return InvestimentoService(carteiras)


# region recomendacao
async def test_deveria_ordenar_alocacoes_pela_classe_de_ativo_quando_gerar_recomendacao(
    investimento: InvestimentoService, carteiras: AsyncMock
):
    # Arrange
    carteiras.obter_compativel.return_value = _carteira()

    # Act
    resposta = await investimento.recomendar(_recomendacao())

    # Assert
    assert [a.classe_ativo for a in resposta.alocacoes] == [
        ClasseAtivo.PosFixadoCDI,
        ClasseAtivo.IPCA,
        ClasseAtivo.PreFixado,
        ClasseAtivo.AcoesBrasil,
    ]
    assert resposta.carteira_nome == "Médio prazo moderado"
    assert resposta.prazo_sugerido_max_anos == 7


async def test_deveria_resumir_as_tres_maiores_classes_quando_gerar_recomendacao(
    investimento: InvestimentoService, carteiras: AsyncMock
):
    # Arrange
    carteiras.obter_compativel.return_value = _carteira()

    # Act
    resposta = await investimento.recomendar(_recomendacao())

    # Assert
    assert "perfil de risco Moderado" in resposta.resumo_texto
    assert "objetivo de médio prazo em aproximadamente 5 anos" in resposta.resumo_texto
    assert "prazo entre 3 e 7 anos" in resposta.resumo_texto
    assert "40% em PosFixadoCDI, 30% em IPCA, 15% em" in resposta.resumo_texto
    assert "não substituem uma análise individualizada" in resposta.resumo_texto


async def test_deveria_descrever_prazo_aberto_quando_carteira_nao_tiver_limite_maximo(
    investimento: InvestimentoService, carteiras: AsyncMock
):
    # Arrange
    carteira = _carteira()
    carteira.prazo_max_anos = None
    carteiras.obter_compativel.return_value = carteira

    # Act
    resposta = await investimento.recomendar(_recomendacao())

    # Assert
    assert "prazo a partir de 3 anos" in resposta.resumo_texto


async def test_deveria_lancar_nao_encontrado_quando_nenhuma_carteira_for_compativel(
    investimento: InvestimentoService, carteiras: AsyncMock
):
    # Arrange
    carteiras.obter_compativel.return_value = None

    # Act / Assert
    with pytest.raises(NaoEncontrado, match="carteira modelo compatível"):
        await investimento.recomendar(_recomendacao())


@pytest.mark.parametrize(
    "campos",
    [
        {"prazo_anos": 0},
        {"valor_inicial": Decimal("0"), "aporte_mensal": Decimal("0")},
    ],
)
async def test_deveria_lancar_erro_negocio_quando_parametros_da_recomendacao_forem_invalidos(
    investimento: InvestimentoService, carteiras: AsyncMock, campos: dict
):
    # Arrange / Act / Assert
    with pytest.raises(ErroNegocio):
        await investimento.recomendar(_recomendacao(**campos))
    carteiras.obter_compativel.assert_not_awaited()


# endregion


# region planos
@pytest.fixture
def planos() -> AsyncMock:
    mock = AsyncMock(spec=PlanoInvestimentoRepository)
    mock.inserir.side_effect = lambda plano: plano
    return mock


@pytest.fixture
def servico_planos(
    planos: AsyncMock, investimento: InvestimentoService
) -> PlanoInvestimentoService:
    return PlanoInvestimentoService(planos, investimento)


def _plano_request(**campos) -> PlanoInvestimentoCreateRequest:
    padrao = {
        "nome": "  Casa própria  ",
        "valor_inicial": Decimal("1000"),
        "aporte_mensal": Decimal("200"),
        "taxa_anual": Decimal("8"),
        "prazo_anos": 5,
        "perfil_risco": PerfilRisco.Moderado,
        "objetivo": ObjetivoInvestimento.MedioPrazo,
    }
    return PlanoInvestimentoCreateRequest(**{**padrao, **campos})


async def test_deveria_criar_plano_com_nome_sem_espacos_quando_dados_forem_validos(
    servico_planos: PlanoInvestimentoService,
):
    # Arrange / Act
    plano = await servico_planos.criar(USUARIO_ID, _plano_request())

    # Assert
    assert plano.nome == "Casa própria"
    assert plano.usuario_id == USUARIO_ID


async def test_deveria_usar_nome_padrao_quando_nome_do_plano_estiver_em_branco(
    servico_planos: PlanoInvestimentoService,
):
    # Arrange / Act
    plano = await servico_planos.criar(USUARIO_ID, _plano_request(nome="   "))

    # Assert
    assert plano.nome == "Plano de investimento"


@pytest.mark.parametrize(
    "campos",
    [
        {"prazo_anos": 0},
        {"valor_inicial": Decimal("0"), "aporte_mensal": Decimal("0")},
    ],
)
async def test_deveria_lancar_erro_negocio_quando_plano_tiver_prazo_ou_valores_invalidos(
    servico_planos: PlanoInvestimentoService, planos: AsyncMock, campos: dict
):
    # Arrange / Act / Assert
    with pytest.raises(ErroNegocio, match="prazo em anos"):
        await servico_planos.criar(USUARIO_ID, _plano_request(**campos))
    planos.inserir.assert_not_awaited()


async def test_deveria_lancar_nao_encontrado_quando_plano_nao_pertencer_ao_usuario(
    servico_planos: PlanoInvestimentoService, planos: AsyncMock
):
    # Arrange
    planos.obter_por_id.return_value = None

    # Act / Assert
    with pytest.raises(NaoEncontrado):
        await servico_planos.obter(uuid.uuid4(), USUARIO_ID)


async def test_deveria_gerar_recomendacao_a_partir_dos_dados_do_plano_salvo(
    servico_planos: PlanoInvestimentoService, planos: AsyncMock, carteiras: AsyncMock
):
    # Arrange
    plano = PlanoInvestimento(
        id=uuid.uuid4(),
        usuario_id=USUARIO_ID,
        nome="Casa",
        valor_inicial=Decimal("1000"),
        aporte_mensal=Decimal("200"),
        taxa_anual=Decimal("8"),
        prazo_anos=5,
        perfil_risco=PerfilRisco.Moderado,
        objetivo=ObjetivoInvestimento.MedioPrazo,
    )
    planos.obter_por_id.return_value = plano
    carteiras.obter_compativel.return_value = _carteira()

    # Act
    resposta = await servico_planos.recomendar(plano.id, USUARIO_ID)

    # Assert
    carteiras.obter_compativel.assert_awaited_once_with(
        PerfilRisco.Moderado, ObjetivoInvestimento.MedioPrazo, 5
    )
    assert resposta.carteira_nome == "Médio prazo moderado"


async def test_deveria_lancar_nao_encontrado_com_mensagem_do_plano_quando_nao_houver_carteira(
    servico_planos: PlanoInvestimentoService, planos: AsyncMock, carteiras: AsyncMock
):
    # Arrange
    planos.obter_por_id.return_value = PlanoInvestimento(
        id=uuid.uuid4(),
        usuario_id=USUARIO_ID,
        nome="Casa",
        valor_inicial=Decimal("1000"),
        aporte_mensal=Decimal("200"),
        taxa_anual=Decimal("8"),
        prazo_anos=5,
        perfil_risco=PerfilRisco.Moderado,
        objetivo=ObjetivoInvestimento.MedioPrazo,
    )
    carteiras.obter_compativel.return_value = None

    # Act / Assert
    with pytest.raises(NaoEncontrado, match="compatível com este plano"):
        await servico_planos.recomendar(uuid.uuid4(), USUARIO_ID)


# endregion
