"""Texto da resposta de pesquisa na internet: sem links do modelo e com o aviso de fonte.

O conteúdo da internet é não confiável. Links escritos pelo modelo são removidos (fica o texto);
só as fontes devolvidas pelo provedor chegam à tela como links, por outro campo da resposta.
"""

import re
from datetime import date

from app.ia.provedor import FonteWeb

# `[texto](destino)` e `![alt](destino)`; o destino aceita um nível de parênteses dentro.
_LINK_EM_LINHA = re.compile(r"!?\[([^\]]*)\]\((?:[^()]|\([^()]*\))*\)")
# `[ref]: https://...` (definição de link por referência).
_DEFINICAO_DE_LINK = re.compile(r"^[ \t]*\[[^\]]+\]:[ \t]*\S.*$", re.MULTILINE)
_MARCAS_DE_MARKDOWN = re.compile(r"[*_\[\]()<>`]")


def remover_links(texto: str) -> str:
    """Troca links e imagens em markdown pelo texto que eles mostram."""
    sem_definicoes = _DEFINICAO_DE_LINK.sub("", texto)
    return _LINK_EM_LINHA.sub(r"\1", sem_definicoes).strip()


def montar_rodape(dia: date, fontes: tuple[FonteWeb, ...]) -> str:
    """Aviso, data e nomes das fontes (texto simples: fica no histórico junto da resposta)."""
    aviso = (
        f"*Pesquisa na internet em {dia:%d/%m/%Y}. Informações da internet, podem estar "
        "desatualizadas ou incorretas; confira na fonte.*"
    )
    if fontes:
        nomes = ", ".join(_MARCAS_DE_MARKDOWN.sub("", fonte.titulo).strip() for fonte in fontes)
        linha_de_fontes = f"Fontes: {nomes}"
    else:
        linha_de_fontes = "Sem fontes: não foi possível confirmar estas informações."
    return f"---\n\n{aviso}\n\n{linha_de_fontes}"
