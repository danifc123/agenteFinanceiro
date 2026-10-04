"""Schemas do módulo financeiro: lançamentos (receitas/despesas) e resumo mensal."""

import uuid

from pydantic import Field

from app.models.enums import TipoLancamento
from app.schemas.base import DataHora, Decimal2, SchemaBase


class LancamentoRequest(SchemaBase):
    categoria_id: uuid.UUID | None = None
    data: DataHora
    descricao: str = Field(max_length=500)
    tipo: TipoLancamento | None = None
    valor: Decimal2


class LancamentoResponse(SchemaBase):
    categoria_id: uuid.UUID | None
    categoria_nome: str | None
    data: DataHora
    data_criacao: DataHora
    descricao: str
    id: uuid.UUID
    tipo: TipoLancamento | None
    usuario_id: uuid.UUID
    valor: Decimal2


class ResumoMensalResponse(SchemaBase):
    ano: int
    economizado: Decimal2
    mes: int
    total_despesas: Decimal2
    total_despesas_fixas: Decimal2
    total_despesas_variaveis: Decimal2
    total_receitas: Decimal2
