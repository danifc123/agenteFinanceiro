"""Valida SVGs de documentação: XML bem formado, autocontidos e acessíveis.

Uso: python validate_svgs.py <pasta-ou-arquivo> [...]
Falha (código 1) se algum SVG: não for XML válido, tiver <script>, @import, <image>/href externo,
ou não tiver <title>.
"""

import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

NS = "{http://www.w3.org/2000/svg}"


def verificar(arquivo: Path) -> list[str]:
    """Retorna a lista de problemas do SVG (vazia se estiver ok)."""
    problemas: list[str] = []
    texto = arquivo.read_text(encoding="utf-8")
    try:
        raiz = ET.fromstring(texto)
    except ET.ParseError as erro:
        return [f"XML inválido: {erro}"]
    if raiz.find(f"{NS}title") is None:
        problemas.append("sem <title>")
    if raiz.find(f".//{NS}script") is not None:
        problemas.append("contém <script>")
    if "@import" in texto:
        problemas.append("usa @import")
    if raiz.find(f".//{NS}image") is not None:
        problemas.append("contém <image>")
    if re.search(r'href="(?!#)', texto):
        problemas.append("href externo")
    if re.search(r"url\(\s*['\"]?https?:", texto):
        problemas.append("url() remota")
    return problemas


def main(alvos: list[str]) -> int:
    arquivos: list[Path] = []
    for alvo in alvos:
        caminho = Path(alvo)
        arquivos += sorted(caminho.rglob("*.svg")) if caminho.is_dir() else [caminho]
    falhas = 0
    for arquivo in arquivos:
        problemas = verificar(arquivo)
        if problemas:
            falhas += 1
            print(f"FALHA {arquivo}: {', '.join(problemas)}")
    print(f"{len(arquivos)} SVG(s) verificados, {falhas} com problema")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or ["."]))
