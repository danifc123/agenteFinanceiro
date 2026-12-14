"""Schemas da meta de aposentadoria. Limites que dependem da data de hoje ficam no service."""

from datetime import date
from decimal import Decimal

from pydantic import Field

from app.models import MetaAposentadoria
from app.schemas.base import DataHora, Decimal2, SchemaBase

_DIGITOS_MAXIMOS_RENDA = 18
_CASAS_DECIMAIS_RENDA = 2


class MetaAposentadoriaRequest(SchemaBase):
    data_nascimento: date
    idade_desejada: int = Field(strict=True)
    renda_mensal_desejada: Decimal = Field(
        max_digits=_DIGITOS_MAXIMOS_RENDA, decimal_places=_CASAS_DECIMAIS_RENDA
    )


class MetaAposentadoriaResponse(SchemaBase):
    atualizado_em: DataHora
    data_nascimento: date
    idade_atual: int
    idade_desejada: int
    renda_mensal_desejada: Decimal2

    @classmethod
    def de_meta(cls, meta: MetaAposentadoria, idade_atual: int) -> "MetaAposentadoriaResponse":
        return cls(
            atualizado_em=meta.atualizado_em,
            data_nascimento=meta.data_nascimento,
            idade_atual=idade_atual,
            idade_desejada=meta.idade_desejada,
            renda_mensal_desejada=meta.renda_mensal_desejada,
        )
