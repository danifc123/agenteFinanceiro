"""Rotas da configuração de IA. Sempre sobre o usuário do token: nunca há id de usuário na URL."""

from typing import Annotated

from fastapi import APIRouter, Query

from app.dependencies import (
    AssistenteServiceDep,
    ConfiguracaoIAServiceDep,
    HistoricoChatServiceDep,
    TesteChaveServiceDep,
    UsuarioLogado,
)
from app.schemas.chat import (
    FonteWebResponse,
    MensagemChatResponse,
    PerguntaRequest,
    PeriodoResponse,
    PropostaPlanoResponse,
    RespostaChatResponse,
)
from app.schemas.ia import ConfiguracaoIARequest, ConfiguracaoIAResponse, TesteChaveResponse
from app.services.historico_chat import LIMITE_MAXIMO, LIMITE_PADRAO

chat = APIRouter(prefix="/ia/chat", tags=["ia"])
provedor = APIRouter(prefix="/ia/provedor", tags=["ia"])


@provedor.delete("", status_code=204)
async def remover(usuario: UsuarioLogado, service: ConfiguracaoIAServiceDep) -> None:
    """Remove a configuração e apaga a chave cifrada (revoga o consentimento)."""
    await service.remover(usuario.id)


@provedor.get("")
async def obter(
    usuario: UsuarioLogado, service: ConfiguracaoIAServiceDep
) -> ConfiguracaoIAResponse:
    """Configuração do usuário logado, sem a chave (só os 4 últimos caracteres)."""
    return await service.obter(usuario.id)  # type: ignore[return-value]


@provedor.post("", status_code=201)
async def cadastrar(
    request: ConfiguracaoIARequest, usuario: UsuarioLogado, service: ConfiguracaoIAServiceDep
) -> ConfiguracaoIAResponse:
    """Cadastra a configuração. Só uma por usuário; exige o consentimento."""
    return await service.cadastrar(usuario.id, request)  # type: ignore[return-value]


@provedor.put("")
async def substituir(
    request: ConfiguracaoIARequest, usuario: UsuarioLogado, service: ConfiguracaoIAServiceDep
) -> ConfiguracaoIAResponse:
    """Substitui todos os campos; exige o consentimento de novo."""
    return await service.substituir(usuario.id, request)  # type: ignore[return-value]


@provedor.post("/teste")
async def testar_chave(usuario: UsuarioLogado, service: TesteChaveServiceDep) -> TesteChaveResponse:
    """Testa a chave cadastrada (até 10 s; 5 testes por minuto)."""
    await service.testar(usuario.id)
    return TesteChaveResponse(sucesso=True, mensagem="O provedor aceitou a chave.")


@chat.post("")
async def perguntar(
    request: PerguntaRequest, usuario: UsuarioLogado, service: AssistenteServiceDep
) -> RespostaChatResponse:
    """Pergunta ao assistente usando o provedor do próprio usuário (10 por minuto)."""
    resposta = await service.perguntar(
        usuario.id, request.pergunta, pesquisar_na_internet=request.pesquisar_na_internet
    )
    periodo = resposta.periodo
    return RespostaChatResponse(
        fontes=(
            [FonteWebResponse(titulo=f.titulo, url=f.url) for f in resposta.fontes]
            if resposta.fontes is not None
            else None
        ),
        periodo=(
            PeriodoResponse(
                descricao=periodo.descricao,
                fim=periodo.fim,
                inicio=periodo.inicio,
                truncado=periodo.truncado,
            )
            if periodo is not None
            else None
        ),
        pesquisa_na_internet=resposta.pesquisou,
        sugestoes_busca=resposta.sugestoes_html,
        proposta_plano=(
            PropostaPlanoResponse.model_validate(resposta.proposta, from_attributes=True)
            if resposta.proposta is not None
            else None
        ),
        resposta=resposta.texto,
        verificada=resposta.verificada,
    )


@chat.delete("/historico", status_code=204)
async def apagar_historico(usuario: UsuarioLogado, service: HistoricoChatServiceDep) -> None:
    """Apaga todo o histórico de conversas do usuário logado."""
    await service.apagar(usuario.id)


@chat.get("/historico")
async def historico(
    usuario: UsuarioLogado,
    service: HistoricoChatServiceDep,
    limite: Annotated[int, Query(ge=1, le=LIMITE_MAXIMO)] = LIMITE_PADRAO,
) -> list[MensagemChatResponse]:
    """Mensagens mais recentes do usuário logado, em ordem cronológica."""
    return await service.listar(usuario.id, limite)  # type: ignore[return-value]
