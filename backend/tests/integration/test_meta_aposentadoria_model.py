"""Tabela MetasAposentadoria (D6): persistência, unicidade por usuário e migration reversível."""

import uuid
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker

from app.models import MetaAposentadoria, Usuario

_ALEMBIC_INI = Path(__file__).resolve().parents[2] / "alembic.ini"


def _meta(usuario_id: uuid.UUID, **extras: object) -> MetaAposentadoria:
    valores: dict[str, object] = {
        "usuario_id": usuario_id,
        "data_nascimento": date(1991, 6, 1),
        "idade_desejada": 55,
        "renda_mensal_desejada": Decimal("8000.00"),
    }
    return MetaAposentadoria(**{**valores, **extras})


async def _criar_usuario(engine: AsyncEngine, email: str) -> uuid.UUID:
    async with async_sessionmaker(engine, expire_on_commit=False)() as session:
        usuario = Usuario(nome="Ana", email=email, senha_hash="x")
        session.add(usuario)
        await session.commit()
        return usuario.id


async def test_meta_persiste_com_data_inteiro_decimal_e_data_de_atualizacao(
    engine: AsyncEngine,
) -> None:
    usuario_id = await _criar_usuario(engine, "ana@exemplo.com")
    fabrica = async_sessionmaker(engine, expire_on_commit=False)
    async with fabrica() as session:
        session.add(_meta(usuario_id))
        await session.commit()

    async with fabrica() as session:
        salva = await session.scalar(select(MetaAposentadoria))

    assert salva is not None
    assert salva.data_nascimento == date(1991, 6, 1)
    assert salva.idade_desejada == 55
    assert salva.renda_mensal_desejada == Decimal("8000.00")
    assert salva.atualizado_em is not None


async def test_segunda_meta_do_mesmo_usuario_e_recusada_pelo_banco(engine: AsyncEngine) -> None:
    usuario_id = await _criar_usuario(engine, "ana@exemplo.com")
    async with async_sessionmaker(engine, expire_on_commit=False)() as session:
        session.add(_meta(usuario_id))
        await session.commit()
        session.add(_meta(usuario_id, idade_desejada=60))

        with pytest.raises(IntegrityError):
            await session.commit()


async def test_usuarios_diferentes_podem_ter_uma_meta_cada(engine: AsyncEngine) -> None:
    ana = await _criar_usuario(engine, "ana@exemplo.com")
    bruno = await _criar_usuario(engine, "bruno@exemplo.com")
    async with async_sessionmaker(engine, expire_on_commit=False)() as session:
        session.add_all([_meta(ana), _meta(bruno)])

        await session.commit()


def _config_alembic(caminho: Path) -> Config:
    config = Config(str(_ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", f"sqlite+aiosqlite:///{caminho.as_posix()}")
    return config


def _tabelas(caminho: Path) -> set[str]:
    engine = create_engine(f"sqlite:///{caminho.as_posix()}")
    try:
        return set(inspect(engine).get_table_names())
    finally:
        engine.dispose()


def test_migration_cria_e_remove_a_tabela_de_metas_sem_tocar_nas_demais(tmp_path: Path) -> None:
    banco = tmp_path / "migration.db"
    config = _config_alembic(banco)

    command.upgrade(config, "head")
    criada = "MetasAposentadoria" in _tabelas(banco)
    command.downgrade(config, "a3c1d9e4b7f2")  # revisão anterior à de metas
    depois = _tabelas(banco)
    command.upgrade(config, "head")

    assert criada
    assert "MetasAposentadoria" not in depois
    assert "ConfiguracoesIA" in depois
    assert "MetasAposentadoria" in _tabelas(banco)
