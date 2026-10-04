"""Rotas de usuários."""

import uuid

from fastapi import APIRouter, Depends

from app.dependencies import UsuarioLogado, UsuarioServiceDep, exigir_root
from app.schemas.usuario import UsuarioResponse, UsuarioUpdateRequest

router = APIRouter(prefix="/usuarios", tags=["usuarios"])


@router.get("", dependencies=[Depends(exigir_root)])
async def listar(service: UsuarioServiceDep) -> list[UsuarioResponse]:
    """Lista todos os usuários. Apenas Root."""
    return await service.listar_todos()  # type: ignore[return-value]


@router.get("/{id}")
async def obter(
    id: uuid.UUID, usuario: UsuarioLogado, service: UsuarioServiceDep
) -> UsuarioResponse:
    """Obtém um usuário. Próprio usuário ou Root."""
    return await service.obter(id, usuario)  # type: ignore[return-value]


@router.put("/{id}")
async def atualizar(
    id: uuid.UUID,
    request: UsuarioUpdateRequest,
    usuario: UsuarioLogado,
    service: UsuarioServiceDep,
) -> UsuarioResponse:
    """Atualiza o cadastro. Próprio usuário ou Root (que não acessa dados financeiros)."""
    return await service.atualizar(id, request, usuario)  # type: ignore[return-value]
