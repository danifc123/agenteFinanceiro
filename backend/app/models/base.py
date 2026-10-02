"""Base declarativa e tipos de coluna compartilhados pelos models."""

from datetime import UTC, datetime
from enum import IntEnum
from typing import Any

from sqlalchemy import DateTime, Integer
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.types import TypeDecorator


class Base(DeclarativeBase):
    pass


class IntEnumColumn(TypeDecorator[IntEnum]):
    """Persiste um IntEnum como inteiro (mesmo formato usado pelo schema legado)."""

    impl = Integer
    cache_ok = True

    def __init__(self, enum_cls: type[IntEnum]) -> None:
        super().__init__()
        self.enum_cls = enum_cls

    def process_bind_param(self, value: IntEnum | None, dialect: Any) -> int | None:
        return None if value is None else int(value)

    def process_result_value(self, value: int | None, dialect: Any) -> IntEnum | None:
        return None if value is None else self.enum_cls(value)


def agora_utc() -> datetime:
    """Retorna o instante atual em UTC (default das colunas de data de criação)."""
    return datetime.now(UTC)


DataHoraColumn = DateTime(timezone=True)
