"""Retenção do histórico do chat: apaga mensagens com mais de 12 meses (D8).

Roda na subida e a cada 24 horas numa tarefa de fundo do `lifespan`. O `DELETE` é idempotente,
então vários processos rodando juntos não dão erro (só repetem o trabalho).
"""

import asyncio
import logging
from collections.abc import Awaitable, Callable
from contextlib import suppress
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models.base import agora_utc
from app.repositories.mensagem_chat import MensagemChatRepository
from app.services.financeiro import subtrair_meses

MESES_DE_RETENCAO = 12
INTERVALO_PADRAO_SEGUNDOS: float = 24 * 60 * 60

logger = logging.getLogger(__name__)


async def apagar_mensagens_expiradas(
    fabrica: Callable[[], AsyncSession] | async_sessionmaker[AsyncSession], agora: datetime
) -> int:
    """Apaga as mensagens criadas há mais de 12 meses; devolve quantas foram apagadas."""
    corte = datetime.combine(
        subtrair_meses(agora.date(), MESES_DE_RETENCAO), agora.timetz().replace(tzinfo=None)
    ).replace(tzinfo=UTC)
    async with fabrica() as session:
        return await MensagemChatRepository(session).apagar_anteriores_a(corte)


async def _repetir(
    fabrica: Callable[[], AsyncSession] | async_sessionmaker[AsyncSession],
    relogio: Callable[[], datetime],
    intervalo_segundos: float,
    esperar: Callable[[float], Awaitable[None]],
) -> None:
    while True:
        try:
            apagadas = await apagar_mensagens_expiradas(fabrica, relogio())
            logger.info(
                "Retenção do chat: %d mensagem(ns) com mais de 12 meses apagada(s).", apagadas
            )
        except Exception:
            # A limpeza não pode derrubar o servidor nem morrer em silêncio: registra e tenta
            # de novo no próximo ciclo.
            logger.warning(
                "Falha na limpeza de retenção do chat; nova tentativa no próximo ciclo.",
                exc_info=True,
            )
        await esperar(intervalo_segundos)


def iniciar_retencao(
    fabrica: Callable[[], AsyncSession] | async_sessionmaker[AsyncSession],
    *,
    relogio: Callable[[], datetime] = agora_utc,
    intervalo_segundos: float = INTERVALO_PADRAO_SEGUNDOS,
    esperar: Callable[[float], Awaitable[None]] = asyncio.sleep,
) -> asyncio.Task[None]:
    """Inicia a tarefa de fundo (a primeira limpeza roda de imediato). Relógio e espera são
    injetáveis para os testes não dependerem do tempo real."""
    return asyncio.create_task(
        _repetir(fabrica, relogio, intervalo_segundos, esperar), name="retencao-chat"
    )


async def encerrar_retencao(tarefa: asyncio.Task[None]) -> None:
    """Cancela a tarefa e espera ela terminar; não faz nada se já terminou."""
    tarefa.cancel()
    with suppress(asyncio.CancelledError):
        await tarefa
