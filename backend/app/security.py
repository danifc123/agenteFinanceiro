"""Hash de senha (bcrypt) e emissão/validação de tokens JWT."""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import bcrypt
import jwt

from app.config import Settings
from app.exceptions import NaoAutenticado
from app.models.enums import TipoUsuario

_ALGORITMO = "HS256"
# O bcrypt só considera os 72 primeiros bytes; o BCrypt.Net legado também truncava.
_LIMITE_BCRYPT = 72


@dataclass(frozen=True)
class UsuarioAtual:
    """Identidade extraída do token da requisição."""

    id: uuid.UUID
    tipo: TipoUsuario

    @property
    def is_root(self) -> bool:
        return self.tipo == TipoUsuario.Root


def criar_token(usuario_id: uuid.UUID, email: str, tipo: TipoUsuario, settings: Settings) -> str:
    """Gera um JWT assinado com id, e-mail e tipo do usuário. Retorna o token."""
    agora = datetime.now(UTC)
    claims = {
        "aud": settings.jwt_audience,
        "email": email,
        "exp": agora + timedelta(minutes=settings.jwt_expiration_minutes),
        "iat": agora,
        "iss": settings.jwt_issuer,
        "sub": str(usuario_id),
        "tipo_usuario": int(tipo),
    }
    return jwt.encode(claims, settings.jwt_key, algorithm=_ALGORITMO)


def decodificar_token(token: str, settings: Settings) -> UsuarioAtual:
    """Valida assinatura, emissor, audiência e validade. Lança NaoAutenticado se inválido."""
    try:
        claims = jwt.decode(
            token,
            settings.jwt_key,
            algorithms=[_ALGORITMO],
            audience=settings.jwt_audience,
            issuer=settings.jwt_issuer,
            options={"require": ["exp", "sub"]},
        )
        return UsuarioAtual(
            id=uuid.UUID(claims["sub"]),
            tipo=TipoUsuario(int(claims.get("tipo_usuario", TipoUsuario.Normal))),
        )
    except (jwt.PyJWTError, ValueError) as erro:
        raise NaoAutenticado("Token inválido ou expirado.") from erro


def hash_senha(senha: str) -> str:
    """Gera o hash bcrypt da senha."""
    return bcrypt.hashpw(_bytes(senha), bcrypt.gensalt()).decode()


def senha_confere(senha: str, hash_armazenado: str) -> bool:
    """Indica se a senha corresponde ao hash (aceita hashes $2a$/$2b$ do backend legado)."""
    try:
        return bcrypt.checkpw(_bytes(senha), hash_armazenado.encode())
    except ValueError:
        return False


def _bytes(senha: str) -> bytes:
    return senha.encode()[:_LIMITE_BCRYPT]
