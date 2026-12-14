"""A exclusão é tudo-ou-nada: se um passo falha, nada do usuário é apagado."""

import uuid
from collections.abc import AsyncIterator
from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
import pytest_asyncio
from sqlalchemy import delete, func, select, table
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.models import Despesa, MetaAposentadoria, Usuario
from app.repositories.conta import ContaRepository


@pytest_asyncio.fixture
async def session(engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    async with async_sessionmaker(engine, expire_on_commit=False)() as sessao:
        yield sessao


async def test_falha_no_meio_desfaz_tudo_e_o_usuario_continua_com_os_dados(
    session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    usuario = Usuario(nome="Ana", email="ana@exemplo.com", senha_hash="x")
    session.add(usuario)
    await session.commit()
    dono = usuario.id  # o rollback expira o objeto; guardamos o id antes
    session.add_all(
        [
            Despesa(
                usuario_id=dono,
                data=datetime(2026, 12, 1, tzinfo=UTC),
                descricao="d",
                valor=Decimal("1"),
            ),
            MetaAposentadoria(
                usuario_id=dono,
                data_nascimento=date(1991, 6, 1),
                idade_desejada=55,
                renda_mensal_desejada=Decimal("1"),
            ),
        ]
    )
    await session.commit()
    repo = ContaRepository(session)
    original = repo._remocoes

    def com_passo_que_falha(usuario_id: uuid.UUID):
        passos = list(original(usuario_id))
        passos.insert(-1, delete(table("TabelaQueNaoExiste")))  # antes de apagar o usuário
        return passos

    monkeypatch.setattr(repo, "_remocoes", com_passo_que_falha)

    with pytest.raises(OperationalError):
        await repo.apagar_tudo(dono)

    assert await session.scalar(select(Usuario).where(Usuario.id == dono)) is not None
    for modelo in (Despesa, MetaAposentadoria):
        total = select(func.count()).select_from(modelo).where(modelo.usuario_id == dono)
        assert await session.scalar(total) == 1, modelo
