"""Adaptador do provedor Google (Gemini `generateContent`), via httpx, sem SDK (design D3).

Formato conferido na documentação atual da Gemini API (Context7): POST
`/v1beta/models/{modelo}:generateContent`, chave no cabeçalho `x-goog-api-key` (nunca na URL, para
não cair em log de URL), `contents` com papéis `user`/`model`, `systemInstruction` e
`generationConfig.maxOutputTokens`; resposta em `candidates[0].content.parts[].text`.
"""

import re
from collections.abc import Sequence
from typing import Any

import httpx

from app.exceptions import ChaveRecusada, ErroNegocio, ProvedorIndisponivel
from app.ia.cliente_seguro import ClienteSeguro
from app.ia.erros_http import verificar_resposta
from app.ia.provedor import MensagemIA

URL_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
_PREFIXO_MODELO = "models/"
# O modelo vai no caminho da URL e é texto livre do usuário: só estes caracteres, para que ele
# não consiga alterar o caminho (barra, "?", ":", "..").
_MODELO_VALIDO = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
_MOTIVO_CHAVE_INVALIDA = "API_KEY_INVALID"
_PAPEL_DA_API = {"user": "user", "assistant": "model"}
_MAX_TOKENS_RESPOSTA = 1024
_MAX_TOKENS_TESTE = 16
_PRAZO_RESPOSTA_SEGUNDOS = 60
_PRAZO_TESTE_SEGUNDOS = 10
_MENSAGEM_MODELO_INVALIDO = (
    "Nome de modelo inválido para o Google: use só letras, números, ponto, hífen e sublinhado "
    "(por exemplo, o nome exibido pelo provedor, sem barras)."
)


def normalizar_modelo(modelo: str) -> str:
    """Remove o prefixo opcional `models/`; devolve o nome pronto para a URL."""
    return modelo.removeprefix(_PREFIXO_MODELO)


def nome_de_modelo_valido(modelo: str) -> bool:
    """Verdadeiro se o nome é seguro para ir no caminho da URL."""
    return _MODELO_VALIDO.fullmatch(normalizar_modelo(modelo)) is not None


class ProvedorGoogle:
    def __init__(self, *, cliente: ClienteSeguro, chave: str, modelo: str) -> None:
        self._cliente = cliente
        self._chave = chave
        self._modelo = modelo

    async def completar(self, *, sistema: str, mensagens: Sequence[MensagemIA]) -> str:
        """Envia a conversa e devolve o texto da resposta."""
        resposta = await self._enviar(
            sistema, mensagens, _MAX_TOKENS_RESPOSTA, _PRAZO_RESPOSTA_SEGUNDOS
        )
        return _extrair_texto(resposta)

    async def testar(self) -> None:
        """Chamada mínima só para saber se a chave é aceita.

        Qualquer 2xx basta: um modelo com raciocínio pode gastar o limite pequeno sem devolver
        texto, e isso não significa que a chave seja ruim.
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
        if not nome_de_modelo_valido(self._modelo):
            raise ErroNegocio(_MENSAGEM_MODELO_INVALIDO)
        corpo: dict[str, Any] = {
            "systemInstruction": {"parts": [{"text": sistema}]},
            "contents": [
                {"role": _PAPEL_DA_API[m.papel], "parts": [{"text": m.conteudo}]} for m in mensagens
            ],
            "generationConfig": {"maxOutputTokens": max_tokens},
        }
        resposta = await self._cliente.post_json(
            f"{URL_BASE}/{normalizar_modelo(self._modelo)}:generateContent",
            headers={"x-goog-api-key": self._chave},
            corpo=corpo,
            prazo_segundos=prazo_segundos,
        )
        _recusar_chave_invalida(resposta)
        verificar_resposta(resposta)
        return resposta


def _recusar_chave_invalida(resposta: httpx.Response) -> None:
    """O Google devolve chave inválida como 400 (não 401); o motivo vem em `error.details`.

    O corpo só é lido para classificar; nada dele entra em mensagem de erro.
    """
    if resposta.status_code != httpx.codes.BAD_REQUEST:
        return
    try:
        corpo = resposta.json()
    except ValueError:
        return
    erro = corpo.get("error") if isinstance(corpo, dict) else None
    detalhes = erro.get("details") if isinstance(erro, dict) else None
    if isinstance(detalhes, list) and any(
        isinstance(item, dict) and item.get("reason") == _MOTIVO_CHAVE_INVALIDA for item in detalhes
    ):
        raise ChaveRecusada


def _extrair_texto(resposta: httpx.Response) -> str:
    """Junta o texto da primeira candidata; sem texto (ex.: bloqueio de segurança) é falha."""
    try:
        corpo = resposta.json()
    except ValueError:
        raise ProvedorIndisponivel from None
    candidatas = corpo.get("candidates") if isinstance(corpo, dict) else None
    if not isinstance(candidatas, list) or not candidatas or not isinstance(candidatas[0], dict):
        raise ProvedorIndisponivel
    conteudo = candidatas[0].get("content")
    partes = conteudo.get("parts") if isinstance(conteudo, dict) else None
    if not isinstance(partes, list):
        raise ProvedorIndisponivel
    textos = [
        parte["text"]
        for parte in partes
        if isinstance(parte, dict) and isinstance(parte.get("text"), str)
    ]
    if not textos:
        raise ProvedorIndisponivel
    return "".join(textos)
