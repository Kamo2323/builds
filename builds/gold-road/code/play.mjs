// npm run play   Serves the built game at http://127.0.0.1:8250/ to this computer only.
// files.json gives every file of the game a name made of its content. The page asks for /a/<that name>, and this server looks the file up in dist/, node_modules/ or assets/.
// A file that is not on this disk comes from the live game and is not saved. That is the case for the sounds and the head whose licences keep them out of the asset download. Your own file at the same path in assets/ is used instead.
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { Readable } from 'node:stream'; import { pipeline } from 'node:stream/promises'
import { page, send, MAIN } from './tools/page.mjs'

const root = import.meta.dirname, port = +process.env.PORT || 8250, live = 'https://snooptyx.dev/gold-road/a/'
const files = JSON.parse(fs.readFileSync(path.join(root, 'files.json'), 'utf8')), names = new Map(Object.entries(files).map(([u, n]) => [n, u]))
const built = { '/build/game.js': 'dist/game.js', [MAIN]: 'dist/main.js' }
const disk = u => path.join(root, built[u] || (u.startsWith('/node_modules/') ? u : 'assets' + u))
const TYPES = { '.js': 'text/javascript', '.json': 'application/json', '.wasm': 'application/wasm', '.woff2': 'font/woff2', '.jpg': 'image/jpeg', '.png': 'image/png', '.avif': 'image/avif', '.webp': 'image/webp', '.ogg': 'audio/ogg' }
// The physics and the unpacking run in threads with shared memory, and a browser allows that only with these two
const SAFE = { 'cross-origin-opener-policy': 'same-origin', 'cross-origin-embedder-policy': 'require-corp', 'x-content-type-options': 'nosniff' }

for (const [f, how] of [['dist/main.js', 'Run npm run build first.'], ['assets', 'Download gold-road-assets.zip and unzip it in this folder first:\nhttps://github.com/Kamo2323/builds/releases/tag/gold-road-assets']]) if (!fs.existsSync(path.join(root, f))) { console.error(`${f} is missing. ${how}`); process.exit(1) }

async function fromLive(q, r, name, type) {
  const a = await fetch(live + name, { headers: { 'accept-encoding': 'identity', ...(q.headers.range ? { range: q.headers.range } : {}) } }), h = { ...SAFE, 'content-type': type, 'cache-control': 'no-cache' }
  for (const k of ['content-length', 'content-range', 'accept-ranges']) if (a.headers.get(k)) h[k] = a.headers.get(k)
  r.writeHead(a.status, h); if (!a.body || q.method === 'HEAD') { await a.body?.cancel(); return r.end() } await pipeline(Readable.fromWeb(a.body), r)
}

http.createServer((q, r) => {
  const at = q.url.split('?')[0], name = at.startsWith('/a/') ? at.slice(3) : null, u = name && names.get(name)
  if (at === '/') return r.writeHead(200, { ...SAFE, 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store' }).end(page({ code: '/build/game.js', files, at: '/a/' }))
  if (!u) return r.writeHead(404, SAFE).end()
  const f = disk(u), type = TYPES[path.extname(name)] || 'application/octet-stream', size = fs.statSync(f, { throwIfNoEntry: false })?.size
  if (size !== undefined) return send(q, r, f, size, { ...SAFE, 'content-type': type, 'accept-ranges': 'bytes', 'cache-control': 'no-store' })
  fromLive(q, r, name, type).catch(e => { console.log(u, String(e.cause || e)); r.headersSent ? r.destroy() : r.writeHead(502, SAFE).end() })
}).listen(port, '127.0.0.1', () => {
  const away = Object.keys(files).filter(u => !fs.existsSync(disk(u)))
  console.log(`Gold Road: http://127.0.0.1:${port}/\n${names.size - away.length} files from this disk, ${away.length} from the live game.`)
})
