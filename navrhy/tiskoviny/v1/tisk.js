// Z .tisk-hotovy.html udělá PDF se spadávkou a náhledy po oříznutí. Volá ho sestavit.py.
const { chromium } = require('playwright');
(async () => {
  const [vstup, pdf, png] = process.argv.slice(2), b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1000, height: 1400 }, deviceScaleFactor: 5 });
  await p.goto('file://' + vstup); await p.evaluate(() => document.fonts.ready);
  const mm = 96 / 25.4;
  for (const id of ['a1', 'a2', 'b1', 'b2', 'c1', 'c2', 'oz']) {
    const r = await p.locator('#' + id).boundingBox(), o = 3 * mm;
    await p.screenshot({ path: `${png}/${id}.png`, fullPage: true, clip: { x: r.x + o, y: r.y + o, width: r.width - 2 * o, height: r.height - 2 * o } });
  }
  const presahy = await p.evaluate(() => [...document.querySelectorAll('.o p,.p p,.p h1')].filter(e => e.scrollWidth > e.clientWidth + 1).map(e => e.textContent));
  if (presahy.length) console.log('PŘESAH', presahy);
  await p.pdf({ path: pdf, preferCSSPageSize: true, printBackground: true });
  await b.close();
})().catch(e => { console.error(e.message); process.exit(1); });
