"""Detecção do mês citado na pergunta (spec: "Pergunta com período")."""

from datetime import date

import pytest

from app.ia.periodo import MesCitado, detectar_mes

HOJE = date(2026, 12, 14)


@pytest.mark.parametrize(
    ("pergunta", "esperado"),
    [
        ("Quanto gastei em março?", MesCitado(2026, 3)),
        ("Quanto gastei em MARÇO?", MesCitado(2026, 3)),
        ("quanto gastei em marco?", MesCitado(2026, 3)),  # sem cedilha
        ("Quanto gastei em março de 2025?", MesCitado(2025, 3)),
        ("Quanto gastei em março/2025?", MesCitado(2025, 3)),
        ("Quanto gastei em 03/2025?", MesCitado(2025, 3)),
        ("Quanto gastei em 3/2025?", MesCitado(2025, 3)),
        ("Quanto gastei em 2025-03?", MesCitado(2025, 3)),
        ("E em janeiro? Foi muito?", MesCitado(2026, 1)),
        ("gastos de dezembro", MesCitado(2026, 12)),  # mês corrente conta
        ("Me mostre fevereiro, por favor", MesCitado(2026, 2)),
    ],
)
def test_mes_citado_e_detectado_com_o_ano_mais_recente_quando_nao_informado(
    pergunta: str, esperado: MesCitado
) -> None:
    assert detectar_mes(pergunta, HOJE) == esperado


def test_mes_que_ainda_nao_chegou_neste_ano_e_o_do_ano_passado() -> None:
    assert detectar_mes("quanto gastei em março?", date(2026, 2, 10)) == MesCitado(2025, 3)


def test_ano_informado_vale_mesmo_no_futuro() -> None:
    assert detectar_mes("e em março de 2027?", HOJE) == MesCitado(2027, 3)


def test_mes_repetido_com_ano_em_uma_das_citacoes_usa_o_ano_informado() -> None:
    assert detectar_mes("em março? sim, março de 2024", HOJE) == MesCitado(2024, 3)


@pytest.mark.parametrize(
    "pergunta",
    [
        "Quanto gastei no total?",
        "",
        "   ",
        "Compare março e maio",  # dois meses diferentes
        "de março de 2025 a março de 2026",  # mesmo mês, anos diferentes
        "Qual o marco legal dos investimentos?",  # "marco" sem preposição de mês
        "Quero uma renda maior no futuro",  # "maior" não é "maio"
        "Gastei 12/2 reais?",  # não é mês/ano
        "em 13/2025",  # mês 13 não existe
    ],
)
def test_pergunta_sem_mes_claro_ou_ambigua_nao_detecta_periodo(pergunta: str) -> None:
    assert detectar_mes(pergunta, HOJE) is None
