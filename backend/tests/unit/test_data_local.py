"""'Hoje' é o dia no horário de São Paulo, não o do servidor (que roda em UTC)."""

from datetime import UTC, date, datetime

import pytest

from app.dependencies import data_local


@pytest.mark.parametrize(
    ("agora_utc", "esperado"),
    [
        (datetime(2026, 12, 16, 0, 42, tzinfo=UTC), date(2026, 12, 15)),  # 21:42 em São Paulo
        (datetime(2026, 12, 16, 2, 59, tzinfo=UTC), date(2026, 12, 15)),
        (datetime(2026, 12, 16, 3, 0, tzinfo=UTC), date(2026, 12, 16)),  # meia-noite em São Paulo
        (datetime(2027, 1, 1, 1, 0, tzinfo=UTC), date(2026, 12, 31)),  # virada do ano
    ],
)
def test_data_local_usa_o_dia_de_sao_paulo(agora_utc: datetime, esperado: date) -> None:
    assert data_local(agora_utc) == esperado
