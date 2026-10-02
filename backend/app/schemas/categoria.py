"""Schemas de categoria."""

import uuid

from pydantic import Field

from app.models.enums import TipoCategoria
from app.schemas.base import SchemaBase


class CategoriaCreateRequest(SchemaBase):
    nome: str = Field(min_length=1, max_length=100)
    tipo: TipoCategoria


class CategoriaResponse(SchemaBase):
    id: uuid.UUID
    nome: str
    tipo: TipoCategoria
    usuario_id: uuid.UUID | None


class CategoriaUpdateRequest(SchemaBase):
    nome: str = Field(min_length=1, max_length=100)
