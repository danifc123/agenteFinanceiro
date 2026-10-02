"""Rotas do módulo financeiro: receitas, despesas e dashboard.

Receitas e despesas têm contrato idêntico, então os dois routers saem da mesma fábrica.
"""

import uuid
from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response

from app.dependencies import (
    DashboardServiceDep,
    UsuarioLogado,
    get_despesa_service,
    get_receita_service,
)
from app.schemas.base import DataHora
from app.schemas.financeiro import LancamentoRequest, LancamentoResponse, ResumoMensalResponse
from app.services.financeiro import LancamentoService

_DataFim = Annotated[DataHora | None, Query(alias="dataFim")]
_DataInicio = Annotated[DataHora | None, Query(alias="dataInicio")]


def criar_router_lancamentos(prefixo: str, provider: Callable[..., LancamentoService]) -> APIRouter:
    """Monta o CRUD de lançamentos de um usuário sob `prefixo` (ex.: /despesas)."""
    router = APIRouter(prefix=prefixo, tags=[prefixo.strip("/")])
    servico = Annotated[LancamentoService, Depends(provider)]
    nome_rota = f"obter_{prefixo.strip('/')}"

    @router.delete("/{id}", status_code=204)
    async def excluir(id: uuid.UUID, usuario: UsuarioLogado, service: servico) -> None:
        await service.excluir(id, usuario.id)

    @router.get("")
    async def listar(
        usuario: UsuarioLogado,
        service: servico,
        data_inicio: _DataInicio = None,
        data_fim: _DataFim = None,
    ) -> list[LancamentoResponse]:
        return await service.listar(usuario.id, data_inicio, data_fim)  # type: ignore[return-value]

    @router.get("/{id}", name=nome_rota)
    async def obter(id: uuid.UUID, usuario: UsuarioLogado, service: servico) -> LancamentoResponse:
        return await service.obter(id, usuario.id)  # type: ignore[return-value]

    @router.post("", status_code=201)
    async def criar(
        request: LancamentoRequest,
        http: Request,
        response: Response,
        usuario: UsuarioLogado,
        service: servico,
    ) -> LancamentoResponse:
        lancamento = await service.criar(usuario.id, request)
        response.headers["Location"] = str(http.url_for(nome_rota, id=lancamento.id))
        return lancamento  # type: ignore[return-value]

    @router.put("/{id}")
    async def atualizar(
        id: uuid.UUID, request: LancamentoRequest, usuario: UsuarioLogado, service: servico
    ) -> LancamentoResponse:
        return await service.atualizar(id, usuario.id, request)  # type: ignore[return-value]

    return router


dashboard = APIRouter(prefix="/dashboard", tags=["dashboard"])


@dashboard.get("/resumo-mensal")
async def resumo_mensal(
    usuario: UsuarioLogado,
    service: DashboardServiceDep,
    ultimos_meses: Annotated[int, Query(alias="ultimosMeses", ge=1, le=120)] = 12,
) -> list[ResumoMensalResponse]:
    """Receitas, despesas e economia por mês nos últimos N meses (padrão: 12)."""
    return await service.resumo_mensal(usuario.id, ultimos_meses)


despesas = criar_router_lancamentos("/despesas", get_despesa_service)
receitas = criar_router_lancamentos("/receitas", get_receita_service)
