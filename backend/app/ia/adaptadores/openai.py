"""Adaptador do provedor OpenAI (Chat Completions), via httpx, sem SDK (design D3).

O mesmo formato é falado por vários serviços compatíveis; o adaptador genérico (tarefa 4.12) o
reaproveita com outro endereço e outro nome para o limite de tokens.

Formato conferido na especificação OpenAPI oficial (Context7): POST /chat/completions com `model`
e `messages` (papéis system, user, assistant); resposta em `choices[].message.content`;
autenticação por `Authorization: Bearer`.
"""

from collections.abc import Sequence
from typing import Any

import httpx

from app.exceptions import ProvedorIndisponivel
from app.ia.cliente_seguro import ClienteSeguro
from app.ia.erros_http import verificar_resposta
from app.ia.provedor import MensagemIA, TextoCortado

URL_OPENAI = "https://api.openai.com/v1/chat/completions"
# Nome atual do limite na OpenAI; `max_tokens` é legado e modelos de raciocínio o recusam.
PARAMETRO_LIMITE_OPENAI = "max_completion_tokens"
_MAX_TOKENS_RESPOSTA = 4096
# Folga para modelos de raciocínio, cujo limite inclui os tokens de raciocínio.
_MAX_TOKENS_TESTE = 16
_PRAZO_RESPOSTA_SEGUNDOS = 60
_PRAZO_TESTE_SEGUNDOS = 10
# (tokens, segundos) de uma resposta comum e de uma longa, como a leitura de um extrato.
_LIMITES_PADRAO = (_MAX_TOKENS_RESPOSTA, _PRAZO_RESPOSTA_SEGUNDOS)
_LIMITES_LONGOS = (16_384, 120)


class ProvedorOpenAI:
    def __init__(
        self,
        *,
        cliente: ClienteSeguro,
        chave: str,
        modelo: str,
        url: str = URL_OPENAI,
        parametro_limite: str = PARAMETRO_LIMITE_OPENAI,
    ) -> None:
        self._cliente = cliente
        self._chave = chave
        self._modelo = modelo
        self._url = url
        self._parametro_limite = parametro_limite

    async def completar(
        self, *, sistema: str, mensagens: Sequence[MensagemIA], resposta_longa: bool = False
    ) -> str:
        """Envia a conversa e devolve o texto da resposta."""
        resposta = await self._enviar(
            sistema, mensagens, *(_LIMITES_LONGOS if resposta_longa else _LIMITES_PADRAO)
        )
        texto = _extrair_texto(resposta)
        motivo = resposta.json()["choices"][0].get("finish_reason")
        return TextoCortado(texto) if motivo == "length" else texto

    async def testar(self) -> None:
        """Chamada mínima só para saber se a chave é aceita.

        Qualquer 2xx basta: um modelo de raciocínio pode gastar o limite pequeno do teste sem
        devolver texto, e isso não significa que a chave seja ruim.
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
        corpo: dict[str, Any] = {
            "model": self._modelo,
            self._parametro_limite: max_tokens,
            "messages": [
                {"role": "system", "content": sistema},
                *({"role": m.papel, "content": m.conteudo} for m in mensagens),
            ],
        }
        resposta = await self._cliente.post_json(
            self._url,
            headers={"Authorization": f"Bearer {self._chave}"},
            corpo=corpo,
            prazo_segundos=prazo_segundos,
        )
        verificar_resposta(resposta)
        return resposta


def _extrair_texto(resposta: httpx.Response) -> str:
    """Texto da primeira escolha; formato inesperado ou texto vazio é falha do provedor."""
    try:
        corpo = resposta.json()
    except ValueError:
        raise ProvedorIndisponivel from None
    escolhas = corpo.get("choices") if isinstance(corpo, dict) else None
    if not isinstance(escolhas, list) or not escolhas or not isinstance(escolhas[0], dict):
        raise ProvedorIndisponivel
    mensagem = escolhas[0].get("message")
    texto = mensagem.get("content") if isinstance(mensagem, dict) else None
    if not isinstance(texto, str) or not texto:
        raise ProvedorIndisponivel
    return texto
