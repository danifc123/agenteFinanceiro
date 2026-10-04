"""Dependências do FastAPI: sessão, autenticação/autorização e montagem dos services."""

from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.database import get_session
from app.exceptions import NaoAutenticado, Proibido
from app.models import Despesa, Receita
from app.repositories.categoria import CategoriaRepository
from app.repositories.financeiro import LancamentoRepository
from app.repositories.investimento import CarteiraModeloRepository, PlanoInvestimentoRepository
from app.repositories.usuario import UsuarioRepository
from app.security import UsuarioAtual, decodificar_token
from app.services.categoria import CategoriaService
from app.services.financeiro import DashboardService, LancamentoService
from app.services.investimento import InvestimentoService, PlanoInvestimentoService
from app.services.usuario import UsuarioService

_esquema_bearer = HTTPBearer(auto_error=False)

SessionDep = Annotated[AsyncSession, Depends(get_session)]
SettingsDep = Annotated[Settings, Depends(get_settings)]


# region autenticação
def get_usuario_atual(
    credenciais: Annotated[HTTPAuthorizationCredentials | None, Depends(_esquema_bearer)],
    settings: SettingsDep,
) -> UsuarioAtual:
    """Extrai a identidade do token Bearer. Lança NaoAutenticado se ausente ou inválido."""
    if credenciais is None:
        raise NaoAutenticado("Autenticação necessária.")
    return decodificar_token(credenciais.credentials, settings)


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


def get_dashboard_service(session: SessionDep) -> DashboardService:
    return DashboardService(
        LancamentoRepository(session, Receita), LancamentoRepository(session, Despesa)
    )


def get_despesa_service(session: SessionDep) -> LancamentoService[Despesa]:
    return LancamentoService(LancamentoRepository(session, Despesa), CategoriaRepository(session))


def get_investimento_service(session: SessionDep) -> InvestimentoService:
    return InvestimentoService(CarteiraModeloRepository(session))


def get_plano_service(session: SessionDep) -> PlanoInvestimentoService:
    return PlanoInvestimentoService(
        PlanoInvestimentoRepository(session), InvestimentoService(CarteiraModeloRepository(session))
    )


def get_receita_service(session: SessionDep) -> LancamentoService[Receita]:
    return LancamentoService(LancamentoRepository(session, Receita), CategoriaRepository(session))


def get_usuario_service(session: SessionDep) -> UsuarioService:
    return UsuarioService(UsuarioRepository(session))


CategoriaServiceDep = Annotated[CategoriaService, Depends(get_categoria_service)]
DashboardServiceDep = Annotated[DashboardService, Depends(get_dashboard_service)]
InvestimentoServiceDep = Annotated[InvestimentoService, Depends(get_investimento_service)]
PlanoServiceDep = Annotated[PlanoInvestimentoService, Depends(get_plano_service)]
UsuarioServiceDep = Annotated[UsuarioService, Depends(get_usuario_service)]

# endregion
