"""Remove dados de identificação do texto de um extrato antes de ele ir ao provedor de IA.

É uma redução por padrões de texto, não uma anonimização: descrições de compras e nomes de
terceiros (por exemplo, em um Pix) continuam no texto.
"""

import re
import unicodedata

_OCULTO = "[removido]"
_MASCARA = r"[\d*•xX]"
_PADROES = [
    re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"),
    # CNPJ, com ou sem pontuação.
    re.compile(r"(?<!\d)\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}(?!\d)"),
    # CPF inteiro ou parcialmente mascarado pelo banco.
    re.compile(rf"(?<![\d,]){_MASCARA}{{3}}\.?\d{{3}}\.?\d{{3}}-?{_MASCARA}{{2}}(?![\d,])"),
    # Cartão: 16 dígitos ou o final após a máscara.
    re.compile(r"(?<!\d)(?:\d{4}[ .-]?){3}\d{4}(?!\d)"),
    re.compile(r"(?:[*•xX]{4}[ .-]?)+\d{4}(?!\d)"),
    re.compile(
        r"\b(?:ag[êe]ncia|ag\.?|conta(?:\s+corrente)?|c/c)\s*(?:n[ºo.]*)?\s*:?\s*"
        r"\d[\d.]*(?:-[\dxX])?(?![\d,])",
        re.IGNORECASE,
    ),
]


def _sem_acento(texto: str) -> str:
    """Tira os acentos mantendo um caractere por caractere, para os índices continuarem valendo."""
    return "".join(unicodedata.normalize("NFD", c)[0] for c in texto)


def _remover_nome(texto: str, nome: str) -> str:
    palavras = _sem_acento(unicodedata.normalize("NFC", nome)).split()
    if len(palavras) < 2 and len("".join(palavras)) < 5:
        return texto
    padrao = re.compile(
        r"(?<!\w)" + r"\s+".join(map(re.escape, palavras)) + r"(?!\w)", re.IGNORECASE
    )
    base = _sem_acento(texto)
    partes: list[str] = []
    fim = 0
    for achado in padrao.finditer(base):
        partes += [texto[fim : achado.start()], _OCULTO]
        fim = achado.end()
    return "".join([*partes, texto[fim:]])


def remover_identificacao(texto: str, nome_do_titular: str) -> str:
    """Devolve o texto sem CPF, CNPJ, agência, conta, cartão, e-mail e o nome do titular."""
    texto = unicodedata.normalize("NFC", texto)
    for padrao in _PADROES:
        texto = padrao.sub(_OCULTO, texto)
    return _remover_nome(texto, nome_do_titular)
