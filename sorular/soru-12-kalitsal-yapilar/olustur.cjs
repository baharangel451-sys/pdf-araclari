// Şekli (SVG) ve soru sayfasını (PDF, PNG) üretir: node olustur.cjs
const fs = require('fs'), path = require('path'), { chromium } = require('playwright');
const S = 'stroke="#222" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"';
const N = 13, P = 32, G0 = 7, G1 = 10; // baz çifti sayısı, aralık, gen sınırları
const dna = (x0, y) => {
  const X = i => x0 + i * P; let s = '';
  s += `<rect x="${X(G0) - 15}" y="${y - 14}" width="${(G1 - G0) * P + 30}" height="128" rx="6" fill="#e3e3e3"/>`;
  for (const yy of [y, y + 100]) s += `<line x1="${X(0)}" y1="${yy}" x2="${X(N - 1)}" y2="${yy}" ${S}/>`;
  for (let i = 0; i < N; i++) {
    const x = X(i);
    s += `<line x1="${x}" y1="${y}" x2="${x}" y2="${y + 100}" ${S}/>`;
    s += `<rect x="${x - 9}" y="${y + 18}" width="18" height="28" fill="#fff" ${S}/><rect x="${x - 9}" y="${y + 54}" width="18" height="28" fill="#fff" ${S}/>`;
    for (const [yy, d] of [[y, -1], [y + 100, 1]]) {
      const p = [0, 1, 2, 3, 4].map(k => { const a = Math.PI / 2 * d + k * 2 * Math.PI / 5; return `${(x + 9 * Math.cos(a)).toFixed(1)},${(yy + 9 * Math.sin(a)).toFixed(1)}`; });
      s += `<polygon points="${p.join(' ')}" fill="#ffd83d" ${S}/>`;
      if (i < N - 1) s += `<circle cx="${x + P / 2}" cy="${yy}" r="5" fill="#f08a24" ${S}/>`;
    }
  }
  return s;
};
const ayrac = (a, b, y, d) => { const m = (a + b) / 2; return `<path d="M${a} ${y} v${10 * d} H${b} v${-10 * d} M${m} ${y + 10 * d} v${10 * d}" fill="none" ${S}/>`; };
const yazi = (x, y, t, k) => `<text x="${x}" y="${y}" text-anchor="middle" font-size="22" ${k ? 'font-weight="700"' : ''}>${t}</text>`;
const krom = (x, y) => {
  const d = `M${x - 26} ${y - 46} Q${x - 2} ${y - 14} ${x - 7} ${y} Q${x - 4} ${y + 16} ${x - 24} ${y + 50} M${x + 26} ${y - 46} Q${x + 2} ${y - 14} ${x + 7} ${y} Q${x + 4} ${y + 16} ${x + 24} ${y + 50}`;
  return `<g fill="none" stroke-linecap="round" stroke-linejoin="round"><path d="${d}" stroke="#222" stroke-width="24"/><path d="${d}" stroke="#b77fd0" stroke-width="20"/></g><ellipse cx="${x}" cy="${y}" rx="9" ry="7" fill="#7d4a99" ${S}/>`;
};
const panel = (ox, ad, hucre, cx, harf, K) => {
  const x0 = ox + 28, y = 300, kx = ox + 330, ky = 110, a = x0 + G0 * P - 15, b = x0 + G1 * P + 15, son = x0 + (N - 1) * P;
  return yazi(ox + 125, 28, ad) + yazi(kx, 28, 'Kromozom') + hucre
    + `<g stroke="#222" stroke-width="1.5" stroke-dasharray="5 4" fill="none"><path d="M${cx} 94 L${kx - 40} 60 M${cx} 126 L${kx - 40} 162"/><path d="M${kx - 34} 172 L${x0 - 6} ${y - 18} M${kx + 34} 172 L${son + 6} ${y - 18}"/></g>`
    + `<circle cx="${cx}" cy="110" r="22" fill="#f3e3fa" ${S}/><path d="M${cx - 9} 104 l8 12 M${cx + 1} 100 l-8 18 M${cx + 6} 104 l7 11 M${cx + 13} 103 l-7 13" stroke="#7d4a99" stroke-width="3" stroke-linecap="round"/>`
    + krom(kx, ky) + dna(x0, y)
    + yazi((a + b) / 2, 226, 'Göz rengi geni') + yazi((a + b) / 2, 252, harf, 1)
    + ayrac(a, b, 280, -1) + (K ? ayrac(x0 - 9, son + 9, y + 122, 1) + yazi((x0 + son) / 2, y + 166, 'K', 1) : '');
};
const kas = `<path d="M8 110 C60 62 190 62 242 110 C190 158 60 158 8 110Z" fill="#f4b3a6" ${S}/><path d="M45 96 C95 78 155 78 205 96 M45 124 C95 142 155 142 205 124" fill="none" stroke="#b5604f" stroke-width="2"/>`;
const deri = `<path d="M508 84 L570 58 L668 62 L722 92 L716 138 L650 162 L556 158 L506 132Z" fill="#fbd9b5" ${S}/>`;
const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 930 475" font-family="Arial, 'Liberation Sans', sans-serif" fill="#111"><rect width="930" height="475" fill="#fff"/>${panel(0, 'Kas hücresi', kas, 125, 'L', true)}<line x1="465" y1="10" x2="465" y2="465" stroke="#999" stroke-width="1.5"/>${panel(490, 'Deri hücresi', deri, 615, 'M', false)}</svg>`;
const html = `<!doctype html><html lang="tr"><meta charset="utf-8"><title>Soru 12</title><style>
@page{size:A4;margin:0}body{margin:0;background:#fff;color:#111;font:11.5pt/1.5 Arial,'Liberation Sans',sans-serif}
#soru{width:170mm;box-sizing:border-box;margin:0 auto;padding:12mm 4mm;display:grid;grid-template-columns:10mm 1fr}
.no,.kok{font-weight:700}p{margin:0 0 3mm}svg{display:block;width:100%;margin:1mm 0 4mm}
.on{display:grid;grid-template-columns:8mm 1fr;margin:0 0 3mm 3mm;row-gap:1mm}.se{display:grid;grid-template-columns:1fr 1fr;row-gap:1.5mm}</style>
<div id="soru"><div class="no">12.</div><div>
<p>Defne, bir kişinin kas ve deri hücrelerinde bulunan aynı kromozomu incelemiştir. Bu kromozomlardaki kalıtsal yapıları şekildeki gibi K, L ve M harfleriyle göstermiştir.</p>${svg}
<p>İncelenen hücrelerde mutasyon gerçekleşmediği bilinmektedir.</p><p>Buna göre K, L ve M ile ilgili,</p>
<div class="on"><span>I.</span><span>K’nin yapısındaki nükleotit sayısı, L’nin yapısındaki nükleotit sayısından fazladır.</span><span>II.</span><span>L ile M’nin nükleotit dizilimleri aynıdır.</span><span>III.</span><span>L ile M farklı hücrelerde bulunduğu için farklı özelliklere ait kalıtsal bilgi taşır.</span></div>
<p class="kok">yargılarından hangileri doğrudur?</p>
<div class="se"><span>A) Yalnız I</span><span>B) Yalnız II</span><span>C) I ve II</span><span>D) I ve III</span></div></div></div></html>`;
(async () => {
  const f = n => path.join(__dirname, n);
  fs.writeFileSync(f('sekil.svg'), svg);
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 900, height: 900 }, deviceScaleFactor: 3 });
  await p.setContent(html);
  await p.locator('#soru').screenshot({ path: f('soru.png') });
  await p.locator('svg').screenshot({ path: f('sekil.png') });
  await p.pdf({ path: f('soru.pdf'), format: 'A4', printBackground: true });
  await b.close();
})();
