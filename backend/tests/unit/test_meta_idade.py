"""Cálculo da idade e limites da meta de aposentadoria (spec retirement-goal)."""

from datetime import date
from decimal import Decimal

import pytest

from app.exceptions import ErroValidacao
from app.services.meta import calcular_idade, validar_meta

HOJE = date(2026, 12, 14)


@pytest.mark.parametrize(
    ("nascimento", "hoje", "idade"),
    [
        (date(1990, 12, 14), date(2026, 12, 14), 36),  # dia do aniversário: já fez
        (date(1990, 12, 15), date(2026, 12, 14), 35),  # véspera: ainda não fez
        (date(1990, 12, 13), date(2026, 12, 14), 36),  # aniversário foi ontem
        (date(1990, 1, 1), date(2026, 12, 31), 36),
        (date(2026, 12, 14), date(2026, 12, 14), 0),  # nascido hoje
        (date(1990, 12, 31), date(2026, 1, 1), 35),  # virada de ano
    ],
)
def test_idade_nas_fronteiras_do_aniversario(nascimento: date, hoje: date, idade: int) -> None:
    assert calcular_idade(nascimento, hoje) == idade


@pytest.mark.parametrize(
    ("hoje", "idade"),
    [
        (date(2024, 2, 28), 23),  # ano bissexto, véspera
        (date(2024, 2, 29), 24),  # ano bissexto, dia
        (date(2025, 2, 28), 24),  # ano comum: ainda não fez
        (date(2025, 3, 1), 25),  # ano comum: passa a fazer em 1º de março
    ],
)
def test_nascido_em_29_de_fevereiro_faz_aniversario_em_1o_de_marco_nos_anos_comuns(
    hoje: date, idade: int
) -> None:
    assert calcular_idade(date(2000, 2, 29), hoje) == idade


def test_data_de_nascimento_no_futuro_nao_tem_idade_e_e_recusada() -> None:
    with pytest.raises(ErroValidacao, match="futuro"):
        validar_meta(date(2026, 12, 15), 60, Decimal("8000"), HOJE)


def test_meta_valida_nao_levanta_erro() -> None:
    validar_meta(date(1991, 6, 1), 55, Decimal("8000.00"), HOJE)


@pytest.mark.parametrize("nascimento", [date(1991, 12, 14), date(1946, 12, 15)])
def test_idade_atual_nos_limites_de_18_e_80_e_aceita(nascimento: date) -> None:
    validar_meta(nascimento, 100, Decimal("1"), HOJE)


@pytest.mark.parametrize(
    ("nascimento", "calculada"),
    [(date(2008, 12, 15), 17), (date(1945, 12, 14), 81), (date(2026, 1, 1), 0)],
)
def test_idade_atual_fora_da_faixa_de_18_a_80_e_recusada_informando_a_faixa(
    nascimento: date, calculada: int
) -> None:
    with pytest.raises(ErroValidacao) as erro:
        validar_meta(nascimento, 90, Decimal("8000"), HOJE)

    assert "18" in erro.value.mensagem
    assert "80" in erro.value.mensagem
    assert str(calculada) in erro.value.mensagem


@pytest.mark.parametrize("desejada", [35, 20, 1])
def test_idade_desejada_menor_ou_igual_a_atual_e_recusada_informando_a_regra(
    desejada: int,
) -> None:
    with pytest.raises(ErroValidacao) as erro:
        validar_meta(date(1991, 6, 1), desejada, Decimal("8000"), HOJE)

    assert "maior que a idade atual" in erro.value.mensagem
    assert "35" in erro.value.mensagem


def test_idade_desejada_acima_de_100_e_recusada_informando_o_maximo() -> None:
    with pytest.raises(ErroValidacao) as erro:
        validar_meta(date(1991, 6, 1), 101, Decimal("8000"), HOJE)

    assert "100" in erro.value.mensagem
    assert "101" in erro.value.mensagem


def test_idade_desejada_de_100_e_aceita() -> None:
    validar_meta(date(1991, 6, 1), 100, Decimal("8000"), HOJE)


@pytest.mark.parametrize("renda", [Decimal("0"), Decimal("0.00"), Decimal("-1"), Decimal("-0.01")])
def test_renda_zero_ou_negativa_e_recusada(renda: Decimal) -> None:
    with pytest.raises(ErroValidacao, match="renda"):
        validar_meta(date(1991, 6, 1), 55, renda, HOJE)


def test_renda_minima_de_um_centavo_e_aceita() -> None:
    validar_meta(date(1991, 6, 1), 55, Decimal("0.01"), HOJE)
