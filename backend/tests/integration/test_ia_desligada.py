"""Sem proteção das chaves configurada, só a IA fica desligada (spec ai-provider)."""

import logging

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

import app.main as principal
from app.config import Settings, get_settings

_ROTA = "/api/ia/provedor"
_CHAVE_API = "sk-chave-que-nao-pode-ser-guardada-9999"
_VALOR_INVALIDO = "valor-invalido-secreto-da-configuracao"
_CORPO = {"provedor": 0, "modelo": "m", "chaveApi": _CHAVE_API, "consentimento": True}


def _sem_ia(api: FastAPI, settings: Settings, valor: str = "") -> None:
    configurado = settings.model_copy(update={"ia_chaves_criptografia": valor})
    api.dependency_overrides[get_settings] = lambda: configurado


@pytest.fixture(params=["ausente", "invalida"])
def sem_ia(request: pytest.FixtureRequest, api: FastAPI, settings: Settings) -> str:
    valor = "" if request.param == "ausente" else _VALOR_INVALIDO
    _sem_ia(api, settings, valor)
    return valor


async def test_rotas_que_nao_sao_de_ia_respondem_como_hoje(
    client: httpx.AsyncClient, ana: dict, sem_ia: str
) -> None:
    for caminho in ("/api/despesas", "/api/receitas", "/api/categorias/sistema"):
        assert (await client.get(caminho, headers=ana["headers"])).status_code == 200, caminho
    resumo = await client.get("/api/dashboard/resumo-mensal", headers=ana["headers"])
    assert resumo.status_code == 200
    assert (await client.get("/health")).status_code == 200


@pytest.mark.parametrize("metodo", ["POST", "GET", "PUT", "DELETE"])
async def test_rotas_de_ia_respondem_503_dizendo_que_a_ia_esta_indisponivel(
    client: httpx.AsyncClient, ana: dict, sem_ia: str, metodo: str
) -> None:
    corpo = _CORPO if metodo in {"POST", "PUT"} else None

    resposta = await client.request(metodo, _ROTA, json=corpo, headers=ana["headers"])

    assert resposta.status_code == 503
    assert "indisponível neste ambiente" in resposta.json()["message"]
    assert _CHAVE_API not in resposta.text
    assert sem_ia not in resposta.text or sem_ia == ""


async def test_com_a_ia_desligada_nada_e_guardado(
    client: httpx.AsyncClient, ana: dict, engine: AsyncEngine, sem_ia: str
) -> None:
    await client.post(_ROTA, json=_CORPO, headers=ana["headers"])

    async with engine.connect() as conexao:
        total = (await conexao.execute(text('SELECT COUNT(*) FROM "ConfiguracoesIA"'))).scalar_one()
    assert total == 0


async def test_rota_de_ia_sem_token_continua_401_mesmo_com_a_ia_desligada(
    client: httpx.AsyncClient, sem_ia: str
) -> None:
    assert (await client.get(_ROTA)).status_code == 401


def test_aviso_na_subida_diz_o_que_falta_sem_expor_valores(
    caplog: pytest.LogCaptureFixture, settings: Settings
) -> None:
    caplog.set_level(logging.WARNING)

    principal.avisar_se_ia_desligada(settings.model_copy(update={"ia_chaves_criptografia": ""}))
    principal.avisar_se_ia_desligada(
        settings.model_copy(update={"ia_chaves_criptografia": _VALOR_INVALIDO})
    )

    assert caplog.text.count("IA_CHAVES_CRIPTOGRAFIA") == 2
    assert "desligada" in caplog.text
    assert _VALOR_INVALIDO not in caplog.text
    assert all(registro.levelno == logging.WARNING for registro in caplog.records)


def test_sem_aviso_quando_a_chave_de_criptografia_e_valida(
    caplog: pytest.LogCaptureFixture, settings: Settings
) -> None:
    from cryptography.fernet import Fernet

    caplog.set_level(logging.WARNING)

    principal.avisar_se_ia_desligada(
        settings.model_copy(update={"ia_chaves_criptografia": Fernet.generate_key().decode()})
    )

    assert caplog.records == []


async def test_subida_da_aplicacao_emite_o_aviso_e_nao_falha(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    api: FastAPI,
    settings: Settings,
) -> None:
    async def banco_preparado(*_: object) -> None:
        return None

    monkeypatch.setattr(principal, "preparar_banco", banco_preparado)
    monkeypatch.setattr(principal, "get_engine", lambda: None)
    monkeypatch.setattr(principal, "get_settings", lambda: settings)
    caplog.set_level(logging.WARNING)

    async with principal._ciclo_de_vida(api):
        pass

    assert "IA_CHAVES_CRIPTOGRAFIA" in caplog.text
