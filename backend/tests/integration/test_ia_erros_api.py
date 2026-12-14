"""Erros de domínio da IA: status HTTP, mensagem útil sem vazamento e cabeçalho Retry-After."""

import httpx
import pytest
from fastapi import FastAPI

from app.exceptions import (
    ChaveRecusada,
    ErroDominio,
    IAIndisponivel,
    LimiteDoProvedor,
    LimiteExcedido,
    ProvedorIndisponivel,
)


def _rota_que_levanta(api: FastAPI, caminho: str, erro: ErroDominio) -> None:
    async def rota() -> None:
        raise erro

    api.add_api_route(caminho, rota, methods=["GET"])


@pytest.mark.parametrize(
    ("erro", "status", "trecho_da_mensagem"),
    [
        (IAIndisponivel(), 503, "indisponível neste ambiente"),
        (ChaveRecusada(), 400, "recusou a chave"),
        (LimiteDoProvedor(), 502, "limite de uso"),
        (ProvedorIndisponivel(), 502, "indisponível"),
    ],
)
async def test_erro_de_ia_responde_com_status_e_mensagem_que_diz_o_que_fazer(
    api: FastAPI,
    client: httpx.AsyncClient,
    erro: ErroDominio,
    status: int,
    trecho_da_mensagem: str,
) -> None:
    _rota_que_levanta(api, "/_teste/erro", erro)

    resposta = await client.get("/_teste/erro")

    assert resposta.status_code == status
    assert trecho_da_mensagem in resposta.json()["message"]


async def test_limite_excedido_responde_429_com_retry_after_e_informa_quando_tentar_de_novo(
    api: FastAPI, client: httpx.AsyncClient
) -> None:
    _rota_que_levanta(api, "/_teste/limite", LimiteExcedido(retry_after_segundos=17))

    resposta = await client.get("/_teste/limite")

    assert resposta.status_code == 429
    assert resposta.headers["Retry-After"] == "17"
    assert "17 segundos" in resposta.json()["message"]


async def test_retry_after_nunca_e_menor_que_um_segundo() -> None:
    erro = LimiteExcedido(retry_after_segundos=0.2)

    assert erro.cabecalhos["Retry-After"] == "1"


async def test_erro_de_dominio_comum_continua_sem_cabecalhos_extras(
    api: FastAPI, client: httpx.AsyncClient
) -> None:
    _rota_que_levanta(api, "/_teste/comum", IAIndisponivel())

    resposta = await client.get("/_teste/comum")

    assert "Retry-After" not in resposta.headers
