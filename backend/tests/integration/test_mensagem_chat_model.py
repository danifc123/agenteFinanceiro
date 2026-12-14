"""Tabela MensagensChat (D6): persistência, índices e migration reversível."""

import uuid
from datetime import UTC, datetime
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, select
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker

from app.models import MensagemChat, Usuario
from app.models.enums import PapelChat

_ALEMBIC_INI = Path(__file__).resolve().parents[2] / "alembic.ini"
_REVISAO_ANTERIOR = "b8e2f6a1c3d5"  # metas de aposentadoria


async def _criar_usuario(engine: AsyncEngine) -> uuid.UUID:
    async with async_sessionmaker(engine, expire_on_commit=False)() as session:
        usuario = Usuario(nome="Ana", email="ana@exemplo.com", senha_hash="x")
        session.add(usuario)
        await session.commit()
        return usuario.id


async def test_mensagem_persiste_com_papel_conteudo_e_data_de_criacao(engine: AsyncEngine) -> None:
    usuario_id = await _criar_usuario(engine)
    fabrica = async_sessionmaker(engine, expire_on_commit=False)
    async with fabrica() as session:
        session.add(
            MensagemChat(usuario_id=usuario_id, papel=PapelChat.Assistente, conteudo="Olá, Ana")
        )
        await session.commit()

    async with fabrica() as session:
        salva = await session.scalar(select(MensagemChat))

    assert salva is not None
    assert salva.papel is PapelChat.Assistente
    assert salva.conteudo == "Olá, Ana"
    # SQLite devolve a data sem fuso; o que importa é que foi preenchida e é recente.
    segundos = datetime.now(UTC).replace(tzinfo=None) - salva.criado_em.replace(tzinfo=None)
    assert abs(segundos.total_seconds()) < 60


async def test_conteudo_longo_e_guardado_sem_truncar(engine: AsyncEngine) -> None:
    usuario_id = await _criar_usuario(engine)
    texto = "ç" * 20_000
    fabrica = async_sessionmaker(engine, expire_on_commit=False)
    async with fabrica() as session:
        session.add(MensagemChat(usuario_id=usuario_id, papel=PapelChat.Usuario, conteudo=texto))
        await session.commit()

    async with fabrica() as session:
        salva = await session.scalar(select(MensagemChat))

    assert salva is not None
    assert salva.conteudo == texto


def _config_alembic(caminho: Path) -> Config:
    config = Config(str(_ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", f"sqlite+aiosqlite:///{caminho.as_posix()}")
    return config


def test_migration_cria_a_tabela_com_indices_e_o_downgrade_a_remove(tmp_path: Path) -> None:
    banco = tmp_path / "migration.db"
    config = _config_alembic(banco)
    engine = create_engine(f"sqlite:///{banco.as_posix()}")
    try:
        command.upgrade(config, "head")
        tabelas = set(inspect(engine).get_table_names())
        colunas_indexadas = {
            coluna
            for indice in inspect(engine).get_indexes("MensagensChat")
            for coluna in indice["column_names"]
        }
        command.downgrade(config, _REVISAO_ANTERIOR)
        depois = set(inspect(engine).get_table_names())
        command.upgrade(config, "head")
        recriada = "MensagensChat" in set(inspect(engine).get_table_names())
    finally:
        engine.dispose()

    assert "MensagensChat" in tabelas
    assert {"UsuarioId", "CriadoEm"} <= colunas_indexadas
    assert "MensagensChat" not in depois
    assert {"MetasAposentadoria", "ConfiguracoesIA"} <= depois
    assert recriada
