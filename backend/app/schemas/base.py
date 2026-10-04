"""Base dos schemas: JSON em camelCase (contrato do frontend) e tipos de serialização."""

from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, PlainSerializer
from pydantic.alias_generators import to_camel


class SchemaBase(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)


def para_utc(valor: datetime) -> datetime:
    """Normaliza para UTC; datas sem fuso são interpretadas como UTC."""
    if valor.tzinfo is None:
        return valor.replace(tzinfo=UTC)
    return valor.astimezone(UTC)


DataHora = Annotated[datetime, AfterValidator(para_utc)]

# Decimal trafega como número no JSON (e não como string), como na API anterior.
Decimal2 = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]
