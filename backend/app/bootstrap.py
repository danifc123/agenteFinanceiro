"""Preparação do banco na subida da API: cria o que falta e insere os dados padrão.

É idempotente e não altera nada que já exista, então serve tanto para um banco novo quanto para
o banco legado (criado pelo EF Core), sem nenhum passo manual.
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app import seeds
from app.models import Base, CarteiraModelo, CarteiraModeloClasse, Categoria, Usuario


async def preparar_banco(engine: AsyncEngine, senha_root: str) -> None:
    """Cria as tabelas ausentes e semeia categorias, carteiras modelo e o usuário Root."""
    async with engine.begin() as conexao:
        await conexao.run_sync(Base.metadata.create_all)

    async with async_sessionmaker(engine, expire_on_commit=False)() as session:
        await _inserir_ausentes(session, Categoria, seeds.categorias_padrao())
        await _inserir_ausentes(session, CarteiraModelo, seeds.carteiras_modelo())
        await _inserir_ausentes(session, CarteiraModeloClasse, seeds.classes_das_carteiras())
        await _semear_root(session, senha_root)
        await session.commit()


async def _inserir_ausentes(session: AsyncSession, modelo: type, itens: list) -> None:
    """Insere apenas os itens cujo id ainda não existe na tabela."""
    existentes = set(await session.scalars(select(modelo.id)))
    session.add_all(item for item in itens if item.id not in existentes)


async def _semear_root(session: AsyncSession, senha: str) -> None:
    """Cria o Root se não houver usuário com o e-mail reservado (a senha é hasheada só se criar)."""
    existente = await session.scalar(select(Usuario.id).where(Usuario.email == seeds.EMAIL_ROOT))
    if existente is None:
        session.add(seeds.usuario_root(senha))
