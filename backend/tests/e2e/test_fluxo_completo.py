"""Jornada completa do usuário pela API (equivalente aos fluxos críticos do frontend)."""

import httpx


async def test_deveria_percorrer_a_jornada_completa_do_cadastro_ao_plano_de_investimento(
    client: httpx.AsyncClient,
):
    # Arrange: cadastro e login
    registro = await client.post(
        "/api/auth/registro",
        json={"nome": "Marina", "email": "marina@exemplo.com", "senha": "Senha@123"},
    )
    assert registro.status_code == 200
    login = await client.post(
        "/api/auth/login", json={"email": "marina@exemplo.com", "senha": "Senha@123"}
    )
    headers = {"Authorization": f"Bearer {login.json()['token']}"}

    # Act: organiza categorias, lança receitas/despesas e consulta o resumo
    salario = (
        await client.get("/api/categorias/sistema", params={"tipo": 0}, headers=headers)
    ).json()
    mercado = (
        await client.post("/api/categorias", json={"nome": "Mercado", "tipo": 1}, headers=headers)
    ).json()
    await client.post(
        "/api/receitas",
        json={
            "valor": 5000,
            "data": "2099-03-05T00:00:00Z",
            "descricao": "Salário",
            "categoriaId": salario[0]["id"],
        },
        headers=headers,
    )
    await client.post(
        "/api/despesas",
        json={
            "valor": 1200.75,
            "data": "2099-03-08T00:00:00Z",
            "descricao": "Compras do mês",
            "categoriaId": mercado["id"],
        },
        headers=headers,
    )
    resumo = await client.get("/api/dashboard/resumo-mensal", headers=headers)
    plano = await client.post(
        "/api/planos-investimento",
        json={
            "nome": "Reserva",
            "valorInicial": 2000,
            "aporteMensal": 500,
            "taxaAnual": 10,
            "prazoAnos": 2,
            "perfilRisco": 0,
            "objetivo": 0,
        },
        headers=headers,
    )
    recomendacao = await client.get(
        f"/api/planos-investimento/{plano.json()['id']}/recomendacao", headers=headers
    )

    # Assert
    assert resumo.json() == [
        {
            "ano": 2099,
            "mes": 3,
            "totalReceitas": 5000.0,
            "totalDespesas": 1200.75,
            "totalDespesasFixas": 0.0,
            "totalDespesasVariaveis": 1200.75,
            "economizado": 3799.25,
        }
    ]
    assert recomendacao.status_code == 200
    assert recomendacao.json()["carteiraNome"] == "Reserva de emergência conservadora"


async def test_deveria_impedir_que_root_acesse_dados_financeiros_de_clientes(
    client: httpx.AsyncClient, ana: dict
):
    # Arrange
    await client.post(
        "/api/despesas",
        json={"valor": 10, "data": "2026-03-10T00:00:00Z", "descricao": "Café"},
        headers=ana["headers"],
    )
    login = await client.post(
        "/api/auth/login", json={"email": "root@financecontrol.local", "senha": "Root@123"}
    )
    headers_root = {"Authorization": f"Bearer {login.json()['token']}"}

    # Act: Root enxerga apenas a própria conta (nenhum lançamento de clientes)
    despesas = await client.get("/api/despesas", headers=headers_root)

    # Assert
    assert despesas.json() == []
