import httpx
import pytest


def _recomendacao(**campos) -> dict:
    padrao = {
        "perfilRisco": 1,
        "objetivo": 1,
        "prazoAnos": 5,
        "valorInicial": 1000,
        "aporteMensal": 200,
    }
    return {**padrao, **campos}


def _plano(**campos) -> dict:
    padrao = {
        "nome": "Casa própria",
        "valorInicial": 1000,
        "aporteMensal": 200,
        "taxaAnual": 8,
        "prazoAnos": 5,
        "perfilRisco": 1,
        "objetivo": 1,
    }
    return {**padrao, **campos}


# region recomendacao
@pytest.mark.parametrize(
    ("perfil", "objetivo", "prazo", "carteira", "classes"),
    [
        (0, 0, 1, "Reserva de emergência conservadora", 3),
        (1, 1, 5, "Objetivo de médio prazo moderado", 5),
        (2, 2, 20, "Aposentadoria de longo prazo agressiva", 5),
    ],
)
async def test_deveria_recomendar_a_carteira_padrao_quando_perfil_objetivo_e_prazo_combinarem(
    client: httpx.AsyncClient, ana: dict, perfil, objetivo, prazo, carteira, classes
):
    # Arrange
    corpo = _recomendacao(perfilRisco=perfil, objetivo=objetivo, prazoAnos=prazo)

    # Act
    resposta = await client.post(
        "/api/investimentos/recomendacao", json=corpo, headers=ana["headers"]
    )

    # Assert
    assert resposta.status_code == 200
    dados = resposta.json()
    assert dados["carteiraNome"] == carteira
    assert len(dados["alocacoes"]) == classes
    assert sum(a["percentual"] for a in dados["alocacoes"]) == 100
    assert dados["resumoTexto"]


async def test_deveria_retornar_404_quando_nao_houver_carteira_para_o_prazo_informado(
    client: httpx.AsyncClient, ana: dict
):
    # Arrange: carteira moderada de médio prazo só vale até 7 anos
    corpo = _recomendacao(prazoAnos=12)

    # Act
    resposta = await client.post(
        "/api/investimentos/recomendacao", json=corpo, headers=ana["headers"]
    )

    # Assert
    assert resposta.status_code == 404
    assert "carteira modelo compatível" in resposta.json()["message"]


async def test_deveria_retornar_400_quando_recomendacao_vier_com_prazo_menor_que_um(
    client: httpx.AsyncClient, ana: dict
):
    # Arrange / Act
    resposta = await client.post(
        "/api/investimentos/recomendacao", json=_recomendacao(prazoAnos=0), headers=ana["headers"]
    )

    # Assert
    assert resposta.status_code == 400


async def test_deveria_retornar_401_quando_recomendacao_for_pedida_sem_token(
    client: httpx.AsyncClient,
):
    # Arrange / Act
    resposta = await client.post("/api/investimentos/recomendacao", json=_recomendacao())

    # Assert
    assert resposta.status_code == 401


# endregion


# region planos
async def test_deveria_criar_plano_com_201_quando_dados_forem_validos(
    client: httpx.AsyncClient, ana: dict
):
    # Arrange / Act
    resposta = await client.post("/api/planos-investimento", json=_plano(), headers=ana["headers"])

    # Assert
    assert resposta.status_code == 201
    dados = resposta.json()
    assert dados["nome"] == "Casa própria"
    assert dados["taxaAnual"] == 8
    assert dados["criadoEm"].endswith("Z")
    assert resposta.headers["location"].endswith(f"/api/planos-investimento/{dados['id']}")


async def test_deveria_retornar_400_quando_plano_tiver_prazo_menor_que_um(
    client: httpx.AsyncClient, ana: dict
):
    # Arrange / Act
    resposta = await client.post(
        "/api/planos-investimento", json=_plano(prazoAnos=0), headers=ana["headers"]
    )

    # Assert
    assert resposta.status_code == 400
    assert "prazo em anos" in resposta.json()["message"]


async def test_deveria_listar_apenas_planos_do_usuario_do_mais_recente_ao_mais_antigo(
    client: httpx.AsyncClient, ana: dict, bruno: dict
):
    # Arrange
    await client.post(
        "/api/planos-investimento", json=_plano(nome="Primeiro"), headers=ana["headers"]
    )
    await client.post(
        "/api/planos-investimento", json=_plano(nome="Segundo"), headers=ana["headers"]
    )
    await client.post(
        "/api/planos-investimento", json=_plano(nome="Do Bruno"), headers=bruno["headers"]
    )

    # Act
    resposta = await client.get("/api/planos-investimento", headers=ana["headers"])

    # Assert
    assert [p["nome"] for p in resposta.json()] == ["Segundo", "Primeiro"]


async def test_deveria_retornar_404_quando_consultar_plano_de_outro_usuario(
    client: httpx.AsyncClient, ana: dict, bruno: dict
):
    # Arrange
    criado = (
        await client.post("/api/planos-investimento", json=_plano(), headers=ana["headers"])
    ).json()

    # Act
    resposta = await client.get(
        f"/api/planos-investimento/{criado['id']}", headers=bruno["headers"]
    )

    # Assert
    assert resposta.status_code == 404


async def test_deveria_recomendar_carteira_a_partir_do_plano_salvo(
    client: httpx.AsyncClient, ana: dict
):
    # Arrange
    criado = (
        await client.post("/api/planos-investimento", json=_plano(), headers=ana["headers"])
    ).json()

    # Act
    resposta = await client.get(
        f"/api/planos-investimento/{criado['id']}/recomendacao", headers=ana["headers"]
    )

    # Assert
    assert resposta.status_code == 200
    assert resposta.json()["carteiraNome"] == "Objetivo de médio prazo moderado"


async def test_deveria_retornar_404_na_recomendacao_quando_plano_nao_tiver_carteira_compativel(
    client: httpx.AsyncClient, ana: dict
):
    # Arrange
    criado = (
        await client.post(
            "/api/planos-investimento", json=_plano(prazoAnos=12), headers=ana["headers"]
        )
    ).json()

    # Act
    resposta = await client.get(
        f"/api/planos-investimento/{criado['id']}/recomendacao", headers=ana["headers"]
    )

    # Assert
    assert resposta.status_code == 404
    assert "compatível com este plano" in resposta.json()["message"]


# endregion
