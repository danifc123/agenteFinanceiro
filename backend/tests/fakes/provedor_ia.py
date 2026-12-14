"""Fake nomeado do provedor de IA: sem rede, com resposta e falha programáveis."""

import asyncio
from collections.abc import Sequence
from dataclasses import dataclass, field

from app.exceptions import ErroDominio
from app.ia.provedor import MensagemIA


@dataclass(frozen=True)
class ChamadaRegistrada:
    sistema: str
    mensagens: Sequence[MensagemIA]


@dataclass
class ProvedorIAFake:
    """Devolve `resposta` ou levanta `falha`; guarda cada chamada para os testes inspecionarem."""

    resposta: str = "Resposta de teste."
    falha: ErroDominio | None = None
    # Segundos que `completar` demora antes de responder (simula provedor lento).
    atraso_segundos: float = 0
    chamadas: list[ChamadaRegistrada] = field(default_factory=list)
    testes: int = 0

    async def completar(self, *, sistema: str, mensagens: Sequence[MensagemIA]) -> str:
        self.chamadas.append(ChamadaRegistrada(sistema=sistema, mensagens=list(mensagens)))
        if self.atraso_segundos:
            await asyncio.sleep(self.atraso_segundos)
        if self.falha is not None:
            raise self.falha
        return self.resposta

    async def testar(self) -> None:
        self.testes += 1
        if self.falha is not None:
            raise self.falha
