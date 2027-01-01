// Starts the game on this computer:  node start.mjs   then open http://127.0.0.1:5230
// Another port:  node start.mjs 8080      Another folder:  node start.mjs 8080 my-site
// A web page that loads modules and workers cannot run from a double click on index.html, it needs a small server. This is one, with no packages to install.
// It answers only to this computer (127.0.0.1). Nobody else in the network can reach it.
// Adapted from start.mjs of "Down the Wall" (MIT, licenses/down-the-wall-LICENSE.txt).
import http from 'node:http'
import fs from 'node:fs'
import path from 'node:path'
import { pipeline } from 'node:stream'
import { fileURLToPath } from 'node:url'

const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.wasm': 'application/wasm', '.webp': 'image/webp', '.avif': 'image/avif', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.m4a': 'audio/mp4', '.glb': 'model/gltf-binary', '.txt': 'text/plain; charset=utf-8', '.png': 'image/png', '.ktx2': 'image/ktx2', '.bin': 'application/octet-stream', '.raw': 'application/octet-stream', '.hdr': 'application/octet-stream', '.flac': 'audio/flac', '.mp3': 'audio/mpeg', '.wav': 'audio/wav', '.ogg': 'audio/ogg' }
const here = path.dirname(fileURLToPath(import.meta.url))

export function serve(port = 5230, folder = 'site') {
  const root = path.resolve(here, folder)
  const server = http.createServer((req, res) => {
    let file
    try { file = path.join(root, decodeURIComponent(new URL(req.url, 'http://x').pathname)) } catch { res.writeHead(400).end(); return }
    if (file.includes('\0')) { res.writeHead(400).end(); return }
    if (file !== root && !file.startsWith(root + path.sep)) { res.writeHead(403).end(); return }
    if (file.endsWith(path.sep)) file = path.join(file, 'index.html')
    fs.stat(file, (err, s) => {
      if (err || !s.isFile()) { res.writeHead(404).end('Not found'); return }
      // no-cache: the browser asks again after every change you make, so a reload always shows the newest code
      const tag = `"${s.size}-${s.mtimeMs}"`, head = { 'Content-Type': TYPES[path.extname(file).toLowerCase()] || 'application/octet-stream', 'Cache-Control': 'no-cache', ETag: tag }
      if (req.headers['if-none-match'] === tag) { res.writeHead(304, head).end(); return }
      res.writeHead(200, { ...head, 'Content-Length': s.size })
      if (req.method === 'HEAD') res.end(); else pipeline(fs.createReadStream(file), res, () => {})   // a closed tab or a file that cannot be read never stops the server
    })
  })
  return new Promise((ok, no) => { server.once('error', no); server.listen(port, '127.0.0.1', () => ok(server)) })
}

// the package has its pictures, shapes and sounds in a zip of their own. assets.txt (written by the packer) names them, without that file nothing is checked
const ZIP = 'https://github.com/Kamo2323/builds/releases/download/blossom-moto-assets/blossom-moto-assets.zip'
const UNZIP = process.platform === 'win32' ? 'tar -xf blossom-moto-assets.zip' : 'unzip blossom-moto-assets.zip'
const away = () => { let list; try { list = fs.readFileSync(path.join(here, 'assets.txt'), 'utf8').trim().split(/\r?\n/) } catch { return [0, 0] } return [list.filter(f => !fs.existsSync(path.join(here, f))).length, list.length] }

const real = f => { try { f = fs.realpathSync(f) } catch {} return process.platform === 'win32' ? f.toLowerCase() : f }   // the same file through a link or with c: and C:
if (process.argv[1] && real(process.argv[1]) === real(fileURLToPath(import.meta.url))) {
  const port = process.argv[2] === undefined ? 5230 : Number(process.argv[2]), folder = process.argv[3] || 'site', stop = s => { console.error(s); process.exitCode = 1 }
  if (!Number.isInteger(port) || port < 1 || port > 65535) stop(`"${process.argv[2]}" is not a port. Try: node start.mjs 5230`)
  else if (!fs.existsSync(path.resolve(here, folder, 'index.html'))) stop(`There is no game in ${path.resolve(here, folder)}. Unpack the whole package and start it again.`)
  else if (folder === 'site' && away()[0] && away()[0] === away()[1]) stop(`The pictures, shapes and sounds are missing: download ${ZIP} into ${here} and run there: ${UNZIP} (a double click can make a folder "site 2", then move its folder assets into site).`)
  else serve(port, folder).then(
    () => { const [n, all] = folder === 'site' ? away() : [0, 0]; if (n) console.log(`${n} of ${all} files in site/assets are missing: run ${UNZIP} again in ${here}.`); console.log(`The game is running. Open http://127.0.0.1:${port} in Chrome or Edge. Ctrl+C stops it.`) },
    (e) => stop(e.code === 'EADDRINUSE' ? `Port ${port} is taken by another program (perhaps the game runs already: open http://127.0.0.1:${port}). Other port: node start.mjs ${port < 65535 ? port + 1 : 5231}` : e.code === 'EACCES' ? `This computer does not allow port ${port}. Other port: node start.mjs ${port === 5230 ? 8080 : 5230}` : e.message),
  )
}
