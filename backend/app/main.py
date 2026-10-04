"""Ponto de entrada da API do Finance Control."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.bootstrap import preparar_banco
from app.config import get_settings
from app.database import get_engine
from app.exceptions import ErroDominio
from app.routers import auth, categorias, financeiro, investimentos, usuarios


async def _tratar_erro_dominio(_: Request, erro: ErroDominio) -> JSONResponse:
    return JSONResponse({"message": erro.mensagem}, status_code=erro.status_code)


async def _tratar_erro_http(_: Request, erro: StarletteHTTPException) -> JSONResponse:
    return JSONResponse({"message": str(erro.detail)}, status_code=erro.status_code)


async def _tratar_erro_validacao(_: Request, erro: RequestValidationError) -> JSONResponse:
    """Responde 422 com `message` (lido pelo frontend) e a lista de campos inválidos."""
    detalhes = [
        {"campo": ".".join(str(p) for p in e["loc"][1:]), "mensagem": e["msg"]}
        for e in erro.errors()
    ]
    primeiro = detalhes[0] if detalhes else {"campo": "", "mensagem": "Dados inválidos."}
    mensagem = f"{primeiro['campo']}: {primeiro['mensagem']}".strip(": ")
    return JSONResponse(
        jsonable_encoder({"message": mensagem, "errors": detalhes}), status_code=422
    )


@asynccontextmanager
async def _ciclo_de_vida(_: FastAPI) -> AsyncIterator[None]:
    """Na subida, garante tabelas e dados padrão no banco."""
    await preparar_banco(get_engine(), get_settings().root_initial_password)
    yield


def create_app() -> FastAPI:
    """Monta a aplicação: CORS, tratamento de erros e rotas sob /api."""
    settings = get_settings()
    app = FastAPI(title="Finance Control API", version="2.0.0", lifespan=_ciclo_de_vida)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_exception_handler(ErroDominio, _tratar_erro_dominio)  # type: ignore[arg-type]
    app.add_exception_handler(RequestValidationError, _tratar_erro_validacao)  # type: ignore[arg-type]
    app.add_exception_handler(StarletteHTTPException, _tratar_erro_http)  # type: ignore[arg-type]

    api = APIRouter(prefix="/api")
    api.include_router(auth.router)
    api.include_router(categorias.router)
    api.include_router(financeiro.dashboard)
    api.include_router(financeiro.despesas)
    api.include_router(investimentos.investimentos)
    api.include_router(investimentos.planos)
    api.include_router(financeiro.receitas)
    api.include_router(usuarios.router)
    app.include_router(api)

    @app.get("/health", tags=["infra"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
