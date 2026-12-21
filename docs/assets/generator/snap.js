// Captura um quadro de um SVG animado num instante t (ms). Uso:
//   node snap.js <arquivo.svg> <saida.png> <largura> <altura> <t-ms> [fundo] [escala] [reduzir-movimento]
// Requer playwright-core (NODE_PATH) e PLAYWRIGHT_CHROMIUM_PATH (Edge/Chrome instalado).
const { chromium } = require('playwright-core');
const path = require('path');
const { pathToFileURL } = require('url');
(async () => {
  const [, , arquivo, saida, w, h, t, fundo, escala, reduzir] = process.argv;
  const browser = await chromium.launch(process.env.PLAYWRIGHT_CHROMIUM_PATH ? { executablePath: process.env.PLAYWRIGHT_CHROMIUM_PATH } : {});
  const page = await browser.newPage({
    viewport: { width: +w, height: +h }, deviceScaleFactor: +(escala || 1),
    reducedMotion: reduzir === 'reduce' ? 'reduce' : 'no-preference',
  });
  await page.goto(pathToFileURL(path.resolve(arquivo)).href);
  if (fundo) await page.evaluate((c) => { document.documentElement.style.background = c; }, fundo);
  await page.evaluate((ms) => document.getAnimations().forEach((a) => { a.pause(); a.currentTime = ms; }), +t);
  await page.screenshot({ path: saida });
  await browser.close();
})();
