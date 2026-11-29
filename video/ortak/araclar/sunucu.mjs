// Basit statik dosya sunucusu (ES modulleri file:// ile yuklenemedigi icin).
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json',
  '.glb': 'model/gltf-binary', '.png': 'image/png', '.jpg': 'image/jpeg', '.mp3': 'audio/mpeg', '.wav': 'audio/wav',
  '.m4a': 'audio/mp4', '.srt': 'text/plain', '.vtt': 'text/vtt', '.css': 'text/css' };
export function sunucuBaslat(kok, port = 0) {
  return new Promise((ok) => {
    const s = http.createServer((req, res) => {
      const p = path.join(kok, decodeURIComponent(req.url.split('?')[0]));
      if (!p.startsWith(kok)) { res.writeHead(403); return res.end(); }
      fs.readFile(p, (err, data) => {
        if (err) { res.writeHead(404); return res.end('yok'); }
        res.writeHead(200, { 'Content-Type': TYPES[path.extname(p)] || 'application/octet-stream' });
        res.end(data);
      });
    });
    s.listen(port, '127.0.0.1', () => ok({ sunucu: s, url: `http://127.0.0.1:${s.address().port}` }));
  });
}
if (process.argv[1] === new URL(import.meta.url).pathname) {
  const { url } = await sunucuBaslat(path.resolve(process.argv[2] || '.'), Number(process.argv[3] || 8080));
  console.log('Sunucu:', url);
}
