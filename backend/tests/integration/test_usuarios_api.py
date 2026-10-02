import httpx

from tests.conftest import login_root


async def test_deveria_listar_todos_os_usuarios_quando_solicitante_for_root(
    client: httpx.AsyncClient, ana: dict
):
    # Arrange
    headers = await login_root(client)

    # Act
    resposta = await client.get("/api/usuarios", headers=headers)

    # Assert
    assert resposta.status_code == 200
    emails = [u["email"] for u in resposta.json()]
    assert "ana@exemplo.com" in emails
    assert "root@financecontrol.local" in emails


async def test_deveria_retornar_403_quando_usuario_normal_listar_usuarios(
    client: httpx.AsyncClient, ana: dict
):
    # Arrange / Act
    resposta = await client.get("/api/usuarios", headers=ana["headers"])

    # Assert
    assert resposta.status_code == 403


async def test_deveria_retornar_proprio_usuario_quando_consultar_pelo_id(
    client: httpx.AsyncClient, ana: dict
):
    # Arrange
    usuario_id = ana["usuario"]["id"]

    # Act
    resposta = await client.get(f"/api/usuarios/{usuario_id}", headers=ana["headers"])

    # Assert
    assert resposta.status_code == 200
    assert resposta.json()["email"] == "ana@exemplo.com"


async def test_deveria_retornar_403_quando_usuario_normal_consultar_outro_usuario(
    client: httpx.AsyncClient, ana: dict, bruno: dict
):
    # Arrange
    id_do_bruno = bruno["usuario"]["id"]

    # Act
    resposta = await client.get(f"/api/usuarios/{id_do_bruno}", headers=ana["headers"])

    # Assert
    assert resposta.status_code == 403


async def test_deveria_permitir_root_consultar_qualquer_usuario(
    client: httpx.AsyncClient, ana: dict
):
    # Arrange
    headers = await login_root(client)

    # Act
    resposta = await client.get(f"/api/usuarios/{ana['usuario']['id']}", headers=headers)

    # Assert
    assert resposta.status_code == 200


async def test_deveria_atualizar_nome_quando_usuario_alterar_o_proprio_cadastro(
    client: httpx.AsyncClient, ana: dict
):
    # Arrange
    usuario_id = ana["usuario"]["id"]

    # Act
    resposta = await client.put(
        f"/api/usuarios/{usuario_id}", json={"nome": "Ana Maria"}, headers=ana["headers"]
    )

    # Assert
    assert resposta.status_code == 200
    assert resposta.json()["nome"] == "Ana Maria"


async def test_deveria_retornar_403_quando_usuario_normal_atualizar_outro_usuario(
    client: httpx.AsyncClient, ana: dict, bruno: dict
):
    # Arrange / Act
    resposta = await client.put(
        f"/api/usuarios/{bruno['usuario']['id']}", json={"nome": "X"}, headers=ana["headers"]
    )

    # Assert
    assert resposta.status_code == 403
