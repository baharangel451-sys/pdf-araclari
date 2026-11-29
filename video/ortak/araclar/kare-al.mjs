// Belirli zamanlardan tek kareler al (gorsel denetim icin).
// Kullanim: node ortak/araclar/kare-al.mjs <film_klasoru> <cikti_klasoru> t1 t2 ...
import { chromium } from 'playwright';
import path from 'node:path';
import fs from 'node:fs';
import { sunucuBaslat } from './sunucu.mjs';
const [film, out, ...ts] = process.argv.slice(2);
fs.mkdirSync(out, { recursive: true });
const { url, sunucu } = await sunucuBaslat(path.resolve(film, '..'));
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
p.on('pageerror', (e) => console.log('[hata]', e.message));
p.on('console', (m) => { if (m.type() === 'error') console.log('[sayfa]', m.text().slice(0, 300)); });
const t0 = Date.now();
await p.goto(`${url}/${path.basename(film)}/index.html?isle=1&olcek=${process.env.OLCEK || 1}`);
await p.waitForFunction(() => window.hazir, null, { timeout: 300000 });
console.log('kurulum', ((Date.now() - t0) / 1000).toFixed(1), 'sn');
for (const t of ts) {
  const s = Date.now();
  const d = await p.evaluate((t) => { window.kare(t); return document.getElementById('c').toDataURL('image/jpeg', 0.92); }, Number(t));
  fs.writeFileSync(path.join(out, `t${Number(t).toFixed(2)}.jpg`), Buffer.from(d.split(',')[1], 'base64'));
  console.log('t', t, ((Date.now() - s) / 1000).toFixed(2), 'sn');
}
await b.close(); sunucu.close();
