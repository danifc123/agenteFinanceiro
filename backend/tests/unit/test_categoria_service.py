import uuid
from unittest.mock import AsyncMock

import pytest

from app.exceptions import ErroNegocio, NaoEncontrado, Proibido
from app.models import Categoria
from app.models.enums import TipoCategoria, TipoUsuario
from app.repositories.categoria import CategoriaRepository
from app.schemas.categoria import CategoriaCreateRequest, CategoriaUpdateRequest
from app.security import UsuarioAtual
from app.services.categoria import CategoriaService

DONO = UsuarioAtual(id=uuid.uuid4(), tipo=TipoUsuario.Normal)
OUTRO = UsuarioAtual(id=uuid.uuid4(), tipo=TipoUsuario.Normal)
ROOT = UsuarioAtual(id=uuid.uuid4(), tipo=TipoUsuario.Root)


@pytest.fixture
def repo() -> AsyncMock:
    mock = AsyncMock(spec=CategoriaRepository)
    mock.inserir.side_effect = lambda categoria: categoria
    return mock


@pytest.fixture
def service(repo: AsyncMock) -> CategoriaService:
    return CategoriaService(repo)


def _categoria(usuario_id: uuid.UUID | None) -> Categoria:
    return Categoria(
        id=uuid.uuid4(), nome="Mercado", tipo=TipoCategoria.Despesa, usuario_id=usuario_id
    )


# region criar
async def test_deveria_criar_categoria_do_usuario_logado_quando_dados_forem_validos(
    service: CategoriaService, repo: AsyncMock
):
    # Arrange
    request = CategoriaCreateRequest(nome="Pets", tipo=TipoCategoria.Despesa)

    # Act
    categoria = await service.criar(DONO.id, request)

    # Assert
    assert categoria.usuario_id == DONO.id
    assert categoria.nome == "Pets"
    repo.inserir.assert_awaited_once()


# endregion


# region obter
async def test_deveria_retornar_categoria_do_sistema_quando_qualquer_usuario_consultar(
    service: CategoriaService, repo: AsyncMock
):
    # Arrange
    categoria = _categoria(None)
    repo.obter_por_id.return_value = categoria

    # Act
    resultado = await service.obter(categoria.id, OUTRO)

    # Assert
    assert resultado is categoria


async def test_deveria_lancar_proibido_quando_usuario_consultar_categoria_de_outro(
    service: CategoriaService, repo: AsyncMock
):
    # Arrange
    repo.obter_por_id.return_value = _categoria(DONO.id)

    # Act / Assert
    with pytest.raises(Proibido):
        await service.obter(uuid.uuid4(), OUTRO)


async def test_deveria_permitir_root_consultar_categoria_de_qualquer_usuario(
    service: CategoriaService, repo: AsyncMock
):
    # Arrange
    categoria = _categoria(DONO.id)
    repo.obter_por_id.return_value = categoria

    # Act
    resultado = await service.obter(categoria.id, ROOT)

    # Assert
    assert resultado is categoria


async def test_deveria_lancar_nao_encontrado_quando_categoria_nao_existir(
    service: CategoriaService, repo: AsyncMock
):
    # Arrange
    repo.obter_por_id.return_value = None

    # Act / Assert
    with pytest.raises(NaoEncontrado):
        await service.obter(uuid.uuid4(), DONO)


# endregion


# region atualizar
async def test_deveria_renomear_categoria_quando_solicitante_for_o_dono(
    service: CategoriaService, repo: AsyncMock
):
    # Arrange
    categoria = _categoria(DONO.id)
    repo.obter_por_id.return_value = categoria

    # Act
    resultado = await service.atualizar(categoria.id, CategoriaUpdateRequest(nome="Feira"), DONO)

    # Assert
    assert resultado.nome == "Feira"
    repo.atualizar.assert_awaited_once_with(categoria)


async def test_deveria_lancar_proibido_quando_usuario_normal_renomear_categoria_do_sistema(
    service: CategoriaService, repo: AsyncMock
):
    # Arrange: regressão — antes, qualquer usuário podia renomear categorias globais
    repo.obter_por_id.return_value = _categoria(None)

    # Act / Assert
    with pytest.raises(Proibido):
        await service.atualizar(uuid.uuid4(), CategoriaUpdateRequest(nome="Hackeada"), DONO)
    repo.atualizar.assert_not_awaited()


async def test_deveria_permitir_root_renomear_categoria_do_sistema(
    service: CategoriaService, repo: AsyncMock
):
    # Arrange
    categoria = _categoria(None)
    repo.obter_por_id.return_value = categoria

    # Act
    resultado = await service.atualizar(categoria.id, CategoriaUpdateRequest(nome="Nova"), ROOT)

    # Assert
    assert resultado.nome == "Nova"


async def test_deveria_lancar_proibido_quando_usuario_renomear_categoria_de_outro(
    service: CategoriaService, repo: AsyncMock
):
    # Arrange
    repo.obter_por_id.return_value = _categoria(DONO.id)

    # Act / Assert
    with pytest.raises(Proibido):
        await service.atualizar(uuid.uuid4(), CategoriaUpdateRequest(nome="X"), OUTRO)


# endregion


# region excluir
async def test_deveria_excluir_categoria_quando_solicitante_for_o_dono(
    service: CategoriaService, repo: AsyncMock
):
    # Arrange
    categoria = _categoria(DONO.id)
    repo.obter_por_id.return_value = categoria

    # Act
    await service.excluir(categoria.id, DONO)

    # Assert
    repo.excluir.assert_awaited_once_with(categoria)


async def test_deveria_lancar_erro_negocio_quando_excluir_categoria_do_sistema(
    service: CategoriaService, repo: AsyncMock
):
    # Arrange
    repo.obter_por_id.return_value = _categoria(None)

    # Act / Assert
    with pytest.raises(ErroNegocio, match="categoria do sistema"):
        await service.excluir(uuid.uuid4(), ROOT)
    repo.excluir.assert_not_awaited()


async def test_deveria_lancar_proibido_quando_excluir_categoria_de_outro_usuario(
    service: CategoriaService, repo: AsyncMock
):
    # Arrange
    repo.obter_por_id.return_value = _categoria(DONO.id)

    # Act / Assert
    with pytest.raises(Proibido):
        await service.excluir(uuid.uuid4(), OUTRO)
    repo.excluir.assert_not_awaited()


# endregion
