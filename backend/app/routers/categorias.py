"""Rotas de categorias."""

import uuid

from fastapi import APIRouter, Request, Response

from app.dependencies import CategoriaServiceDep, UsuarioLogado
from app.models.enums import TipoCategoria
from app.schemas.categoria import CategoriaCreateRequest, CategoriaResponse, CategoriaUpdateRequest

router = APIRouter(prefix="/categorias", tags=["categorias"])


@router.delete("/{id}", status_code=204)
async def excluir(id: uuid.UUID, usuario: UsuarioLogado, service: CategoriaServiceDep) -> None:
    await service.excluir(id, usuario)


@router.get("/minhas")
async def listar_minhas(
    usuario: UsuarioLogado, service: CategoriaServiceDep, tipo: TipoCategoria | None = None
) -> list[CategoriaResponse]:
    """Categorias personalizadas do usuário logado."""
    return await service.listar_minhas(usuario.id, tipo)  # type: ignore[return-value]


@router.get("/sistema")
async def listar_sistema(
    _: UsuarioLogado, service: CategoriaServiceDep, tipo: TipoCategoria | None = None
) -> list[CategoriaResponse]:
    """Categorias padrão do sistema (disponíveis a todos)."""
    return await service.listar_sistema(tipo)  # type: ignore[return-value]


@router.get("/{id}", name="obter_categoria")
async def obter(
    id: uuid.UUID, usuario: UsuarioLogado, service: CategoriaServiceDep
) -> CategoriaResponse:
    return await service.obter(id, usuario)  # type: ignore[return-value]


@router.post("", status_code=201)
async def criar(
    request: CategoriaCreateRequest,
    http: Request,
    response: Response,
    usuario: UsuarioLogado,
    service: CategoriaServiceDep,
) -> CategoriaResponse:
    categoria = await service.criar(usuario.id, request)
    response.headers["Location"] = str(http.url_for("obter_categoria", id=categoria.id))
    return categoria  # type: ignore[return-value]


@router.put("/{id}")
async def atualizar(
    id: uuid.UUID,
    request: CategoriaUpdateRequest,
    usuario: UsuarioLogado,
    service: CategoriaServiceDep,
) -> CategoriaResponse:
    return await service.atualizar(id, request, usuario)  # type: ignore[return-value]
