// one graphics job at a time on this computer. acquire(name) waits in line; the lock of a dead process is taken away.
import fs from 'node:fs'
import path from 'node:path'
const dir = path.resolve(import.meta.dirname, '../.cache/locks')
const alive = p => { try { process.kill(p, 0); return true } catch { return false } }
export async function acquire(name='gpu',who='',leave) {   // leave(): asked every few seconds while waiting, true = give up the place, acquire gives null
  fs.mkdirSync(path.join(dir, name), {recursive:true}); const me = `${String(Date.now()).padStart(15, '0')}-${process.pid}`, d = path.join(dir, name), f = path.join(d, me); fs.writeFileSync(f, who)
  const off = () => { try { fs.unlinkSync(f) } catch {} }; process.on('exit', off); for (const s of ['SIGINT','SIGTERM','SIGHUP']) process.on(s, () => { off(); process.exit(1) })
  const hold = path.resolve(import.meta.dirname, '../.cache/power-hold')
  for (let i = 1;;i++) { if (leave && i%12 === 0 && await leave()) { off(); return null } if (fs.existsSync(hold)) { await new Promise(r => setTimeout(r, 3000)); continue } const q = fs.readdirSync(d).sort().filter(x => { const p = +x.split('-')[1]; if (alive(p)) return true; try { fs.unlinkSync(path.join(d, x)) } catch {} return false }); if (q[0] === me) return off; await new Promise(r => setTimeout(r, 300)) }
}
// command line: node tools/lock.mjs <name> -- command args...
if (process.argv[1] && import.meta.filename === fs.realpathSync(process.argv[1])) {
  const i = process.argv.indexOf('--'), name = process.argv[2], {spawn} = await import('node:child_process'), off = await acquire(name, process.argv.slice(i+1).join(' ').slice(0, 200)); const c = spawn(process.argv[i+1], process.argv.slice(i+2), {stdio:'inherit'})
  for (const s of ['SIGINT','SIGTERM']) process.on(s, () => c.kill(s)); c.on('exit', k => { off(); process.exit(k ?? 1) })
}
