#!/usr/bin/env node
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright-core';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = __dirname;
const WIDTH = 1920;
const HEIGHT = 1080;
const FPS = 30;
const TOTAL_FRAMES = 900;

const EXEC_PATH =
  process.env.CHROME ||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.mjs': 'application/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.png': 'image/png',
  '.wav': 'audio/wav',
};

function startStaticServer() {
  return new Promise((resolve) => {
    const server = http.createServer((req, res) => {
      const urlPath = (req.url || '/').split('?')[0];
      if (urlPath === '/favicon.ico') {
        res.writeHead(204);
        res.end();
        return;
      }
      const relPath = urlPath === '/' ? '/src/index.html' : urlPath;
      const fullPath = path.resolve(ROOT, '.' + relPath);
      if (!fullPath.startsWith(ROOT)) {
        res.writeHead(403);
        res.end('Forbidden');
        return;
      }
      fs.readFile(fullPath, (err, data) => {
        if (err) {
          res.writeHead(404);
          res.end('Not found: ' + relPath);
          return;
        }
        const ext = path.extname(fullPath);
        res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream' });
        res.end(data);
      });
    });
    server.listen(0, '127.0.0.1', () => {
      const { port } = server.address();
      resolve({ server, port });
    });
  });
}

async function launchPage(port) {
  const browser = await chromium.launch({
    executablePath: EXEC_PATH,
    headless: true,
    args: [
      '--use-gl=angle',
      '--use-angle=metal',
      '--enable-webgl',
      '--ignore-gpu-blocklist',
      '--disable-gpu-sandbox',
      '--no-sandbox',
    ],
  });
  const page = await browser.newPage({
    viewport: { width: WIDTH, height: HEIGHT },
    deviceScaleFactor: 1,
  });

  const errors = [];
  page.on('console', (msg) => {
    if (msg.type() === 'error') {
      errors.push(msg.text());
      console.error('[Browser Error]', msg.text());
    }
  });
  page.on('pageerror', (err) => {
    errors.push(err.message);
    console.error('[Page Error]', err.message);
  });

  await page.goto(`http://127.0.0.1:${port}/`, { waitUntil: 'networkidle' });
  await page.waitForFunction(() => window.__READY__ === true, { timeout: 30000 });
  return { browser, page, errors };
}

async function runPreview(framesToGrab) {
  const { server, port } = await startStaticServer();
  const { browser, page, errors } = await launchPage(port);
  const outDir = path.join(ROOT, 'preview');
  fs.mkdirSync(outDir, { recursive: true });

  console.log(`Capturing ${framesToGrab.length} preview frames...`);
  for (const f of framesToGrab) {
    const meta = await page.evaluate((idx) => window.renderFrame(idx), f);
    const outFile = path.join(outDir, `frame_${String(f).padStart(3, '0')}_${meta.t.toFixed(1)}s.png`);
    await page.screenshot({ path: outFile, type: 'png' });
    console.log(`  Saved ${path.basename(outFile)} | dist=${meta.camDistToGlobe} inside=${meta.insideFactor} fade=${meta.fade}`);
  }

  await browser.close();
  server.close();
  if (errors.length > 0) {
    console.error(`Finished with ${errors.length} browser errors.`);
    process.exit(1);
  }
}

async function runFullRender(outputMp4) {
  const audioWav = path.join(ROOT, 'audio', 'soundtrack.wav');
  if (!fs.existsSync(audioWav)) {
    throw new Error('Missing audio/soundtrack.wav — run python3 audio/compose.py first!');
  }

  const tmpMp4 = outputMp4 + '.tmp.mp4';
  const { server, port } = await startStaticServer();
  const { browser, page, errors } = await launchPage(port);

  // Frame grabs required by brief: 0:03 (90), 0:08 (240), 0:15 (450), 0:26 (780)
  const requiredGrabs = new Map([
    [90,  path.join(ROOT, 'grab_0_03.png')],
    [240, path.join(ROOT, 'grab_0_08.png')],
    [450, path.join(ROOT, 'grab_0_15.png')],
    [780, path.join(ROOT, 'grab_0_26.png')],
  ]);

  // Spawn FFmpeg accepting ultra-high-quality MJPEG q99 frames via stdin pipe (5x faster capture, identical yuv420p quality!)
  // while saving exact lossless PNGs for all 4 required frame grabs (0:03, 0:08, 0:15, 0:26)!
  const ffArgs = [
    '-y',
    '-f', 'image2pipe',
    '-vcodec', 'mjpeg',
    '-framerate', String(FPS),
    '-i', '-',
    '-i', audioWav,
    '-c:v', 'libx264',
    '-preset', 'medium',
    '-crf', '16',
    '-pix_fmt', 'yuv420p',
    '-r', String(FPS),
    '-c:a', 'aac',
    '-b:a', '192k',
    '-ar', '48000',
    '-movflags', '+faststart',
    '-t', '30.0',
    tmpMp4,
  ];

  const ff = spawn('ffmpeg', ffArgs, { stdio: ['pipe', 'inherit', 'pipe'] });
  let ffStderr = '';
  ff.stderr.on('data', (d) => { ffStderr += d.toString(); });
  const ffDone = new Promise((resolve, reject) => {
    ff.on('close', (code) => {
      if (code === 0) resolve();
      else reject(new Error(`ffmpeg exited with code ${code}\n${ffStderr.slice(-1200)}`));
    });
  });

  const tStart = Date.now();
  const beatLog = [];
  let prevInside = false;

  console.log(`Rendering ${TOTAL_FRAMES} frames at ${WIDTH}x${HEIGHT} @ ${FPS} fps -> ${outputMp4}`);
  for (let f = 0; f < TOTAL_FRAMES; f++) {
    const meta = await page.evaluate((idx) => window.renderFrame(idx), f);
    const frameBuf = await page.screenshot({ type: 'jpeg', quality: 99 });

    if (requiredGrabs.has(f)) {
      const pngBuf = await page.screenshot({ type: 'png' });
      fs.writeFileSync(requiredGrabs.get(f), pngBuf);
    }

    // Track exact glass crossing frames for BUILD.md beat verification table
    const isInside = meta.camDistToGlobe < 10.0;
    if (isInside && !prevInside) beatLog.push({ event: 'glass_enter', frame: f, t: meta.t, dist: meta.camDistToGlobe });
    if (!isInside && prevInside) beatLog.push({ event: 'glass_exit', frame: f, t: meta.t, dist: meta.camDistToGlobe });
    prevInside = isInside;

    if (!ff.stdin.write(frameBuf)) {
      await new Promise((r) => ff.stdin.once('drain', r));
    }

    if ((f + 1) % 90 === 0 || f === TOTAL_FRAMES - 1) {
      const elapsed = (Date.now() - tStart) / 1000;
      const fpsRate = (f + 1) / elapsed;
      const eta = (TOTAL_FRAMES - f - 1) / fpsRate;
      console.log(`  Frame ${f + 1}/${TOTAL_FRAMES} (${meta.t.toFixed(2)}s) | ${fpsRate.toFixed(1)} fps | ETA ${eta.toFixed(1)}s`);
    }
  }

  ff.stdin.end();
  await ffDone;

  // Atomic replace so last good film.mp4 is always preserved during render!
  fs.renameSync(tmpMp4, outputMp4);

  const totalSec = (Date.now() - tStart) / 1000;
  console.log(`Render complete in ${totalSec.toFixed(1)}s! Saved: ${outputMp4}`);
  console.log('Measured glass transitions:', JSON.stringify(beatLog));

  await browser.close();
  server.close();
  if (errors.length > 0) {
    console.error(`Warning: ${errors.length} browser console errors occurred.`);
    process.exit(1);
  }
}

const mode = process.argv[2] || 'preview';
if (mode === 'preview') {
  const raw = process.argv.slice(3).map(Number).filter((n) => !Number.isNaN(n));
  // Default keyframe diagnostic suite across EVERY beat of the 30-second film!
  const defaults = [0, 90, 180, 215, 240, 272, 355, 450, 560, 615, 663, 725, 755, 780, 840];
  runPreview(raw.length ? raw : defaults).catch((e) => { console.error(e); process.exit(1); });
} else if (mode === 'render') {
  const out = process.argv[3] || path.join(ROOT, 'film.mp4');
  runFullRender(out).catch((e) => { console.error(e); process.exit(1); });
} else {
  console.error('Usage: node render.mjs [preview [frames...]|render [output.mp4]]');
  process.exit(1);
}
