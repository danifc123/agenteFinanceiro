"""Tabela ConfiguracoesIA (D6): persistência, unicidade por usuário e migration reversível."""

import uuid
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker

from app.models import ConfiguracaoIA, Usuario
from app.models.enums import TipoProvedorIA

_ALEMBIC_INI = Path(__file__).resolve().parents[2] / "alembic.ini"


def _configuracao(usuario_id: uuid.UUID, **extras: object) -> ConfiguracaoIA:
    valores: dict[str, object] = {
        "usuario_id": usuario_id,
        "provedor": TipoProvedorIA.Anthropic,
        "modelo": "modelo-de-teste",
        "chave_criptografada": "token-cifrado",
        "chave_final4": "1234",
    }
    return ConfiguracaoIA(**{**valores, **extras})


async def _criar_usuario(engine: AsyncEngine, email: str) -> uuid.UUID:
    async with async_sessionmaker(engine, expire_on_commit=False)() as session:
        usuario = Usuario(nome="Ana", email=email, senha_hash="x")
        session.add(usuario)
        await session.commit()
        return usuario.id


async def test_configuracao_persiste_com_enum_datas_e_endereco_nulo(engine: AsyncEngine) -> None:
    usuario_id = await _criar_usuario(engine, "ana@exemplo.com")
    fabrica = async_sessionmaker(engine, expire_on_commit=False)
    async with fabrica() as session:
        session.add(_configuracao(usuario_id))
        await session.commit()

    async with fabrica() as session:
        salva = await session.scalar(select(ConfiguracaoIA))

    assert salva is not None
    assert salva.provedor is TipoProvedorIA.Anthropic
    assert salva.endereco_base is None
    assert salva.consentimento_em is not None
    assert salva.criado_em is not None
    assert salva.atualizado_em is not None


async def test_segunda_configuracao_do_mesmo_usuario_e_recusada_pelo_banco(
    engine: AsyncEngine,
) -> None:
    usuario_id = await _criar_usuario(engine, "ana@exemplo.com")
    async with async_sessionmaker(engine, expire_on_commit=False)() as session:
        session.add(_configuracao(usuario_id))
        await session.commit()
        session.add(_configuracao(usuario_id, provedor=TipoProvedorIA.OpenAI))

        with pytest.raises(IntegrityError):
            await session.commit()


async def test_usuarios_diferentes_podem_ter_uma_configuracao_cada(engine: AsyncEngine) -> None:
    ana = await _criar_usuario(engine, "ana@exemplo.com")
    bruno = await _criar_usuario(engine, "bruno@exemplo.com")
    async with async_sessionmaker(engine, expire_on_commit=False)() as session:
        session.add_all([_configuracao(ana), _configuracao(bruno)])

        await session.commit()


def _config_alembic(caminho: Path) -> Config:
    config = Config(str(_ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", f"sqlite+aiosqlite:///{caminho.as_posix()}")
    return config


def _tabelas(caminho: Path) -> set[str]:
    from sqlalchemy import create_engine

    engine = create_engine(f"sqlite:///{caminho.as_posix()}")
    try:
        return set(inspect(engine).get_table_names())
    finally:
        engine.dispose()


def test_migration_cria_e_remove_a_tabela_de_configuracoes_de_ia(tmp_path: Path) -> None:
    banco = tmp_path / "migration.db"
    config = _config_alembic(banco)

    command.upgrade(config, "head")
    criada = "ConfiguracoesIA" in _tabelas(banco)
    command.downgrade(config, "e7257719262e")  # revisão anterior à de ConfiguracoesIA
    removida = "ConfiguracoesIA" not in _tabelas(banco)
    command.upgrade(config, "head")

    assert criada
    assert removida
    assert "ConfiguracoesIA" in _tabelas(banco)
