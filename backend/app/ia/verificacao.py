"""Verificação dos valores citados na resposta do assistente (D3, com a decisão A).

Regras, nesta ordem:
1. `{{chave}}` é trocado pelo valor que o servidor calculou (certo por construção). Chave que
   não existe bloqueia a resposta.
2. Fora de `<simulacao>...</simulacao>`, todo valor em reais solto precisa ser igual (em módulo) a
   um valor calculado pelo servidor ou a um valor da própria pergunta; senão a resposta é
   bloqueada. Percentuais soltos não bloqueiam: são comuns em explicações ("100% em renda fixa",
   "IR de 15%") e bloqueá-los escondia respostas educativas inteiras.
3. Dentro de `<simulacao>` os valores são hipotéticos: não são verificados e a exibição leva
   um rótulo.
Marcação malformada (chaves ou tags soltas, simulação aninhada) bloqueia: falha fechada.
"""

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from enum import StrEnum

from app.ia.formatacao import formatar_percentual, formatar_reais

_ROTULO_SIMULACAO = "(Simulação, valores hipotéticos que não são dados seus: {texto})"
_MARCADOR = re.compile(r"\{\{\s*([A-Za-z0-9_]+)\s*\}\}")
_SIMULACAO = re.compile(r"<simulacao>(.*?)</simulacao>", re.DOTALL)
_NUMERO = r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?"
_REAIS = re.compile(
    rf"(?<![\w$])(?P<sinal>[-−])?R\$\s*(?P<numero>{_NUMERO})|(?P<reais>{_NUMERO})\s*reais\b",
    re.IGNORECASE,
)
_PERCENTUAL = re.compile(rf"(?P<numero>{_NUMERO})\s*(?:%|por cento\b)", re.IGNORECASE)
_PREFIXO_REAIS_ANTES_DO_MARCADOR = re.compile(r"(?:R\$\s*)?(\{\{\s*[A-Za-z0-9_]+\s*\}\})")
_PERCENTUAL_DEPOIS_DO_MARCADOR = re.compile(r"(\{\{\s*[A-Za-z0-9_]+\s*\}\})\s*%")
_PRESENCA_DE_MARCACAO = re.compile(r"\{\{|\}\}|</?simulacao>", re.IGNORECASE)
_ROTULOS_MENSAIS = {
    "receitas": "Receitas",
    "despesas": "Despesas",
    "despesas_fixas": "Despesas fixas",
    "despesas_variaveis": "Despesas variáveis",
    "economizado": "Economizado",
    "taxa_poupanca": "Taxa de poupança",
}
_ROTULOS_FIXOS = {
    "total_receitas_periodo": "Total de receitas do período",
    "total_despesas_periodo": "Total de despesas do período",
    "saldo_periodo": "Saldo do período",
    "meta_renda_mensal": "Renda mensal desejada na aposentadoria",
}
_CHAVE_MENSAL = re.compile(r"^(?P<tipo>[a-z_]+?)_(?P<ano>\d{4})_(?P<mes>\d{2})$")


class _Tipo(StrEnum):
    REAIS = "reais"
    PERCENTUAL = "percentual"


@dataclass(frozen=True)
class _Literal:
    tipo: _Tipo
    trecho: str
    valor: Decimal


@dataclass(frozen=True)
class ResultadoVerificacao:
    aprovado: bool
    chaves_usadas: tuple[str, ...]
    desconhecidos: tuple[str, ...]
    # Valores soltos que não conferem, como o modelo os escreveu (ex.: "R$ 180,00").
    divergentes: tuple[str, ...]
    # Texto pronto para exibir; só tem sentido quando `aprovado`.
    texto: str


def _decimal(numero: str) -> Decimal | None:
    """Converte "1.234,56", "1234,56", "8.5" ou "150"; ponto é milhar só com 3 dígitos."""
    if "," in numero:
        limpo = numero.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(?:\.\d{3})+", numero):
        limpo = numero.replace(".", "")
    else:
        limpo = numero
    try:
        return Decimal(limpo)
    except InvalidOperation:
        return None


def _literais(texto: str) -> list[_Literal]:
    achados: list[_Literal] = []
    for achado in _REAIS.finditer(texto):
        numero = achado["numero"] or achado["reais"]
        valor = _decimal(numero)
        if valor is not None:
            achados.append(_Literal(_Tipo.REAIS, achado.group(0), valor))
    for achado in _PERCENTUAL.finditer(texto):
        valor = _decimal(achado["numero"])
        if valor is not None:
            achados.append(_Literal(_Tipo.PERCENTUAL, achado.group(0), valor))
    return achados


def _conhecidos(textos: Iterable[str]) -> set[tuple[_Tipo, Decimal]]:
    return {(item.tipo, abs(item.valor)) for texto in textos for item in _literais(texto)}


def _normalizar_exibicao(literal: _Literal) -> str:
    formatar = formatar_reais if literal.tipo is _Tipo.REAIS else formatar_percentual
    return formatar(literal.valor)


def _substituir_marcadores(
    texto: str, valores: Mapping[str, str], usadas: list[str], desconhecidos: list[str]
) -> str:
    texto = _PREFIXO_REAIS_ANTES_DO_MARCADOR.sub(r"\1", texto)
    texto = _PERCENTUAL_DEPOIS_DO_MARCADOR.sub(r"\1", texto)

    def trocar(achado: re.Match[str]) -> str:
        chave = achado.group(1)
        if chave not in valores:
            desconhecidos.append(chave)
            return achado.group(0)
        if chave not in usadas:
            usadas.append(chave)
        return valores[chave]

    return _MARCADOR.sub(trocar, texto)


def verificar_valores(
    resposta: str, pergunta: str, valores: Mapping[str, str]
) -> ResultadoVerificacao:
    """Aplica as regras acima. `valores` é a tabela chave -> valor formatado do contexto."""
    usadas: list[str] = []
    desconhecidos: list[str] = []
    divergentes: list[str] = []
    permitidos = _conhecidos([*valores.values(), pergunta])

    fora_de_simulacao = _SIMULACAO.sub(" ", resposta)
    sem_marcadores = _MARCADOR.sub(" ", fora_de_simulacao)
    for literal in _literais(sem_marcadores):
        if literal.tipo is _Tipo.REAIS and (literal.tipo, abs(literal.valor)) not in permitidos:
            divergentes.append(_normalizar_exibicao(literal))

    def rotular(achado: re.Match[str]) -> str:
        return _ROTULO_SIMULACAO.format(texto=achado.group(1).strip())

    texto = _substituir_marcadores(
        _SIMULACAO.sub(rotular, resposta), valores, usadas, desconhecidos
    )
    malformada = _PRESENCA_DE_MARCACAO.search(_MARCADOR.sub("", fora_de_simulacao)) is not None
    aprovado = bool(resposta.strip()) and not (divergentes or desconhecidos or malformada)
    return ResultadoVerificacao(
        aprovado=aprovado,
        chaves_usadas=tuple(usadas),
        desconhecidos=tuple(dict.fromkeys(desconhecidos)),
        divergentes=tuple(dict.fromkeys(divergentes)),
        texto=texto,
    )


def _rotular_chave(chave: str) -> str:
    if chave in _ROTULOS_FIXOS:
        return _ROTULOS_FIXOS[chave]
    mensal = _CHAVE_MENSAL.match(chave)
    if mensal and mensal["tipo"] in _ROTULOS_MENSAIS:
        return f"{_ROTULOS_MENSAIS[mensal['tipo']]} de {mensal['mes']}/{mensal['ano']}"
    return chave


def mensagem_de_divergencia(
    resultado: ResultadoVerificacao, valores: Mapping[str, str], chaves_de_referencia: Iterable[str]
) -> str:
    """Texto exibido no lugar de uma resposta bloqueada.

    Nunca contém o texto do modelo. Lista os valores calculados pelo sistema: os de referência
    (ex.: totais do mês) e os marcadores que a resposta usou; chaves que não existem são ignoradas.
    """
    chaves = [
        chave
        for chave in dict.fromkeys([*chaves_de_referencia, *resultado.chaves_usadas])
        if chave in valores
    ]
    partes = ["Não consegui confirmar os números desta resposta, por isso não a exibo."]
    if resultado.divergentes:
        partes.append(
            "Valores citados que não conferem com os seus dados: "
            + ", ".join(resultado.divergentes)
            + "."
        )
    if resultado.desconhecidos:
        partes.append("A resposta fez referência a dados que não existem.")
    if chaves:
        partes.append("Valores calculados pelo sistema a partir dos seus dados:")
        partes.extend(f"- {_rotular_chave(chave)}: {valores[chave]}" for chave in chaves)
    return "\n".join(partes)
