import { open } from './browser.mjs'; import fs from 'node:fs';
const { page, close } = await open('?hold', { quiet: true }); await page.waitForFunction(() => window.G?.ready || window.G?.failed, null, { timeout: 60000 });
await page.evaluate(async (js) => { await (0, eval)(`(async()=>{${js}})()`); }, fs.readFileSync(process.argv[2], 'utf8'));
const c = await page.context().newCDPSession(page); await c.send('Profiler.enable'); await c.send('Profiler.setSamplingInterval', { interval: 200 }); await c.send('Profiler.start');
console.log(await page.evaluate(() => G.prof(60).then(JSON.stringify))); const { profile } = await c.send('Profiler.stop');
const self = new Map(), dt = profile.timeDeltas, id = new Map(profile.nodes.map(n => [n.id, n])); profile.samples.forEach((s, i) => { const n = id.get(s), f = n.callFrame, k = f.functionName + ' ' + f.url.split('/').pop() + ':' + f.lineNumber; self.set(k, (self.get(k) || 0) + dt[i]); });
const tot = [...self.values()].reduce((a, b) => a + b, 0); console.log('total ms/frame', (tot / 60000).toFixed(2)); for (const [k, v] of [...self].sort((a, b) => b[1] - a[1]).slice(0, +(process.argv[3] || 28))) console.log((v / 60000).toFixed(2), k); await close(); process.exit(0);
