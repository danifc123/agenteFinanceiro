# Gerador dos diagramas e GIFs

Scripts Python que produzem tudo em `docs/assets/`. Os dados vêm de `sequencias.py` (passos de cada fluxo) e
`diagramas.py` (estrutura); `fc_lib.py` é a biblioteca de desenho (ícones do domínio, sequência animada), sobre `svg_lib.py` e `icons_base.py`.

| Script | Função |
|---|---|
| `build_all.py` | Gera os SVGs (escuro e claro), os ícones soltos e, se receber uma pasta, as fontes dos GIFs |
| `build_gifs.py` | Renderiza quadros das fontes e monta os GIFs em `docs/assets/gifs/` |
| `render_frames.js` / `make_gif.py` | Captura quadro a quadro (Playwright) / monta o GIF (Pillow) |
| `snap.js` | Captura um quadro de um SVG animado num instante dado (para inspeção) |
| `hero.py` | Fonte do GIF do topo do README |
| `validate_svgs.py` | Confere que os SVGs são autossuficientes (sem script, sem recurso remoto, com título e descrição) |
| `preview_readme.js` | Renderiza o README para inspecionar |
| `build_seq.py` | Versão antiga, **redundante** com `build_all.py` (mantida, nada foi apagado) |

## Como regenerar

As ferramentas auxiliares **não fazem parte do projeto**: instale-as numa pasta temporária, fora do repositório.

```bash
# SVGs (só precisa de Python 3):
cd docs/assets/generator
python build_all.py <pasta-temporaria-das-fontes-gif>
python validate_svgs.py ..

# GIFs (precisa de: playwright-core em NODE_PATH, um Edge/Chrome instalado e Pillow):
export NODE_PATH=<pasta>/node_modules
export PLAYWRIGHT_CHROMIUM_PATH=<caminho do msedge.exe ou chrome.exe>
python build_gifs.py <pasta-das-fontes-gif> <pasta-temporaria-dos-quadros> <python-com-pillow>
```

Para mudar um fluxo, edite `sequencias.py` (cada passo é uma mensagem ou uma nota) e regenere.
**Antes, atualize [`../../processo-do-sistema.md`](../../processo-do-sistema.md)**: ele é a fonte de verdade dos desenhos.

## O que foi e não foi executado

- Foram executados nesta documentação: `build_all.py`, `build_gifs.py`, `make_gif.py`, `snap.js`, `validate_svgs.py` (76 SVGs, 0 problemas).
- Não foi executado: `build_seq.py` (redundante) e a prévia do README em todos os temas e larguras.
- Dependências usadas só em pasta temporária: `playwright-core`, `marked`, `Pillow`. Nenhuma entrou em `package.json` ou `pyproject.toml`.
