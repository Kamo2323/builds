import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { chromium } from 'playwright-core';

const ROOT = process.cwd();
const FPS = 30;
const DURATION = 30.0;
const TOTAL_FRAMES = FPS * DURATION; // 900
const WIDTH = 1920;
const HEIGHT = 1080;

const MODE = process.argv[2] || 'full'; // 'audit' | 'stills' | 'full'
const OUT_MP4 = process.argv[3] || path.join(ROOT, 'film.mp4');
const AUDIO_WAV = path.join(ROOT, 'audio.wav');
const CRF = process.argv[4] || '16';
const PRESET = process.argv[5] || 'medium';

const CHROMIUM_PATH =
  process.env.CHROME ||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.mjs': 'application/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.png': 'image/png',
};

let frameHandler = null;

function startServer() {
  return new Promise((resolve) => {
    const server = http.createServer((req, res) => {
      const urlPath = (req.url || '/').split('?')[0];
      if (req.method === 'POST' && urlPath === '/frame') {
        const chunks = [];
        req.on('data', (c) => chunks.push(c));
        req.on('end', () => {
          const buf = Buffer.concat(chunks);
          if (frameHandler) {
            frameHandler(buf)
              .then(() => {
                res.writeHead(200);
                res.end('ok');
              })
              .catch((err) => {
                res.writeHead(500);
                res.end(String(err));
              });
          } else {
            res.writeHead(200);
            res.end('ok');
          }
        });
        return;
      }

      const rel = urlPath === '/' ? 'index.html' : urlPath.replace(/^\/+/, '');
      const filePath = path.join(ROOT, rel);
      if (!filePath.startsWith(ROOT) || !fs.existsSync(filePath)) {
        res.writeHead(404);
        res.end('Not found');
        return;
      }
      const ext = path.extname(filePath);
      res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream' });
      fs.createReadStream(filePath).pipe(res);
    });
    server.listen(0, '127.0.0.1', () => {
      const { port } = server.address();
      resolve({ server, port });
    });
  });
}

async function run() {
  const { server, port } = await startServer();
  const browser = await chromium.launch({
    headless: true,
    executablePath: CHROMIUM_PATH,
    args: [
      '--use-gl=angle',
      '--use-angle=metal',
      '--enable-webgl',
      '--ignore-gpu-blocklist',
      '--disable-dev-shm-usage',
      '--no-sandbox',
    ],
  });

  const page = await browser.newPage({ viewport: { width: WIDTH, height: HEIGHT }, deviceScaleFactor: 1 });
  const errors = [];
  page.on('console', (msg) => {
    if (msg.type() === 'error') errors.push(msg.text());
  });
  page.on('pageerror', (err) => errors.push(String(err)));

  await page.goto(`http://127.0.0.1:${port}/`, { waitUntil: 'load' });
  await page.waitForFunction(() => window.__ready === true, { timeout: 30000 });

  if (errors.length) {
    console.warn('Page console errors:', errors);
  }

  // Always print automated camera clearance & tram coordinate audit!
  const audit = await page.evaluate(() => window.__audit());
  console.log('AUDIT:', JSON.stringify(audit, null, 2));

  if (MODE === 'audit') {
    await browser.close();
    server.close();
    return;
  }

  if (MODE === 'stills' || MODE === 'cmp') {
    const outDir = path.join(ROOT, MODE === 'cmp' ? 'cmp' : 'stills');
    fs.mkdirSync(outDir, { recursive: true });
    const times = MODE === 'cmp'
      ? [1.0, 2.7, 3.5, 8.0, 14.0, 19.5, 24.0, 28.0]
      : [0.0, 3.0, 6.8, 7.5, 8.9, 9.3, 11.8, 12.6, 15.0, 16.5, 20.6, 22.8, 25.0, 26.5, 27.6, 29.3];
    for (const t of times) {
      await page.evaluate((time) => window.__renderAt(time), t);
      const name = MODE === 'cmp'
        ? `v4_${t.toFixed(1)}s.png`
        : `t_${String(t.toFixed(2)).padStart(5, '0')}.png`;
      await page.screenshot({ path: path.join(outDir, name) });
      console.log('Saved', name);
    }
    await browser.close();
    server.close();
    return;
  }

  // FULL OFFLINE FRAME-BY-FRAME RENDER (900 frames exact -> raw RGBA pipe straight to FFmpeg!)
  const hasAudio = fs.existsSync(AUDIO_WAV);
  const tmpMp4 = OUT_MP4 + '.tmp.mp4';
  const ffArgs = [
    '-y',
    '-f', 'rawvideo',
    '-pix_fmt', 'rgba',
    '-s', `${WIDTH}x${HEIGHT}`,
    '-r', String(FPS),
    '-i', 'pipe:0',
  ];
  if (hasAudio) {
    ffArgs.push('-i', AUDIO_WAV, '-map', '0:v:0', '-map', '1:a:0');
  }
  ffArgs.push(
    '-vf', 'vflip',
    '-c:v', 'libx264',
    '-preset', PRESET,
    '-crf', CRF,
    '-pix_fmt', 'yuv420p',
    '-movflags', '+faststart'
  );
  if (hasAudio) {
    ffArgs.push('-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-shortest');
  }
  ffArgs.push('-frames:v', String(TOTAL_FRAMES), tmpMp4);

  const ff = spawn('ffmpeg', ffArgs, { stdio: ['pipe', 'ignore', 'pipe'] });
  let ffErr = '';
  ff.stderr.on('data', (d) => {
    ffErr += d.toString();
  });

  const ffDone = new Promise((resolve, reject) => {
    ff.on('close', (code) => {
      if (code === 0) resolve();
      else reject(new Error(`ffmpeg exited ${code}:\n${ffErr.slice(-2000)}`));
    });
  });

  frameHandler = (buf) =>
    new Promise((resolve, reject) => {
      if (buf.length !== WIDTH * HEIGHT * 4) {
        return reject(new Error(`Unexpected RGBA byte count: ${buf.length}`));
      }
      const ok = ff.stdin.write(buf);
      if (ok) resolve();
      else ff.stdin.once('drain', resolve);
    });

  const t0 = Date.now();
  for (let f = 0; f < TOTAL_FRAMES; f++) {
    const t = f / FPS;
    await page.evaluate(
      async ({ time, url }) => {
        await window.__uploadFrame(time, url);
      },
      { time: t, url: `http://127.0.0.1:${port}/frame` }
    );
    if ((f + 1) % 90 === 0 || f === 0 || f === TOTAL_FRAMES - 1) {
      const elapsed = ((Date.now() - t0) / 1000).toFixed(1);
      const fpsRate = ((f + 1) / Math.max(0.1, (Date.now() - t0) / 1000)).toFixed(2);
      console.log(`Frame ${f + 1}/${TOTAL_FRAMES} (t=${t.toFixed(2)}s) — ${elapsed}s elapsed (${fpsRate} fps)`);
    }
  }

  ff.stdin.end();
  await ffDone;
  fs.renameSync(tmpMp4, OUT_MP4);
  console.log(`Rendered ${OUT_MP4} in ${((Date.now() - t0) / 1000).toFixed(1)}s`);

  await browser.close();
  server.close();
}

run().catch((err) => {
  console.error(err);
  process.exit(1);
});
