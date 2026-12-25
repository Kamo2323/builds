// Shared launcher for headless checks with the installed Chrome on the real GPU.
import { chromium } from 'playwright-core'; import { spawn } from 'node:child_process'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
import { take } from './card.mjs';
const here = path.dirname(fileURLToPath(import.meta.url));
export const PORT = +(process.env.OD_PORT || 8137); // another port plays another copy of the game
export async function server() { try { await fetch(`http://127.0.0.1:${PORT}/`); return null; } catch { const p = spawn(process.execPath, [path.join(here, '..', 'serve.mjs'), PORT], { stdio: 'ignore', detached: true, windowsHide: true }); p.unref(); await new Promise(r => setTimeout(r, 500)); return null; } } // left running: several builders share it }
export async function open(query = '', { w = 1920, h = 1080, headless = true, quiet = false } = {}) {
  const free = await take(path.basename(process.argv[1] || 'capture', '.mjs')); // one line in gpu.lock, at most 110 seconds
  const srv = await server();
  // OD_PROFILE=<name>: keep a browser profile, so compiled shaders are reused between runs. One run at a time per name.
  const prof = process.env.OD_PROFILE && path.join(here, '..', '..', 'temp', 'profile-' + process.env.OD_PROFILE); const opts = { channel: 'chrome', headless, viewport: { width: w, height: h }, args: ['--enable-unsafe-webgpu', '--enable-features=WebGPUDeveloperFeatures', '--ignore-gpu-blocklist', '--disable-gpu-vsync', '--disable-frame-rate-limit', '--autoplay-policy=no-user-gesture-required', '--force-high-performance-gpu'] };
  const b = prof ? await chromium.launchPersistentContext(prof, opts) : await chromium.launch(opts); const page = prof ? (b.pages()[0] || await b.newPage()) : await b.newPage({ viewport: { width: w, height: h } });
  const seen = new Map();
  page.on('console', m => { const t = m.text(); if (quiet && m.type() !== 'error') return; const n = (seen.get(t) || 0) + 1; seen.set(t, n); if (n < 3) console.log(`[${m.type()}]`, t.slice(0, 900)); });
  page.on('pageerror', e => console.log('[pageerror]', String(e.stack || e).slice(0, 1500)));
  await page.goto(`http://127.0.0.1:${PORT}/${query}`);
  return { b, page, close: async () => { await b.close(); srv?.kill(); free(); } };
}
