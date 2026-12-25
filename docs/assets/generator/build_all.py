"""Gera todos os SVGs de docs/assets (dark e light) e, opcionalmente, as fontes dos GIFs.

Uso:  python build_all.py [pasta-temporaria-para-as-fontes-dos-GIFs]
Não gera os GIFs: veja build_gifs.py (precisa de Chromium e Pillow fora do projeto).
"""
import sys
from pathlib import Path
import diagramas, fc_lib, hero
from icons_base import ICONS
from sequencias import TODAS

RAIZ = Path(__file__).resolve().parent.parent  # docs/assets
FONTES = Path(sys.argv[1]) if len(sys.argv) > 1 else None

ESTRUTURAIS = {"topologia": diagramas.topologia, "camadas": diagramas.camadas, "modulos": diagramas.modulos,
               "modelo-de-dados": diagramas.modelo_dados, "seguranca": diagramas.seguranca,
               "desenvolvimento": diagramas.desenvolvimento, "icones": diagramas.icones}
for nome, fn in ESTRUTURAIS.items():
    for tema in ("dark", "light"):
        fc_lib.salvar(RAIZ / f"{nome}-{tema}.svg", fn(tema))
    print("ok", nome)
for spec in TODAS:
    for tema in ("dark", "light"):
        fc_lib.salvar(RAIZ / f"{spec['id']}-{tema}.svg", fc_lib.sequencia(spec, tema, "svg"))
    if FONTES:
        fc_lib.salvar(FONTES / f"{spec['id']}-gif.svg", fc_lib.sequencia(spec, "dark", "gif"))
    print("ok", spec["id"])
if FONTES:
    fc_lib.salvar(FONTES / "hero-gif.svg", hero.hero("dark", "gif"))
# ícones avulsos (traço na cor primária do app)
for nome, corpo in ICONS.items():
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="#0A8763" '
           f'stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" role="img"><title>{nome}</title>{corpo}</svg>\n')
    fc_lib.salvar(RAIZ / "icons" / f"{nome}.svg", svg)
print("avisos:", len(fc_lib.AVISOS))
