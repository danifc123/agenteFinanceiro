"""Adaptador do provedor Google (Gemini `generateContent`), via httpx, sem SDK (design D3).

Formato conferido na documentação atual da Gemini API (Context7): POST
`/v1beta/models/{modelo}:generateContent`, chave no cabeçalho `x-goog-api-key` (nunca na URL, para
não cair em log de URL), `contents` com papéis `user`/`model`, `systemInstruction` e
`generationConfig.maxOutputTokens`; resposta em `candidates[0].content.parts[].text`.
"""

import re
from collections.abc import Sequence
from typing import Any
from urllib.parse import urlparse

import httpx

from app.exceptions import ChaveRecusada, ErroNegocio, ProvedorIndisponivel
from app.ia.cliente_seguro import ClienteSeguro
from app.ia.erros_http import verificar_resposta
from app.ia.provedor import FonteWeb, MensagemIA, ResultadoPesquisa, TextoCortado

URL_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
_PREFIXO_MODELO = "models/"
# O modelo vai no caminho da URL e é texto livre do usuário: só estes caracteres, para que ele
# não consiga alterar o caminho (barra, "?", ":", "..").
_MODELO_VALIDO = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
_MOTIVO_CHAVE_INVALIDA = "API_KEY_INVALID"
_PAPEL_DA_API = {"user": "user", "assistant": "model"}
_MAX_TOKENS_RESPOSTA = 4096
_MAX_TOKENS_PESQUISA = 4096
_MAX_TOKENS_TESTE = 16
_PRAZO_RESPOSTA_SEGUNDOS = 60
_PRAZO_TESTE_SEGUNDOS = 10
# (tokens, segundos) de uma resposta comum e de uma longa, como a leitura de um extrato.
_LIMITES_PADRAO = (_MAX_TOKENS_RESPOSTA, _PRAZO_RESPOSTA_SEGUNDOS)
_LIMITES_LONGOS = (16_384, 120)
_FERRAMENTA_DE_BUSCA = [{"google_search": {}}]
_MAXIMO_DE_FONTES = 10
_TAMANHO_MAXIMO_TITULO = 120
_TAMANHO_MAXIMO_URL = 2048
_TAMANHO_MAXIMO_SUGESTOES = 50_000
_URL_WEB = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)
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

    async def completar(
        self, *, sistema: str, mensagens: Sequence[MensagemIA], resposta_longa: bool = False
    ) -> str:
        """Envia a conversa e devolve o texto da resposta."""
        resposta = await self._enviar(
            sistema, mensagens, *(_LIMITES_LONGOS if resposta_longa else _LIMITES_PADRAO)
        )
        return _texto_da_resposta(resposta)

    async def pesquisar(self, *, sistema: str, pergunta: str) -> ResultadoPesquisa:
        """Responde a pergunta com a busca do Google ligada (Grounding with Google Search).

        Só a pergunta atual vai ao provedor: nada de histórico nem de dados do usuário.
        """
        resposta = await self._enviar(
            sistema,
            [MensagemIA(papel="user", conteudo=pergunta)],
            _MAX_TOKENS_PESQUISA,
            _PRAZO_RESPOSTA_SEGUNDOS,
            ferramentas=_FERRAMENTA_DE_BUSCA,
        )
        texto = _texto_da_resposta(resposta)
        metadados = _metadados_de_busca(resposta)
        return ResultadoPesquisa(
            texto=texto,
            fontes=_extrair_fontes(metadados),
            sugestoes_html=_extrair_sugestoes(metadados),
        )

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
        ferramentas: list[dict[str, Any]] | None = None,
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
        if ferramentas:
            corpo["tools"] = ferramentas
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


def _texto_da_resposta(resposta: httpx.Response) -> str:
    """Texto da resposta, marcado como `TextoCortado` se ela bateu no limite de tokens."""
    texto = _extrair_texto(resposta)
    motivo = resposta.json()["candidates"][0].get("finishReason")
    return TextoCortado(texto) if motivo == "MAX_TOKENS" else texto


def _metadados_de_busca(resposta: httpx.Response) -> dict[str, Any]:
    """`groundingMetadata` da primeira candidata; vazio se não vier ou vier malformado."""
    try:
        corpo = resposta.json()
        candidata = corpo["candidates"][0]
        metadados = candidata.get("groundingMetadata")
    except (ValueError, KeyError, IndexError, TypeError, AttributeError):
        return {}
    return metadados if isinstance(metadados, dict) else {}


def _extrair_fontes(metadados: dict[str, Any]) -> tuple[FonteWeb, ...]:
    """Fontes web, sem repetir endereço, só http/https e no máximo `_MAXIMO_DE_FONTES`."""
    blocos = metadados.get("groundingChunks")
    if not isinstance(blocos, list):
        return ()
    fontes: list[FonteWeb] = []
    vistos: set[str] = set()
    for bloco in blocos:
        web = bloco.get("web") if isinstance(bloco, dict) else None
        url = web.get("uri") if isinstance(web, dict) else None
        if (
            not isinstance(url, str)
            or len(url) > _TAMANHO_MAXIMO_URL
            or _URL_WEB.fullmatch(url) is None
            or url in vistos
        ):
            continue
        vistos.add(url)
        titulo = web.get("title") if isinstance(web, dict) else None
        if not isinstance(titulo, str) or not titulo.strip():
            titulo = urlparse(url).hostname or url
        fontes.append(FonteWeb(titulo=titulo.strip()[:_TAMANHO_MAXIMO_TITULO], url=url))
        if len(fontes) == _MAXIMO_DE_FONTES:
            break
    return tuple(fontes)


def _extrair_sugestoes(metadados: dict[str, Any]) -> str | None:
    """HTML das sugestões de busca, se vier como texto de tamanho razoável."""
    entrada = metadados.get("searchEntryPoint")
    html = entrada.get("renderedContent") if isinstance(entrada, dict) else None
    if isinstance(html, str) and 0 < len(html) <= _TAMANHO_MAXIMO_SUGESTOES:
        return html
    return None
