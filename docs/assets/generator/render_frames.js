// Renderiza quadros PNG de um SVG animado (CSS/SMIL) congelando o relógio das animações.
// Uso:  node render_frames.js <arquivo.svg> <pasta-saida> <largura> <altura> <fps> <duracao-s> [fundo]
// Requer playwright-core instalado em pasta temporária (NODE_PATH) e um Chromium:
//   - defina PLAYWRIGHT_CHROMIUM_PATH com o executável, ou
//   - rode `npx playwright-core install chromium` e deixe o padrão.
// O [fundo] (ex.: #0A1626) pinta o entorno do SVG para os cantos arredondados não ficarem brancos no GIF.
const { chromium } = require('playwright-core');
const fs = require('fs');
const path = require('path');
const { pathToFileURL } = require('url');

(async () => {
  const [, , arquivo, saida, w, h, fps, duracao, fundo] = process.argv;
  if (!arquivo || !saida || !w || !h || !fps || !duracao) {
    console.error('uso: node render_frames.js <svg> <saida> <largura> <altura> <fps> <duracao-s> [fundo]');
    process.exit(2);
  }
  fs.mkdirSync(saida, { recursive: true });
  const browser = await chromium.launch(
    process.env.PLAYWRIGHT_CHROMIUM_PATH ? { executablePath: process.env.PLAYWRIGHT_CHROMIUM_PATH } : {}
  );
  const page = await browser.newPage({ viewport: { width: +w, height: +h } });
  await page.goto(pathToFileURL(path.resolve(arquivo)).href);
  if (fundo) await page.evaluate((cor) => { document.documentElement.style.background = cor; }, fundo);
  const quadros = Math.round(+fps * +duracao);
  for (let i = 0; i < quadros; i++) {
    const t = (i / +fps) * 1000;
    // Pausa todas as animações no instante t: quadros determinísticos, sem depender do relógio real.
    await page.evaluate((ms) => {
      document.getAnimations().forEach((a) => { a.pause(); a.currentTime = ms; });
    }, t);
    await page.screenshot({ path: path.join(saida, `f${String(i).padStart(4, '0')}.png`) });
  }
  await browser.close();
  console.log(`${quadros} quadros em ${saida}`);
})();
