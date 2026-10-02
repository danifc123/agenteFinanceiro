"""Rotas de investimento: recomendação de carteira e planos."""

import uuid

from fastapi import APIRouter, Request, Response

from app.dependencies import InvestimentoServiceDep, PlanoServiceDep, UsuarioLogado
from app.schemas.investimento import (
    PlanoInvestimentoCreateRequest,
    PlanoInvestimentoResponse,
    RecomendacaoRequest,
    RecomendacaoResponse,
)

investimentos = APIRouter(prefix="/investimentos", tags=["investimentos"])
planos = APIRouter(prefix="/planos-investimento", tags=["planos-investimento"])


@investimentos.post("/recomendacao")
async def gerar_recomendacao(
    request: RecomendacaoRequest, _: UsuarioLogado, service: InvestimentoServiceDep
) -> RecomendacaoResponse:
    """Carteira modelo para perfil de risco, objetivo e prazo informados."""
    return await service.recomendar(request)


@planos.get("")
async def listar(
    usuario: UsuarioLogado, service: PlanoServiceDep
) -> list[PlanoInvestimentoResponse]:
    return await service.listar(usuario.id)  # type: ignore[return-value]


@planos.get("/{id}", name="obter_plano")
async def obter(
    id: uuid.UUID, usuario: UsuarioLogado, service: PlanoServiceDep
) -> PlanoInvestimentoResponse:
    return await service.obter(id, usuario.id)  # type: ignore[return-value]


@planos.get("/{id}/recomendacao")
async def recomendar(
    id: uuid.UUID, usuario: UsuarioLogado, service: PlanoServiceDep
) -> RecomendacaoResponse:
    """Recomendação de carteira para um plano salvo."""
    return await service.recomendar(id, usuario.id)


@planos.post("", status_code=201)
async def criar(
    request: PlanoInvestimentoCreateRequest,
    http: Request,
    response: Response,
    usuario: UsuarioLogado,
    service: PlanoServiceDep,
) -> PlanoInvestimentoResponse:
    plano = await service.criar(usuario.id, request)
    response.headers["Location"] = str(http.url_for("obter_plano", id=plano.id))
    return plano  # type: ignore[return-value]
