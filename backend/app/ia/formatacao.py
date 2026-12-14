"""Formatação pt-BR de dinheiro e percentual.

Explícita (sem `locale`) para a saída ser igual em qualquer máquina; `Decimal` do começo ao fim.
"""

from decimal import ROUND_HALF_UP, Decimal

_DUAS_CASAS = Decimal("0.01")


def _formatar_numero(valor: Decimal) -> tuple[str, str]:
    """Devolve (sinal, número) com milhar em ponto e duas casas em vírgula."""
    arredondado = valor.quantize(_DUAS_CASAS, rounding=ROUND_HALF_UP)
    sinal = "-" if arredondado < 0 else ""
    inteiro, decimais = f"{abs(arredondado):.2f}".split(".")
    com_milhar = f"{int(inteiro):,}".replace(",", ".")
    return sinal, f"{com_milhar},{decimais}"


def formatar_reais(valor: Decimal) -> str:
    """Ex.: `Decimal("1234.5")` -> `R$ 1.234,50`; negativo -> `-R$ 150,00`."""
    sinal, numero = _formatar_numero(valor)
    return f"{sinal}R$ {numero}"


def formatar_percentual(valor: Decimal) -> str:
    """Valor já em pontos percentuais: `Decimal("8")` -> `8,00%`."""
    sinal, numero = _formatar_numero(valor)
    return f"{sinal}{numero}%"
