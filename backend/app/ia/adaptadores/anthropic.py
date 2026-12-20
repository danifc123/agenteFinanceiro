"""Adaptador do provedor Anthropic (Messages API), via httpx, sem SDK (design D3).

Formato conferido na documentação atual do SDK oficial (Context7): POST /v1/messages com
`model`, `max_tokens`, `system` e `messages`; resposta com `content` em blocos, e o texto nos
blocos `type == "text"`. Autenticação por `Authorization: Bearer` e versão em `anthropic-version`.
"""

from collections.abc import Sequence

import httpx

from app.exceptions import ProvedorIndisponivel
from app.ia.cliente_seguro import ClienteSeguro
from app.ia.erros_http import verificar_resposta
from app.ia.provedor import MensagemIA, TextoCortado

URL_MENSAGENS = "https://api.anthropic.com/v1/messages"
# Versão da API usada pelo SDK oficial atual; confirmar com a chave real (tarefa 6.1).
VERSAO_API = "2026-10-21"
_MAX_TOKENS_RESPOSTA = 4096
_MAX_TOKENS_TESTE = 8
_PRAZO_RESPOSTA_SEGUNDOS = 60
_PRAZO_TESTE_SEGUNDOS = 10
# (tokens, segundos) de uma resposta comum e de uma longa, como a leitura de um extrato.
_LIMITES_PADRAO = (_MAX_TOKENS_RESPOSTA, _PRAZO_RESPOSTA_SEGUNDOS)
_LIMITES_LONGOS = (16_384, 120)


class ProvedorAnthropic:
    def __init__(self, *, cliente: ClienteSeguro, chave: str, modelo: str) -> None:
        self._cliente = cliente
        self._chave = chave
        self._modelo = modelo

    async def completar(
        self, *, sistema: str, mensagens: Sequence[MensagemIA], resposta_longa: bool = False
    ) -> str:
        """Envia a conversa e devolve o texto da resposta."""
        resposta = await self._enviar(
            sistema, mensagens, *(_LIMITES_LONGOS if resposta_longa else _LIMITES_PADRAO)
        )
        texto = _extrair_texto(resposta)
        cortada = resposta.json().get("stop_reason") == "max_tokens"
        return TextoCortado(texto) if cortada else texto

    async def testar(self) -> None:
        """Chamada mínima (poucos tokens) só para saber se a chave é aceita.

        Qualquer 2xx basta: um modelo com raciocínio pode não devolver bloco de texto no limite
        pequeno do teste, e isso não significa que a chave seja ruim.
        """
        await self._enviar(
            "Responda apenas: ok.",
            [MensagemIA(papel="user", conteudo="ping")],
            _MAX_TOKENS_TESTE,
            _PRAZO_TESTE_SEGUNDOS,
        )

    async def _enviar(
        self,
        sistema: str,
        mensagens: Sequence[MensagemIA],
        max_tokens: int,
        prazo_segundos: float,
    ) -> httpx.Response:
        resposta = await self._cliente.post_json(
            URL_MENSAGENS,
            headers={
                "Authorization": f"Bearer {self._chave}",
                "anthropic-version": VERSAO_API,
            },
            corpo={
                "model": self._modelo,
                "max_tokens": max_tokens,
                "system": sistema,
                "messages": [{"role": m.papel, "content": m.conteudo} for m in mensagens],
            },
            prazo_segundos=prazo_segundos,
        )
        verificar_resposta(resposta)
        return resposta


def _extrair_texto(resposta: httpx.Response) -> str:
    """Junta os blocos de texto da resposta; formato inesperado ou sem texto é falha do provedor."""
    try:
        corpo = resposta.json()
    except ValueError:
        raise ProvedorIndisponivel from None
    blocos = corpo.get("content") if isinstance(corpo, dict) else None
    if not isinstance(blocos, list):
        raise ProvedorIndisponivel
    textos = [
        bloco["text"]
        for bloco in blocos
        if isinstance(bloco, dict)
        and bloco.get("type") == "text"
        and isinstance(bloco.get("text"), str)
    ]
    if not textos:
        raise ProvedorIndisponivel
    return "".join(textos)
