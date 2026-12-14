"""Contrato dos provedores de IA: a regra de negócio só conhece esta interface."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal, Protocol


@dataclass(frozen=True)
class MensagemIA:
    """Uma mensagem da conversa enviada ao provedor."""

    papel: Literal["user", "assistant"]
    conteudo: str


class ProvedorIA(Protocol):
    """Fronteira de I/O com um provedor de IA (Google, Anthropic, OpenAI ou genérico)."""

    async def completar(self, *, sistema: str, mensagens: Sequence[MensagemIA]) -> str:
        """Devolve o texto da resposta. Falhas viram erros de domínio (ChaveRecusada etc.)."""
        ...

    async def testar(self) -> None:
        """Valida a chave com uma chamada mínima; levanta erro de domínio se falhar."""
        ...
