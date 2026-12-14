"""Schemas de usuário e autenticação."""

import uuid

from pydantic import ConfigDict, Field, SecretStr

from app.models.enums import TipoUsuario
from app.schemas.base import DataHora, SchemaBase


class EsqueciSenhaRequest(SchemaBase):
    email: str


class LoginRequest(SchemaBase):
    email: str
    senha: str


class UsuarioCreateRequest(SchemaBase):
    email: str = Field(min_length=1, max_length=256)
    nome: str = Field(min_length=1, max_length=200)
    senha: str = Field(min_length=1)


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
