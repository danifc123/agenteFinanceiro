"""Guarda contra SSRF: só endereços HTTPS que resolvem exclusivamente para IPs públicos."""

import asyncio
import ipaddress
import socket
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from urllib.parse import urlsplit

from app.exceptions import ErroNegocio

IPv4ouIPv6 = ipaddress.IPv4Address | ipaddress.IPv6Address

# (host, porta) -> IPs em texto. Injetável para testar sem DNS real.
Resolvedor = Callable[[str, int], Awaitable[list[str]]]

_PORTA_HTTPS_PADRAO = 443


class EnderecoNaoPermitido(ErroNegocio):
    """O endereço do provedor foi recusado. A mensagem nunca ecoa caminho nem query."""


@dataclass(frozen=True)
class EnderecoValidado:
    """Endereço aprovado: `ip` é o destino da conexão; `host` vai no Host e no SNI/TLS."""

    host: str
    ip: str
    porta: int


async def resolver_dns(host: str, porta: int) -> list[str]:
    """Resolve `host` para todos os IPs (v4 e v6) devolvidos pelo sistema operacional."""
    infos = await asyncio.get_running_loop().getaddrinfo(host, porta, type=socket.SOCK_STREAM)
    ips = (str(info[4][0]).split("%", maxsplit=1)[0] for info in infos)
    return list(dict.fromkeys(ips))


async def validar_endereco(url: str, resolver: Resolvedor = resolver_dns) -> EnderecoValidado:
    """Valida `url` e devolve o IP público para conectar, ou levanta `EnderecoNaoPermitido`."""
    partes = urlsplit(url)
    if partes.scheme != "https":
        raise EnderecoNaoPermitido("O endereço do provedor deve usar HTTPS.")
    host = partes.hostname
    if not host:
        raise EnderecoNaoPermitido(
            "Endereço do provedor inválido: informe uma URL no formato https://servidor/..."
        )
    try:
        porta = partes.port or _PORTA_HTTPS_PADRAO
    except ValueError:
        raise EnderecoNaoPermitido("Porta do endereço do provedor inválida.") from None

    ips = [host] if _eh_ip(host) else await resolver(host, porta)
    if not ips:
        raise EnderecoNaoPermitido(f"Não foi possível resolver o endereço '{host}'.")
    if not all(_eh_publico(ipaddress.ip_address(ip)) for ip in ips):
        raise EnderecoNaoPermitido(
            f"O endereço '{host}' aponta para a rede interna e não é permitido."
        )
    return EnderecoValidado(host=host, ip=ips[0], porta=porta)


def _eh_ip(texto: str) -> bool:
    try:
        ipaddress.ip_address(texto)
    except ValueError:
        return False
    return True


def _eh_publico(ip: IPv4ouIPv6) -> bool:
    """Verdadeiro só para IP roteável na internet pública."""
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return ip.is_global and not (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )
