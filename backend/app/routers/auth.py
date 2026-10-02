"""Rotas de autenticação (públicas)."""

from fastapi import APIRouter

from app.dependencies import SettingsDep, UsuarioServiceDep
from app.exceptions import ErroNegocio
from app.models import Usuario
from app.schemas.usuario import (
    EsqueciSenhaRequest,
    LoginRequest,
    LoginResponse,
    UsuarioCreateRequest,
    UsuarioResponse,
)
from app.security import criar_token

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/esqueci-senha")
async def esqueci_senha(request: EsqueciSenhaRequest, service: UsuarioServiceDep) -> dict[str, str]:
    """Inicia a recuperação de senha.

    Por segurança, a resposta é sempre a mesma, exista ou não a conta. O envio do e-mail de
    redefinição (token + link) ainda não está implementado.
    """
    email = request.email.strip()
    if not email:
        raise ErroNegocio("Informe o e-mail.")
    await service.obter_por_email(email)
    return {
        "mensagem": "Se existir uma conta com este e-mail, "
        "você receberá instruções para redefinir a senha."
    }


@router.post("/login")
async def login(
    request: LoginRequest, service: UsuarioServiceDep, settings: SettingsDep
) -> LoginResponse:
    """Autentica e devolve o token JWT com os dados do usuário."""
    usuario = await service.autenticar(request.email, request.senha)
    return _resposta_login(usuario, settings)


@router.post("/registro")
async def registro(
    request: UsuarioCreateRequest, service: UsuarioServiceDep, settings: SettingsDep
) -> LoginResponse:
    """Registra um novo usuário (sempre Normal) e já devolve o token."""
    usuario = await service.criar(request)
    return _resposta_login(usuario, settings)


def _resposta_login(usuario: Usuario, settings: SettingsDep) -> LoginResponse:
    token = criar_token(usuario.id, usuario.email, usuario.tipo_usuario, settings)
    return LoginResponse(token=token, usuario=UsuarioResponse.model_validate(usuario))
