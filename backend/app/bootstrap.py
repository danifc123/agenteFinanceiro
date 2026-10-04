"""Preparação do banco na subida da API: aplica as migrations e insere os dados padrão.

É idempotente e não altera nada que já exista, então serve tanto para um banco novo quanto para
o banco legado (criado pelo EF Core, já marcado com `alembic stamp head` na baseline), sem nenhum
passo manual.
"""

import asyncio
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app import seeds
from app.models import CarteiraModelo, CarteiraModeloClasse, Categoria, Usuario

_ALEMBIC_INI = Path(__file__).resolve().parent.parent / "alembic.ini"


async def preparar_banco(engine: AsyncEngine, senha_root: str) -> None:
    """Aplica as migrations pendentes e semeia categorias, carteiras modelo e o usuário Root."""
    url = engine.url.render_as_string(hide_password=False)
    await asyncio.to_thread(_migrar, url)

    async with async_sessionmaker(engine, expire_on_commit=False)() as session:
        await _inserir_ausentes(session, Categoria, seeds.categorias_padrao())
        await _inserir_ausentes(session, CarteiraModelo, seeds.carteiras_modelo())
        await _inserir_ausentes(session, CarteiraModeloClasse, seeds.classes_das_carteiras())
        await _semear_root(session, senha_root)
        await session.commit()


def _migrar(database_url: str) -> None:
    """Roda `alembic upgrade head` contra `database_url` (thread à parte: env.py abre seu próprio
    loop asyncio)."""
    config = Config(str(_ALEMBIC_INI))
    # "%" escapado: o Config do Alembic usa configparser por baixo, que trata "%" como
    # interpolação — URLs com caracteres especiais no path (ex.: "C:" -> "C%3A" no Windows)
    # quebrariam sem isso.
    config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))
    command.upgrade(config, "head")


async def _inserir_ausentes(session: AsyncSession, modelo: type, itens: list) -> None:
    """Insere apenas os itens cujo id ainda não existe na tabela."""
    existentes = set(await session.scalars(select(modelo.id)))
    session.add_all(item for item in itens if item.id not in existentes)


async def _semear_root(session: AsyncSession, senha: str) -> None:
    """Cria o Root se não houver usuário com o e-mail reservado (a senha é hasheada só se criar)."""
    existente = await session.scalar(select(Usuario.id).where(Usuario.email == seeds.EMAIL_ROOT))
    if existente is None:
        session.add(seeds.usuario_root(senha))
