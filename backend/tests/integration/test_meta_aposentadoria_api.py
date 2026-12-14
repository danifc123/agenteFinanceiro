"""Rotas /api/meta-aposentadoria: cadastro, consulta, atualização e remoção (retirement-goal)."""

from datetime import date

import httpx
import pytest
from fastapi import FastAPI

from app.dependencies import get_hoje

_ROTA = "/api/meta-aposentadoria"
HOJE = date(2026, 12, 14)


@pytest.fixture(autouse=True)
def hoje_fixo(api: FastAPI) -> None:
    api.dependency_overrides[get_hoje] = lambda: HOJE


def _corpo(**extras: object) -> dict[str, object]:
    base: dict[str, object] = {
        "dataNascimento": "1991-06-01",  # 35 anos em 14/12/2026
        "idadeDesejada": 55,
        "rendaMensalDesejada": 8000.00,
    }
    return {**base, **extras}


async def test_cadastro_bem_sucedido_guarda_a_meta_e_devolve_a_idade_calculada(
    client: httpx.AsyncClient, ana: dict
) -> None:
    resposta = await client.post(_ROTA, json=_corpo(), headers=ana["headers"])

    assert resposta.status_code == 201
    assert resposta.json() == {
        "dataNascimento": "1991-06-01",
        "idadeAtual": 35,
        "idadeDesejada": 55,
        "rendaMensalDesejada": 8000.0,
        "atualizadoEm": resposta.json()["atualizadoEm"],
    }
    consulta = await client.get(_ROTA, headers=ana["headers"])
    assert consulta.status_code == 200
    assert consulta.json()["idadeDesejada"] == 55


@pytest.mark.parametrize("desejada", [35, 30])
async def test_idade_desejada_menor_ou_igual_a_atual_responde_422_com_a_regra(
    client: httpx.AsyncClient, ana: dict, desejada: int
) -> None:
    resposta = await client.post(_ROTA, json=_corpo(idadeDesejada=desejada), headers=ana["headers"])

    assert resposta.status_code == 422
    assert "maior que a idade atual" in resposta.json()["message"]
    assert (await client.get(_ROTA, headers=ana["headers"])).status_code == 404


async def test_idade_desejada_de_101_responde_422_informando_o_maximo_de_100(
    client: httpx.AsyncClient, ana: dict
) -> None:
    resposta = await client.post(_ROTA, json=_corpo(idadeDesejada=101), headers=ana["headers"])

    assert resposta.status_code == 422
    assert "100" in resposta.json()["message"]


@pytest.mark.parametrize("nascimento", ["2008-12-15", "1945-12-14"])
async def test_idade_atual_de_17_ou_81_responde_422_informando_a_faixa(
    client: httpx.AsyncClient, ana: dict, nascimento: str
) -> None:
    resposta = await client.post(
        _ROTA, json=_corpo(dataNascimento=nascimento, idadeDesejada=90), headers=ana["headers"]
    )

    assert resposta.status_code == 422
    assert "18" in resposta.json()["message"]
    assert "80" in resposta.json()["message"]


async def test_data_de_nascimento_no_futuro_responde_422(
    client: httpx.AsyncClient, ana: dict
) -> None:
    resposta = await client.post(
        _ROTA, json=_corpo(dataNascimento="2026-12-15"), headers=ana["headers"]
    )

    assert resposta.status_code == 422
    assert "futuro" in resposta.json()["message"]


@pytest.mark.parametrize("renda", [0, -1, -0.01])
async def test_renda_zero_ou_negativa_responde_422(
    client: httpx.AsyncClient, ana: dict, renda: float
) -> None:
    resposta = await client.post(
        _ROTA, json=_corpo(rendaMensalDesejada=renda), headers=ana["headers"]
    )

    assert resposta.status_code == 422
    assert "renda" in resposta.json()["message"]


@pytest.mark.parametrize(
    "extras",
    [
        {"dataNascimento": "nao-e-data"},
        {"idadeDesejada": "cinquenta"},
        {"idadeDesejada": 55.5},
        {"rendaMensalDesejada": "muito"},
        {"rendaMensalDesejada": 8000.123},
        {"rendaMensalDesejada": 10**17},
    ],
)
async def test_formato_invalido_responde_422(
    client: httpx.AsyncClient, ana: dict, extras: dict[str, object]
) -> None:
    resposta = await client.post(_ROTA, json=_corpo(**extras), headers=ana["headers"])

    assert resposta.status_code == 422


@pytest.mark.parametrize("campo", ["dataNascimento", "idadeDesejada", "rendaMensalDesejada"])
async def test_campo_ausente_responde_422_informando_qual(
    client: httpx.AsyncClient, ana: dict, campo: str
) -> None:
    corpo = _corpo()
    del corpo[campo]

    resposta = await client.post(_ROTA, json=corpo, headers=ana["headers"])

    assert resposta.status_code == 422
    assert campo in resposta.json()["message"]


async def test_segunda_meta_responde_400_dizendo_que_so_existe_uma_por_usuario(
    client: httpx.AsyncClient, ana: dict
) -> None:
    await client.post(_ROTA, json=_corpo(), headers=ana["headers"])

    resposta = await client.post(_ROTA, json=_corpo(idadeDesejada=60), headers=ana["headers"])

    assert resposta.status_code == 400
    assert "uma meta por usuário" in resposta.json()["message"]
    assert (await client.get(_ROTA, headers=ana["headers"])).json()["idadeDesejada"] == 55


async def test_consulta_sem_meta_responde_404(client: httpx.AsyncClient, ana: dict) -> None:
    resposta = await client.get(_ROTA, headers=ana["headers"])

    assert resposta.status_code == 404
    assert "message" in resposta.json()


async def test_atualizacao_mostra_o_novo_valor_na_consulta_seguinte(
    client: httpx.AsyncClient, ana: dict
) -> None:
    await client.post(_ROTA, json=_corpo(), headers=ana["headers"])

    atualizacao = await client.put(
        _ROTA, json=_corpo(rendaMensalDesejada=12000.50), headers=ana["headers"]
    )

    assert atualizacao.status_code == 200
    consulta = await client.get(_ROTA, headers=ana["headers"])
    assert consulta.json()["rendaMensalDesejada"] == 12000.5


async def test_atualizacao_invalida_responde_422_e_a_meta_anterior_continua(
    client: httpx.AsyncClient, ana: dict
) -> None:
    await client.post(_ROTA, json=_corpo(), headers=ana["headers"])

    resposta = await client.put(_ROTA, json=_corpo(idadeDesejada=20), headers=ana["headers"])

    assert resposta.status_code == 422
    assert (await client.get(_ROTA, headers=ana["headers"])).json()["idadeDesejada"] == 55


async def test_atualizar_sem_meta_responde_404(client: httpx.AsyncClient, ana: dict) -> None:
    resposta = await client.put(_ROTA, json=_corpo(), headers=ana["headers"])

    assert resposta.status_code == 404


async def test_apagar_responde_204_e_a_consulta_seguinte_informa_que_nao_ha_meta(
    client: httpx.AsyncClient, ana: dict
) -> None:
    await client.post(_ROTA, json=_corpo(), headers=ana["headers"])

    resposta = await client.delete(_ROTA, headers=ana["headers"])

    assert resposta.status_code == 204
    assert (await client.get(_ROTA, headers=ana["headers"])).status_code == 404


async def test_apagar_sem_meta_responde_404(client: httpx.AsyncClient, ana: dict) -> None:
    assert (await client.delete(_ROTA, headers=ana["headers"])).status_code == 404


async def test_idade_atual_acompanha_a_data_de_hoje(
    api: FastAPI, client: httpx.AsyncClient, ana: dict
) -> None:
    await client.post(_ROTA, json=_corpo(), headers=ana["headers"])
    api.dependency_overrides[get_hoje] = lambda: date(2027, 6, 1)  # aniversário de 36

    consulta = await client.get(_ROTA, headers=ana["headers"])

    assert consulta.json()["idadeAtual"] == 36
