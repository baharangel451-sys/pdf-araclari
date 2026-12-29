// Soruyu PNG ve PDF olarak üretir: node sorular/dna-kromozom-gen/olustur.cjs
const { chromium } = require('playwright'); const path = require('path'); const fs = require('fs');
const N = 12, X0 = 238, DX = 28, S = '#222';
const besgen = (x, y, yon) => `<polygon points="${[0,1,2,3,4].map(i => { const a = (-90 + i * 72) * Math.PI / 180; return `${(x + 8 * Math.cos(a)).toFixed(1)},${(y + yon * 8 * Math.sin(a)).toFixed(1)}`; }).join(' ')}" fill="#ffd90f" stroke="${S}"/>`;
function dna(y) {
  const u = i => y - 36 + 4 * Math.sin(i * 0.9), a = i => y + 36 + 4 * Math.sin(i * 0.9);
  let c = '', n = '';
  for (let i = 0; i < N; i++) {
    const x = X0 + i * DX;
    c += `<path d="M${x} ${u(i)}V${a(i)}" stroke="${S}"/>`;
    n += `<rect x="${x-7}" y="${y-21}" width="14" height="17" fill="#cfd2d6" stroke="${S}"/><rect x="${x-7}" y="${y+4}" width="14" height="17" fill="#cfd2d6" stroke="${S}"/>`;
    n += besgen(x, u(i), 1) + besgen(x, a(i), -1);
    if (i < N - 1) for (const f of [u, a]) {
      c += `<path d="M${x} ${f(i)}L${x+DX} ${f(i+1)}" stroke="${S}"/>`;
      n += `<circle cx="${x+DX/2}" cy="${(f(i)+f(i+1))/2}" r="4.5" fill="#f58220" stroke="${S}"/>`;
    }
  }
  return c + n;
}
const ayrac = (x1, x2, y, yon, h) => { const m = (x1 + x2) / 2;
  return `<path d="M${x1} ${y}v${6*yon}H${m-5}l5 ${7*yon}l5 ${-7*yon}H${x2}v${-6*yon}" fill="none" stroke="${S}" stroke-width="1.6"/><text x="${m}" y="${yon < 0 ? y - 19 : y + 31}" class="h">${h}</text>`; };
const kromozom = (x, y) => `<g stroke="${S}" stroke-width="1.2" fill="#a04fc4"><path d="M${x-13} ${y-38}c-8 0-9 8-7 14c3 11 10 17 10 24s-8 13-10 24c-2 7 0 14 7 14s9-6 10-13c1-9 3-15 3-25s-2-16-3-25c-1-7-3-13-10-13z"/><path d="M${x+13} ${y-38}c8 0 9 8 7 14c-3 11-10 17-10 24s8 13 10 24c2 7 0 14-7 14s-9-6-10-13c-1-9-3-15-3-25s2-16 3-25c1-7 3-13 10-13z"/><ellipse cx="${x}" cy="${y}" rx="6" ry="5"/></g>`;
const cekirdek = (x, y) => `<circle cx="${x}" cy="${y}" r="17" fill="#d9b8ea" stroke="${S}" stroke-width="1.2"/><path d="M${x-9} ${y-4}q5-7 9 0t9 0M${x-9} ${y+5}q5-7 9 0t9 0" fill="none" stroke="#7b2fa0" stroke-width="1.8"/>`;
const kas = y => `<path d="M4 ${y}C32 ${y-10} 42 ${y-29} 68 ${y-29}S106 ${y-10} 134 ${y}C106 ${y+10} 94 ${y+29} 68 ${y+29}S32 ${y+10} 4 ${y}Z" fill="#f4a6a0" stroke="${S}" stroke-width="1.4"/>`;
const deri = y => `<path d="M38 ${y-37}L98 ${y-37}L130 ${y}L98 ${y+37}L38 ${y+37}L6 ${y}Z" fill="#fbdcb8" stroke="${S}" stroke-width="1.4" stroke-linejoin="round"/>`;
const satir = (y, hucre, ad, ust, alt) => `${hucre(y)}
 <path d="M68 ${y-17}L163 ${y-38}M68 ${y+17}L163 ${y+38}M187 ${y-34}L228 ${y-38}M187 ${y+34}L228 ${y+38}" stroke="${S}" fill="none"/>
 ${cekirdek(68, y)}${kromozom(175, y)}${dna(y)}
 <text x="68" y="${y+62}" class="e">${ad}</text>
 ${ayrac(X0+4*DX-10, X0+7*DX+10, y-52, -1, ust)}${alt ? ayrac(X0-10, X0+(N-1)*DX+10, y+52, 1, alt) : ''}`;
const svg = `<svg viewBox="0 0 566 520" width="566" xmlns="http://www.w3.org/2000/svg">${satir(95, kas, "Elif'in kas hücresi", 'L', 'K')}${satir(278, deri, "Elif'in deri hücresi", 'M', '')}${satir(434, deri, "Can'ın deri hücresi", 'R', '')}<text x="564" y="514" class="n">Şekil temsilîdir.</text></svg>`;
const html = `<!doctype html><html lang="tr"><meta charset="utf-8"><title>DNA, kromozom ve gen sorusu</title><style>
@page{size:A4;margin:18mm 0 0 0}body{margin:0;background:#fff}
#s{width:610px;margin:auto;padding:24px 26px;font:17px/1.45 "Liberation Sans",Arial,sans-serif;color:#111;display:flex;gap:10px}
.no{font-weight:700;color:#0b8a8f}p{margin:0 0 10px}svg{display:block;margin:4px 0 12px}
.h{font:700 18px "Liberation Sans",Arial;text-anchor:middle}.e{font:16px "Liberation Sans",Arial;text-anchor:middle}
.n{font:italic 13px "Liberation Sans",Arial;text-anchor:end}
.o{display:grid;grid-template-columns:28px 1fr;row-gap:4px;margin-bottom:12px}
.c{display:grid;grid-template-columns:1fr 1fr;row-gap:6px}</style>
<div id="s"><div class="no">12.</div><div>
<p>Bir araştırmacı, Elif'in kas ve deri hücreleri ile Can'ın deri hücresindeki göz rengi genini incelemiştir. İncelenen yapılar şekilde K, L, M ve R harfleri kullanılarak gösterilmiştir.</p>
${svg}
<p>L, M ve R göz rengi genini göstermektedir. L ve M, Elif'in aynı kromozomunda bulunmaktadır. İncelenen hücrelerde mutasyon gerçekleşmemiştir.</p>
<p>Buna göre,</p>
<div class="o"><span>I.</span><span>K'nin nükleotit sayısı, L'nin nükleotit sayısından fazladır.</span><span>II.</span><span>L ile M'nin nükleotit dizilimleri aynıdır.</span><span>III.</span><span>L ile R, farklı kişilere ait oldukları için farklı nükleotit dizilimine sahip olmak zorundadır.</span></div>
<p><b>yargılarından hangileri doğrudur?</b></p>
<div class="c"><span>A) Yalnız I</span><span>B) I ve II</span><span>C) II ve III</span><span>D) I, II ve III</span></div>
</div></div></html>`;
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 700, height: 900 }, deviceScaleFactor: 3 });
  await p.setContent(html);
  await p.locator('#s').screenshot({ path: path.join(__dirname, 'soru.png') });
  await p.locator('svg').screenshot({ path: path.join(__dirname, 'sekil.png') });
  await p.pdf({ path: path.join(__dirname, 'soru.pdf'), preferCSSPageSize: true, printBackground: true });
  await b.close();
})();
