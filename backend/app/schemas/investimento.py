"""Schemas de investimento: recomendação de carteira e planos."""

import uuid

from pydantic import Field

from app.models.enums import ClasseAtivo, ObjetivoInvestimento, PerfilRisco
from app.schemas.base import DataHora, Decimal2, SchemaBase


class CarteiraClasseResponse(SchemaBase):
    classe_ativo: ClasseAtivo
    descricao_classe: str
    percentual: Decimal2


class PlanoInvestimentoCreateRequest(SchemaBase):
    aporte_mensal: Decimal2
    nome: str = Field(default="", max_length=200)
    objetivo: ObjetivoInvestimento
    perfil_risco: PerfilRisco
    prazo_anos: int
    taxa_anual: Decimal2
    valor_inicial: Decimal2


class PlanoInvestimentoResponse(SchemaBase):
    aporte_mensal: Decimal2
    criado_em: DataHora
    id: uuid.UUID
    nome: str
    objetivo: ObjetivoInvestimento
    perfil_risco: PerfilRisco
    prazo_anos: int
    taxa_anual: Decimal2
    valor_inicial: Decimal2


class RecomendacaoRequest(SchemaBase):
    aporte_mensal: Decimal2
    objetivo: ObjetivoInvestimento
    perfil_risco: PerfilRisco
    prazo_anos: int
    valor_inicial: Decimal2


class RecomendacaoResponse(SchemaBase):
    alocacoes: list[CarteiraClasseResponse]
    carteira_descricao: str
    carteira_nome: str
    objetivo: ObjetivoInvestimento
    perfil_risco: PerfilRisco
    prazo_sugerido_max_anos: int | None
    prazo_sugerido_min_anos: int
    resumo_texto: str
