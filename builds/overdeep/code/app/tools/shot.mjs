// node tools/shot.mjs out-prefix "x,y,z,tx,ty,tz[,fov]" ... [--q=low] [--t=12] [--n=40] : renders still views with the game renderer
import { open } from './browser.mjs'; import fs from 'node:fs'; import path from 'node:path';
const a = process.argv.slice(2), opt = Object.fromEntries(a.filter(x => x.startsWith('--')).map(x => { const s = x.slice(2), i = s.indexOf('='); return i < 0 ? [s, '1'] : [s.slice(0, i), s.slice(i + 1)]; })), [pre, ...views] = a.filter(x => !x.startsWith('--')); if (opt.jsf) opt.js = fs.readFileSync(opt.jsf, 'utf8'); const t0 = Date.now();
const { page, close } = await open('?hold' + (opt.q ? '&' + opt.q : ''), { w: +(opt.w || 1920), h: +(opt.h || 1080) });
try { 
  await page.waitForFunction(() => window.G?.ready || window.G?.failed, null, { timeout: 120000 }); const f = await page.evaluate(() => G.failed); if (f) throw f; console.log('boot', Date.now() - t0, 'ms');
  for (let i = 0; i < views.length; i++) {
    const v = views[i].split(',').map(Number); const out = path.resolve(import.meta.dirname, '..', '..', 'temp', `${pre}_${i}.jpg`); fs.mkdirSync(path.dirname(out), { recursive: true });
    const info = await page.evaluate(async ([v, t, n, first, js]) => { if (js) await (0, eval)(`(async()=>{${js}})()`); if (first) { G.T.value = t; } G.look(...v); G.sh.force = true; for (let k = 0; k < n; k++) { G.step(1 / 60); if (k % 8 === 7) await G.r.backend.device.queue.onSubmittedWorkDone(); } const t0 = performance.now(); for (let k = 0; k < 10; k++) G.step(1 / 60); await G.r.backend.device.queue.onSubmittedWorkDone(); const ms = (performance.now() - t0) / 10; return { ms: +ms.toFixed(1), calls: G.r.info.render.drawCalls, tris: G.r.info.render.triangles }; }, [v, +(opt.t || 12), +(opt.n || 40), i === 0, opt.js || '']);
    await page.screenshot({ path: out, type: 'jpeg', quality: 92 }); console.log(out, JSON.stringify(info));
  }
} catch (e) { console.log('FAIL', String(e).slice(0, 1200)); } await close(); console.log('total', Date.now() - t0, 'ms'); process.exit(0);
