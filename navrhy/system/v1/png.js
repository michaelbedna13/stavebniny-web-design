// Vykreslí loga do PNG. Spuštění: node navrhy/system/v1/png.js (potřebuje playwright)
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const D = path.join(__dirname, 'logo');
const seznam = [['logo', [340, 1600]], ['logo-inverzni', [1600]], ['logo-na-cihlove', [1600]], ['logo-jednobarevne', [1600]], ['ikona', [180, 512]], ['favicon', [16, 32, 48]]];
(async () => {
  const b = await chromium.launch();
  await Promise.all(seznam.flatMap(([j, w]) => w.map(async (s) => {
    const o = fs.readFileSync(path.join(D, j + '.svg'), 'utf8'), [, vw, vh] = o.match(/viewBox="[\d.-]+ [\d.-]+ ([\d.]+) ([\d.]+)"/);
    const p = await b.newPage({ viewport: { width: s, height: Math.round(s * vh / vw) } });
    await p.setContent(`<style>*{margin:0}svg{display:block;width:100vw;height:100vh}</style>${o}`);
    await p.screenshot({ path: path.join(D, `${j}-${s}.png`), omitBackground: true });
  })));
  await b.close();
  // favicon.ico: hlavička a PNG za sebou
  const im = [16, 32, 48].map((s) => [s, fs.readFileSync(path.join(D, `favicon-${s}.png`))]);
  const h = Buffer.alloc(6 + 16 * im.length); h.writeUInt16LE(1, 2); h.writeUInt16LE(im.length, 4);
  let k = h.length;
  im.forEach(([s, d], i) => { const o = 6 + 16 * i; h[o] = s; h[o + 1] = s; h.writeUInt16LE(1, o + 4); h.writeUInt16LE(32, o + 6); h.writeUInt32LE(d.length, o + 8); h.writeUInt32LE(k, o + 12); k += d.length; });
  fs.writeFileSync(path.join(D, 'favicon.ico'), Buffer.concat([h, ...im.map((x) => x[1])]));
  im.forEach(([s]) => fs.unlinkSync(path.join(D, `favicon-${s}.png`)));
})();
