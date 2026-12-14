"""Rotas da meta de aposentadoria. Sempre sobre o usuário do token: não há id na URL."""

from fastapi import APIRouter

from app.dependencies import MetaServiceDep, UsuarioLogado
from app.schemas.meta import MetaAposentadoriaRequest, MetaAposentadoriaResponse

router = APIRouter(prefix="/meta-aposentadoria", tags=["meta-aposentadoria"])


@router.delete("", status_code=204)
async def apagar(usuario: UsuarioLogado, service: MetaServiceDep) -> None:
    await service.apagar(usuario.id)


@router.get("")
async def obter(usuario: UsuarioLogado, service: MetaServiceDep) -> MetaAposentadoriaResponse:
    """Meta do usuário logado, com a idade atual calculada hoje."""
    meta = await service.obter(usuario.id)
    return MetaAposentadoriaResponse.de_meta(meta, service.idade_atual(meta))


@router.post("", status_code=201)
async def cadastrar(
    request: MetaAposentadoriaRequest, usuario: UsuarioLogado, service: MetaServiceDep
) -> MetaAposentadoriaResponse:
    meta = await service.cadastrar(usuario.id, request)
    return MetaAposentadoriaResponse.de_meta(meta, service.idade_atual(meta))


@router.put("")
async def atualizar(
    request: MetaAposentadoriaRequest, usuario: UsuarioLogado, service: MetaServiceDep
) -> MetaAposentadoriaResponse:
    meta = await service.atualizar(usuario.id, request)
    return MetaAposentadoriaResponse.de_meta(meta, service.idade_atual(meta))
