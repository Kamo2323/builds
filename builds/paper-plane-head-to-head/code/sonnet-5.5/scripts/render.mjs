// Deterministic offline renderer driver: serves the project, drives headless Chrome, writes PNG frames.
// usage: node scripts/render.mjs [--cpu] [--frames 0,60,120 | --range 0-1199 | --times 2,6,11] [--out frames] [--q key=value ...]
import { chromium } from 'playwright-core';
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const argv = process.argv.slice(2);
const has = (k) => argv.includes('--' + k);
const arg = (k, d = null) => { const i = argv.indexOf('--' + k); return i >= 0 && argv[i + 1] && !argv[i + 1].startsWith('--') ? argv[i + 1] : d; };

const cpu = has('cpu');
const outDir = path.resolve(root, arg('out', 'frames'));
fs.mkdirSync(outDir, { recursive: true });
const prefix = arg('prefix', 'f_');

let frames = [];
if (arg('frames')) frames = arg('frames').split(',').map(Number);
else if (arg('times')) frames = arg('times').split(',').map((t) => Math.round(Number(t) * 60));
else if (arg('range')) { const [a, b] = arg('range').split('-').map(Number); for (let f = a; f <= b; f++) frames.push(f); }
else frames = [0];
const skipExisting = has('resume');
if (arg('part')) { const [k, n] = arg('part').split('/').map(Number); frames = frames.filter((f) => f % n === k); }
// --cams "frame:u,y,z,tu,ty,tz[,fov[,ap[,focus]]];..." renders debug cameras (file cam_<n>.png) in one page load
const camList = arg('cams') ? arg('cams').split(';').map((c) => { const [fr, rest] = c.split(':'); const v = rest.split(','); return { frame: Number(fr), camc: v.slice(0, 6).join(','), fov: v[6], ap: v[7], focus: v[8] }; }) : null;
if (camList) frames = camList.map((_, i) => i);

const mime = { '.html': 'text/html', '.js': 'text/javascript', '.glsl': 'text/plain', '.json': 'application/json' };
const server = http.createServer((req, res) => {
  const u = decodeURIComponent(req.url.split('?')[0]);
  const f = path.join(root, u === '/' ? 'index.html' : u);
  if (!f.startsWith(root) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { res.writeHead(404); res.end('nf'); return; }
  res.writeHead(200, { 'Content-Type': mime[path.extname(f)] || 'application/octet-stream', 'Cache-Control': 'no-store' });
  fs.createReadStream(f).pipe(res);
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const port = server.address().port;

// ---- minimal PNG writer (RGBA8, flipped vertically because GL reads bottom-up)
const crcTable = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
const crc32 = (buf) => { let c = 0xffffffff; for (let i = 0; i < buf.length; i++) c = crcTable[(c ^ buf[i]) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; };
function chunk(type, data) {
  const len = Buffer.alloc(4); len.writeUInt32BE(data.length);
  const td = Buffer.concat([Buffer.from(type), data]);
  const crc = Buffer.alloc(4); crc.writeUInt32BE(crc32(td));
  return Buffer.concat([len, td, crc]);
}
function encodePNG(rgba, w, h) {
  const raw = Buffer.alloc((w * 3 + 1) * h);
  for (let y = 0; y < h; y++) {
    const src = (h - 1 - y) * w * 4, dst = y * (w * 3 + 1);
    raw[dst] = 0;
    for (let x = 0; x < w; x++) { raw[dst + 1 + x * 3] = rgba[src + x * 4]; raw[dst + 2 + x * 3] = rgba[src + x * 4 + 1]; raw[dst + 3 + x * 3] = rgba[src + x * 4 + 2]; }
  }
  const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4); ihdr[8] = 8; ihdr[9] = 2;
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', ihdr), chunk('IDAT', zlib.deflateSync(raw, { level: 3 })), chunk('IEND', Buffer.alloc(0))]);
}

const chromePath = process.env.CHROME || { win32: 'C:/Program Files/Google/Chrome/Application/chrome.exe', darwin: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' }[process.platform] || 'google-chrome';
const gpuArgs = cpu
  ? ['--use-angle=swiftshader', '--use-gl=angle', '--disable-gpu', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-gpu-compositing', '--disable-gpu-rasterization']
  : [`--use-angle=${arg('angle', 'd3d11')}`, '--ignore-gpu-blocklist', '--enable-gpu-rasterization', '--disable-gpu-watchdog', '--disable-gpu-process-crash-limit'];
const ctx = await chromium.launchPersistentContext(path.join(root, '.chrome-profile' + (arg('profile') ? '-' + arg('profile') : '')), {
  executablePath: chromePath, headless: true, args: [...gpuArgs, '--hide-scrollbars', '--no-first-run', '--disable-background-timer-throttling', '--disable-renderer-backgrounding'],
  viewport: { width: 320, height: 240 },
});
const page = ctx.pages()[0] || await ctx.newPage();
page.on('console', (m) => { const t = m.text(); if (!t.startsWith('[vite]')) console.log('[page]', t.slice(0, 600)); });
page.on('pageerror', (e) => console.error('[pageerror]', String(e).slice(0, 1500)));

const q = [];
for (const [i, a] of argv.entries()) if (a === '--q' && argv[i + 1]) q.push(argv[i + 1]);
const url = `http://127.0.0.1:${port}/index.html?${q.join('&')}`;
console.log('loading', url, cpu ? '(CPU/SwiftShader)' : '(GPU)');
const t0 = Date.now();
await page.goto(url, { waitUntil: 'domcontentloaded' });
await page.waitForFunction(() => window.__film && (window.__film.error || window.__film.info), null, { timeout: 0 });
const err = await page.evaluate(() => window.__film.error);
if (err) { console.error('INIT ERROR\n' + err); await ctx.close(); server.close(); process.exit(1); }
console.log('init ok in', ((Date.now() - t0) / 1000).toFixed(1) + 's', JSON.stringify(await page.evaluate(() => window.__film.info)));

if (!has('nobake')) {
  const bt = await page.evaluate(async () => { try { return await window.__R.bake(); } catch (e) { return 'ERR ' + (e.stack || e); } });
  console.log('bake', typeof bt === 'number' ? (bt / 1000).toFixed(1) + 's' : bt);
}
const cfg = await page.evaluate(() => window.__R.config);
const W = cfg.outW, H = cfg.outH;
const passes = arg('passes') ? Number(arg('passes')) : undefined;
let done = 0;
const tStart = Date.now();
for (const f of frames) {
  const fn = path.join(outDir, camList ? `cam_${prefix === 'f_' ? '' : prefix}${f}.png` : `${prefix}${String(f).padStart(4, '0')}.png`);
  if (skipExisting && fs.existsSync(fn)) { done++; continue; }
  const t1 = Date.now();
  const cc = camList ? camList[f] : null;
  const b64 = await page.evaluate(async ([fr, ps, dc]) => {
    try { window.__R.setDbgCam(dc); const buf = await window.__R.renderFrame(dc ? dc.frame : fr, { passes: ps }); return window.__R.bufToBase64(buf); } catch (e) { return 'ERR ' + (e.stack || e); }
  }, [f, passes, cc]);
  if (b64.startsWith('ERR')) { console.error('frame', f, b64); break; }
  const rgba = Buffer.from(b64, 'base64');
  fs.writeFileSync(fn, encodePNG(rgba, W, H));
  done++;
  const dt = (Date.now() - t1) / 1000;
  const eta = ((Date.now() - tStart) / 1000 / done) * (frames.length - done);
  console.log(`frame ${f} ${dt.toFixed(1)}s  [${done}/${frames.length}] eta ${(eta / 60).toFixed(1)} min -> ${path.basename(fn)}`);
}
await ctx.close();
server.close();
