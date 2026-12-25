// Static server for the game. `node serve.mjs [port]`. POST /__save/<file> writes into ../temp (used by the capture tools only).
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const root = path.dirname(fileURLToPath(import.meta.url)), port = +(process.argv[2] || 8137), temp = path.join(root, '..', 'temp');
const types = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.glb': 'model/gltf-binary', '.gltf': 'model/gltf+json', '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.avif': 'image/avif', '.wasm': 'application/wasm', '.ktx2': 'image/ktx2', '.bin': 'application/octet-stream', '.ogg': 'audio/ogg', '.mp3': 'audio/mpeg', '.wav': 'audio/wav', '.woff2': 'font/woff2' };
http.createServer((q, r) => {
  const u = decodeURIComponent(q.url.split('?')[0]);
  if (q.method === 'POST' && u.startsWith('/__save/')) {
    const f = path.join(temp, u.slice(8)); if (!f.startsWith(temp)) { r.writeHead(403).end(); return; }
    fs.mkdirSync(path.dirname(f), { recursive: true }); const w = fs.createWriteStream(f, { flags: q.headers['x-append'] ? 'a' : 'w' });
    q.pipe(w).on('finish', () => r.writeHead(200).end('ok')); return;
  }
  let f = path.join(root, u === '/' ? 'index.html' : u); if (!f.startsWith(root)) { r.writeHead(403).end(); return; }
  if (!fs.existsSync(f) || fs.statSync(f).isDirectory()) { const p = path.join(root, 'public', u); if (fs.existsSync(p) && fs.statSync(p).isFile()) f = p; else { r.writeHead(404).end('no'); return; } }
  const s = fs.statSync(f), tag = `"${s.size}-${s.mtimeMs}"`;
  if (q.headers['if-none-match'] === tag) { r.writeHead(304).end(); return; }
  r.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream', 'content-length': s.size, etag: tag, 'cache-control': 'no-cache', 'cross-origin-opener-policy': 'same-origin', 'cross-origin-embedder-policy': 'require-corp' });
  fs.createReadStream(f).pipe(r);
}).listen(port, '127.0.0.1', () => console.log('OVERDEEP http://127.0.0.1:' + port));
