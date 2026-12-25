// Renderiza o README (Markdown) em um HTML local e tira capturas em fatias, em dark ou light,
// para a verificação visual. Mermaid e callouts do GitHub não renderizam aqui; imagens e tabelas sim.
// Uso:  node preview_readme.js <README.md> <prefixo-saida> <dark|light> [raiz-para-imagens]
// Requer playwright-core e marked (instalados em pasta temporária, via NODE_PATH) e um Chromium
// (PLAYWRIGHT_CHROMIUM_PATH ou `npx playwright-core install chromium`).
const { chromium } = require('playwright-core');
const fs = require('fs');
const path = require('path');
const { pathToFileURL } = require('url');
const { marked } = require('marked'); // require (e não import()) respeita o NODE_PATH

(async () => {
  const [, , readme, prefixo, esquema, raizArg] = process.argv;
  if (!readme || !prefixo || !esquema) {
    console.error('uso: node preview_readme.js <README.md> <prefixo> <dark|light> [raiz]');
    process.exit(2);
  }
  const raiz = path.resolve(raizArg || path.dirname(readme));
  const css = `body{font-family:-apple-system,Segoe UI,sans-serif;max-width:980px;margin:0 auto;padding:24px;line-height:1.5}
@media(prefers-color-scheme:dark){body{background:#0d1117;color:#e6edf3}th,td{border-color:#30363d!important}code{background:#161b22!important}}
img{max-width:100%}table{border-collapse:collapse}th,td{border:1px solid #d0d7de;padding:6px 10px}code{background:#eef;padding:1px 4px}`;
  const html = `<html><head><meta charset="utf-8"><base href="${pathToFileURL(raiz).href}/"><style>${css}</style></head>`
    + `<body>${marked.parse(fs.readFileSync(readme, 'utf8'))}</body></html>`;
  const arquivoHtml = path.join(path.dirname(path.resolve(prefixo)), 'preview-readme.html');
  fs.mkdirSync(path.dirname(arquivoHtml), { recursive: true });
  fs.writeFileSync(arquivoHtml, html);

  const browser = await chromium.launch(
    process.env.PLAYWRIGHT_CHROMIUM_PATH ? { executablePath: process.env.PLAYWRIGHT_CHROMIUM_PATH } : {}
  );
  const page = await browser.newPage({ viewport: { width: 1100, height: 900 }, colorScheme: esquema });
  await page.goto(pathToFileURL(arquivoHtml).href);
  await page.waitForTimeout(1200); // deixa GIFs/SVGs carregarem
  const altura = await page.evaluate(() => document.body.scrollHeight);
  const fatia = 1700;
  for (let i = 0; i * fatia < altura; i++) {
    await page.screenshot({
      path: `${prefixo}${i}.png`, fullPage: true,
      clip: { x: 0, y: i * fatia, width: 1100, height: Math.min(fatia, altura - i * fatia) },
    });
  }
  await browser.close();
  console.log(`${Math.ceil(altura / fatia)} fatias (${esquema})`);
})();
