"""Schemas de usuário e autenticação."""

import re
import uuid
from typing import Annotated

from pydantic import AfterValidator, ConfigDict, Field, SecretStr

from app.models.enums import TipoUsuario
from app.schemas.base import DataHora, SchemaBase

_EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
_SENHA_MIN_CARACTERES = 8
_SENHA_MAX_BYTES = 72  # o bcrypt ignora o que passa disso


def _normalizar_email(email: str) -> str:
    return email.strip().lower()


def _validar_email(email: str) -> str:
    email = _normalizar_email(email)
    if not _EMAIL.fullmatch(email):
        raise ValueError("E-mail inválido: use o formato nome@dominio.com.")
    return email


def _validar_senha(senha: str) -> str:
    if len(senha) < _SENHA_MIN_CARACTERES:
        raise ValueError(f"A senha deve ter ao menos {_SENHA_MIN_CARACTERES} caracteres.")
    if len(senha.encode()) > _SENHA_MAX_BYTES:
        raise ValueError(f"A senha deve ter no máximo {_SENHA_MAX_BYTES} bytes.")
    if not any(c.isalpha() for c in senha) or not any(c.isdigit() for c in senha):
        raise ValueError("A senha deve ter ao menos uma letra e um número.")
    return senha


# Login e recuperação só normalizam: contas antigas podem ter e-mail/senha fora da regra nova.
EmailNormalizado = Annotated[str, AfterValidator(_normalizar_email)]
EmailValido = Annotated[str, Field(min_length=1, max_length=256), AfterValidator(_validar_email)]
SenhaForte = Annotated[str, AfterValidator(_validar_senha)]


class EsqueciSenhaRequest(SchemaBase):
    email: EmailNormalizado


class LoginRequest(SchemaBase):
    email: EmailNormalizado
    senha: str


class UsuarioCreateRequest(SchemaBase):
    email: EmailValido
    nome: str = Field(min_length=1, max_length=200)
    senha: SenhaForte


class UsuarioResponse(SchemaBase):
    data_criacao: DataHora
    email: str
    id: uuid.UUID
    nome: str
    tipo_usuario: TipoUsuario


class LoginResponse(SchemaBase):
    token: str
    usuario: UsuarioResponse


class UsuarioUpdateRequest(SchemaBase):
    nome: str = Field(min_length=1, max_length=200)


class ExclusaoContaRequest(SchemaBase):
    """Confirmação da exclusão: a senha atual. Não ecoa o valor em erros de validação."""

    model_config = ConfigDict(hide_input_in_errors=True)

    senha: SecretStr = Field(min_length=1)
