import httpx
import pytest

ROTAS = ["/api/despesas", "/api/receitas"]


def _lancamento(**campos) -> dict:
    padrao = {"valor": 150.5, "data": "2026-03-10T12:00:00Z", "descricao": "Mercado"}
    return {**padrao, **campos}


@pytest.mark.parametrize("rota", ROTAS)
async def test_deveria_criar_lancamento_com_201_e_valor_numerico_quando_dados_forem_validos(
    client: httpx.AsyncClient, ana: dict, rota: str
):
    # Arrange
    corpo = _lancamento()

    # Act
    resposta = await client.post(rota, json=corpo, headers=ana["headers"])

    # Assert
    assert resposta.status_code == 201
    dados = resposta.json()
    assert dados["valor"] == 150.5
    assert dados["usuarioId"] == ana["usuario"]["id"]
    assert dados["categoriaNome"] is None
    assert dados["data"].endswith("Z")
    assert resposta.headers["location"].endswith(f"{rota}/{dados['id']}")


@pytest.mark.parametrize("rota", ROTAS)
async def test_deveria_devolver_tipo_fixo_quando_lancamento_for_criado_como_fixo(
    client: httpx.AsyncClient, ana: dict, rota: str
):
    # Arrange / Act
    resposta = await client.post(rota, json=_lancamento(tipo=0), headers=ana["headers"])

    # Assert
    assert resposta.json()["tipo"] == 0


@pytest.mark.parametrize("rota", ROTAS)
async def test_deveria_devolver_tipo_nulo_quando_lancamento_nao_informar_tipo(
    client: httpx.AsyncClient, ana: dict, rota: str
):
    # Arrange / Act
    resposta = await client.post(rota, json=_lancamento(), headers=ana["headers"])

    # Assert
    assert resposta.json()["tipo"] is None


@pytest.mark.parametrize("rota", ROTAS)
async def test_deveria_devolver_nome_da_categoria_quando_lancamento_usar_categoria_do_sistema(
    client: httpx.AsyncClient, ana: dict, rota: str
):
    # Arrange
    sistema = (await client.get("/api/categorias/sistema", headers=ana["headers"])).json()
    categoria = sistema[0]

    # Act
    resposta = await client.post(
        rota, json=_lancamento(categoriaId=categoria["id"]), headers=ana["headers"]
    )

    # Assert
    assert resposta.status_code == 201
    assert resposta.json()["categoriaNome"] == categoria["nome"]


@pytest.mark.parametrize("rota", ROTAS)
async def test_deveria_retornar_400_quando_lancamento_usar_categoria_de_outro_usuario(
    client: httpx.AsyncClient, ana: dict, bruno: dict, rota: str
):
    # Arrange
    categoria = await client.post(
        "/api/categorias", json={"nome": "Privada", "tipo": 1}, headers=bruno["headers"]
    )

    # Act
    resposta = await client.post(
        rota, json=_lancamento(categoriaId=categoria.json()["id"]), headers=ana["headers"]
    )

    # Assert
    assert resposta.status_code == 400
    assert resposta.json()["message"] == "Categoria inválida."


@pytest.mark.parametrize("rota", ROTAS)
async def test_deveria_listar_apenas_lancamentos_do_usuario_do_mais_recente_ao_mais_antigo(
    client: httpx.AsyncClient, ana: dict, bruno: dict, rota: str
):
    # Arrange
    await client.post(rota, json=_lancamento(data="2026-01-05T00:00:00Z"), headers=ana["headers"])
    await client.post(rota, json=_lancamento(data="2026-03-05T00:00:00Z"), headers=ana["headers"])
    await client.post(rota, json=_lancamento(descricao="do Bruno"), headers=bruno["headers"])

    # Act
    resposta = await client.get(rota, headers=ana["headers"])

    # Assert
    datas = [item["data"] for item in resposta.json()]
    assert len(datas) == 2
    assert datas == sorted(datas, reverse=True)


@pytest.mark.parametrize("rota", ROTAS)
async def test_deveria_filtrar_lancamentos_pelo_periodo_quando_informar_data_inicio_e_data_fim(
    client: httpx.AsyncClient, ana: dict, rota: str
):
    # Arrange
    for data in ("2026-01-10T00:00:00Z", "2026-02-10T00:00:00Z", "2026-03-10T00:00:00Z"):
        await client.post(rota, json=_lancamento(data=data), headers=ana["headers"])

    # Act
    resposta = await client.get(
        rota,
        params={"dataInicio": "2026-02-01T00:00:00Z", "dataFim": "2026-02-28T23:59:59Z"},
        headers=ana["headers"],
    )

    # Assert
    assert [item["data"][:10] for item in resposta.json()] == ["2026-02-10"]


@pytest.mark.parametrize("rota", ROTAS)
async def test_deveria_retornar_404_quando_consultar_lancamento_de_outro_usuario(
    client: httpx.AsyncClient, ana: dict, bruno: dict, rota: str
):
    # Arrange
    criado = await client.post(rota, json=_lancamento(), headers=ana["headers"])

    # Act
    resposta = await client.get(f"{rota}/{criado.json()['id']}", headers=bruno["headers"])

    # Assert
    assert resposta.status_code == 404


@pytest.mark.parametrize("rota", ROTAS)
async def test_deveria_atualizar_lancamento_quando_solicitante_for_o_dono(
    client: httpx.AsyncClient, ana: dict, rota: str
):
    # Arrange
    criado = (await client.post(rota, json=_lancamento(), headers=ana["headers"])).json()
    categoria = (await client.get("/api/categorias/sistema", headers=ana["headers"])).json()[0]

    # Act
    resposta = await client.put(
        f"{rota}/{criado['id']}",
        json=_lancamento(valor=99.99, descricao="Editado", categoriaId=categoria["id"]),
        headers=ana["headers"],
    )

    # Assert
    assert resposta.status_code == 200
    dados = resposta.json()
    assert dados["valor"] == 99.99
    assert dados["descricao"] == "Editado"
    assert dados["categoriaNome"] == categoria["nome"]


@pytest.mark.parametrize("rota", ROTAS)
async def test_deveria_retornar_404_quando_atualizar_lancamento_de_outro_usuario(
    client: httpx.AsyncClient, ana: dict, bruno: dict, rota: str
):
    # Arrange
    criado = (await client.post(rota, json=_lancamento(), headers=ana["headers"])).json()

    # Act
    resposta = await client.put(
        f"{rota}/{criado['id']}", json=_lancamento(), headers=bruno["headers"]
    )

    # Assert
    assert resposta.status_code == 404


@pytest.mark.parametrize("rota", ROTAS)
async def test_deveria_excluir_lancamento_com_204_e_nao_listar_mais_quando_solicitante_for_o_dono(
    client: httpx.AsyncClient, ana: dict, rota: str
):
    # Arrange
    criado = (await client.post(rota, json=_lancamento(), headers=ana["headers"])).json()

    # Act
    resposta = await client.delete(f"{rota}/{criado['id']}", headers=ana["headers"])

    # Assert
    assert resposta.status_code == 204
    assert (await client.get(rota, headers=ana["headers"])).json() == []


@pytest.mark.parametrize("rota", ROTAS)
async def test_deveria_retornar_404_quando_excluir_lancamento_de_outro_usuario(
    client: httpx.AsyncClient, ana: dict, bruno: dict, rota: str
):
    # Arrange
    criado = (await client.post(rota, json=_lancamento(), headers=ana["headers"])).json()

    # Act
    resposta = await client.delete(f"{rota}/{criado['id']}", headers=bruno["headers"])

    # Assert
    assert resposta.status_code == 404


async def test_deveria_manter_receitas_e_despesas_em_tabelas_separadas(
    client: httpx.AsyncClient, ana: dict
):
    # Arrange
    await client.post("/api/receitas", json=_lancamento(), headers=ana["headers"])

    # Act
    despesas = await client.get("/api/despesas", headers=ana["headers"])

    # Assert
    assert despesas.json() == []


async def test_deveria_resumir_receitas_despesas_e_economia_por_mes_quando_consultar_dashboard(
    client: httpx.AsyncClient, ana: dict
):
    # Arrange: datas futuras garantem a inclusão independente do dia em que o teste roda
    h = ana["headers"]
    await client.post(
        "/api/receitas", json=_lancamento(valor=1000, data="2099-01-10T00:00:00Z"), headers=h
    )
    await client.post(
        "/api/receitas", json=_lancamento(valor=500, data="2099-02-10T00:00:00Z"), headers=h
    )
    await client.post(
        "/api/despesas", json=_lancamento(valor=300, data="2099-01-20T00:00:00Z"), headers=h
    )

    # Act
    resposta = await client.get("/api/dashboard/resumo-mensal", headers=h)

    # Assert
    assert resposta.status_code == 200
    assert resposta.json() == [
        {
            "ano": 2099,
            "mes": 1,
            "totalReceitas": 1000.0,
            "totalDespesas": 300.0,
            "totalDespesasFixas": 0.0,
            "totalDespesasVariaveis": 300.0,
            "economizado": 700.0,
        },
        {
            "ano": 2099,
            "mes": 2,
            "totalReceitas": 500.0,
            "totalDespesas": 0.0,
            "totalDespesasFixas": 0.0,
            "totalDespesasVariaveis": 0.0,
            "economizado": 500.0,
        },
    ]


async def test_deveria_separar_despesas_fixas_e_variaveis_no_resumo_mensal(
    client: httpx.AsyncClient, ana: dict
):
    # Arrange: uma despesa fixa, uma variável e uma sem classificação (tratada como variável)
    h = ana["headers"]
    await client.post(
        "/api/despesas",
        json=_lancamento(valor=200, data="2099-05-05T00:00:00Z", tipo=0),
        headers=h,
    )
    await client.post(
        "/api/despesas",
        json=_lancamento(valor=50, data="2099-05-06T00:00:00Z", tipo=1),
        headers=h,
    )
    await client.post(
        "/api/despesas", json=_lancamento(valor=30, data="2099-05-07T00:00:00Z"), headers=h
    )

    # Act
    resposta = await client.get("/api/dashboard/resumo-mensal", headers=h)

    # Assert
    mes = next(r for r in resposta.json() if r["mes"] == 5)
    assert mes["totalDespesas"] == 280.0
    assert mes["totalDespesasFixas"] == 200.0
    assert mes["totalDespesasVariaveis"] == 80.0


async def test_deveria_ignorar_lancamentos_anteriores_ao_periodo_quando_informar_ultimos_meses(
    client: httpx.AsyncClient, ana: dict
):
    # Arrange
    h = ana["headers"]
    await client.post("/api/receitas", json=_lancamento(data="2000-01-10T00:00:00Z"), headers=h)

    # Act
    resposta = await client.get(
        "/api/dashboard/resumo-mensal", params={"ultimosMeses": 6}, headers=h
    )

    # Assert
    assert resposta.json() == []


async def test_deveria_isolar_o_resumo_mensal_por_usuario(
    client: httpx.AsyncClient, ana: dict, bruno: dict
):
    # Arrange
    await client.post(
        "/api/receitas", json=_lancamento(data="2099-01-10T00:00:00Z"), headers=ana["headers"]
    )

    # Act
    resposta = await client.get("/api/dashboard/resumo-mensal", headers=bruno["headers"])

    # Assert
    assert resposta.json() == []
