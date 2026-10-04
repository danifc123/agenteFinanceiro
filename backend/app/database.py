"""Engine e sessões assíncronas do SQLAlchemy."""

from collections.abc import AsyncIterator
from functools import lru_cache

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import get_settings


@lru_cache
def get_engine() -> AsyncEngine:
    """Retorna o engine da aplicação (criado uma única vez)."""
    url = get_settings().database_url
    # Fixa a sessão em UTC para que agregações por mês (extract) sigam o fuso dos dados.
    args = {"server_settings": {"timezone": "UTC"}} if url.startswith("postgresql") else {}
    return create_async_engine(url, connect_args=args, pool_pre_ping=True)


@lru_cache
def get_sessionmaker() -> async_sessionmaker[AsyncSession]:
    """Retorna a fábrica de sessões ligada ao engine da aplicação."""
    return async_sessionmaker(get_engine(), expire_on_commit=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    """Dependência do FastAPI: abre uma sessão por requisição e a fecha ao final."""
    async with get_sessionmaker()() as session:
        yield session
