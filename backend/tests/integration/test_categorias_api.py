import httpx

from tests.conftest import login_root


async def test_deveria_listar_somente_categorias_de_despesa_do_sistema_quando_filtrar_por_tipo_1(
    client: httpx.AsyncClient, ana: dict
):
    # Arrange / Act
    resposta = await client.get(
        "/api/categorias/sistema", params={"tipo": 1}, headers=ana["headers"]
    )

    # Assert
    assert resposta.status_code == 200
    categorias = resposta.json()
    assert len(categorias) == 6
    assert all(c["tipo"] == 1 and c["usuarioId"] is None for c in categorias)
    assert [c["nome"] for c in categorias] == sorted(c["nome"] for c in categorias)


async def test_deveria_listar_todas_as_categorias_do_sistema_quando_nao_houver_filtro(
    client: httpx.AsyncClient, ana: dict
):
    # Arrange / Act
    resposta = await client.get("/api/categorias/sistema", headers=ana["headers"])

    # Assert
    assert len(resposta.json()) == 9


async def test_deveria_criar_categoria_do_usuario_e_listar_em_minhas_quando_dados_forem_validos(
    client: httpx.AsyncClient, ana: dict
):
    # Arrange
    corpo = {"nome": "Pets", "tipo": 1}

    # Act
    criada = await client.post("/api/categorias", json=corpo, headers=ana["headers"])
    minhas = await client.get("/api/categorias/minhas", headers=ana["headers"])

    # Assert
    assert criada.status_code == 201
    assert criada.headers["location"].endswith(f"/api/categorias/{criada.json()['id']}")
    assert criada.json()["usuarioId"] == ana["usuario"]["id"]
    assert [c["nome"] for c in minhas.json()] == ["Pets"]


async def test_deveria_retornar_403_quando_usuario_consultar_categoria_de_outro(
    client: httpx.AsyncClient, ana: dict, bruno: dict
):
    # Arrange
    criada = await client.post(
        "/api/categorias", json={"nome": "Privada", "tipo": 1}, headers=ana["headers"]
    )

    # Act
    resposta = await client.get(f"/api/categorias/{criada.json()['id']}", headers=bruno["headers"])

    # Assert
    assert resposta.status_code == 403


async def test_deveria_retornar_404_quando_categoria_nao_existir(
    client: httpx.AsyncClient, ana: dict
):
    # Arrange
    id_inexistente = "99999999-9999-9999-9999-999999999999"

    # Act
    resposta = await client.get(f"/api/categorias/{id_inexistente}", headers=ana["headers"])

    # Assert
    assert resposta.status_code == 404


async def test_deveria_renomear_categoria_quando_solicitante_for_o_dono(
    client: httpx.AsyncClient, ana: dict
):
    # Arrange
    criada = await client.post(
        "/api/categorias", json={"nome": "Pets", "tipo": 1}, headers=ana["headers"]
    )

    # Act
    resposta = await client.put(
        f"/api/categorias/{criada.json()['id']}", json={"nome": "Bichos"}, headers=ana["headers"]
    )

    # Assert
    assert resposta.status_code == 200
    assert resposta.json()["nome"] == "Bichos"


async def test_deveria_retornar_403_quando_usuario_normal_renomear_categoria_do_sistema(
    client: httpx.AsyncClient, ana: dict
):
    # Arrange
    sistema = (await client.get("/api/categorias/sistema", headers=ana["headers"])).json()

    # Act
    resposta = await client.put(
        f"/api/categorias/{sistema[0]['id']}", json={"nome": "Hackeada"}, headers=ana["headers"]
    )

    # Assert
    assert resposta.status_code == 403


async def test_deveria_excluir_categoria_com_204_quando_solicitante_for_o_dono(
    client: httpx.AsyncClient, ana: dict
):
    # Arrange
    criada = await client.post(
        "/api/categorias", json={"nome": "Pets", "tipo": 1}, headers=ana["headers"]
    )

    # Act
    resposta = await client.delete(f"/api/categorias/{criada.json()['id']}", headers=ana["headers"])

    # Assert
    assert resposta.status_code == 204
    minhas = await client.get("/api/categorias/minhas", headers=ana["headers"])
    assert minhas.json() == []


async def test_deveria_retornar_400_quando_excluir_categoria_do_sistema(
    client: httpx.AsyncClient, ana: dict
):
    # Arrange
    sistema = (await client.get("/api/categorias/sistema", headers=ana["headers"])).json()

    # Act
    resposta = await client.delete(f"/api/categorias/{sistema[0]['id']}", headers=ana["headers"])

    # Assert
    assert resposta.status_code == 400
    assert "categoria do sistema" in resposta.json()["message"]


async def test_deveria_permitir_root_renomear_categoria_do_sistema(client: httpx.AsyncClient):
    # Arrange
    headers = await login_root(client)
    sistema = (await client.get("/api/categorias/sistema", headers=headers)).json()

    # Act
    resposta = await client.put(
        f"/api/categorias/{sistema[0]['id']}", json={"nome": "Renomeada"}, headers=headers
    )

    # Assert
    assert resposta.status_code == 200
