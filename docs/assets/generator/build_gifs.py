"""Renderiza os GIFs a partir das fontes SVG geradas por build_all.py.

Uso:  python build_gifs.py <pasta-das-fontes> <pasta-temporaria-dos-quadros> <python-com-pillow>
Variáveis: NODE_PATH (playwright-core) e PLAYWRIGHT_CHROMIUM_PATH (Edge/Chrome instalado).
Saída: docs/assets/gifs/*.gif (tema escuro, fundo plano, 10 fps, 64 cores).
"""
import re
import subprocess
import sys
from pathlib import Path

from sequencias import TODAS

FONTES, QUADROS, PY = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
AQUI = Path(__file__).resolve().parent
SAIDA = AQUI.parent / "gifs"
SAIDA.mkdir(exist_ok=True)
FPS, CORES = 10, 64
NOMES = {"sequencia-requisicao": "requisicao-autenticada", "sequencia-autenticacao": "autenticacao",
         "sequencia-chat-verificacao": "chat-verificacao", "sequencia-chat-pesquisa": "chat-pesquisa",
         "sequencia-importacao": "importacao-pdf"}
trabalhos = [(f"{s['id']}-gif.svg", NOMES[s["id"]], s["slot"] * len(s["steps"]) + 3.8) for s in TODAS]
trabalhos.append(("hero-gif.svg", "hero", 13))
for arq, nome, dur in trabalhos:
    svg = FONTES / arq
    w, h = re.search(r'viewBox="0 0 (\d+) (\d+)"', svg.read_text(encoding="utf-8")).groups()
    pasta = QUADROS / nome
    subprocess.run(["node", str(AQUI / "render_frames.js"), str(svg), str(pasta), w, h, str(FPS), f"{dur:.2f}", "#0B1020"], check=True)
    subprocess.run([PY, str(AQUI / "make_gif.py"), str(pasta), str(SAIDA / f"{nome}.gif"), str(FPS), str(CORES)], check=True)
