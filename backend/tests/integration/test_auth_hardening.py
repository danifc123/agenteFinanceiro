"""Spec harden-auth: limite de login, senha forte no cadastro e e-mail normalizado."""

import httpx
import pytest

from app.models import Usuario
from app.security import hash_senha


async def _login(client: httpx.AsyncClient, email: str, senha: str) -> httpx.Response:
    return await client.post("/api/auth/login", json={"email": email, "senha": senha})


# region limite de login
async def test_deveria_retornar_429_quando_login_passar_de_10_tentativas_mesmo_com_senha_correta(
    client: httpx.AsyncClient, ana: dict
):
    # Arrange
    for _ in range(10):
        assert (await _login(client, "ana@exemplo.com", "errada")).status_code == 401

    # Act
    resposta = await _login(client, "ana@exemplo.com", "Senha@123")

    # Assert
    assert resposta.status_code == 429
    assert int(resposta.headers["Retry-After"]) >= 1


async def test_deveria_retornar_429_quando_email_inexistente_passar_do_limite(
    client: httpx.AsyncClient,
):
    # Arrange
    for _ in range(10):
        assert (await _login(client, "fantasma@exemplo.com", "x")).status_code == 401

    # Act
    resposta = await _login(client, "fantasma@exemplo.com", "x")

    # Assert
    assert resposta.status_code == 429


async def test_deveria_processar_login_de_outro_email_quando_um_email_estourar_o_limite(
    client: httpx.AsyncClient, ana: dict, bruno: dict
):
    # Arrange
    for _ in range(11):
        await _login(client, "ana@exemplo.com", "errada")

    # Act
    resposta = await _login(client, "bruno@exemplo.com", "Senha@123")

    # Assert
    assert resposta.status_code == 200


async def test_deveria_contar_no_mesmo_limite_quando_email_variar_so_na_caixa(
    client: httpx.AsyncClient, ana: dict
):
    # Arrange
    for _ in range(10):
        await _login(client, "ana@exemplo.com", "errada")

    # Act
    resposta = await _login(client, "ANA@exemplo.com", "Senha@123")

    # Assert
    assert resposta.status_code == 429


# endregion


# region senha forte
@pytest.mark.parametrize(
    "senha",
    ["Ab1", "somenteletras", "12345678", "a1" * 37],
    ids=["curta", "sem_numero", "sem_letra", "mais_de_72_bytes"],
)
async def test_deveria_retornar_422_quando_registrar_com_senha_fraca(
    client: httpx.AsyncClient, senha: str
):
    # Arrange
    corpo = {"nome": "Ana", "email": "ana@exemplo.com", "senha": senha}

    # Act
    resposta = await client.post("/api/auth/registro", json=corpo)

    # Assert
    assert resposta.status_code == 422
    assert "senha" in resposta.json()["message"]
    assert (await _login(client, "ana@exemplo.com", senha)).status_code == 401


async def test_deveria_permitir_login_quando_conta_antiga_tiver_senha_fraca(
    client: httpx.AsyncClient, engine
):
    # Arrange: conta criada antes da regra, direto no banco
    from sqlalchemy.ext.asyncio import async_sessionmaker

    async with async_sessionmaker(engine, expire_on_commit=False)() as session:
        session.add(Usuario(nome="Velho", email="velho@exemplo.com", senha_hash=hash_senha("abc")))
        await session.commit()

    # Act
    resposta = await _login(client, "velho@exemplo.com", "abc")

    # Assert
    assert resposta.status_code == 200


# endregion


# region e-mail
@pytest.mark.parametrize("email", ["ana", "ana@", "@x.com", "ana@x", "a b@x.com"])
async def test_deveria_retornar_422_quando_registrar_com_email_invalido(
    client: httpx.AsyncClient, email: str
):
    # Arrange
    corpo = {"nome": "Ana", "email": email, "senha": "Senha@123"}

    # Act
    resposta = await client.post("/api/auth/registro", json=corpo)

    # Assert
    assert resposta.status_code == 422


async def test_deveria_gravar_email_em_minusculas_quando_registrar_com_espacos_e_maiusculas(
    client: httpx.AsyncClient,
):
    # Arrange
    corpo = {"nome": "Ana", "email": "  Ana@Exemplo.COM ", "senha": "Senha@123"}

    # Act
    resposta = await client.post("/api/auth/registro", json=corpo)

    # Assert
    assert resposta.status_code == 200
    assert resposta.json()["usuario"]["email"] == "ana@exemplo.com"


async def test_deveria_retornar_400_quando_registrar_email_existente_com_outra_caixa(
    client: httpx.AsyncClient, ana: dict
):
    # Arrange
    corpo = {"nome": "Outra", "email": "  ANA@exemplo.com ", "senha": "Senha@123"}

    # Act
    resposta = await client.post("/api/auth/registro", json=corpo)

    # Assert
    assert resposta.status_code == 400


async def test_deveria_logar_quando_email_vier_com_outra_caixa(
    client: httpx.AsyncClient, ana: dict
):
    # Act
    resposta = await _login(client, "ANA@Exemplo.com", "Senha@123")

    # Assert
    assert resposta.status_code == 200


async def test_deveria_logar_quando_conta_antiga_tiver_email_com_maiusculas(
    client: httpx.AsyncClient, engine
):
    # Arrange
    from sqlalchemy.ext.asyncio import async_sessionmaker

    async with async_sessionmaker(engine, expire_on_commit=False)() as session:
        session.add(
            Usuario(nome="Velha", email="Velha@Exemplo.com", senha_hash=hash_senha("Senha@123"))
        )
        await session.commit()

    # Act
    resposta = await _login(client, "velha@exemplo.com", "Senha@123")

    # Assert
    assert resposta.status_code == 200


# endregion
