import uuid
from datetime import UTC, datetime, timedelta

import bcrypt
import jwt
import pytest

from app.config import Settings
from app.exceptions import NaoAutenticado
from app.models.enums import TipoUsuario
from app.security import criar_token, decodificar_token, hash_senha, senha_confere


# region senha
def test_deveria_confirmar_senha_quando_hash_foi_gerado_a_partir_dela():
    # Arrange
    senha = "Senha@123"

    # Act
    hash_gerado = hash_senha(senha)

    # Assert
    assert hash_gerado != senha
    assert senha_confere(senha, hash_gerado)


def test_deveria_rejeitar_senha_quando_ela_difere_da_original():
    # Arrange
    hash_gerado = hash_senha("Senha@123")

    # Act
    resultado = senha_confere("outra-senha", hash_gerado)

    # Assert
    assert resultado is False


def test_deveria_validar_hash_legado_do_bcrypt_net_quando_prefixo_for_2a():
    # Arrange: o backend C# gerava hashes com prefixo $2a$
    senha = "Root@123"
    hash_legado = bcrypt.hashpw(senha.encode(), bcrypt.gensalt(prefix=b"2a")).decode()

    # Act
    resultado = senha_confere(senha, hash_legado)

    # Assert
    assert hash_legado.startswith("$2a$")
    assert resultado is True


def test_deveria_aceitar_senha_maior_que_72_bytes_quando_gerar_e_verificar_hash():
    # Arrange
    senha = "a" * 100

    # Act
    hash_gerado = hash_senha(senha)

    # Assert
    assert senha_confere(senha, hash_gerado)


def test_deveria_rejeitar_senha_quando_hash_estiver_malformado():
    # Arrange / Act
    resultado = senha_confere("qualquer", "isto-nao-e-um-hash")

    # Assert
    assert resultado is False


# endregion


# region token
def test_deveria_devolver_id_e_tipo_quando_token_for_valido(settings: Settings):
    # Arrange
    usuario_id = uuid.uuid4()
    token = criar_token(usuario_id, "ana@exemplo.com", TipoUsuario.Root, settings)

    # Act
    usuario = decodificar_token(token, settings)

    # Assert
    assert usuario.id == usuario_id
    assert usuario.tipo == TipoUsuario.Root
    assert usuario.is_root is True


def test_deveria_marcar_usuario_como_nao_root_quando_tipo_for_normal(settings: Settings):
    # Arrange
    token = criar_token(uuid.uuid4(), "ana@exemplo.com", TipoUsuario.Normal, settings)

    # Act
    usuario = decodificar_token(token, settings)

    # Assert
    assert usuario.is_root is False


def test_deveria_lancar_nao_autenticado_quando_token_estiver_expirado(settings: Settings):
    # Arrange
    expirado = jwt.encode(
        {
            "sub": str(uuid.uuid4()),
            "tipo_usuario": 0,
            "iss": settings.jwt_issuer,
            "aud": settings.jwt_audience,
            "exp": datetime.now(UTC) - timedelta(minutes=1),
        },
        settings.jwt_key,
        algorithm="HS256",
    )

    # Act / Assert
    with pytest.raises(NaoAutenticado):
        decodificar_token(expirado, settings)


def test_deveria_lancar_nao_autenticado_quando_assinatura_for_de_outra_chave(settings: Settings):
    # Arrange
    outra = settings.model_copy(update={"jwt_key": "outra-chave-com-pelo-menos-32-caracteres!!"})
    token = criar_token(uuid.uuid4(), "ana@exemplo.com", TipoUsuario.Normal, outra)

    # Act / Assert
    with pytest.raises(NaoAutenticado):
        decodificar_token(token, settings)


def test_deveria_lancar_nao_autenticado_quando_audience_for_diferente(settings: Settings):
    # Arrange
    outra = settings.model_copy(update={"jwt_audience": "OutroSistema"})
    token = criar_token(uuid.uuid4(), "ana@exemplo.com", TipoUsuario.Normal, outra)

    # Act / Assert
    with pytest.raises(NaoAutenticado):
        decodificar_token(token, settings)


def test_deveria_lancar_nao_autenticado_quando_token_for_lixo(settings: Settings):
    # Arrange / Act / Assert
    with pytest.raises(NaoAutenticado):
        decodificar_token("nao.e.um.jwt", settings)


# endregion
