"""Formatação pt-BR de valores: explícita, sem depender de `locale` do sistema."""

from decimal import Decimal

import pytest

from app.ia.formatacao import formatar_percentual, formatar_reais


@pytest.mark.parametrize(
    ("valor", "esperado"),
    [
        (Decimal("0"), "R$ 0,00"),
        (Decimal("150"), "R$ 150,00"),
        (Decimal("150.5"), "R$ 150,50"),
        (Decimal("1234.56"), "R$ 1.234,56"),
        (Decimal("1234567.89"), "R$ 1.234.567,89"),
        (Decimal("0.01"), "R$ 0,01"),
        (Decimal("999.999"), "R$ 1.000,00"),  # arredonda para duas casas
        (Decimal("-150"), "-R$ 150,00"),
        (Decimal("-1234.5"), "-R$ 1.234,50"),
        (Decimal("-0.001"), "R$ 0,00"),  # nunca "-R$ 0,00"
    ],
)
def test_reais_usam_ponto_de_milhar_virgula_decimal_e_duas_casas(
    valor: Decimal, esperado: str
) -> None:
    assert formatar_reais(valor) == esperado


@pytest.mark.parametrize(
    ("valor", "esperado"),
    [
        (Decimal("8"), "8,00%"),
        (Decimal("12.5"), "12,50%"),
        (Decimal("0"), "0,00%"),
        (Decimal("100"), "100,00%"),
        (Decimal("-3.456"), "-3,46%"),
        (Decimal("1234.5"), "1.234,50%"),
    ],
)
def test_percentual_usa_virgula_decimal_e_duas_casas(valor: Decimal, esperado: str) -> None:
    assert formatar_percentual(valor) == esperado
