// Renders the film in pieces and lets one render at a time use the graphics card. The lock file is tmp/gpu.lock, or gpu.lock in RENDER_LOCK_DIR.
// node gpu.mjs hold <command...>                       take the lock, run one command, drop the lock (short visual checks)
// node gpu.mjs film DIR WIDTH SPP [lossless] [gap]   render the film in resumable pieces. If DIR/approved.txt exists, only the pieces named
//                                                      in it are rendered, and names can be added while it runs. 'gap' frees the card for 2 minutes every 20.
import fs from 'fs'; import path from 'path'; import { spawn, execFileSync } from 'child_process'; import { fileURLToPath } from 'url';
const root = path.dirname(fileURLToPath(import.meta.url)), S = process.env.RENDER_LOCK_DIR || path.join(root, 'tmp'), LOCK = `${S}/gpu.lock`; fs.mkdirSync(S, { recursive: true });
const HOLD = 20 * 60e3, GAP = process.argv.includes('gap') ? 2 * 60e3 : 0, sleep = ms => new Promise(r => setTimeout(r, ms)), clock = () => new Date().toTimeString().slice(0, 8), say = s => console.log(`${clock()} ${s}`);
const alive = p => { try { process.kill(p, 0); return true; } catch (e) { return e.code === 'EPERM'; } };
const stamp = () => { const d = new Date(); return new Date(d - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 19); };
let line = null; const read = () => { try { return fs.readFileSync(LOCK, 'utf8'); } catch { return null; } };
// The lock may hold several lines, because another build may add its own under ours. Each line names a pid.
const lines = t => (t || '').split(/\r?\n/).map(s => s.trim()).filter(Boolean), pid = l => +(l.match(/pid (\d+)/) || [])[1] || 0;
const others = t => lines(t).filter(l => pid(l) !== process.pid && pid(l) && alive(pid(l))); // living holders that are not us
async function take() {
  for (let told = ''; ;) { const l = read(); if (l != null) { const o = others(l); if (o.length) { if (told !== o[0]) say('waiting for: ' + (told = o[0])); await sleep(5e3); continue; } await sleep(1500); if (read() !== l) continue; say('replacing a stale lock: ' + lines(l).join(' / ')); try { fs.unlinkSync(LOCK); } catch { } }
    line = `night-train-film | ${stamp()} | pid ${process.pid}`; try { fs.writeFileSync(LOCK, line + '\n', { flag: 'wx' }); } catch { line = null; continue; } await sleep(300); if (lines(read())[0] === line) { say('lock taken'); return; } line = null; } }
function drop() { if (!line) return; const t = read(), rest = lines(t).filter(l => pid(l) !== process.pid); if (t != null && rest.length < lines(t).length) { if (rest.length) fs.writeFileSync(LOCK, rest.join('\n') + '\n'); else fs.unlinkSync(LOCK); say('lock dropped' + (rest.length ? ', left in place: ' + rest.join(' / ') : '')); } line = null; }
const kids = new Set(); const kill = () => { for (const k of kids) try { execFileSync('taskkill', ['/PID', String(k.pid), '/T', '/F'], { stdio: 'ignore' }); } catch { } }; process.on('exit', () => { kill(); drop(); }); for (const s of ['SIGINT', 'SIGTERM', 'SIGHUP']) process.on(s, () => process.exit(1));
const run = (cmd, args, log) => new Promise(r => { const o = log ? fs.openSync(log, 'w') : 'inherit', k = spawn(cmd, args, { cwd: root, stdio: ['ignore', o, o] }); kids.add(k); k.on('close', c => { kids.delete(k); if (log) fs.closeSync(o); r(c); }); });
const probe = f => { try { return +execFileSync('ffprobe', ['-v', 'error', '-count_packets', '-select_streams', 'v', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', f]).toString().trim().replace(',', ''); } catch { return -1; } };
// name, start, end, shader cache. Two pieces with the same cache never run together.
export const PIECES = [['a1', 0, 4, 'open'], ['b1', 7.5, 11, 'dine'], ['a2', 4, 7.5, 'open'], ['b2', 11, 14, 'dine'], ['c1', 14, 18, 'green'], ['d1', 22, 25.6, 'sea'], ['c2', 18, 22, 'green'], ['d2', 25.6, 29, 'sea'], ['e1', 29, 33.2, 'lib'], ['f1', 37, 40.5, 'obs'], ['e2', 33.2, 37, 'lib'], ['f2', 40.5, 44, 'obs'], ['g1', 44, 49, 'reveal'], ['h1', 49, 53.2, 'rev2'], ['h2', 53.2, 57.5, 'reveal']];
async function film(dir, w, spp, ...o) {
  const D = path.resolve(root, dir), ll = o.includes('lossless') ? ['lossless=1'] : []; fs.mkdirSync(D, { recursive: true }); const ok = p => fs.existsSync(`${D}/${p[0]}.ok`), left = () => PIECES.filter(p => !ok(p)), may = () => { try { const a = fs.readFileSync(`${D}/approved.txt`, 'utf8').split(/\s+/); return left().filter(p => a.includes(p[0])); } catch { return left(); } }; const fails = {};
  while (left().length) {
    await take(); const t0 = Date.now(), busy = new Set(), going = new Set(); let stop = false;
    const lane = async () => { while (!stop && (!GAP || Date.now() - t0 < HOLD)) { const p = may().find(p => !going.has(p[0]) && !busy.has(p[3])); if (!p) { if (!left().some(p => !going.has(p[0]))) return; await sleep(500); continue; } going.add(p[0]); busy.add(p[3]); const f = `${D}/${p[0]}.mp4`, a = Date.now(), want = Math.round(p[2] * 30) - Math.round(p[1] * 30);
      const c = await run('node', ['film.mjs', `t0=${p[1]}`, `t1=${p[2]}`, `out=${f}`, `w=${w}`, `spp=${spp}`, 'adapt=1', `prof=${p[3]}`, ...ll], `${D}/${p[0]}.log`); const n = c ? -1 : probe(f); busy.delete(p[3]); if (n === want) { fs.writeFileSync(`${D}/${p[0]}.ok`, ''); say(`${p[0]} done, ${n} frames in ${Math.round((Date.now() - a) / 1000)} s`); } else { say(`${p[0]} FAILED, exit ${c}, ${n} of ${want} frames`); if ((fails[p[0]] = (fails[p[0]] || 0) + 1) > 1) stop = true; } going.delete(p[0]); } };
    await Promise.all([lane(), sleep(3000).then(lane)]); drop(); if (stop) { say('stopping: a piece failed twice'); process.exit(1); } if (left().length) { say(`${left().length} pieces left`); await sleep(GAP); } }
  fs.writeFileSync(`${D}/list.txt`, [...PIECES].sort((a, b) => a[1] - b[1]).map(p => `file '${p[0]}.mp4'`).join('\n')); say('all pieces done'); }
const [mode, ...rest] = process.argv.slice(2);
if (mode === 'hold') { await take(); const c = await run(rest[0], rest.slice(1)); drop(); process.exit(c); } else if (mode === 'film') await film(...rest); else if (mode) { console.log('hold or film'); process.exit(1); }
