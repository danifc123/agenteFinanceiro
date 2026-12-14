"""Revisão 8.5: a chave e o texto da conversa não chegam a nenhum log pelo caminho HTTP real."""

import logging

import httpx
import pytest

from app.ia.adaptadores.anthropic import ProvedorAnthropic
from app.ia.adaptadores.generico import criar_provedor_generico
from app.ia.adaptadores.google import ProvedorGoogle
from app.ia.adaptadores.openai import ProvedorOpenAI
from app.ia.cliente_seguro import ClienteSeguro
from app.ia.provedor import MensagemIA, ProvedorIA

_CHAVE = "sk-chave-que-nao-pode-vazar-ZZZ9999"
_PERGUNTA = "pergunta-sigilosa-sobre-meu-salario-de-7777"
_RESPOSTAS = {
    "anthropic": {"content": [{"type": "text", "text": "ok"}]},
    "google": {"candidates": [{"content": {"parts": [{"text": "ok"}]}}]},
    "openai": {"choices": [{"message": {"content": "ok"}}]},
}


async def _resolver(host: str, porta: int) -> list[str]:
    return ["104.18.7.192"]


def _provedores(handler) -> dict[str, ProvedorIA]:
    cliente = ClienteSeguro(resolver=_resolver, transport=httpx.MockTransport(handler))
    return {
        "anthropic": ProvedorAnthropic(cliente=cliente, chave=_CHAVE, modelo="m"),
        "google": ProvedorGoogle(cliente=cliente, chave=_CHAVE, modelo="gemini-x"),
        "openai": ProvedorOpenAI(cliente=cliente, chave=_CHAVE, modelo="m"),
        "generico": criar_provedor_generico(
            cliente=cliente, endereco_base="https://api.exemplo.com/v1", chave=_CHAVE, modelo="m"
        ),
    }


@pytest.mark.parametrize("nome", ["anthropic", "google", "openai", "generico"])
async def test_chave_e_pergunta_nao_aparecem_em_log_nem_na_url_em_nenhum_adaptador(
    nome: str, caplog: pytest.LogCaptureFixture
) -> None:
    urls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        urls.append(str(request.url))
        return httpx.Response(200, json=_RESPOSTAS["openai" if nome == "generico" else nome])

    caplog.set_level(logging.DEBUG)
    provedor = _provedores(handler)[nome]

    await provedor.completar(sistema="s", mensagens=[MensagemIA(papel="user", conteudo=_PERGUNTA)])
    await provedor.testar()

    assert urls, "o adaptador deveria ter feito a chamada"
    assert all(_CHAVE not in url for url in urls)
    assert _CHAVE not in caplog.text
    assert _PERGUNTA not in caplog.text
