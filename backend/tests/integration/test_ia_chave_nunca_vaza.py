"""A chave de API nunca volta em resposta, erro ou log (spec ai-provider)."""

import logging

import httpx
import pytest
from cryptography.fernet import Fernet
from fastapi import FastAPI

from app.config import Settings, get_settings

_ROTA = "/api/ia/provedor"
_CHAVE = "sk-ultra-secreta-QWER5678"
_OUTRA_CHAVE = "sk-outra-ultra-secreta-TYUI4321"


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


def _exigir_captura_funcionando(caplog: pytest.LogCaptureFixture) -> None:
    """A aplicação hoje não loga nesses fluxos; um registro-canário prova que a captura vê tudo."""
    logging.getLogger("app.ia").debug("canario-de-captura")
    assert "canario-de-captura" in caplog.text


def _sem_chave(resposta: httpx.Response) -> None:
    assert _CHAVE not in resposta.text
    assert _OUTRA_CHAVE not in resposta.text
    assert _CHAVE not in str(dict(resposta.headers))


@pytest.mark.parametrize(
    ("corpo", "status"),
    [
        (_corpo(consentimento=False), 422),
        (_corpo(provedor=99), 422),
        (_corpo(modelo=""), 422),
        (_corpo(provedor=0, enderecoBase="https://api.exemplo.com"), 422),
        (_corpo(provedor=3), 422),
        (_corpo(provedor=3, enderecoBase="https://127.0.0.1/v1"), 400),
        (_corpo(provedor=3, enderecoBase="http://api.exemplo.com/v1"), 400),
    ],
    ids=[
        "sem_consentimento",
        "provedor_invalido",
        "modelo_vazio",
        "nativo_com_endereco",
        "generico_sem_endereco",
        "endereco_interno",
        "sem_https",
    ],
)
async def test_resposta_de_erro_de_cadastro_nao_contem_a_chave(
    client: httpx.AsyncClient, ana: dict, corpo: dict[str, object], status: int
) -> None:
    resposta = await client.post(_ROTA, json=corpo, headers=ana["headers"])

    assert resposta.status_code == status
    _sem_chave(resposta)


async def test_resposta_de_erro_de_segunda_configuracao_nao_contem_a_chave(
    client: httpx.AsyncClient, ana: dict
) -> None:
    await client.post(_ROTA, json=_corpo(), headers=ana["headers"])

    resposta = await client.post(_ROTA, json=_corpo(chaveApi=_OUTRA_CHAVE), headers=ana["headers"])

    assert resposta.status_code == 400
    _sem_chave(resposta)


async def test_resposta_de_erro_de_substituicao_nao_contem_a_chave(
    client: httpx.AsyncClient, ana: dict
) -> None:
    await client.post(_ROTA, json=_corpo(), headers=ana["headers"])

    resposta = await client.put(
        _ROTA, json=_corpo(chaveApi=_OUTRA_CHAVE, consentimento=False), headers=ana["headers"]
    )

    assert resposta.status_code == 422
    _sem_chave(resposta)


async def test_respostas_de_sucesso_e_consulta_mostram_so_os_4_ultimos_caracteres(
    client: httpx.AsyncClient, ana: dict
) -> None:
    cadastro = await client.post(_ROTA, json=_corpo(), headers=ana["headers"])
    consulta = await client.get(_ROTA, headers=ana["headers"])
    troca = await client.put(_ROTA, json=_corpo(chaveApi=_OUTRA_CHAVE), headers=ana["headers"])

    for resposta in (cadastro, consulta, troca):
        _sem_chave(resposta)
        assert not any("chaveapi" in nome.lower() for nome in resposta.json())
    assert cadastro.json()["chaveFinal4"] == "5678"
    assert troca.json()["chaveFinal4"] == "4321"


async def test_nenhum_log_contem_a_chave_ao_cadastrar_consultar_substituir_e_remover(
    client: httpx.AsyncClient, ana: dict, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)

    await client.post(_ROTA, json=_corpo(), headers=ana["headers"])
    await client.get(_ROTA, headers=ana["headers"])
    await client.put(_ROTA, json=_corpo(chaveApi=_OUTRA_CHAVE), headers=ana["headers"])
    await client.delete(_ROTA, headers=ana["headers"])

    texto = caplog.text + "".join(str(r.args) + str(r.exc_text) for r in caplog.records)
    assert _CHAVE not in texto
    assert _OUTRA_CHAVE not in texto
    _exigir_captura_funcionando(caplog)


async def test_nenhum_log_contem_a_chave_nas_operacoes_que_falham(
    client: httpx.AsyncClient, ana: dict, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)

    await client.post(_ROTA, json=_corpo(consentimento=False), headers=ana["headers"])
    await client.post(
        _ROTA, json=_corpo(provedor=3, enderecoBase="https://10.0.0.5/v1"), headers=ana["headers"]
    )
    await client.post(_ROTA, json=_corpo(), headers=ana["headers"])
    await client.post(_ROTA, json=_corpo(chaveApi=_OUTRA_CHAVE), headers=ana["headers"])

    texto = caplog.text + "".join(str(r.args) + str(r.exc_text) for r in caplog.records)
    assert _CHAVE not in texto
    assert _OUTRA_CHAVE not in texto
    _exigir_captura_funcionando(caplog)
