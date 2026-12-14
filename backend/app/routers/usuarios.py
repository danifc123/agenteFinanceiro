"""Rotas de usuários."""

import uuid

from fastapi import APIRouter, Depends

from app.dependencies import (
    ExclusaoContaServiceDep,
    UsuarioLogado,
    UsuarioServiceDep,
    exigir_root,
)
from app.schemas.usuario import ExclusaoContaRequest, UsuarioResponse, UsuarioUpdateRequest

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


@router.delete("/{id}", status_code=204)
async def excluir(
    id: uuid.UUID,
    request: ExclusaoContaRequest,
    usuario: UsuarioLogado,
    service: ExclusaoContaServiceDep,
) -> None:
    """Exclui a própria conta e todos os dados dela, confirmando com a senha (irreversível).

    Só o próprio usuário; nem o Root exclui a conta de outro, e a conta Root não se exclui.
    """
    await service.excluir(id, usuario, request.senha.get_secret_value())
