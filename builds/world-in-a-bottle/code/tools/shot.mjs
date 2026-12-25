// Render still frames of the scene at given times.
//   node tools/shot.mjs 0 3.2 6.5            writes frames/shot_<t>.jpg at 1920x1080
//   node tools/shot.mjs --sheet 0 1 2 3      also writes frames/sheet.jpg (a grid, for review)
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import puppeteer from 'puppeteer-core';

const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg' };
export function serve() {
  const server = http.createServer((req, res) => {
    const p = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]));
    if (!p.startsWith(ROOT)) { res.writeHead(403); return res.end(); }
    fs.readFile(p.endsWith('/') ? p + 'index.html' : p, (err, data) => {
      if (err) { res.writeHead(404); return res.end('not found'); }
      res.writeHead(200, { 'Content-Type': MIME[path.extname(p)] || 'application/octet-stream' }); res.end(data);
    });
  });
  return new Promise((r) => server.listen(0, '127.0.0.1', () => r(server)));
}
export async function open(server, query = 't=0') {
  const browser = await puppeteer.launch({
    executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: true,
    args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader', '--hide-scrollbars', '--window-size=1920,1080'],
  });
  const page = await browser.newPage();
  await page.setViewport({ width: 1920, height: 1080, deviceScaleFactor: 1 });
  const logs = [];
  page.on('console', (m) => logs.push(`[${m.type()}] ${m.text()}`));
  page.on('pageerror', (e) => logs.push(`[pageerror] ${e.message}`));
  await page.goto(`http://127.0.0.1:${server.address().port}/index.html?${query}`, { waitUntil: 'load' });
  await page.waitForFunction('window.__ready || window.__error', { timeout: 120000 }).catch(() => {});
  const err = await page.evaluate('window.__error || null');
  return { browser, page, logs, err };
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const args = process.argv.slice(2);
  const sheet = args.includes('--sheet');
  const extra = (args.find((a) => a.startsWith('--q=')) || '').slice(4);
  const times = args.filter((a) => !a.startsWith('--')).map(Number);
  const server = await serve();
  const { browser, page, logs, err } = await open(server, `t=0${extra ? '&' + extra : ''}`);
  if (err) { console.log('PAGE ERROR', err); }
  const gpu = await page.evaluate(() => { const c = document.createElement('canvas').getContext('webgl2'); const e = c && c.getExtension('WEBGL_debug_renderer_info'); return e ? c.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'unknown'; });
  console.log('renderer:', gpu);
  fs.mkdirSync(path.join(ROOT, 'frames'), { recursive: true });
  const files = [];
  for (const t of times) {
    const t0 = Date.now();
    await page.evaluate((tt) => window.renderAt(tt), t);
    const f = path.join(ROOT, 'frames', `shot_${t.toFixed(2)}.jpg`);
    await page.screenshot({ path: f, type: 'jpeg', quality: 90 });
    files.push(f); console.log(`t=${t} ${Date.now() - t0}ms`);
  }
  const bad = logs.filter((l) => /error|warn/i.test(l));
  if (bad.length) console.log(bad.slice(0, 30).join('\n'));
  await browser.close(); server.close();
  if (sheet) console.log('FILES ' + files.join(' '));
}
