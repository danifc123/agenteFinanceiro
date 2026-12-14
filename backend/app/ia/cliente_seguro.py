"""Cliente HTTP único das chamadas a provedores de IA, com a guarda de SSRF embutida."""

import asyncio
from collections.abc import Mapping
from typing import Any

import httpx

from app.exceptions import ProvedorIndisponivel
from app.ia.ssrf import Resolvedor, resolver_dns, validar_endereco

_PORTA_HTTPS_PADRAO = 443
# Teto da resposta de um provedor: texto de LLM tem poucos KB; 2 MiB cobre qualquer resposta
# legítima e impede que um endereço malicioso esgote a memória do servidor.
TAMANHO_MAXIMO_RESPOSTA_BYTES = 2 * 1024 * 1024
_MENSAGEM_RESPOSTA_GRANDE = "O provedor de IA devolveu uma resposta grande demais."
_MENSAGEM_REDIRECIONAMENTO = (
    "O provedor de IA respondeu com um redirecionamento, que não é permitido."
)


class ClienteSeguro:
    """Faz POST JSON conectando no IP já validado, sem seguir redirecionamentos nem usar proxy.

    A guarda de SSRF roda a cada chamada (não só no cadastro): o nome pode passar a resolver para
    a rede interna depois. O nome original segue no `Host` e no SNI/TLS.
    """

    def __init__(
        self,
        *,
        resolver: Resolvedor = resolver_dns,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._resolver = resolver
        self._transport = transport

    async def post_json(
        self,
        url: str,
        *,
        headers: Mapping[str, str],
        corpo: Mapping[str, Any],
        prazo_segundos: float,
    ) -> httpx.Response:
        """Envia `corpo` como JSON para `url` em até `prazo_segundos` no total.

        Levanta `EnderecoNaoPermitido` se o endereço for recusado e `ProvedorIndisponivel` se
        houver falha de rede, prazo esgotado ou redirecionamento. Nunca inclui URL ou cabeçalhos
        nas mensagens de erro.
        """
        try:
            async with asyncio.timeout(prazo_segundos):
                validado = await validar_endereco(url, self._resolver)
                destino = httpx.URL(url).copy_with(host=validado.ip, userinfo=b"")
                cabecalhos = {**headers, "Host": _valor_do_host(validado.host, validado.porta)}
                async with httpx.AsyncClient(
                    transport=self._transport,
                    follow_redirects=False,
                    trust_env=False,
                    timeout=prazo_segundos,
                ) as cliente:
                    async with cliente.stream(
                        "POST",
                        destino,
                        headers=cabecalhos,
                        json=corpo,
                        extensions={"sni_hostname": validado.host},
                    ) as fluxo:
                        resposta = await _ler_com_limite(fluxo)
        except TimeoutError:
            raise ProvedorIndisponivel from None
        except httpx.HTTPError:
            raise ProvedorIndisponivel from None
        if resposta.is_redirect:
            raise ProvedorIndisponivel(_MENSAGEM_REDIRECIONAMENTO)
        return resposta


async def _ler_com_limite(fluxo: httpx.Response) -> httpx.Response:
    """Lê o corpo em pedaços e aborta ao passar do teto, sem carregar o resto na memória."""
    declarado = fluxo.headers.get("content-length", "")
    if declarado.isdigit() and int(declarado) > TAMANHO_MAXIMO_RESPOSTA_BYTES:
        raise ProvedorIndisponivel(_MENSAGEM_RESPOSTA_GRANDE)
    corpo = bytearray()
    async for pedaco in fluxo.aiter_bytes():  # já descomprimido: cobre bomba gzip
        corpo.extend(pedaco)
        if len(corpo) > TAMANHO_MAXIMO_RESPOSTA_BYTES:
            raise ProvedorIndisponivel(_MENSAGEM_RESPOSTA_GRANDE)
    return httpx.Response(
        fluxo.status_code,
        headers=_sem_codificacao(fluxo.headers),
        content=bytes(corpo),
        request=fluxo.request,
    )


def _sem_codificacao(cabecalhos: httpx.Headers) -> list[tuple[str, str]]:
    """Cabeçalhos sem os que descrevem o corpo original (o corpo remontado já está decodificado)."""
    ignorados = {"content-encoding", "content-length", "transfer-encoding"}
    return [
        (nome, valor) for nome, valor in cabecalhos.multi_items() if nome.lower() not in ignorados
    ]


def _valor_do_host(host: str, porta: int) -> str:
    nome = f"[{host}]" if ":" in host else host
    return nome if porta == _PORTA_HTTPS_PADRAO else f"{nome}:{porta}"
