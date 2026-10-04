import httpx

from tests.conftest import registrar


async def test_deveria_retornar_token_e_usuario_normal_quando_registrar_com_dados_validos(
    client: httpx.AsyncClient,
):
    # Arrange
    corpo = {"nome": "Ana", "email": "ana@exemplo.com", "senha": "Senha@123"}

    # Act
    resposta = await client.post("/api/auth/registro", json=corpo)

    # Assert
    assert resposta.status_code == 200
    dados = resposta.json()
    assert dados["token"]
    assert dados["usuario"]["email"] == "ana@exemplo.com"
    assert dados["usuario"]["tipoUsuario"] == 0
    assert "senhaHash" not in dados["usuario"]
    assert "dataCriacao" in dados["usuario"]


async def test_deveria_retornar_400_com_mensagem_quando_registrar_email_ja_cadastrado(
    client: httpx.AsyncClient, ana: dict
):
    # Arrange
    corpo = {"nome": "Outra Ana", "email": "ana@exemplo.com", "senha": "Senha@123"}

    # Act
    resposta = await client.post("/api/auth/registro", json=corpo)

    # Assert
    assert resposta.status_code == 400
    assert "ana@exemplo.com" in resposta.json()["message"]


async def test_deveria_retornar_token_quando_login_tiver_credenciais_corretas(
    client: httpx.AsyncClient, ana: dict
):
    # Arrange
    corpo = {"email": "ana@exemplo.com", "senha": "Senha@123"}

    # Act
    resposta = await client.post("/api/auth/login", json=corpo)

    # Assert
    assert resposta.status_code == 200
    assert resposta.json()["usuario"]["id"] == ana["usuario"]["id"]


async def test_deveria_retornar_401_quando_login_tiver_senha_incorreta(
    client: httpx.AsyncClient, ana: dict
):
    # Arrange
    corpo = {"email": "ana@exemplo.com", "senha": "errada"}

    # Act
    resposta = await client.post("/api/auth/login", json=corpo)

    # Assert
    assert resposta.status_code == 401
    assert resposta.json()["message"] == "Email ou senha inválidos."


async def test_deveria_autenticar_usuario_root_criado_pela_migration(client: httpx.AsyncClient):
    # Arrange
    corpo = {"email": "root@financecontrol.local", "senha": "Root@123"}

    # Act
    resposta = await client.post("/api/auth/login", json=corpo)

    # Assert
    assert resposta.status_code == 200
    assert resposta.json()["usuario"]["tipoUsuario"] == 1


async def test_deveria_responder_sucesso_generico_quando_email_do_esqueci_senha_nao_existir(
    client: httpx.AsyncClient,
):
    # Arrange
    corpo = {"email": "ninguem@exemplo.com"}

    # Act
    resposta = await client.post("/api/auth/esqueci-senha", json=corpo)

    # Assert
    assert resposta.status_code == 200
    assert "Se existir uma conta" in resposta.json()["mensagem"]


async def test_deveria_retornar_400_quando_esqueci_senha_vier_sem_email(client: httpx.AsyncClient):
    # Arrange
    corpo = {"email": "   "}

    # Act
    resposta = await client.post("/api/auth/esqueci-senha", json=corpo)

    # Assert
    assert resposta.status_code == 400
    assert resposta.json()["message"] == "Informe o e-mail."


async def test_deveria_retornar_422_com_mensagem_quando_payload_do_registro_for_invalido(
    client: httpx.AsyncClient,
):
    # Arrange
    corpo = {"nome": "", "email": "x@exemplo.com", "senha": "abc"}

    # Act
    resposta = await client.post("/api/auth/registro", json=corpo)

    # Assert
    assert resposta.status_code == 422
    assert resposta.json()["message"]


async def test_deveria_retornar_401_quando_rota_protegida_for_chamada_sem_token(
    client: httpx.AsyncClient,
):
    # Arrange / Act
    resposta = await client.get("/api/despesas")

    # Assert
    assert resposta.status_code == 401


async def test_deveria_retornar_401_quando_token_for_invalido(client: httpx.AsyncClient):
    # Arrange
    headers = {"Authorization": "Bearer token-invalido"}

    # Act
    resposta = await client.get("/api/despesas", headers=headers)

    # Assert
    assert resposta.status_code == 401


async def test_deveria_registrar_usuarios_distintos_quando_emails_forem_diferentes(
    client: httpx.AsyncClient, ana: dict
):
    # Arrange / Act
    outro = await registrar(client, "carla@exemplo.com", "Carla")

    # Assert
    assert outro["usuario"]["id"] != ana["usuario"]["id"]
