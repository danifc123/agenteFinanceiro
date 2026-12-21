"""Gera os SVGs de sequência (dark/light) e as fontes dos GIFs (modo celular, tema escuro)."""
import sys
from pathlib import Path
import fc_lib
from sequencias import TODAS

RAIZ = Path(__file__).resolve().parent.parent  # docs/assets
FONTES_GIF = Path(sys.argv[1]) if len(sys.argv) > 1 else None  # pasta temporária para as fontes dos GIFs

for spec in TODAS:
    for tema in ("dark", "light"):
        fc_lib.salvar(RAIZ / f"{spec['id']}-{tema}.svg", fc_lib.sequencia(spec, tema, "svg"))
    if FONTES_GIF:
        fc_lib.salvar(FONTES_GIF / f"{spec['id']}-gif.svg", fc_lib.sequencia(spec, "dark", "gif"))
    print("ok", spec["id"])
print("avisos:", len(fc_lib.AVISOS))
