// Biyoçeşitlilik Macerası: kaynak.html + yazı tipleri + varliklar/ -> tek dosyalık oyun
// Görseller ve sesler ElevenLabs ile üretildi; hepsi dosyanın içine gömülür (internet gerekmez).
// Kullanım: node oyunlar/biyocesitlilik-macerasi/derle.js
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, extname } from 'node:path';
import { fileURLToPath } from 'node:url';

const klasor = dirname(fileURLToPath(import.meta.url));
const turler = { '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.mp3': 'audio/mpeg' };
const onbellek = {};
const gom = ad => (onbellek[ad] ??= `data:${turler[extname(ad)]};base64,${readFileSync(join(klasor, 'varliklar', ad)).toString('base64')}`);

const yazi = readFileSync(join(klasor, '..', 'ortak', 'yazi-tipleri.css'), 'utf8');
const icerik = readFileSync(join(klasor, 'kaynak.html'), 'utf8')
  .replace('/*YAZI-TIPLERI*/', () => yazi)
  .replace(/varlik:([\w.-]+)/g, (_, ad) => gom(ad));

// Önizleme (Artifact) için yalnızca içerik
writeFileSync(join(klasor, 'onizleme.html'), icerik);

// Akıllı tahta / flash bellek için tam belge
const tam = `<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
</head>
<body>
${icerik}
</body>
</html>
`;
writeFileSync(join(klasor, 'biyocesitlilik-macerasi.html'), tam);
console.log('Hazır: biyocesitlilik-macerasi.html', Math.round(tam.length / 1024), 'KB');
