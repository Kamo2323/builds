// TAKES PICTURES OF THE RUNNING GAME in a hidden Chrome (own profile, own graphics lock, so only one runs at a time).
//   node tools/shot.mjs --out shots/road/a.jpg --m road,gates --at 40                          bike at s = 40 m, chase camera
//   node tools/shot.mjs --out shots/x.jpg --t 1.2,3.5,6                                        play from the start, picture at these seconds (x_1.2.jpg ...)
//   node tools/shot.mjs --out shots/x.jpg --at 30,90 --cam "px,py,pz,lx,ly,lz,fov"             fixed camera
//   more: --n 16 (film steps per picture, 1 = quick), --w 960 --h 540, --q "a=1&b=2" extra address options, --settle .3 (seconds the game runs before the picture with --at),
//         --eval "js" runs in the page before the pictures (G is the game), --print "js expression" prints a value after the pictures, --live (60 smoothed live pictures instead of film), --sheet joins the pictures into one
import fs from 'node:fs'
import path from 'node:path'
import {execFileSync} from 'node:child_process'
import {chromium} from 'playwright-core'
import {acquire} from './lock.mjs'
import {serve} from '../start.mjs'
const A = {}; for (let i = 2;i < process.argv.length;i++) { const a = process.argv[i]; if (a.startsWith('--')) { const n = process.argv[i+1]; if (n === undefined || (n.startsWith('--') && !/^--?\d/.test(n))) A[a.slice(2)] = true; else { A[a.slice(2)] = n; i++ } } }
const root = path.resolve(import.meta.dirname, '..'), out = path.resolve(A.out || path.join(root, 'shots/shot.jpg')), w = +(A.w || 960), h = +(A.h || Math.round(w*9/16)), n = +(A.n || 16)
fs.mkdirSync(path.dirname(out), {recursive:true})
const sheet = files => { if (A.sheet && files.length > 1) { const s = out.replace(/(\.\w+)$/, '_sheet$1'), c = Math.ceil(Math.sqrt(files.length)); execFileSync('ffmpeg', ['-y','-loglevel','error',...files.flatMap(f => ['-i', f]),'-filter_complex', files.map((_,i) => `[${i}:v]scale=${Math.min(w, 800)}:-1[v${i}]`).join(';')+';'+files.map((_,i) => `[v${i}]`).join('')+`xstack=inputs=${files.length}:layout=${files.map((_,i) => { const x = i%c, y = Math.floor(i/c); return `${x ? Array(x).fill('w0').join('+') : 0}_${y ? Array(y).fill('h0').join('+') : 0}` }).join('|')}:fill=black`, s]); files.push(s) } }
const here = A.local || process.env.BM_LOCAL, H = here ? {} : await import('./pc/hand.mjs').catch(() => ({})), t00 = Date.now(); let off = null
while (!off) { if (H.hand) { const r = await H.hand('shot', process.argv.slice(2), out); if (r) { sheet(r.files); console.log(r.text); process.exit(r.code) } } off = await acquire('gpu', process.argv.slice(2).join(' '), H.ready) }
const t0 = Date.now()
const server = await serve(0, 'site'), port = server.address().port
const kill = setTimeout(() => { console.log('TIMEOUT after 240 s'); process.exit(2) }, +(A.timeout || 240)*1000)
const b = await chromium.launchPersistentContext(path.join(root, '.cache/chrome'), {channel:process.env.BM_CHANNEL || 'chrome', headless:true, viewport:{width:w, height:h}, args:['--enable-gpu','--ignore-gpu-blocklist',`--use-angle=${process.env.BM_ANGLE || (process.platform === 'darwin' ? 'metal' : 'd3d11')}`,'--mute-audio','--disable-extensions','--no-first-run']})
const page = await b.newPage(), log = []
page.on('pageerror', e => log.push('ERROR '+(e.stack || e.message))); page.on('console', m => { const t = m.type(), s = m.text(); if ((t === 'error' || t === 'warning' || /^!/.test(s)) && !/GPU stall|404/.test(s)) log.push(`${t}: ${s}`) }); page.on('response', r => { if (r.status() >= 400 && !/favicon/.test(r.url())) log.push(`${r.status()} ${r.url().replace(/.*?\/\/[^/]+/, '')}`) })
const q = new URLSearchParams(A.q || ''); q.set('man', 1); q.set('w', w); q.set('h', h); if (A.m !== undefined) q.set('m', A.m === true ? '' : A.m); if (A.cam) q.set('cam', A.cam)
await page.goto(`http://127.0.0.1:${port}/${A.page || ''}?${q}`); let ok = true
try { await page.waitForFunction('window.G&&G.ready||window.DONE', null, {timeout:120000, polling:100}) } catch { ok = false; log.push('NOT READY after 120 s') }
const files = []
if (ok) {
  if (A.eval) await page.evaluate(A.eval)
  const save = async f => { const d = await page.evaluate(`document.querySelector('canvas').toDataURL('${/png$/.test(f) ? 'image/png' : 'image/jpeg'}',.93)`); fs.writeFileSync(f, Buffer.from(d.split(',')[1], 'base64')); files.push(f) }
  const ext = path.extname(out), base = out.slice(0, -ext.length), at = A.at !== undefined ? String(A.at).split(',').map(Number) : null, ts = A.t !== undefined ? String(A.t).split(',').map(Number) : null, L = at || ts || [null]; let now = 0
  const take = () => page.evaluate(([n,live]) => { if (live) { for (let i = 0;i < 60;i++) { G.tick(1/60); G.P.render() } } else G.shot(n) }, [n, !!A.live])
  for (const x of L) { if (at) await page.evaluate(([s,e]) => { G.goto(s); G.skip(e) }, [x, +(A.settle || .3)]); else if (ts) { await page.evaluate(d => G.skip(d), x-now); now = x+(A.live ? 1 : 1/60) } await take(); if (await page.evaluate('!!G.P?.r?.getContext?.()?.isContextLost?.()')) { log.push(`ERROR the graphics context was lost at ${x}: this picture and the later ones are missing, run it again`); break } await save(L.length > 1 ? `${base}_${x}${ext}` : out) }
  if (A.print) console.log('print:', JSON.stringify(await page.evaluate(A.print)))
  const info = await page.evaluate('({took:G.took,errors:G.errors,tris:G.P.r.info.render.triangles,calls:G.P.r.info.render.calls,geo:G.P.r.info.memory.geometries,tex:G.P.r.info.memory.textures})').catch(() => null); if (info) { console.log('modules ms:', JSON.stringify(info.took), '| geometries', info.geo, 'textures', info.tex); for (const e of info.errors) log.push('MODULE '+e) }
}
await b.close(); server.close(); clearTimeout(kill); off()
sheet(files)
for (const f of files) console.log(f)
const seen = new Set(log.map(l => l.slice(0, 1200))); for (const l of [...seen].slice(0, 12)) console.log(l)
console.log(`waited ${((t0-t00)/1000).toFixed(0)} s, ran ${((Date.now()-t0)/1000).toFixed(1)} s`)
process.exit(ok && !log.some(l => /ERROR|MODULE/.test(l)) ? 0 : 1)
