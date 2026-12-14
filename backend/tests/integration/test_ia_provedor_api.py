"""Rotas /api/ia/provedor: sempre sobre o usuário do token, sem id na URL (spec ai-provider)."""

import httpx
import pytest
from cryptography.fernet import Fernet
from fastapi import FastAPI

from app.config import Settings, get_settings

_ROTA = "/api/ia/provedor"
_CHAVE = "sk-chave-secreta-ABCD1234"
_OUTRA_CHAVE = "sk-outra-chave-WXYZ9876"


@pytest.fixture(autouse=True)
def ia_habilitada(api: FastAPI, settings: Settings) -> None:
    com_ia = settings.model_copy(update={"ia_chaves_criptografia": Fernet.generate_key().decode()})
    api.dependency_overrides[get_settings] = lambda: com_ia


def _corpo(**extras: object) -> dict[str, object]:
    base: dict[str, object] = {
        "provedor": 0,
        "modelo": "modelo-x",
        "chaveApi": _CHAVE,
        "consentimento": True,
    }
    return {**base, **extras}


async def test_cadastro_responde_201_sem_a_chave_e_com_os_4_ultimos_caracteres(
    client: httpx.AsyncClient, ana: dict
) -> None:
    resposta = await client.post(_ROTA, json=_corpo(), headers=ana["headers"])

    assert resposta.status_code == 201
    corpo = resposta.json()
    assert corpo["provedor"] == 0
    assert corpo["modelo"] == "modelo-x"
    assert corpo["chaveFinal4"] == "1234"
    assert _CHAVE not in resposta.text


async def test_consulta_devolve_a_configuracao_do_proprio_usuario(
    client: httpx.AsyncClient, ana: dict
) -> None:
    await client.post(_ROTA, json=_corpo(modelo="modelo-y"), headers=ana["headers"])

    resposta = await client.get(_ROTA, headers=ana["headers"])

    assert resposta.status_code == 200
    assert resposta.json()["modelo"] == "modelo-y"
    assert _CHAVE not in resposta.text


async def test_consulta_sem_configuracao_responde_404(client: httpx.AsyncClient, ana: dict) -> None:
    resposta = await client.get(_ROTA, headers=ana["headers"])

    assert resposta.status_code == 404
    assert "message" in resposta.json()


async def test_segunda_configuracao_responde_400_dizendo_que_so_existe_uma(
    client: httpx.AsyncClient, ana: dict
) -> None:
    await client.post(_ROTA, json=_corpo(), headers=ana["headers"])

    resposta = await client.post(_ROTA, json=_corpo(provedor=2), headers=ana["headers"])

    assert resposta.status_code == 400
    assert "uma configuração por usuário" in resposta.json()["message"]


async def test_substituicao_troca_a_chave_e_responde_com_o_novo_final(
    client: httpx.AsyncClient, ana: dict
) -> None:
    await client.post(_ROTA, json=_corpo(), headers=ana["headers"])

    resposta = await client.put(_ROTA, json=_corpo(chaveApi=_OUTRA_CHAVE), headers=ana["headers"])

    assert resposta.status_code == 200
    assert resposta.json()["chaveFinal4"] == "9876"
    consulta = await client.get(_ROTA, headers=ana["headers"])
    assert consulta.json()["chaveFinal4"] == "9876"


async def test_troca_de_provedor_sem_consentimento_responde_422_e_a_anterior_continua(
    client: httpx.AsyncClient, ana: dict
) -> None:
    await client.post(_ROTA, json=_corpo(), headers=ana["headers"])

    resposta = await client.put(
        _ROTA, json=_corpo(provedor=2, consentimento=False), headers=ana["headers"]
    )

    assert resposta.status_code == 422
    assert "consentimento" in resposta.json()["message"]
    assert (await client.get(_ROTA, headers=ana["headers"])).json()["provedor"] == 0


async def test_remocao_responde_204_e_a_consulta_seguinte_responde_404(
    client: httpx.AsyncClient, ana: dict
) -> None:
    await client.post(_ROTA, json=_corpo(), headers=ana["headers"])

    resposta = await client.delete(_ROTA, headers=ana["headers"])

    assert resposta.status_code == 204
    assert (await client.get(_ROTA, headers=ana["headers"])).status_code == 404


@pytest.mark.parametrize("metodo", ["POST", "GET", "PUT", "DELETE"])
async def test_sem_token_responde_401_e_nada_e_guardado(
    client: httpx.AsyncClient, ana: dict, metodo: str
) -> None:
    corpo = _corpo() if metodo in {"POST", "PUT"} else None

    resposta = await client.request(metodo, _ROTA, json=corpo)

    assert resposta.status_code == 401
    assert (await client.get(_ROTA, headers=ana["headers"])).status_code == 404


async def test_usuario_nunca_enxerga_nem_altera_a_configuracao_de_outro(
    client: httpx.AsyncClient, ana: dict, bruno: dict
) -> None:
    await client.post(_ROTA, json=_corpo(), headers=ana["headers"])

    consulta = await client.get(_ROTA, headers=bruno["headers"])
    alteracao = await client.put(_ROTA, json=_corpo(modelo="invasor"), headers=bruno["headers"])
    remocao = await client.delete(_ROTA, headers=bruno["headers"])

    assert consulta.status_code == 404
    assert alteracao.status_code == 404
    assert remocao.status_code == 404
    da_ana = (await client.get(_ROTA, headers=ana["headers"])).json()
    assert da_ana["modelo"] == "modelo-x"


async def test_cada_usuario_tem_a_sua_configuracao_sem_misturar(
    client: httpx.AsyncClient, ana: dict, bruno: dict
) -> None:
    await client.post(_ROTA, json=_corpo(modelo="da-ana"), headers=ana["headers"])
    await client.post(_ROTA, json=_corpo(modelo="do-bruno", provedor=1), headers=bruno["headers"])

    assert (await client.get(_ROTA, headers=ana["headers"])).json()["modelo"] == "da-ana"
    assert (await client.get(_ROTA, headers=bruno["headers"])).json()["modelo"] == "do-bruno"


async def test_generico_com_endereco_interno_digitado_e_recusado_com_422_ou_400(
    client: httpx.AsyncClient, ana: dict
) -> None:
    resposta = await client.post(
        _ROTA,
        json=_corpo(provedor=3, enderecoBase="https://127.0.0.1/v1"),
        headers=ana["headers"],
    )

    assert resposta.status_code == 400
    assert "rede interna" in resposta.json()["message"]
    assert (await client.get(_ROTA, headers=ana["headers"])).status_code == 404
