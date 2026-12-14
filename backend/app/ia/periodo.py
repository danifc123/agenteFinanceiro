"""Detecção do mês citado na pergunta do usuário ("em março", "março de 2025", "03/2025").

Regras simples e previsíveis (D2): só meses por extenso ou no formato mês/ano. Qualquer
ambiguidade (dois meses, o mesmo mês em anos diferentes) devolve `None` e o chamador usa o
período padrão; a resposta sempre informa o período efetivamente considerado.
"""

import re
import unicodedata
from datetime import date
from typing import NamedTuple

_MESES = (
    "janeiro",
    "fevereiro",
    "marco",
    "abril",
    "maio",
    "junho",
    "julho",
    "agosto",
    "setembro",
    "outubro",
    "novembro",
    "dezembro",
)
# "marco" (sem cedilha) também é substantivo e nome; só vale como mês depois de preposição.
# "março" (com cedilha) é inequívoco, por isso o texto não pode perder os acentos antes de casar.
_NOMES = "|".join(m for m in _MESES if m != "marco") + "|março|marco"
_PADRAO_NOME = re.compile(
    rf"(?:\b(?P<prefixo>em|de|do|no|mes de)\s+)?\b(?P<mes>{_NOMES})\b"
    r"(?:\s*(?:de|/)\s*(?P<ano>20\d{2})\b)?"
)
_PADRAO_NUMERICO = re.compile(r"(?<![\d/.,-])(?P<mes>1[0-2]|0?[1-9])/(?P<ano>20\d{2})\b")
_PADRAO_ISO = re.compile(r"\b(?P<ano>20\d{2})-(?P<mes>0[1-9]|1[0-2])\b")


class MesCitado(NamedTuple):
    ano: int
    mes: int


def _normalizar(texto: str) -> str:
    """Minúsculas e forma composta (NFC), para "ç" decomposto casar com "ç"."""
    return unicodedata.normalize("NFC", texto.lower())


def _citacoes(texto: str) -> list[tuple[int, int | None]]:
    """Lista (mês, ano ou None) de cada citação encontrada."""
    citacoes: list[tuple[int, int | None]] = []
    for achado in _PADRAO_NOME.finditer(texto):
        nome = achado["mes"]
        if nome == "marco" and achado["prefixo"] is None:
            continue
        ano = int(achado["ano"]) if achado["ano"] else None
        citacoes.append((_MESES.index(nome.replace("ç", "c")) + 1, ano))
    for achado in _PADRAO_NUMERICO.finditer(texto):
        citacoes.append((int(achado["mes"]), int(achado["ano"])))
    for achado in _PADRAO_ISO.finditer(texto):
        citacoes.append((int(achado["mes"]), int(achado["ano"])))
    return citacoes


def detectar_mes(pergunta: str, hoje: date) -> MesCitado | None:
    """Mês citado na pergunta, ou `None` se não houver ou se for ambíguo.

    Sem ano, vale o mês mais recente que não esteja no futuro (o corrente conta).
    """
    citacoes = _citacoes(_normalizar(pergunta))
    meses = {mes for mes, _ in citacoes}
    if len(meses) != 1:
        return None
    (mes,) = meses
    anos = {ano for _, ano in citacoes if ano is not None}
    if len(anos) > 1:
        return None
    if anos:
        return MesCitado(anos.pop(), mes)
    return MesCitado(hoje.year if mes <= hoje.month else hoje.year - 1, mes)
