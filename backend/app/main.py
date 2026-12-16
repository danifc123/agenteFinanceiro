"""Ponto de entrada da API do Finance Control."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.bootstrap import preparar_banco
from app.config import SENHA_ROOT_PADRAO, Settings, get_settings
from app.database import get_engine, get_sessionmaker
from app.exceptions import ErroDominio
from app.ia.retencao import encerrar_retencao, iniciar_retencao
from app.routers import (
    auth,
    categorias,
    financeiro,
    ia,
    importacao,
    investimentos,
    meta,
    usuarios,
)

_log = logging.getLogger(__name__)


async def _tratar_erro_dominio(_: Request, erro: ErroDominio) -> JSONResponse:
    return JSONResponse(
        {"message": erro.mensagem}, status_code=erro.status_code, headers=erro.cabecalhos
    )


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


def avisar_se_ia_desligada(settings: Settings) -> None:
    """Registra um aviso se a IA ficará desligada por falta de chave de criptografia válida.

    O aviso diz o que falta, nunca o valor configurado. A API sobe normalmente sem a IA.
    """
    if settings.ia_habilitada:
        return
    motivo = "ausente" if not settings.ia_chaves else "inválida (não é uma chave Fernet)"
    _log.warning(
        "IA desligada: a variável IA_CHAVES_CRIPTOGRAFIA está %s. "
        "As rotas de IA responderão 503; as demais seguem normais.",
        motivo,
    )


def avisar_se_root_padrao(settings: Settings) -> None:
    """Registra um aviso se a senha inicial do Root é a padrão (o valor nunca entra no log)."""
    if settings.root_initial_password == SENHA_ROOT_PADRAO:
        _log.warning(
            "A senha inicial do Root está no valor padrão. Defina ROOT_INITIAL_PASSWORD antes "
            "de publicar: ela vale só na primeira criação do banco."
        )


@asynccontextmanager
async def _ciclo_de_vida(_: FastAPI) -> AsyncIterator[None]:
    """Na subida, prepara o banco, avisa se a IA está desligada e liga a retenção do chat."""
    settings = get_settings()
    await preparar_banco(get_engine(), settings.root_initial_password)
    avisar_se_ia_desligada(settings)
    avisar_se_root_padrao(settings)
    retencao = iniciar_retencao(get_sessionmaker())
    try:
        yield
    finally:
        await encerrar_retencao(retencao)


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
    api.include_router(ia.chat)
    api.include_router(ia.provedor)
    api.include_router(importacao.router)
    api.include_router(investimentos.investimentos)
    api.include_router(investimentos.planos)
    api.include_router(meta.router)
    api.include_router(financeiro.receitas)
    api.include_router(usuarios.router)
    app.include_router(api)

    @app.get("/health", tags=["infra"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
