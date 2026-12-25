// Render the whole 12 s loop frame by frame and encode it.
//   node tools/capture.mjs [fps=60] [name=bottle] [scale=1]
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { serve, open } from './shot.mjs';

const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const fps = Number(process.argv[2] || 60), name = process.argv[3] || 'bottle', scale = Number(process.argv[4] || 1);
const LOOP = 12, n = Math.round(LOOP * fps);
const dir = path.join(ROOT, 'frames', name); fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir, { recursive: true });
const server = await serve();
const { browser, page, err } = await open(server, 't=0');
if (err) { console.log('PAGE ERROR', err); process.exit(1); }
const t0 = Date.now(); const cam = [];
for (let i = 0; i < n; i++) {
  const t = i / fps;
  await page.evaluate((tt) => window.renderAt(tt), t);
  cam.push(await page.evaluate(() => window.__dbg));
  await page.screenshot({ path: path.join(dir, `f_${String(i).padStart(4, '0')}.${scale === 1 ? 'png' : 'jpg'}`), type: scale === 1 ? 'png' : 'jpeg', ...(scale === 1 ? {} : { quality: 88 }) });
  if (i % 60 === 0) console.log(`frame ${i}/${n} ${((Date.now() - t0) / 1000).toFixed(0)}s`);
}
fs.writeFileSync(path.join(ROOT, 'frames', `${name}_cam.json`), JSON.stringify(cam));
await browser.close(); server.close();
const out = path.join(ROOT, 'out', `${name}.mp4`); fs.mkdirSync(path.join(ROOT, 'out'), { recursive: true });
const vf = scale === 1 ? [] : ['-vf', `scale=${Math.round(1920 * scale)}:-2:flags=lanczos`];
execFileSync('ffmpeg', ['-v', 'error', '-y', '-framerate', String(fps), '-i', path.join(dir, `f_%04d.${scale === 1 ? 'png' : 'jpg'}`), ...vf,
  '-c:v', 'libx264', '-preset', 'slow', '-crf', scale === 1 ? '14' : '20', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', out]);
console.log('wrote', out, `${((Date.now() - t0) / 1000).toFixed(0)}s`);
