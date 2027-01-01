// RECORDS THE FILM from the running game: the autopilot plays, every picture is the sum of n small steps of the game.
//   node tools/film.mjs --out film/preview.mp4 --w 640 --n 4                quick look at the whole ride
//   node tools/film.mjs --out film/a.mp4 --w 1920 --n 40 --from 300 --to 600       only these pictures (the game is played up to there without pictures)
//   options: --fps 60 --sec 35.7 --sh .35 (shutter) --keep (keep the single pictures in film/frames/<name>) --crf 14 --wav other.wav (without it the game's own sound of exactly these pictures, --silent = none) --q "extra=address options" --m parts
// Pictures that exist already in film/frames/<name> are kept with --resume, so a stopped recording can go on.
//   --resume --redo 0-138,654-2064       keeps what is there and records only these pictures again (from, up to but without the last) and those that are missing
import fs from 'node:fs'
import path from 'node:path'
import {spawnSync} from 'node:child_process'
import {chromium} from 'playwright-core'
import {acquire} from './lock.mjs'
import {serve} from '../start.mjs'
const A = {}; for (let i = 2;i < process.argv.length;i++) { const a = process.argv[i]; if (a.startsWith('--')) { const n = process.argv[i+1]; if (n === undefined || n.startsWith('--')) A[a.slice(2)] = true; else { A[a.slice(2)] = n; i++ } } }
if (!A.noenc && spawnSync('ffmpeg', ['-version']).status !== 0) { console.log('ffmpeg is missing, and the recorder needs it at the end: https://ffmpeg.org'); process.exit(1) }
const root = path.resolve(import.meta.dirname, '..'), out = path.resolve(A.out || path.join(root, 'film/preview.mp4')), w = +(A.w || 640), h = +(A.h || Math.round(w*9/16)), n = +(A.n || 4), fps = +(A.fps || 60), sh = +(A.sh || .35), F = Math.round((A.sec || 35.7)*fps), from = +(A.from || 0), to = Math.min(F, +(A.to || F))
const name = path.basename(out).replace(/\.\w+$/, ''), dir = path.join(root, 'film/frames', name); fs.mkdirSync(dir, {recursive:true}); if (!A.resume) for (const f of fs.readdirSync(dir)) fs.unlinkSync(path.join(dir, f))
const file = k => path.join(dir, String(k).padStart(5, '0')+'.jpg'); let start = from; const redo = A.redo ? String(A.redo).split(',').map(x => x.split('-').map(Number)) : null, kept = k => redo && A.resume && fs.existsSync(file(k)) && !redo.some(([a,b]) => k >= a && k < b); if (A.resume && !redo) while (start < to && fs.existsSync(file(start))) start++
if (!A.local && !process.env.BM_LOCAL && !A.noenc) { const {hand} = await import('./pc/hand.mjs').catch(() => ({})), r = hand && await hand('film', process.argv.slice(2), out); if (r) { console.log(r.text); process.exit(r.code) } }
const off = await acquire('gpu', 'film '+name), server = await serve(0, 'site'), port = server.address().port, t0 = Date.now()
const b = await chromium.launchPersistentContext(path.join(root, '.cache/chrome'), {channel:process.env.BM_CHANNEL || 'chrome', headless:true, viewport:{width:w, height:h}, args:['--enable-gpu','--ignore-gpu-blocklist',`--use-angle=${process.env.BM_ANGLE || (process.platform === 'darwin' ? 'metal' : 'd3d11')}`,'--mute-audio','--disable-extensions','--no-first-run','--disable-background-timer-throttling']})
const page = await b.newPage(), seen = new Set; page.on('pageerror', e => { const s = 'ERROR '+(e.stack || e.message); if (!seen.has(s)) { seen.add(s); console.log(s.slice(0, 600)) } })
const q = new URLSearchParams(A.q || ''); q.set('man', 1); q.set('film', 1); q.set('w', w); q.set('h', h); if (A.m) q.set('m', A.m)
await page.goto(`http://127.0.0.1:${port}/?${q}`); await page.waitForFunction('window.G&&G.ready', null, {timeout:240000, polling:200}); console.log(`loaded in ${((Date.now()-t0)/1000).toFixed(1)} s`, JSON.stringify(await page.evaluate('G.errors')))
if (start > 0) await page.evaluate(async ([k,fps]) => { const T = k/fps, N = Math.round(T*240); for (let i = 0;i < N;i++) { G.tick(1/240); if (i%240 === 0) await new Promise(r => setTimeout(r)) } G.P.fresh = true }, [start, fps])
await page.evaluate(async () => { try { await G.P.warm() } catch (e) { console.warn(e) } G.P.fresh = true; G.mods.sound?.clear?.() })
const t1 = Date.now(), log = [], SKIP = 90   // kept pictures more than 90 before the next stretch are played in coarse steps, the last 90 exactly like the film
let done = 0, last = to-1; if (redo) while (last > start && kept(last)) last--
for (let k = start;k < to;k++) {
  if (redo && k > last) break
  if (redo && kept(k)) { let d = 1; while (d <= SKIP && kept(k+d)) d++; if (d > SKIP) { await page.evaluate(([fps]) => { for (let i = 0;i < 4;i++) G.tick(1/fps/4) }, [fps]); continue } }
  if (kept(k)) { const near = [1, 2, 3, 4].some(d => k+d < to && !kept(k+d)); await page.evaluate(([n,fps,sh,near]) => { if (near) G.shot(n, fps, sh); else { G.pass(n, fps, sh); G.P.fresh = true } }, [n, fps, sh, near]); continue }   // the game is played in exactly the same steps, without pictures
  done++
  const [d,st,lost] = await page.evaluate(([n,fps,sh]) => { G.shot(n, fps, sh); const r = G.ride.r; return [document.querySelector('canvas').toDataURL('image/jpeg', 1), [r.t, r.s, r.v, r.y, +r.air, r.rpm], G.P.r.getContext().isContextLost()] }, [n, fps, sh])
  if (lost) { console.log(`STOPPED: the graphics context was lost at picture ${k}. Nothing black was written. Run the same command again with --resume`); await b.close(); server.close(); off(); process.exit(4) }
  fs.writeFileSync(file(k), Buffer.from(d.split(',')[1], 'base64')); log.push([k, ...st.map(x => +(+x).toFixed(3))])
  if (done%60 === 0 || k === to-1) { const e = (Date.now()-t1)/1000, m = done; console.log(`${k+1}/${to}  ${(e/m).toFixed(2)} s per picture, ${((to-k-1)*e/m/60).toFixed(1)} min left  s=${st[1].toFixed(0)}`) }
}
fs.writeFileSync(out.replace(/\.\w+$/, '')+'.log.json', JSON.stringify(log))
if (!A.wav && !A.silent) { const t2 = Date.now(), d = await page.evaluate(async () => { if (!G.mods.sound?.film) return null; const a = new Uint8Array(await G.mods.sound.film()); let t = ''; for (let i = 0;i < a.length;i += 32768) t += String.fromCharCode(...a.subarray(i, i+32768)); return btoa(t) }).catch(e => { console.log('SOUND ERROR', e.message); return null }); if (d) { A.wav = out.replace(/\.\w+$/, '')+'.wav'; fs.writeFileSync(A.wav, Buffer.from(d, 'base64')); console.log(`sound ${((Date.now()-t2)/1000).toFixed(1)} s, ${(d.length*.75/1e6).toFixed(1)} MB`) } else console.log('no sound') }
await b.close(); server.close(); off()
if (!A.noenc) { const a = ['-y','-loglevel','error','-framerate',String(fps),'-start_number',String(from),'-i',path.join(dir, '%05d.jpg')]; if (A.wav) a.push('-i', path.resolve(A.wav)); a.push('-c:v','libx264','-preset',w > 1000 ? 'slow' : 'veryfast','-crf',String(A.crf || 16),'-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709','-movflags','+faststart'); if (A.wav) a.push('-c:a','aac','-b:a','256k','-shortest'); a.push(out); const r = spawnSync('ffmpeg', a, {stdio:'inherit'}); if (r.status !== 0) { console.log(`ffmpeg could not make the film. The single pictures are still in ${dir}`); process.exit(1) } console.log(out); if (!A.keep && !A.resume) for (const f of fs.readdirSync(dir)) fs.unlinkSync(path.join(dir, f)) } process.exit(0)
