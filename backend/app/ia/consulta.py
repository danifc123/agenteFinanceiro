"""Pedido de busca na internet feito pelo modelo e recusa de consulta com dado do usuário.

O modelo, quando precisa de informação de fora, responde só com `<pesquisar>consulta</pesquisar>`.
O servidor valida o formato e confere que a consulta não repete nada que o usuário digitou
(descrições, nomes de planos) nem valores dos dados dele. Só então a busca é feita, e ela recebe
apenas a consulta. A validação falha fechada: na dúvida, a busca não acontece.
"""

import json
import re
import unicodedata
from dataclasses import dataclass

TAMANHO_MINIMO = 5
TAMANHO_MAXIMO = 200
_BLOCO = re.compile(r"<pesquisar>(.*?)</pesquisar>", re.DOTALL | re.IGNORECASE)
_TAG = re.compile(r"</?pesquisar>", re.IGNORECASE)
_PROIBIDOS = re.compile(r"[<>{}\[\]%]|R\$", re.IGNORECASE)
_PALAVRA = re.compile(r"[a-z]{4,}")
_NUMERO = re.compile(r"\d+(?:[.,]\d+)*")
_CHAVES_DE_TEXTO = frozenset({"descricao", "nome"})
# O período é texto do sistema ("últimos 3 meses"), não do usuário.
_CHAVES_IGNORADAS = frozenset({"periodo", "periodo_detalhado"})
_ANO_MINIMO = 1900
_ANO_MAXIMO = 2100
_DIGITOS_DE_NUMERO_PEQUENO = 2


@dataclass(frozen=True)
class PedidoDePesquisa:
    # Nulo quando o bloco existe, mas está fora do formato combinado.
    consulta: str | None


@dataclass(frozen=True)
class DadosPrivados:
    numeros: frozenset[str]
    palavras: frozenset[str]


def _simplificar(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return sem_acento.lower()


def _formato_valido(consulta: str) -> bool:
    return (
        TAMANHO_MINIMO <= len(consulta) <= TAMANHO_MAXIMO
        and "\n" not in consulta
        and "\r" not in consulta
        and _PROIBIDOS.search(consulta) is None
    )


def extrair_pedido(texto: str) -> PedidoDePesquisa | None:
    """None: sem marcação. Com marcação: a consulta válida ou `consulta=None` (inválida)."""
    if _TAG.search(texto) is None:
        return None
    blocos = _BLOCO.findall(texto)
    if len(blocos) != 1 or len(_TAG.findall(texto)) != 2:  # noqa: PLR2004 - abre e fecha
        return PedidoDePesquisa(consulta=None)
    consulta = blocos[0].strip()
    return PedidoDePesquisa(consulta=consulta if _formato_valido(consulta) else None)


def sem_pedido(texto: str) -> str:
    """Texto sem o bloco de busca (provedor sem busca ou pedido que não será atendido)."""
    return _TAG.sub("", _BLOCO.sub("", texto))


def _textos(valor: object) -> list[str]:
    if isinstance(valor, dict):
        encontrados: list[str] = []
        for chave, item in valor.items():
            if chave in _CHAVES_IGNORADAS:
                continue
            if chave in _CHAVES_DE_TEXTO and isinstance(item, str):
                encontrados.append(item)
            else:
                encontrados.extend(_textos(item))
        return encontrados
    if isinstance(valor, list):
        return [texto for item in valor for texto in _textos(item)]
    return []


def _numeros(texto: str) -> set[str]:
    resultado: set[str] = set()
    for achado in _NUMERO.findall(texto):
        resultado.add(re.sub(r"\D", "", achado))
        resultado.add(re.split(r"[.,]", achado)[0])
    return resultado


def coletar_dados_privados(contexto_json: str) -> DadosPrivados:
    """Palavras digitadas pelo usuário e números presentes nos dados enviados ao provedor."""
    documento = json.loads(contexto_json)
    palavras = {p for texto in _textos(documento) for p in _PALAVRA.findall(_simplificar(texto))}
    return DadosPrivados(numeros=frozenset(_numeros(contexto_json)), palavras=frozenset(palavras))


def _numero_e_dado_do_usuario(digitos: str, dados: DadosPrivados) -> bool:
    if len(digitos) <= _DIGITOS_DE_NUMERO_PEQUENO:
        return False
    if len(digitos) == 4 and _ANO_MINIMO <= int(digitos) <= _ANO_MAXIMO:  # noqa: PLR2004
        return False
    return digitos in dados.numeros


def consulta_e_segura(consulta: str, dados: DadosPrivados) -> bool:
    """True se a consulta não repete palavra nem valor dos dados do usuário."""
    if any(palavra in dados.palavras for palavra in _PALAVRA.findall(_simplificar(consulta))):
        return False
    return not any(_numero_e_dado_do_usuario(digitos, dados) for digitos in _numeros(consulta))
