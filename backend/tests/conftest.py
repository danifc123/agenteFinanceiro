"""Fixtures compartilhadas.

As variáveis de ambiente são definidas antes de qualquer import da app. O banco de testes é
preparado pelo mesmo bootstrap da API (tabelas + dados padrão); um banco-modelo é gerado uma vez
por sessão e copiado para cada teste, garantindo isolamento e velocidade.
"""

import os

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
os.environ.setdefault("JWT_KEY", "chave-de-teste-com-pelo-menos-32-caracteres!")

import asyncio  # noqa: E402
import shutil  # noqa: E402
from collections.abc import AsyncIterator  # noqa: E402
from pathlib import Path  # noqa: E402

import httpx  # noqa: E402
import pytest  # noqa: E402
import pytest_asyncio  # noqa: E402
from fastapi import FastAPI  # noqa: E402
from sqlalchemy.ext.asyncio import (  # noqa: E402
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.bootstrap import preparar_banco  # noqa: E402
from app.config import Settings, get_settings  # noqa: E402
from app.database import get_session  # noqa: E402
from app.dependencies import get_limitador_login  # noqa: E402
from app.ia.limite import LimitadorDeUso  # noqa: E402
from app.main import create_app  # noqa: E402


@pytest.fixture
def settings() -> Settings:
    return Settings(
        _env_file=None,  # o teste não depende do .env local
        database_url="sqlite+aiosqlite:///:memory:",
        jwt_audience="FinanceControl",
        jwt_expiration_minutes=60,
        jwt_issuer="FinanceControl",
        jwt_key="chave-de-teste-com-pelo-menos-32-caracteres!",
    )


@pytest.fixture(scope="session")
def banco_modelo(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Banco SQLite com tabelas e dados padrão, criado uma vez e copiado por teste."""
    caminho = tmp_path_factory.mktemp("db") / "modelo.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{caminho.as_posix()}")

    async def criar() -> None:
        await preparar_banco(engine, "Root@123")
        await engine.dispose()

    asyncio.run(criar())
    return caminho


@pytest_asyncio.fixture
async def engine(banco_modelo: Path, tmp_path: Path) -> AsyncIterator[AsyncEngine]:
    copia = tmp_path / "teste.db"
    shutil.copy(banco_modelo, copia)
    engine = create_async_engine(f"sqlite+aiosqlite:///{copia.as_posix()}")
    yield engine
    await engine.dispose()


@pytest.fixture
def api(engine: AsyncEngine, settings: Settings) -> FastAPI:
    app = create_app()
    fabrica = async_sessionmaker(engine, expire_on_commit=False)

    async def sessao_de_teste() -> AsyncIterator[AsyncSession]:
        async with fabrica() as session:
            yield session

    app.dependency_overrides[get_session] = sessao_de_teste
    # Configuração fixa nos testes: um .env local (ex.: com a IA ligada) não pode mudar o resultado.
    app.dependency_overrides[get_settings] = lambda: settings
    # Limitador de login novo por teste: o `lru_cache` de produção vazaria contagem entre testes.
    limitador_login = LimitadorDeUso(maximo=10, janela_segundos=60)
    app.dependency_overrides[get_limitador_login] = lambda: limitador_login
    return app


@pytest_asyncio.fixture
async def client(api: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    transporte = httpx.ASGITransport(app=api)
    async with httpx.AsyncClient(transport=transporte, base_url="http://test") as cliente:
        yield cliente


async def registrar(client: httpx.AsyncClient, email: str, nome: str = "Usuário") -> dict:
    """Cria um usuário e devolve {"headers": {...}, "usuario": {...}} prontos para uso."""
    resposta = await client.post(
        "/api/auth/registro", json={"nome": nome, "email": email, "senha": "Senha@123"}
    )
    assert resposta.status_code == 200, resposta.text
    corpo = resposta.json()
    return {"headers": {"Authorization": f"Bearer {corpo['token']}"}, "usuario": corpo["usuario"]}


async def login_root(client: httpx.AsyncClient) -> dict[str, str]:
    """Autentica o usuário Root criado pela migration inicial."""
    resposta = await client.post(
        "/api/auth/login", json={"email": "root@financecontrol.local", "senha": "Root@123"}
    )
    assert resposta.status_code == 200, resposta.text
    return {"Authorization": f"Bearer {resposta.json()['token']}"}


@pytest_asyncio.fixture
async def ana(client: httpx.AsyncClient) -> dict:
    return await registrar(client, "ana@exemplo.com", "Ana")


@pytest_asyncio.fixture
async def bruno(client: httpx.AsyncClient) -> dict:
    return await registrar(client, "bruno@exemplo.com", "Bruno")
