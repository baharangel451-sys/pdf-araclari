// Deterministik kare isleme: Chromium (Playwright) sayfayi acar, her kare icin window.kare(t) cagrilir,
// tuval JPEG olarak kaydedilir. SwiftShader tek cekirdek kullandigindan kareler --paralel tarayiciya bolunur.
// Sonra FFmpeg kare dizisinden MP4 uretir. Ses ayrica eklenir (birlestir.sh).
// Kullanim: node ortak/araclar/isle.mjs <film_klasoru> --bas 0 --son 10 --cikti x.mp4 [--paralel 4] [--olcek 1] [--kareler dizin]
import { chromium } from 'playwright';
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import fs from 'node:fs';
import os from 'node:os';
import { sunucuBaslat } from './sunucu.mjs';

const arg = (k, v) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : v; };
const film = process.argv[2];
const bas = Number(arg('bas', 0)), son = Number(arg('son', 60)), fps = Number(arg('fps', 30));
const cikti = arg('cikti', path.join(film, 'onizleme.mp4'));
const olcek = Number(arg('olcek', 1));
const paralel = Number(arg('paralel', Math.max(1, os.cpus().length)));
const kareler = arg('kareler', path.join(film, 'kareler'));
fs.mkdirSync(kareler, { recursive: true });

const ilk = Math.round(bas * fps), son_ = Math.round(son * fps);
const hepsi = [];
for (let f = ilk; f < son_; f++) {
  const dosya = path.join(kareler, `k${String(f).padStart(5, '0')}.jpg`);
  if (!fs.existsSync(dosya) || arg('yeniden', null)) hepsi.push(f); // kaldigi yerden devam eder
}
console.log(`islenecek kare: ${hepsi.length} / ${son_ - ilk}, paralel: ${paralel}`);
const { url, sunucu } = await sunucuBaslat(path.resolve(film, '..'));
const t0 = Date.now();
let biten = 0;

async function isci(no, liste) {
  const tarayici = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const sayfa = await tarayici.newPage({ viewport: { width: 1920, height: 1080 } });
  sayfa.on('pageerror', (e) => console.log(`[isci ${no} hata]`, e.message));
  await sayfa.goto(`${url}/${path.basename(film)}/index.html?isle=1&olcek=${olcek}`);
  await sayfa.waitForFunction(() => window.hazir, null, { timeout: 300000 });
  for (const f of liste) {
    const veri = await sayfa.evaluate((t) => { window.kare(t); return document.getElementById('c').toDataURL('image/jpeg', 0.95); }, f / fps);
    fs.writeFileSync(path.join(kareler, `k${String(f).padStart(5, '0')}.jpg`), Buffer.from(veri.split(',')[1], 'base64'));
    biten++;
    if (biten % 30 === 0) {
      const g = (Date.now() - t0) / 1000;
      console.log(`${biten}/${hepsi.length}  ${(g / biten).toFixed(2)} sn/kare  kalan ~${((hepsi.length - biten) * g / biten / 60).toFixed(1)} dk`);
    }
  }
  await tarayici.close();
}

// kareleri araya serpistirerek bol (her isci zamanin her yerinden alir; yuk dengeli olur)
const isler = Array.from({ length: paralel }, (_, i) => hepsi.filter((_, j) => j % paralel === i));
await Promise.all(isler.map((l, i) => isci(i, l)));
sunucu.close();

const r = spawnSync('ffmpeg', ['-loglevel', 'error', '-y', '-framerate', String(fps), '-start_number', String(ilk),
  '-i', path.join(kareler, 'k%05d.jpg'), '-frames:v', String(son_ - ilk), '-vf', 'scale=1920:1080:flags=lanczos',
  '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', '-r', String(fps), '-movflags', '+faststart', cikti], { stdio: 'inherit' });
console.log(r.status === 0 ? `bitti: ${cikti}` : 'ffmpeg hatasi', ((Date.now() - t0) / 1000).toFixed(0), 'sn');
