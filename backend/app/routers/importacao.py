"""Rotas da importação de extrato e fatura. Sempre sobre o usuário do token."""

from fastapi import APIRouter, Request

from app.dependencies import ImportacaoServiceDep, UsuarioLogado
from app.exceptions import ErroNegocio
from app.ia.extrato_ia import Origem
from app.ia.extrato_pdf import ARQUIVO_GRANDE, MAXIMO_DE_BYTES
from app.schemas.importacao import ConfirmacaoRequest, ConfirmacaoResponse, PreviaResponse

router = APIRouter(prefix="/importacao", tags=["importacao"])


async def _ler_corpo(request: Request) -> bytes:
    """Lê o corpo em blocos e para assim que passa do tamanho máximo."""
    conteudo = bytearray()
    async for bloco in request.stream():
        conteudo += bloco
        if len(conteudo) > MAXIMO_DE_BYTES:
            raise ErroNegocio(ARQUIVO_GRANDE)
    return bytes(conteudo)


@router.post(
    "/extrato",
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {"application/pdf": {"schema": {"type": "string", "format": "binary"}}},
        }
    },
)
async def prever(
    request: Request,
    origem: Origem,
    usuario: UsuarioLogado,
    service: ImportacaoServiceDep,
    consentimento: bool = False,
) -> PreviaResponse:
    """Lê o PDF (corpo da requisição) e devolve as movimentações para revisão. Não grava nada."""
    return await service.prever(usuario.id, origem, consentimento, lambda: _ler_corpo(request))


@router.post("/confirmar", status_code=201)
async def confirmar(
    request: ConfirmacaoRequest, usuario: UsuarioLogado, service: ImportacaoServiceDep
) -> ConfirmacaoResponse:
    """Grava os itens revisados como receitas e despesas, todos ou nenhum."""
    return await service.confirmar(usuario.id, request.itens)
