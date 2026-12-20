"""Schemas da importação de extrato e fatura."""

import uuid
from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field, StringConstraints

from app.models.enums import TipoLancamento
from app.schemas.base import Decimal2, SchemaBase

MAXIMO_DE_ITENS = 300
Natureza = Literal["despesa", "receita"]


class ItemDaPreviaResponse(SchemaBase):
    categoria_id: uuid.UUID | None
    data: date
    descricao: str
    marcado: bool
    natureza: Natureza
    possivel_repetido: bool
    selo: str | None
    tipo: TipoLancamento
    valor: Decimal2


class PreviaResponse(SchemaBase):
    itens: list[ItemDaPreviaResponse]


class ItemConfirmadoRequest(SchemaBase):
    categoria_id: uuid.UUID | None = None
    data: date
    descricao: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)
    ]
    natureza: Natureza
    tipo: TipoLancamento
    valor: Annotated[Decimal2, Field(gt=0, le=Decimal(10**12), decimal_places=2)]


class ConfirmacaoRequest(SchemaBase):
    itens: list[ItemConfirmadoRequest] = Field(min_length=1, max_length=MAXIMO_DE_ITENS)


class ConfirmacaoResponse(SchemaBase):
    despesas: int
    receitas: int
