from collections.abc import AsyncIterator
from pathlib import Path

import pytest_asyncio
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker, create_async_engine

from app.bootstrap import preparar_banco
from app.models import CarteiraModelo, CarteiraModeloClasse, Categoria, Usuario
from app.models.enums import TipoUsuario
from app.security import senha_confere


@pytest_asyncio.fixture
async def engine_vazio(tmp_path: Path) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{(tmp_path / 'vazio.db').as_posix()}")
    yield engine
    await engine.dispose()


async def _contar(engine: AsyncEngine, modelo) -> int:
    async with async_sessionmaker(engine)() as session:
        return await session.scalar(select(func.count()).select_from(modelo))


async def test_deveria_criar_tabelas_e_dados_padrao_quando_banco_estiver_vazio(
    engine_vazio: AsyncEngine,
):
    # Arrange / Act
    await preparar_banco(engine_vazio, "Root@123")

    # Assert
    assert await _contar(engine_vazio, Categoria) == 9
    assert await _contar(engine_vazio, CarteiraModelo) == 3
    assert await _contar(engine_vazio, CarteiraModeloClasse) == 13
    assert await _contar(engine_vazio, Usuario) == 1


async def test_deveria_criar_usuario_root_com_a_senha_informada(engine_vazio: AsyncEngine):
    # Arrange / Act
    await preparar_banco(engine_vazio, "SenhaForte#1")

    # Assert
    async with async_sessionmaker(engine_vazio)() as session:
        root = await session.scalar(select(Usuario))
    assert root.email == "root@financecontrol.local"
    assert root.tipo_usuario == TipoUsuario.Root
    assert senha_confere("SenhaForte#1", root.senha_hash)


async def test_deveria_manter_os_mesmos_dados_quando_preparar_banco_for_executado_duas_vezes(
    engine_vazio: AsyncEngine,
):
    # Arrange
    await preparar_banco(engine_vazio, "Root@123")

    # Act
    await preparar_banco(engine_vazio, "Root@123")

    # Assert
    assert await _contar(engine_vazio, Categoria) == 9
    assert await _contar(engine_vazio, CarteiraModeloClasse) == 13
    assert await _contar(engine_vazio, Usuario) == 1


async def test_deveria_preservar_alteracoes_existentes_quando_preparar_banco_rodar_de_novo(
    engine_vazio: AsyncEngine,
):
    # Arrange: Root já trocou a senha e renomeou uma categoria padrão
    await preparar_banco(engine_vazio, "Root@123")
    async with async_sessionmaker(engine_vazio)() as session:
        root = await session.scalar(select(Usuario))
        root.senha_hash = "hash-trocado"
        categoria = await session.scalar(select(Categoria).where(Categoria.nome == "Lazer"))
        categoria.nome = "Diversão"
        await session.commit()

    # Act
    await preparar_banco(engine_vazio, "Root@123")

    # Assert
    async with async_sessionmaker(engine_vazio)() as session:
        assert (await session.scalar(select(Usuario))).senha_hash == "hash-trocado"
        nomes = set(await session.scalars(select(Categoria.nome)))
    assert "Diversão" in nomes
    assert "Lazer" not in nomes
