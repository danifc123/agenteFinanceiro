import uuid
from unittest.mock import AsyncMock

import pytest

from app.exceptions import ErroNegocio, NaoAutenticado, NaoEncontrado, Proibido
from app.ia.limite import LimitadorDeUso
from app.models import Usuario
from app.models.enums import TipoUsuario
from app.repositories.usuario import UsuarioRepository
from app.schemas.usuario import UsuarioCreateRequest, UsuarioUpdateRequest
from app.security import UsuarioAtual, hash_senha, senha_confere
from app.services.usuario import UsuarioService


@pytest.fixture
def repo() -> AsyncMock:
    mock = AsyncMock(spec=UsuarioRepository)
    mock.inserir.side_effect = lambda usuario: usuario
    return mock


@pytest.fixture
def service(repo: AsyncMock) -> UsuarioService:
    return UsuarioService(repo, LimitadorDeUso(maximo=10, janela_segundos=60))


def _usuario(**campos) -> Usuario:
    padrao = {
        "email": "ana@exemplo.com",
        "id": uuid.uuid4(),
        "nome": "Ana",
        "senha_hash": hash_senha("Senha@123"),
        "tipo_usuario": TipoUsuario.Normal,
    }
    return Usuario(**{**padrao, **campos})


# region criar
async def test_deveria_criar_usuario_normal_com_senha_hasheada_quando_email_estiver_livre(
    service: UsuarioService, repo: AsyncMock
):
    # Arrange
    repo.obter_por_email.return_value = None
    request = UsuarioCreateRequest(nome="Ana", email="ana@exemplo.com", senha="Senha@123")

    # Act
    usuario = await service.criar(request)

    # Assert
    assert usuario.tipo_usuario == TipoUsuario.Normal
    assert usuario.senha_hash != "Senha@123"
    assert senha_confere("Senha@123", usuario.senha_hash)
    repo.inserir.assert_awaited_once()


async def test_deveria_lancar_erro_negocio_quando_email_ja_estiver_cadastrado(
    service: UsuarioService, repo: AsyncMock
):
    # Arrange
    repo.obter_por_email.return_value = _usuario()
    request = UsuarioCreateRequest(nome="Ana", email="ana@exemplo.com", senha="Senha@123")

    # Act / Assert
    with pytest.raises(ErroNegocio, match="ana@exemplo.com"):
        await service.criar(request)
    repo.inserir.assert_not_awaited()


# endregion


# region autenticar
async def test_deveria_retornar_usuario_quando_credenciais_forem_corretas(
    service: UsuarioService, repo: AsyncMock
):
    # Arrange
    esperado = _usuario()
    repo.obter_por_email.return_value = esperado

    # Act
    usuario = await service.autenticar("ana@exemplo.com", "Senha@123")

    # Assert
    assert usuario is esperado


async def test_deveria_lancar_nao_autenticado_quando_senha_estiver_incorreta(
    service: UsuarioService, repo: AsyncMock
):
    # Arrange
    repo.obter_por_email.return_value = _usuario()

    # Act / Assert
    with pytest.raises(NaoAutenticado, match="Email ou senha inválidos"):
        await service.autenticar("ana@exemplo.com", "errada")


async def test_deveria_lancar_nao_autenticado_quando_email_nao_existir(
    service: UsuarioService, repo: AsyncMock
):
    # Arrange
    repo.obter_por_email.return_value = None

    # Act / Assert
    with pytest.raises(NaoAutenticado, match="Email ou senha inválidos"):
        await service.autenticar("ninguem@exemplo.com", "Senha@123")


# endregion


# region obter
async def test_deveria_retornar_usuario_quando_solicitante_for_o_proprio(
    service: UsuarioService, repo: AsyncMock
):
    # Arrange
    usuario = _usuario()
    repo.obter_por_id.return_value = usuario
    solicitante = UsuarioAtual(id=usuario.id, tipo=TipoUsuario.Normal)

    # Act
    resultado = await service.obter(usuario.id, solicitante)

    # Assert
    assert resultado is usuario


async def test_deveria_lancar_proibido_quando_solicitante_normal_consultar_outro_usuario(
    service: UsuarioService, repo: AsyncMock
):
    # Arrange
    repo.obter_por_id.return_value = _usuario()
    solicitante = UsuarioAtual(id=uuid.uuid4(), tipo=TipoUsuario.Normal)

    # Act / Assert
    with pytest.raises(Proibido):
        await service.obter(uuid.uuid4(), solicitante)


async def test_deveria_retornar_usuario_quando_solicitante_for_root(
    service: UsuarioService, repo: AsyncMock
):
    # Arrange
    usuario = _usuario()
    repo.obter_por_id.return_value = usuario
    root = UsuarioAtual(id=uuid.uuid4(), tipo=TipoUsuario.Root)

    # Act
    resultado = await service.obter(usuario.id, root)

    # Assert
    assert resultado is usuario


async def test_deveria_lancar_nao_encontrado_quando_usuario_nao_existir(
    service: UsuarioService, repo: AsyncMock
):
    # Arrange
    repo.obter_por_id.return_value = None
    id_inexistente = uuid.uuid4()
    solicitante = UsuarioAtual(id=id_inexistente, tipo=TipoUsuario.Normal)

    # Act / Assert
    with pytest.raises(NaoEncontrado):
        await service.obter(id_inexistente, solicitante)


# endregion


# region atualizar
async def test_deveria_atualizar_nome_quando_solicitante_for_o_proprio_usuario(
    service: UsuarioService, repo: AsyncMock
):
    # Arrange
    usuario = _usuario()
    repo.obter_por_id.return_value = usuario
    solicitante = UsuarioAtual(id=usuario.id, tipo=TipoUsuario.Normal)

    # Act
    resultado = await service.atualizar(
        usuario.id, UsuarioUpdateRequest(nome="Ana Maria"), solicitante
    )

    # Assert
    assert resultado.nome == "Ana Maria"
    repo.atualizar.assert_awaited_once_with(usuario)


async def test_deveria_lancar_proibido_quando_usuario_normal_atualizar_outro_usuario(
    service: UsuarioService, repo: AsyncMock
):
    # Arrange
    solicitante = UsuarioAtual(id=uuid.uuid4(), tipo=TipoUsuario.Normal)

    # Act / Assert
    with pytest.raises(Proibido):
        await service.atualizar(uuid.uuid4(), UsuarioUpdateRequest(nome="X"), solicitante)
    repo.atualizar.assert_not_awaited()


# endregion
