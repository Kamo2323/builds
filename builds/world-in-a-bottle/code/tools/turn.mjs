// Contact sheet of one model under the storm lights.
//   node tools/turn.mjs ship                         eight default views into frames/turn_ship.jpg
//   node tools/turn.mjs ship out.jpg "az=30,el=10,r=1.2,ty=0.3;az=200,el=5,r=0.5,flash=1"   custom views
//   add --full to also keep each view at 1920x1080 as frames/turn_<m>_<i>.jpg
// View keys: az el r tx ty tz t flash beam fov. Camera orbits the point (tx, ty, tz); az 0 looks along -z, az 90 looks along -x.
import fs from 'node:fs'; import path from 'node:path'; import { execFileSync } from 'node:child_process'; import { fileURLToPath } from 'node:url';
import puppeteer from 'puppeteer-core'; import { serve } from './shot.mjs';
const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const args = process.argv.slice(2).filter((a) => !a.startsWith('--')), full = process.argv.includes('--full');
const m = args[0] || 'ship', out = args[1] || `frames/turn_${m}.jpg`;
const DEF = 'az=35,el=10,r=1.9;az=90,el=6,r=1.9;az=145,el=12,r=1.9;az=215,el=10,r=1.9,flash=1;az=270,el=6,r=1.9;az=325,el=28,r=1.9;az=20,el=4,r=0.7,ty=0.3;az=250,el=18,r=0.6,ty=0.25,flash=0.7';
const views = (args[2] || DEF).split(';').map((s) => Object.fromEntries(s.split(',').map((kv) => { const [k, v] = kv.split('='); return [k.trim(), Number(v)]; })));
const server = await serve();
const browser = await puppeteer.launch({ executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: true,
  args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader', '--hide-scrollbars', '--window-size=1920,1080'] });
const page = await browser.newPage(); await page.setViewport({ width: 1920, height: 1080, deviceScaleFactor: 1 });
const logs = []; page.on('console', (x) => logs.push(`[${x.type()}] ${x.text()}`)); page.on('pageerror', (e) => logs.push(`[pageerror] ${e.message}`));
await page.goto(`http://127.0.0.1:${server.address().port}/model.html?m=${m}`, { waitUntil: 'load' });
await page.waitForFunction('window.__ready || window.__error', { timeout: 120000 }).catch(() => {});
const err = await page.evaluate('window.__error || null'); if (err) console.log('PAGE ERROR', err);
fs.mkdirSync(path.join(ROOT, 'frames'), { recursive: true });
const files = [];
if (!err) for (let i = 0; i < views.length; i++) {
  await page.evaluate((v) => window.renderView(v), views[i]);
  const f = path.join(ROOT, 'frames', `turn_${m}_${i}.jpg`); await page.screenshot({ path: f, type: 'jpeg', quality: 90 }); files.push(f);
}
if (!err) console.log('info', JSON.stringify(await page.evaluate('window.__info()')));
const bad = logs.filter((l) => /error|warn/i.test(l) && !/404/.test(l)); if (bad.length) console.log(bad.slice(0, 20).join('\n'));
await browser.close(); server.close();
if (files.length) {
  const cols = files.length <= 2 ? files.length : files.length <= 4 ? 2 : 4;
  execFileSync('python3', ['-I', '-c', `
import sys
from PIL import Image
out, cols, fs = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
W, H = (960, 540) if len(fs) <= 4 else (640, 360)
rows = (len(fs) + cols - 1) // cols
s = Image.new('RGB', (W * cols, H * rows))
for i, f in enumerate(fs): s.paste(Image.open(f).resize((W, H), Image.LANCZOS), ((i % cols) * W, (i // cols) * H))
s.save(out, quality=88)`, path.resolve(ROOT, out), String(cols), ...files]);
  if (!full) files.forEach((f) => fs.unlinkSync(f));
  console.log('wrote', out);
}
