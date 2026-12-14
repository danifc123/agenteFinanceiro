"""Retenção de 12 meses do histórico: regra de corte e tarefa de fundo (D8)."""

import asyncio
import logging
import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.ia.retencao import apagar_mensagens_expiradas, encerrar_retencao, iniciar_retencao
from app.models import MensagemChat, Usuario
from app.models.enums import PapelChat

# Datas longe da fronteira (12 meses antes de 14/12/2026 = 14/12/2025): SQLite compara sem fuso.
AGORA = datetime(2026, 12, 14, 12, tzinfo=UTC)
TREZE_MESES_ATRAS = datetime(2025, 11, 14, 12, tzinfo=UTC)
ONZE_MESES_ATRAS = datetime(2026, 1, 14, 12, tzinfo=UTC)


def _fabrica(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False)


async def _usuario(engine: AsyncEngine, email: str) -> uuid.UUID:
    async with _fabrica(engine)() as session:
        usuario = Usuario(nome="U", email=email, senha_hash="x")
        session.add(usuario)
        await session.commit()
        return usuario.id


async def _gravar(engine: AsyncEngine, usuario: uuid.UUID, quando: datetime, texto: str) -> None:
    async with _fabrica(engine)() as session:
        session.add(
            MensagemChat(
                usuario_id=usuario, papel=PapelChat.Usuario, conteudo=texto, criado_em=quando
            )
        )
        await session.commit()


async def _textos(engine: AsyncEngine) -> set[str]:
    async with _fabrica(engine)() as session:
        return set(await session.scalars(select(MensagemChat.conteudo)))


async def test_conversa_de_13_meses_e_apagada_e_a_de_11_meses_e_mantida(
    engine: AsyncEngine,
) -> None:
    ana = await _usuario(engine, "ana@exemplo.com")
    await _gravar(engine, ana, TREZE_MESES_ATRAS, "velha")
    await _gravar(engine, ana, ONZE_MESES_ATRAS, "recente")

    apagadas = await apagar_mensagens_expiradas(_fabrica(engine), AGORA)

    assert apagadas == 1
    assert await _textos(engine) == {"recente"}


async def test_a_limpeza_vale_para_todos_os_usuarios_e_e_idempotente(engine: AsyncEngine) -> None:
    ana = await _usuario(engine, "ana@exemplo.com")
    bruno = await _usuario(engine, "bruno@exemplo.com")
    await _gravar(engine, ana, TREZE_MESES_ATRAS, "velha-ana")
    await _gravar(engine, bruno, TREZE_MESES_ATRAS, "velha-bruno")
    await _gravar(engine, bruno, ONZE_MESES_ATRAS, "recente-bruno")

    primeira = await apagar_mensagens_expiradas(_fabrica(engine), AGORA)
    segunda = await apagar_mensagens_expiradas(_fabrica(engine), AGORA)

    assert (primeira, segunda) == (2, 0)
    assert await _textos(engine) == {"recente-bruno"}


async def test_fim_de_mes_nao_quebra_o_calculo_do_corte(engine: AsyncEngine) -> None:
    ana = await _usuario(engine, "ana@exemplo.com")
    await _gravar(engine, ana, datetime(2025, 1, 31, tzinfo=UTC), "velha")
    await _gravar(engine, ana, datetime(2026, 3, 1, tzinfo=UTC), "recente")

    apagadas = await apagar_mensagens_expiradas(
        _fabrica(engine), datetime(2026, 2, 28, 12, tzinfo=UTC)
    )

    assert apagadas == 1
    assert await _textos(engine) == {"recente"}


class Intervalo:
    """Espera injetada: não dorme; conta os ciclos e, passados os livres, trava até cancelar."""

    def __init__(self, ciclos_livres: int) -> None:
        self.ciclos_livres = ciclos_livres
        self.chamadas = 0
        self.ciclo_concluido = asyncio.Event()
        self._para_sempre = asyncio.Event()

    async def __call__(self, segundos: float) -> None:
        self.chamadas += 1
        self.ciclo_concluido.set()
        if self.chamadas > self.ciclos_livres:
            await self._para_sempre.wait()
        await asyncio.sleep(0)


async def test_tarefa_roda_ao_iniciar_apaga_e_encerra_de_forma_limpa(engine: AsyncEngine) -> None:
    ana = await _usuario(engine, "ana@exemplo.com")
    await _gravar(engine, ana, TREZE_MESES_ATRAS, "velha")
    await _gravar(engine, ana, ONZE_MESES_ATRAS, "recente")
    espera = Intervalo(ciclos_livres=0)

    tarefa = iniciar_retencao(
        _fabrica(engine), relogio=lambda: AGORA, intervalo_segundos=86_400, esperar=espera
    )
    await asyncio.wait_for(espera.ciclo_concluido.wait(), timeout=5)
    apagou_na_subida = await _textos(engine)
    await encerrar_retencao(tarefa)

    assert apagou_na_subida == {"recente"}
    assert tarefa.done()
    assert espera.chamadas == 1


async def test_tarefa_repete_a_cada_intervalo(engine: AsyncEngine) -> None:
    espera = Intervalo(ciclos_livres=2)

    tarefa = iniciar_retencao(
        _fabrica(engine), relogio=lambda: AGORA, intervalo_segundos=86_400, esperar=espera
    )
    while espera.chamadas < 3:
        await asyncio.sleep(0.01)
    await encerrar_retencao(tarefa)

    assert espera.chamadas == 3
    assert tarefa.done()


async def test_erro_de_banco_e_registrado_e_a_tarefa_continua_viva_para_o_proximo_ciclo(
    engine: AsyncEngine, caplog: pytest.LogCaptureFixture
) -> None:
    chamadas_a_fabrica = 0

    def fabrica_com_defeito() -> AsyncSession:
        nonlocal chamadas_a_fabrica
        chamadas_a_fabrica += 1
        if chamadas_a_fabrica == 1:
            raise ConnectionError("banco fora do ar")
        return _fabrica(engine)()

    espera = Intervalo(ciclos_livres=1)

    with caplog.at_level(logging.WARNING):
        tarefa = iniciar_retencao(
            fabrica_com_defeito,  # type: ignore[arg-type]
            relogio=lambda: AGORA,
            intervalo_segundos=1,
            esperar=espera,
        )
        while chamadas_a_fabrica < 2:
            await asyncio.sleep(0.01)
        vivo_depois_do_erro = not tarefa.done()
        await encerrar_retencao(tarefa)

    assert vivo_depois_do_erro
    assert any("retenção" in registro.getMessage().lower() for registro in caplog.records)


async def test_encerrar_uma_tarefa_ja_finalizada_nao_levanta_erro(engine: AsyncEngine) -> None:
    espera = Intervalo(ciclos_livres=0)
    tarefa = iniciar_retencao(
        _fabrica(engine), relogio=lambda: AGORA, intervalo_segundos=1, esperar=espera
    )
    await asyncio.wait_for(espera.ciclo_concluido.wait(), timeout=5)

    await encerrar_retencao(tarefa)
    await encerrar_retencao(tarefa)

    assert tarefa.done()
