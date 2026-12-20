"""Contrato dos provedores de IA: a regra de negócio só conhece esta interface."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal, Protocol, runtime_checkable


@dataclass(frozen=True)
class MensagemIA:
    """Uma mensagem da conversa enviada ao provedor."""

    papel: Literal["user", "assistant"]
    conteudo: str


class TextoCortado(str):
    """Texto que o provedor interrompeu por bater no limite de tokens da resposta."""

    __slots__ = ()


class ProvedorIA(Protocol):
    """Fronteira de I/O com um provedor de IA (Google, Anthropic, OpenAI ou genérico)."""

    async def completar(
        self, *, sistema: str, mensagens: Sequence[MensagemIA], resposta_longa: bool = False
    ) -> str:
        """Devolve o texto da resposta. Falhas viram erros de domínio (ChaveRecusada etc.).

        `resposta_longa` amplia o limite de tokens e o prazo, para saídas extensas como a leitura
        de um extrato inteiro.
        """
        ...

    async def testar(self) -> None:
        """Valida a chave com uma chamada mínima; levanta erro de domínio se falhar."""
        ...


@dataclass(frozen=True)
class FonteWeb:
    """Página consultada pela pesquisa: só endereços http ou https."""

    titulo: str
    url: str


@dataclass(frozen=True)
class ResultadoPesquisa:
    """Resposta de uma pesquisa na internet, com as fontes que o provedor devolveu."""

    texto: str
    fontes: tuple[FonteWeb, ...] = ()
    # HTML das sugestões de busca que o Google exige exibir; nunca é inserido na página do app.
    sugestoes_html: str | None = None


@runtime_checkable
class ProvedorComPesquisa(Protocol):
    """Provedor com busca nativa na internet. Os demais não têm este método."""

    async def pesquisar(self, *, sistema: str, pergunta: str) -> ResultadoPesquisa:
        """Responde só à pergunta atual, usando a busca do provedor."""
        ...
