"""Dependências do FastAPI: sessão, autenticação/autorização e montagem dos services."""

from datetime import UTC, date, datetime, timedelta, timezone
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.database import get_session
from app.exceptions import IAIndisponivel, NaoAutenticado, Proibido
from app.ia.criptografia import CofreDeChaves
from app.ia.fabrica import FabricaDeProvedor, criar_provedor
from app.ia.limite import LimitadorDeUso
from app.models import Despesa, Receita
from app.repositories.categoria import CategoriaRepository
from app.repositories.configuracao_ia import ConfiguracaoIARepository
from app.repositories.conta import ContaRepository
from app.repositories.financeiro import LancamentoRepository
from app.repositories.importacao import ImportacaoRepository
from app.repositories.investimento import CarteiraModeloRepository, PlanoInvestimentoRepository
from app.repositories.mensagem_chat import MensagemChatRepository
from app.repositories.meta import MetaRepository
from app.repositories.usuario import UsuarioRepository
from app.security import UsuarioAtual, decodificar_token
from app.services.assistente import PRAZO_CHAT_SEGUNDOS, AssistenteService
from app.services.categoria import CategoriaService
from app.services.contexto_assistente import ContextoService
from app.services.exclusao_conta import ExclusaoContaService
from app.services.financeiro import DashboardService, LancamentoService
from app.services.historico_chat import HistoricoChatService
from app.services.ia import ConfiguracaoIAService, TesteChaveService
from app.services.importacao import ImportacaoService
from app.services.investimento import InvestimentoService, PlanoInvestimentoService
from app.services.meta import MetaService
from app.services.usuario import UsuarioService

_esquema_bearer = HTTPBearer(auto_error=False)
_TESTES_DE_CHAVE_POR_MINUTO = 5
_PERGUNTAS_POR_MINUTO = 10
_PESQUISAS_POR_DIA = 20
_SEGUNDOS_POR_DIA = 24 * 60 * 60
_IMPORTACOES_POR_DIA = 10
_TENTATIVAS_DE_EXCLUSAO_POR_MINUTO = 5
_TENTATIVAS_DE_LOGIN_POR_MINUTO = 10

SessionDep = Annotated[AsyncSession, Depends(get_session)]
SettingsDep = Annotated[Settings, Depends(get_settings)]


# region autenticação
async def get_usuario_atual(
    credenciais: Annotated[HTTPAuthorizationCredentials | None, Depends(_esquema_bearer)],
    settings: SettingsDep,
    session: SessionDep,
) -> UsuarioAtual:
    """Extrai a identidade do token Bearer e confere que o usuário ainda existe.

    Lança NaoAutenticado se o token estiver ausente, inválido ou for de um usuário que não existe
    mais (ex.: conta excluída). O tipo de usuário continua vindo do token.
    """
    if credenciais is None:
        raise NaoAutenticado("Autenticação necessária.")
    atual = decodificar_token(credenciais.credentials, settings)
    if await UsuarioRepository(session).obter_por_id(atual.id) is None:
        raise NaoAutenticado("Sessão inválida: faça login novamente.")
    return atual


UsuarioLogado = Annotated[UsuarioAtual, Depends(get_usuario_atual)]


def exigir_root(usuario: UsuarioLogado) -> UsuarioAtual:
    """Policy 'Root': apenas o administrador do sistema passa."""
    if not usuario.is_root:
        raise Proibido("Acesso restrito ao administrador.")
    return usuario


# endregion


# region services
def get_categoria_service(session: SessionDep) -> CategoriaService:
    return CategoriaService(CategoriaRepository(session))


# São Paulo é UTC-3 o ano todo desde o fim do horário de verão (2019). Deslocamento fixo para não
# depender da base de fusos do sistema, que não existe no Windows sem o pacote `tzdata`.
_FUSO_DE_SAO_PAULO = timezone(timedelta(hours=-3), "America/Sao_Paulo")


def data_local(agora: datetime) -> date:
    """Dia do calendário em São Paulo para um instante com fuso."""
    return agora.astimezone(_FUSO_DE_SAO_PAULO).date()


def get_hoje() -> date:
    """Data de hoje em São Paulo; dependência à parte para os testes fixarem a data."""
    return data_local(datetime.now(UTC))


def get_configuracao_ia_service(
    session: SessionDep, settings: SettingsDep
) -> ConfiguracaoIAService:
    """Monta o service de IA; sem chave de criptografia válida a IA fica indisponível (503)."""
    if not settings.ia_habilitada:
        raise IAIndisponivel
    return ConfiguracaoIAService(
        ConfiguracaoIARepository(session), CofreDeChaves(settings.ia_chaves)
    )


def get_fabrica_provedor() -> FabricaDeProvedor:
    return criar_provedor


@lru_cache
def get_limitador_teste() -> LimitadorDeUso:
    """Limitador único do processo: 5 testes de chave por usuário por minuto."""
    return LimitadorDeUso(maximo=_TESTES_DE_CHAVE_POR_MINUTO, janela_segundos=60)


@lru_cache
def get_limitador_chat() -> LimitadorDeUso:
    """Limitador único do processo: 10 perguntas ao assistente por usuário por minuto."""
    return LimitadorDeUso(maximo=_PERGUNTAS_POR_MINUTO, janela_segundos=60)


@lru_cache
def get_limitador_pesquisa() -> LimitadorDeUso:
    """Limitador único do processo: 20 pesquisas na internet por usuário por dia."""
    return LimitadorDeUso(maximo=_PESQUISAS_POR_DIA, janela_segundos=_SEGUNDOS_POR_DIA)


@lru_cache
def get_limitador_exclusao() -> LimitadorDeUso:
    """Limitador único do processo: 5 confirmações de senha de exclusão por usuário por minuto."""
    return LimitadorDeUso(maximo=_TENTATIVAS_DE_EXCLUSAO_POR_MINUTO, janela_segundos=60)


@lru_cache
def get_limitador_login() -> LimitadorDeUso:
    """Limitador único do processo: 10 tentativas de login por e-mail por minuto."""
    return LimitadorDeUso(maximo=_TENTATIVAS_DE_LOGIN_POR_MINUTO, janela_segundos=60)


def get_teste_chave_service(
    session: SessionDep,
    settings: SettingsDep,
    fabrica: Annotated[FabricaDeProvedor, Depends(get_fabrica_provedor)],
    limitador: Annotated[LimitadorDeUso, Depends(get_limitador_teste)],
) -> TesteChaveService:
    if not settings.ia_habilitada:
        raise IAIndisponivel
    return TesteChaveService(
        ConfiguracaoIARepository(session), CofreDeChaves(settings.ia_chaves), fabrica, limitador
    )


def get_assistente_service(  # noqa: PLR0913 - composição de dependências do FastAPI
    session: SessionDep,
    settings: SettingsDep,
    fabrica: Annotated[FabricaDeProvedor, Depends(get_fabrica_provedor)],
    limitador: Annotated[LimitadorDeUso, Depends(get_limitador_chat)],
    limitador_pesquisa: Annotated[LimitadorDeUso, Depends(get_limitador_pesquisa)],
    hoje: Annotated[date, Depends(get_hoje)],
) -> AssistenteService:
    if not settings.ia_habilitada:
        raise IAIndisponivel
    contexto = ContextoService(
        receitas=LancamentoRepository(session, Receita),
        despesas=LancamentoRepository(session, Despesa),
        planos=PlanoInvestimentoRepository(session),
        metas=MetaRepository(session),
        hoje=hoje,
    )
    return AssistenteService(
        ConfiguracaoIARepository(session),
        CofreDeChaves(settings.ia_chaves),
        fabrica,
        limitador,
        contexto,
        MensagemChatRepository(session),
        hoje,
        prazo_segundos=PRAZO_CHAT_SEGUNDOS,
        limitador_pesquisa=limitador_pesquisa,
    )


@lru_cache
def get_limitador_importacao() -> LimitadorDeUso:
    """Limitador único do processo: 10 leituras de extrato por usuário por dia."""
    return LimitadorDeUso(maximo=_IMPORTACOES_POR_DIA, janela_segundos=_SEGUNDOS_POR_DIA)


def get_importacao_service(
    session: SessionDep,
    settings: SettingsDep,
    fabrica: Annotated[FabricaDeProvedor, Depends(get_fabrica_provedor)],
    limitador: Annotated[LimitadorDeUso, Depends(get_limitador_importacao)],
    hoje: Annotated[date, Depends(get_hoje)],
) -> ImportacaoService:
    if not settings.ia_habilitada:
        raise IAIndisponivel
    return ImportacaoService(
        ConfiguracaoIARepository(session),
        CofreDeChaves(settings.ia_chaves),
        fabrica,
        limitador,
        UsuarioRepository(session),
        CategoriaRepository(session),
        LancamentoRepository(session, Receita),
        LancamentoRepository(session, Despesa),
        ImportacaoRepository(session),
        hoje,
    )


def get_historico_chat_service(session: SessionDep) -> HistoricoChatService:
    """Não exige a IA ligada: o usuário sempre pode ver e apagar o próprio histórico."""
    return HistoricoChatService(MensagemChatRepository(session))


def get_dashboard_service(session: SessionDep) -> DashboardService:
    return DashboardService(
        LancamentoRepository(session, Receita), LancamentoRepository(session, Despesa)
    )


def get_despesa_service(session: SessionDep) -> LancamentoService[Despesa]:
    return LancamentoService(LancamentoRepository(session, Despesa), CategoriaRepository(session))


def get_investimento_service(session: SessionDep) -> InvestimentoService:
    return InvestimentoService(CarteiraModeloRepository(session))


def get_meta_service(session: SessionDep, hoje: Annotated[date, Depends(get_hoje)]) -> MetaService:
    return MetaService(MetaRepository(session), hoje)


def get_plano_service(session: SessionDep) -> PlanoInvestimentoService:
    return PlanoInvestimentoService(
        PlanoInvestimentoRepository(session), InvestimentoService(CarteiraModeloRepository(session))
    )


def get_receita_service(session: SessionDep) -> LancamentoService[Receita]:
    return LancamentoService(LancamentoRepository(session, Receita), CategoriaRepository(session))


def get_exclusao_conta_service(
    session: SessionDep, limitador: Annotated[LimitadorDeUso, Depends(get_limitador_exclusao)]
) -> ExclusaoContaService:
    return ExclusaoContaService(UsuarioRepository(session), ContaRepository(session), limitador)


def get_usuario_service(
    session: SessionDep, limitador: Annotated[LimitadorDeUso, Depends(get_limitador_login)]
) -> UsuarioService:
    return UsuarioService(UsuarioRepository(session), limitador)


AssistenteServiceDep = Annotated[AssistenteService, Depends(get_assistente_service)]
ImportacaoServiceDep = Annotated[ImportacaoService, Depends(get_importacao_service)]
CategoriaServiceDep = Annotated[CategoriaService, Depends(get_categoria_service)]
ConfiguracaoIAServiceDep = Annotated[ConfiguracaoIAService, Depends(get_configuracao_ia_service)]
TesteChaveServiceDep = Annotated[TesteChaveService, Depends(get_teste_chave_service)]
HistoricoChatServiceDep = Annotated[HistoricoChatService, Depends(get_historico_chat_service)]
ExclusaoContaServiceDep = Annotated[ExclusaoContaService, Depends(get_exclusao_conta_service)]
DashboardServiceDep = Annotated[DashboardService, Depends(get_dashboard_service)]
InvestimentoServiceDep = Annotated[InvestimentoService, Depends(get_investimento_service)]
MetaServiceDep = Annotated[MetaService, Depends(get_meta_service)]
PlanoServiceDep = Annotated[PlanoInvestimentoService, Depends(get_plano_service)]
UsuarioServiceDep = Annotated[UsuarioService, Depends(get_usuario_service)]

# endregion
