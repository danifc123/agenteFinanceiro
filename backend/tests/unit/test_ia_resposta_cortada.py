"""Limite de tamanho da resposta: cada adaptador pede 4096 tokens e avisa quando ela foi cortada."""

import json
from typing import Any

import httpx
import pytest

from app.ia.adaptadores.anthropic import ProvedorAnthropic
from app.ia.adaptadores.google import ProvedorGoogle
from app.ia.adaptadores.openai import ProvedorOpenAI
from app.ia.provedor import MensagemIA, TextoCortado


class ClienteFalso:
    def __init__(self, resposta: dict[str, Any]) -> None:
        self.resposta = resposta
        self.corpos: list[dict[str, Any]] = []

    async def post_json(self, url: str, **kwargs: Any) -> httpx.Response:
        self.corpos.append(kwargs["corpo"])
        return httpx.Response(200, json=self.resposta, request=httpx.Request("POST", url))


def _google(motivo: str) -> dict[str, Any]:
    return {"candidates": [{"finishReason": motivo, "content": {"parts": [{"text": "Texto."}]}}]}


def _anthropic(motivo: str) -> dict[str, Any]:
    return {"stop_reason": motivo, "content": [{"type": "text", "text": "Texto."}]}


def _openai(motivo: str) -> dict[str, Any]:
    return {"choices": [{"finish_reason": motivo, "message": {"content": "Texto."}}]}


_CASOS = [
    (ProvedorGoogle, _google, "MAX_TOKENS", "STOP"),
    (ProvedorAnthropic, _anthropic, "max_tokens", "end_turn"),
    (ProvedorOpenAI, _openai, "length", "stop"),
]


@pytest.mark.parametrize(("classe", "corpo", "cortou", "terminou"), _CASOS)
@pytest.mark.parametrize("foi_cortada", [True, False])
async def test_adaptador_marca_so_a_resposta_que_bateu_no_limite(
    classe: Any, corpo: Any, cortou: str, terminou: str, foi_cortada: bool
) -> None:
    cliente = ClienteFalso(corpo(cortou if foi_cortada else terminou))
    provedor = classe(cliente=cliente, chave="chave-de-teste", modelo="modelo")

    texto = await provedor.completar(sistema="s", mensagens=[MensagemIA("user", "oi")])

    assert texto == "Texto."
    assert isinstance(texto, TextoCortado) is foi_cortada


@pytest.mark.parametrize(("classe", "corpo", "cortou", "terminou"), _CASOS)
async def test_adaptador_pede_ate_4096_tokens(
    classe: Any, corpo: Any, cortou: str, terminou: str
) -> None:
    cliente = ClienteFalso(corpo(terminou))
    provedor = classe(cliente=cliente, chave="chave-de-teste", modelo="modelo")

    await provedor.completar(sistema="s", mensagens=[MensagemIA("user", "oi")])

    assert "4096" in json.dumps(cliente.corpos[0])


async def test_pesquisa_do_google_tambem_marca_a_resposta_cortada() -> None:
    cliente = ClienteFalso(_google("MAX_TOKENS"))
    provedor = ProvedorGoogle(cliente=cliente, chave="chave-de-teste", modelo="modelo")  # type: ignore[arg-type]

    resultado = await provedor.pesquisar(sistema="s", pergunta="selic?")

    assert isinstance(resultado.texto, TextoCortado)
